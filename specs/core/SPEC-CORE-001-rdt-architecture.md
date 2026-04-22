# SPEC-CORE-001 — Kimera-LLM RDT Architecture
# Version: 1.0.0 | Priority date: 2026-04-22
# Classification: PRIVATE — IP #15 (OODA-Fused Transformer)


> ⚠️ **AMEND PENDING · SPEC-META-LLM-001 tenant integration** — este spec será atualizado para suportar tenancy multi-projeto (project_id + tenant_id + LoRA hierarchy L0-L3). Ver SPEC-META-LLM-001 §11.

═══════════════════════════════════════════════════════════════════
§1. MATHEMATICAL FOUNDATION
═══════════════════════════════════════════════════════════════════

§1.1 Recurrent Depth Transformer (RDT)

  Hidden state evolution:
    h_0    = Prelude(x)                          [86M params, frozen]
    h_{t+1} = A·h_t + B·e + Transformer(h_t, e) [43M, weight-shared]
    y      = Coda(h_N)                           [remaining params]

  Where:
    x ∈ ℝ^{d_model}   = input observation
    e ∈ ℝ^{d_model}   = injected context (continuous input)
    h_t ∈ ℝ^{d_model}  = hidden state at iteration t
    A ∈ ℝ^{d×d}       = state transition matrix
    B ∈ ℝ^{d×d}       = input injection matrix
    d_model = 2048 (7B variant) | 1536 (3B) | 1024 (1B)

§1.2 Stability Constraint (mandatory)

  Spectral radius: ρ(A) < 1
  Enforced via: spectral normalization during training
    A_norm = A / max(ρ(A), 1.0 + ε)  where ε = 1e-8

  Proof of convergence:
    ||h_{t+1} - h*|| ≤ ρ(A) · ||h_t - h*||
    Since ρ(A) < 1: lim_{t→∞} h_t = h* (fixed point)
    BOA threshold τ detects proximity to h*

§1.3 BOA Halting Condition

  score_t = σ(W_boa · h_t + b_boa)  ∈ [0, 1]
  HALT if score_t > τ_specialist

  τ values by specialist:
    governance:  0.80
    enterprise:  0.75
    design:      0.80
    code:        0.75
    voice:       0.85
    trading:     0.80

  N_max bounds (prevents infinite loops):
    1B model: N_max = 2
    3B model: N_max = 4
    7B model: N_max = 8
    13B model: N_max = 12
    30B model: N_max = 16

§1.4 MLA LoRA KV Compression

  Standard KV: K, V ∈ ℝ^{seq × n_heads × d_head}
    Memory: 2 × seq × n_heads × d_head × sizeof(f16)

  MLA compressed KV:
    C_KV = W_down · concat(K, V)  ∈ ℝ^{seq × r}  where r = 64
    K = W_up_K · C_KV
    V = W_up_V · C_KV

  Memory reduction:
    Standard: 2 × 4096 × 32 × 128 × 2 = 67MB per layer
    MLA r=64: 4096 × 64 × 2 = 0.5MB per layer
    Ratio: 134× reduction (confirmed in DISC-042)


═══════════════════════════════════════════════════════════════════
§2. RUST TYPE SYSTEM
═══════════════════════════════════════════════════════════════════

§2.1 Core Types

```rust
/// RDT hidden state
#[derive(Clone, Debug)]
pub struct HiddenState {
    pub tensor: Tensor,           // shape: [batch, d_model]
    pub iteration: u32,
    pub boa_score: f32,
    pub converged: bool,
}

/// BOA halting configuration per specialist
#[derive(Clone, Debug, Deserialize)]
pub struct HaltingConfig {
    pub threshold: f32,           // τ (0.0-1.0)
    pub n_max: u32,               // max iterations
    pub early_exit_ratio: f32,    // stop if score delta < this
}

/// LoRA adapter (domain + client + device layers)
#[derive(Clone, Debug)]
pub struct LoraAdapter {
    pub id: String,               // "governance-3b-v0.1.0"
    pub rank: usize,              // 64 default
    pub alpha: f32,               // LoRA scaling factor
    pub A: Tensor,                // down-projection [d_model, r]
    pub B: Tensor,                // up-projection [r, d_model]
    pub target_layers: Vec<usize>,// which Recurrent Block layers
}

/// Specialist runtime state
pub struct KimeraLlmRuntime {
    pub prelude: Arc<PreludeModel>,         // 86M, shared + frozen
    pub recurrent: Arc<RecurrentBlock>,     // 43M, weight-shared
    pub coda: Arc<CodaModel>,              // variable
    pub active_adapters: LruCache<String, LoraAdapter>,  // max 3
    pub halting_config: HaltingConfig,
    pub boa_head: Arc<BioScoreHead>,        // score_t = σ(W·h + b)
}
```

§2.2 Forward Pass Algorithm

```rust
impl KimeraLlmRuntime {
    pub async fn forward(
        &self,
        observation: &Observation,
        context: &KcpContext,
    ) -> Result<KopOutput, KimeraError> {

        // Stage 1: Prelude (B1+B2 equivalent)
        let e = self.encode_context(context);   // B·e injection
        let mut h = self.prelude.forward(observation)?; // h_0

        // Stage 2: Recurrent Block (B3 equivalent, AirLLM)
        let mut n = 0u32;
        let boa_score = loop {
            // AirLLM: load only current layer slice
            let layer_slice = self.recurrent
                .load_layers(n, self.halting_config.n_max)
                .await?;

            // h_{t+1} = A·h_t + B·e + T(h_t, e)
            h = self.recurrent.step(&h, &e, &layer_slice)?;

            // Apply active LoRA adapter
            if let Some(adapter) = self.get_active_adapter() {
                h = adapter.apply(&h)?;
            }

            // BOA halting check
            let score = self.boa_head.score(&h)?;
            n += 1;

            if score > self.halting_config.threshold
                || n >= self.halting_config.n_max
            {
                break score;
            }
        };

        // Emit Phase Commit
        self.emit_phase_commit(observation, &h, boa_score, n)?;

        // Stage 3: Coda (G1 equivalent)
        let output = self.coda.forward(&h)?;

        // Route to KOP format
        Ok(self.kop_router.route(output, boa_score)?)
    }
}
```

§2.3 Adaptive Parameter Selection State Machine

```
States:
  CLASSIFY   → Idle, awaiting request
  DRAFT_1B   → Sub-agent 1.5B running (N=1-2)
  PROCESS_3B → Manager 3B running (N=2-4)
  PROCESS_7B → Manager 7B running (N=4-8)
  ESCALATE   → Requesting Master 30B via KCP
  DELIVER    → Output ready

Transitions:
  CLASSIFY   →[pred > 0.85]→ DRAFT_1B
  CLASSIFY   →[0.65-0.85]→  PROCESS_3B
  CLASSIFY   →[< 0.65]→     PROCESS_7B
  CLASSIFY   →[out-domain]→  ESCALATE

  DRAFT_1B   →[BOA ≥ τ]→    DELIVER
  DRAFT_1B   →[BOA < τ, n=2]→ PROCESS_3B

  PROCESS_3B →[BOA ≥ τ]→    DELIVER
  PROCESS_3B →[BOA < τ, n=4]→ PROCESS_7B

  PROCESS_7B →[BOA ≥ τ]→    DELIVER
  PROCESS_7B →[BOA < τ, n=8]→ ESCALATE

  ESCALATE   →[KCP response]→ DELIVER
  ESCALATE   →[timeout 5s]→   DELIVER (partial)
```


═══════════════════════════════════════════════════════════════════
§3. PERFORMANCE SPECIFICATIONS
═══════════════════════════════════════════════════════════════════

§3.1 Latency Budgets (KS-5 Xeon-E3 1270 v6, AVX2)

  Sub-agent 1.5B Q4_K (N=1):  50ms ± 10ms
  Manager 3B Q4_K (N=2):      80ms ± 15ms
  Manager 3B Q4_K (N=4):     160ms ± 25ms
  Manager 7B Q4_K (N=2):     120ms ± 20ms
  Manager 7B Q4_K (N=6):     380ms ± 50ms
  KCP round-trip Contabo LAN:  3.3ms ± 0.5ms
  LoRA hot-swap (cold):        200ms (disk read)
  LoRA hot-swap (LRU cached):    5ms (RAM)

§3.2 Memory Guarantees

  Prelude always loaded: 130MB (86M × 1.5 bytes/param Q8_K)
  Recurrent peak (1 layer): 7MB (43M/6 layers × 1.0 bytes Q6_K)
  Coda loaded on demand: 50MB
  3 LoRA adapters cached: 150MB
  KV cache per request (MLA): 0.5MB × N_layers

  Total peak per specialist: ~350MB
  Available on KS-5 64GB: 182 simultaneous specialists

§3.3 Throughput on KS-5

  Single specialist sequential: 8-20 tok/s
  Speculative decoding (1.5B→7B):
    Acceptance rate target: >70%
    Effective throughput: 32-120 tok/s
  4 specialists concurrent: 32-48 tok/s combined


═══════════════════════════════════════════════════════════════════
§4. LORA ADAPTER SPECIFICATION
═══════════════════════════════════════════════════════════════════

§4.1 Adapter Hierarchy

  Level 1 — Domain adapter (~50MB):
    Target: Recurrent Block layers 0-5 (all)
    Rank: r=64
    Alpha: α=128 (scaling = α/r = 2.0)
    Training: 3500+ pairs, 1 epoch, lr=2e-4
    File: {specialist}-{version}.lora.safetensors

  Level 2 — Client adapter (~8MB):
    Target: Recurrent Block layers 2-4 (middle)
    Rank: r=16
    Alpha: α=32
    Training: 500+ pairs client-specific
    File: {specialist}-{client}-{version}.lora.safetensors

  Level 3 — Device adapter (~2MB):
    Target: Coda layers only
    Rank: r=8
    Alpha: α=16
    Training: 200+ pairs device interactions
    File: {specialist}-{device}-{version}.lora.safetensors

§4.2 Hot-swap Protocol

  1. Request arrives with [domain, client, device]
  2. Compose adapter key: "{domain}/{client}/{device}"
  3. Check LRU cache (max 3 adapters × 50MB = 150MB)
  4. If miss: load from disk (200ms one-time)
  5. If evict needed: LRU eviction, persist to disk
  6. Apply adapter: h_adapted = h + ΔW(h) where ΔW = B·A (rank decomp)
  7. No model restart required

§4.3 Federated LoRA Delta Sync (via KCP)

  When specialist learns new pattern:
    delta = current_lora_weights - previous_lora_weights
    if ||delta||_F > threshold_update:
        KCP broadcast: {
            adapter_id, delta_bytes, boa_score_improvement,
            n_examples_that_caused_update, ed25519_sig
        }

  Receiver applies delta:
    new_weights = current_weights + learning_rate × delta
    Verify: ed25519_verify(delta_bytes, sig, sender_pubkey)
    If valid: merge, emit Phase Commit class=AdapterUpdate
    If invalid: discard, log security event


═══════════════════════════════════════════════════════════════════
§5. AIRLLM LAYER LOADING SPECIFICATION
═══════════════════════════════════════════════════════════════════

§5.1 Layer Loading Algorithm

  Model: N_layers total (e.g., 32 for 7B)
  GPU VRAM budget: V_max (e.g., 200MB on KS-5)
  Layer size: L_size = total_params / N_layers

  Algorithm:
    for t in 0..N_loops:
      layer_idx = t % N_layers  (wrap if N_loops > N_layers)
      
      if layer_idx not in vram_cache:
        if vram_used + L_size > V_max:
          evict oldest layer from cache
        load_layer_from_disk(layer_idx)
        vram_cache[layer_idx] = loaded_layer
        vram_used += L_size

      h = vram_cache[layer_idx].forward(h, e)

      if boa_head.score(h) > threshold:
        break  # early exit

§5.2 Prefetch Strategy

  During t=0, prefetch layers 1,2 in background thread
  During t=1, prefetch layer 3
  Overlaps compute with IO: reduces effective latency 30-40%

§5.3 Layer Eviction Policy

  Priority (higher = keep):
    Prelude layers: always keep (never evict)
    BOA head:       always keep
    Recently used:  standard LRU
    LoRA target layers: bump priority × 2


═══════════════════════════════════════════════════════════════════
§6. QUANTIZATION SPECIFICATION (per DISC-017)
═══════════════════════════════════════════════════════════════════

§6.1 Q-Mixed Strategy (IP #15 novel contribution)

  Region          Layers    Quant     Bits/weight  SNR (dB)
  ─────────────── ───────── ───────── ──────────── ────────
  Embedding       embed     Q8_K      8.50         66.0
  Prelude/Percep  0-5       Q4_K_S    4.50         31.1
  Recurrent/Reas  6-12      Q6_K      6.56         48.0
  Coda/Generation 13-17     Q4_K_S    4.50         31.1
  Output head     output    Q8_K      8.50         66.0
  BOA head        boa       FP16      16.00        76.5 (precision critical)

  Rationale:
    Reasoning layers (6-12) = D2 Score segment → protect SNR
    BOA head = halting decision → maximum precision
    Peripheral layers = tolerant to noise

§6.2 Compound Noise Budget

  Full forward path SNR: 20.6 dB (borderline, acceptable)
  D2 Score isolated path: 39.5 dB (clean)
  Mitigation:
    - BOA isolates scoring to Q6_K layers only
    - Distillation training makes model noise-aware
    - Claude fallback <10% for high-complexity (v0.2.0)


═══════════════════════════════════════════════════════════════════
§7. FAILURE MODES AND RECOVERY
═══════════════════════════════════════════════════════════════════

  Failure              Impact              Recovery
  ─────────────────    ──────────────────  ──────────────────────
  LoRA load timeout    Use base model      Warn, degrade gracefully
  BOA never converges  N_max reached       Deliver partial, log
  KCP peer timeout     Can't escalate      Local fallback, queue
  OOM during load      Layer load fails    Reduce batch size, retry
  Spectral violation   Training instable   Rollback to prev adapter
  Ed25519 fail         Reject delta        Log security event, alert

§7.1 Graceful Degradation Stack

  Tier 1: full specialist (3B/7B + LoRA + BOA)
  Tier 2: base model only (no LoRA adapter)
  Tier 3: sub-agent 1.5B only (minimal)
  Tier 4: KCP delegation to peer (if available)
  Tier 5: Claude proxy fallback (v0.2.0 only, <10%)


═══════════════════════════════════════════════════════════════════
§8. TEST VECTORS
═══════════════════════════════════════════════════════════════════

§8.1 BOA Convergence Test

  Input: observation {situation_key: "brain_sync_error",
                      redis_ok: false, cpu: 45.2}
  Expected:
    N_loops_to_converge: 2 ± 1
    final_boa_score: 0.91 ± 0.02
    phase_commit_class: Normal (known pattern)

§8.2 Speculative Decoding Acceptance Test

  Draft model: governance-1.5b
  Verify model: governance-3b
  Test corpus: 1000 governance queries
  Expected acceptance rate: >70%
  If <70%: increase draft temperature by 0.1, retry

§8.3 Memory Budget Test

  Load governance-3b + enterprise-7b simultaneously
  Expected peak VRAM: <500MB (both AirLLM)
  Expected RAM: <2GB total
  Test on: KS-5 64GB (must have >62GB free after load)

§8.4 LoRA Hot-swap Latency Test

  3 adapters in cache (LRU full)
  Request 4th adapter (cache miss)
  Expected: <250ms to serve first token
  Cached adapter swap: <10ms
