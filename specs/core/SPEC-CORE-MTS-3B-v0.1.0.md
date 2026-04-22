# SPEC-CORE-MTS-3B — Kimera Mythos Transformer Series 3B Base
# Version: 0.1.0 | Priority date: 2026-04-22
# Classification: PRIVATE (IP-sensitive — kimera-llms repo)
# Supersedes: (new)  |  Depends: SPEC-CORE-001, SPEC-CORE-002, SPEC-TRAIN-001,
#                                SPEC-034, SPEC-PROTO-001, AUDIT-2026-04-22


> ⚠️ **AMEND PENDING · SPEC-META-LLM-001 tenant integration** — quando Control
> Plane chegar, este spec ganha project_id + tenant_id nos LoRA adapters
> (L0-L3 hierarchy).

> 🎯 **Primeiro teste: domínio enterprise** (não governance). Escolha
> pragmática — enterprise domain é customer-facing, produz validação B2B
> direta, e tem mais superfície pra calibrar ACTHalting.

═══════════════════════════════════════════════════════════════════
§1. IDENTIDADE
═══════════════════════════════════════════════════════════════════

  Nome canônico:     `kimera-mts-3b-<specialist>-v<M>.<m>.<p>`
  Família:           Kimera-MTS (Mythos Transformer Series)
  Arquitetura:       Recurrent-Depth Transformer (RDT) · OpenMythos-based
  Base:              Qwen2.5-3B-Instruct (Apache 2.0) + OpenMythos (MIT)
  Primeiro variant:  `kimera-mts-3b-enterprise-v0.1.0`

  IP claims:
    #13  Adaptive Semantic Resolution   (halting adaptive N)
    #14  OODA 12-Task Container         (integração scheduler externo)
    #15  OODA-Fused Transformer         (RDT loop = OODA interno)
    #17  OODA Phase Commits             (BOA score emission)
    #22  KCP Resource Federation        (hot-swap adapter entre clientes)
    #10  BOA Visual Scoring             (halting_score driver)

  Brand discipline (ADR-020):
    - Internal code: "Kimera-MTS", "RDT", "OODA", "BOA" permitidos
    - Customer-facing: sanitized via CI brand-leak gate (task #121)


═══════════════════════════════════════════════════════════════════
§2. ARQUITETURA BASE
═══════════════════════════════════════════════════════════════════

§2.1 Stack composicional (OpenMythos structure + Qwen2.5 weights)

    ┌─ Embedding (vocab=32000, dim=3072) ← Qwen2.5 tokenizer-aligned
    │
    ├─ Prelude (2 layers)  ─── FROZEN   ← Qwen2.5 layers [0,1]
    │
    ├─ RecurrentBlock (1 layer, weight-shared, looped N=1..4)
    │   h_{t+1} = A·h_t + B·e + Transformer(h_t, e)
    │   A ∈ ℝ^{3072×3072}, spectral norm ρ(A)<1
    │   B ∈ ℝ^{3072×3072}, LTI injection (learnable)
    │   ACTHalting head: σ(W·h_t + b), threshold=0.80, N_max=4
    │
    ├─ Coda (2 layers)    ─── LIGHTLY ADAPTED (LoRA r=16)
    │                        ← Qwen2.5 layers [penúltimos 2]
    │
    ├─ RMSNorm → LM head  ← Qwen2.5 original lm_head (frozen)

§2.2 Params breakdown

    Prelude (frozen):      ~330M   (Qwen2.5 layer 0-1 reused)
    RecurrentBlock (new):  ~43M    (shared block + A, B, halting)
    Coda (LoRA-adapted):   ~330M base + ~5M LoRA trainable
    LM head (frozen):      ~100M
    ─────────────────────────────
    Total active:         ~803M (3B conceptual via recurrence depth)
    Trainable:            ~48M  (Recurrent new + Coda LoRA)
    Trainable after NF4+LoRA r=64: ~2-5M real gradient params

§2.3 Attention config (MLA)

    attn_type:         "mla"
    kv_lora_rank:      256       → 97% KV cache compression
    q_lora_rank:       512
    qk_rope_head_dim:  32
    qk_nope_head_dim:  64
    v_head_dim:        64
    n_heads:           16

§2.4 MoE FFN (no RecurrentBlock)

    n_experts:         64
    n_shared_experts:  2
    n_experts_per_tok: 4
    expert_dim:        2048


═══════════════════════════════════════════════════════════════════
§2.5 ENGINEERING FLOW DIAGRAMS
═══════════════════════════════════════════════════════════════════

§2.5.1 Stack anatomy (static structure)

   ┌──────────────────────────────────────────────────────────────┐
   │                  KIMERA-MTS-3B ENTERPRISE v0.1.0             │
   │                                                              │
   │  INPUT tokens (B, T) ∈ ℤ^{vocab=32000}                       │
   │         │                                                    │
   │         ▼                                                    │
   │  ┌─────────────────┐                                         │
   │  │  Embedding      │  token_id → dim=3072                    │
   │  │  ← Qwen2.5      │  FROZEN (reuse pretrained)              │
   │  └────────┬────────┘                                         │
   │           │ (B, T, 3072)                                     │
   │           ▼                                                  │
   │  ┌─────────────────┐                                         │
   │  │  PRELUDE (x2)   │  layer[0], layer[1] Qwen2.5             │
   │  │  330M params    │  FROZEN · preserves base knowledge      │
   │  │  MLA attention  │  kv_lora_rank=256, q_lora_rank=512      │
   │  │  MoE FFN        │  64 experts, 2 shared, 4 per token      │
   │  └────────┬────────┘                                         │
   │           │ h_0 = Prelude(embedding(x))                      │
   │           ▼                                                  │
   │  ┌══════════════════════════════════════════════════════════┐│
   │  │       RECURRENT BLOCK  (43M, weight-shared, NEW)          ││
   │  │                                                           ││
   │  │   for t in 1..N_max (N=1..4):                             ││
   │  │     h_t = A · h_{t-1} + B · e + Transformer(h_{t-1}, e)   ││
   │  │           ↑                ↑          ↑                   ││
   │  │     state A∈ℝ^{d×d}   injection     MLA + MoE             ││
   │  │     ρ(A) < 1          B·e learnable shared block          ││
   │  │                                                           ││
   │  │     score_t = σ(W_boa · h_t + b_boa)                      ││
   │  │                                                           ││
   │  │     HALT if score_t ≥ τ (0.80) OR t == N_max              ││
   │  │           → emit Phase Commit {situation, t, score}       ││
   │  └══════════════════════════════════════════════════════════┘│
   │           │ h_N (halted at N loops)                          │
   │           ▼                                                  │
   │  ┌─────────────────┐                                         │
   │  │  CODA (x2)      │  layer[-2], layer[-1] Qwen2.5           │
   │  │  330M base      │  + LoRA r=16 domain light adaptation    │
   │  │  + 5M trainable │  (enterprise KOP mode = text + hybrid)  │
   │  └────────┬────────┘                                         │
   │           │                                                  │
   │           ▼                                                  │
   │  ┌─────────────────┐                                         │
   │  │ RMSNorm+LM head │ ← Qwen2.5 original (FROZEN)             │
   │  └────────┬────────┘                                         │
   │           ▼                                                  │
   │  OUTPUT logits (B, T, vocab=32000)                           │
   │         + halt_trace  [(t, score_t)...]  ← BOA commits       │
   └──────────────────────────────────────────────────────────────┘

§2.5.2 Inference flow (dynamic with adaptive halting)

   Panel Gateway :9225 (OODA Rust)          MTS-3B Sidecar Python
   ───────────────────────────────────     ──────────────────────────────
   
   B1/B2 Observe+Orient                           
        ↓ situation_key("contract_review")        
        ↓ observation = {parties:2, cls:lgpd}     
                                                  
   POST /v1/mts/enterprise-3b/infer ─────────────► Prelude (frozen forward)
        body: {                                          ↓ h_0
          input: observation,                     ┌──────────────────────┐
          loop_context: {iter: 0},                │  Loop t=1            │
          halting_threshold: 0.80                 │  h_1 = A·h_0 + B·e   │
        }                                         │  score_1 = 0.72      │
                                                  │  halt? No            │
                                                  │      ↓               │
                                                  │  Loop t=2            │
                                                  │  h_2 = A·h_1 + B·e   │
                                                  │  score_2 = 0.83      │
                                                  │  halt? YES (≥0.80)   │
                                                  └──────────┬───────────┘
                                                             ↓ h_2
                                                  Coda (LoRA forward)
                                                             ↓
                                                  RMSNorm → LM head
                                                             ↓
   B3 Decide ← response JSON ──────────────────── response + halt_trace
        ↓                                          {
   D2 Score (real, não stub 0.5)                     output: "Decisão: ...",
        ↓ boa_score = 0.83                           n_loops: 2,
   D3 Trigger Phase Commit Ed25519                   halt_scores: [0.72, 0.83],
        ↓                                            adapter: "enterprise-contracts-lora"
   G1 Act → user-facing response                   }

§2.5.3 Training flow (BPTT + LoRA · fase 3 calibration)

   enterprise-dataset-v1.jsonl (10K pairs chatml)
         │
         ▼
   ┌─────────────────────────────────────────────────────┐
   │  Training loop (PyTorch + peft + bnb 4-bit NF4)     │
   │                                                     │
   │  for batch in dataloader:                           │
   │    ┌── forward ─────────────────────────────────┐   │
   │    │  input_ids → Prelude (frozen)              │   │
   │    │       ↓ h_0                                │   │
   │    │  for t in 1..N (from `n_loops_optimal`):   │   │
   │    │    h_t = A·h_{t-1} + B·e + Transform(...)  │   │
   │    │    score_t computed                        │   │
   │    │       ↓ h_N                                │   │
   │    │  Coda (LoRA) → logits                      │   │
   │    └────────────────────────────────────────────┘   │
   │                                                     │
   │    loss = CE(logits, targets) × training_weight     │
   │         + λ · max(0, ρ(A) - 0.99)                   │
   │         + halting_loss(score_t, halt_labels)        │
   │                                                     │
   │    ┌── BPTT backward ───────────────────────────┐   │
   │    │  grad flows: LM_head → Coda_LoRA →         │   │
   │    │              → RecurrentBlock (1 shared    │   │
   │    │                weight, update via sum of   │   │
   │    │                N BPTT gradients)           │   │
   │    │              → A, B, W_boa                 │   │
   │    │              → Prelude (frozen, no grad)   │   │
   │    └────────────────────────────────────────────┘   │
   │                                                     │
   │    optimizer.step()  (paged_adamw_8bit)             │
   │                                                     │
   │  Checkpoint every 100 steps · export final LoRA     │
   └─────────────────────────────────────────────────────┘

§2.5.4 OODA ↔ RDT mapping (1:1, closes the loop)

   Panel OODA 12-task Rust         MTS-3B RDT intra-model
   ─────────────────────────        ──────────────────────────
   B1 Observe (signal bus)    ↔   Prelude input encoding
   B2 Orient (situation_key)  ↔   Prelude output (h_0)
   B3 Decide (was stub 0.5)   ↔   RecurrentBlock loop (N iterations)
   G1 Act (response emit)     ↔   Coda → LM head → logits
   G2 Render (iced projector) ↔   [fora do modelo — Rust]
   G3 Sync (MongoDB write)    ↔   [fora do modelo — Rust]
   D1 Diff (state comparison) ↔   [fora do modelo — Rust]
   D2 Score (real replacement) ↔  ACTHalting head σ(W·h_t+b)
   D3 Trigger (threshold)     ↔   halt when score_t ≥ τ
   A1 Baseline (session init) ↔   h_0 initialization
   A2 Material (vocab inject) ↔   B · e (LTIInjection learnable)
   A3 Evolution (fine-tune)   ↔   weight update (A, B, LoRA)

   LEGENDA:
     Panel OODA = extra-model orchestrator (tokio tasks Rust)
     RDT        = intra-model recurrence (PyTorch sidecar)
     Conexão    = HTTP `/v1/mts/{specialist}/infer` chamada por B3 Decide

§2.5.5 Weight transfer Qwen2.5-3B → MTS-3B (Fase 2 mapping)

   Qwen2.5-3B-Instruct (HuggingFace)        MTS-3B enterprise v0.1.0
   ──────────────────────────────────       ──────────────────────────
   Embedding (vocab=151936→32000)     ───►  Embedding (vocab=32000)
                                             [prune vocab via MythosTokenizer]
   
   Layer 0  (self_attn + mlp)         ───►  Prelude.layer[0]  FROZEN
   Layer 1                            ───►  Prelude.layer[1]  FROZEN
   
   Layer 2..27 (24 middle layers)     ──╳   DISCARDED
                                             [middle Qwen replaced by RecurrentBlock]
   
   [NEW — from OpenMythos structure]  ───►  RecurrentBlock.transformer_block
                                             + A matrix  (ℝ^{3072×3072})  RANDOM INIT
                                             + B matrix  (ℝ^{3072×3072})  RANDOM INIT
                                             + W_boa     (ℝ^{3072×1})     RANDOM INIT
   
   Layer 26 (penúltimo)               ───►  Coda.layer[0]   LoRA r=16
   Layer 27 (último)                  ───►  Coda.layer[1]   LoRA r=16
   
   RMSNorm + LM head                  ───►  RMSNorm + LM head  FROZEN

   Mapping script: `scripts/weight_transfer_qwen_to_mts.py`
   Output:         `kimera-mts-3b-enterprise/v0.1.0/pretrained/`
                   ├── prelude.safetensors    (330M, from Qwen layers 0-1)
                   ├── coda_base.safetensors  (330M, from Qwen layers 26-27)
                   ├── recurrent_init.safetensors (43M random init)
                   └── weight_transfer_manifest.json (SHA + lineage)

§2.5.6 Sub-agent hot-swap (enterprise adapter pool)

   Request chega via KCP
         │
         ▼
   classifier-1.5b (AirLLM)
         │ "domain=contracts, complexity=medium"
         ▼
   Adapter cache (LRU, max 3 em RAM):
     ┌────────────────────────────────────────────┐
     │  contracts-lora  ← HOT (last 5min)          │
     │  onboarding-lora ← WARM                     │
     │  lgpd-lora       ← WARM                     │
     │  crm-lora        ← COLD (disk only, ~50MB)  │
     └────────────────────────────────────────────┘
         │ load contracts-lora (if cold, ~400ms)
         ▼
   Recurrent Block + contracts-lora adapter
         │ N loops até halt
         ▼
   Coda → response
         │
         ▼
   KCP response + Phase Commit

§2.5.7 OODA 12 → 16 tasks grid + BOA commit flow (closes the loop)

   PANEL GATEWAY :9225 — 16-task tokio scaffold (SPEC-002 amended)
   ─────────────────────────────────────────────────────────────────

              BLUE             GREEN            DELTA            ALPHA
              (situação)       (ação)           (meta)           (memória)
   ───────────────────────────────────────────────────────────────────────────
   Observe    B1 Observe  ◉    G1 Observe  ◉    D1 Observe  ◉    A1 Observe  ◉
              signal bus       action intake    metric tap       session state
              REAL             REAL             REAL             REAL

   Orient     B2 Orient   ◉    G2 Orient   ◉    D2 Orient   ◉    A2 Orient   ◉
              situation_key    intent parse     baseline diff    context hist
              REAL             REAL             REAL             REAL

   Decide     B3 Decide   ◑    G3 Decide   ◑    D3 Decide   ◑    A3 Decide   ◑
              → MTS-3B infer   → action exec    → trigger alert  → pattern save
              STUB→REAL        STUB→REAL        STUB→REAL        STUB→REAL
                   ↓                ↓                ↓                ↓
   ─── the DECIDE row calls MTS-3B sidecar over HTTP `/v1/mts/enterprise-3b/infer` ───

   Recur 🆕  B4 Recurrent ✦   G4 Generate ✦   D4 Halting  ✦   A4 Evolution ✦
              apply A·h_t      LLM call loop    σ(W_boa·h_t)    BPTT update
              (intra-MTS)      (Coda decode)    halt decision    weight refresh
              NEW              NEW              NEW              NEW

   LEGENDA:
     ◉ REAL já rodando em gateway :9225 (task #61 Wave β-1)
     ◑ STUB hoje (boa_score hardcoded 0.5) → real quando Fase 3 entrega
     ✦ NEW — 4 novas tasks que materializam RDT loop no framework OODA


§2.5.8 BOA commit lineage (IP #17 · fecha self-improvement loop)

   Tick t=0: request chega via signal bus
          │
          ▼
   ┌─ B3 Decide → HTTP /v1/mts/enterprise-3b/infer ──────────────┐
   │                                                             │
   │      MTS-3B sidecar Python                                  │
   │      ┌────────────────────────────────────────────────┐     │
   │      │  B4/G4/D4 internal loop (ACTHalting)           │     │
   │      │  loop t=1: score=0.72 · halt=false             │     │
   │      │  loop t=2: score=0.83 · halt=TRUE (≥0.80)      │     │
   │      └────────────────┬───────────────────────────────┘     │
   │                       │                                     │
   │      response + halt_trace:                                 │
   │      {                                                      │
   │        output: "...",                                       │
   │        n_loops: 2,                                          │
   │        halt_scores: [0.72, 0.83],                           │
   │        final_boa: 0.83                                      │
   │      }                                                      │
   └────────────────┬────────────────────────────────────────────┘
                    │
                    ▼
   ┌─ D3 Score Trigger (now REAL, reads halt_trace[-1]) ──────────┐
   │   boa_score = 0.83                                            │
   │   commit_class = Normal (≥ 0.75)                              │
   │                                                               │
   │   emit Phase Commit Ed25519:                                  │
   │   ┌──────────────────────────────────────────────────┐        │
   │   │ {                                                │        │
   │   │   decision_id: uuid,                             │        │
   │   │   situation_key: "contract_review",              │        │
   │   │   boa_score: 0.83,                               │        │
   │   │   n_loops_used: 2,                               │        │
   │   │   adapter: "enterprise-contracts-lora",          │        │
   │   │   timestamp: ts_ns,                              │        │
   │   │   prev_hash: <ed25519>,                          │        │
   │   │   signature: <ed25519>                           │        │
   │   │ }                                                │        │
   │   └──────────────────────────────────────────────────┘        │
   └────────────────┬──────────────────────────────────────────────┘
                    │
                    ▼
   ┌─ Audit SQLite + kma:boa:commits stream ──────────────────────┐
   │   audit chain Ed25519 verify · kma-redis stream ←─── 596+   │
   │                                                              │
   │   Rolling window: last 1000 commits                          │
   │                                                              │
   │   Gate trigger for A4 Evolution:                             │
   │     if new_commits_since_last_retrain ≥ 500:                 │
   │        emit Signal::RetrainCandidate                         │
   │        → A4 Evolution task picks up                          │
   └────────────────┬─────────────────────────────────────────────┘
                    │
                    ▼
   ┌─ A4 Evolution (auto-refine loop · IP #15 + #17) ─────────────┐
   │   1. Collect last 500-1000 Phase Commits for this specialist │
   │   2. Convert to chatml training pairs (boa_score = weight)   │
   │   3. Fine-tune RecurrentBlock + Coda LoRA deltas             │
   │      - Local CPU if small delta (~$0)                        │
   │      - Vast RTX 3090 if delta >1000 commits ($0.15-0.33)     │
   │   4. Validate BOA eval on holdout (must not regress)         │
   │   5. Hot-swap new LoRA adapter (LRU cache replaces old)      │
   │   6. Emit audit event `mts.retrain.completed`                │
   └──────────────────────────────────────────────────────────────┘
                    │
                    ▼ (ciclo recomeça com specialist melhorado)
            [next decision benefits from fine-tune]


§2.5.9 Upgrade path 12 → 16 tasks (backward-compat)

   Fase A (hoje):  12 tasks (3 fases × 4 grupos) · scaffold observacional
                   B3/G3/D3/A3 stubs · boa_score 0.5 hardcoded
                   Real signal bus · real audit chain · real 596 commits

   Fase B (Fase 3+4 deste spec):
                   + Deploy MTS-3B sidecar Python (enterprise)
                   + Wire B3 Decide → HTTP call sidecar
                   + Real boa_score from halt_trace[-1]
                   Mantém 12 tasks topology; só substitui stub por real LLM call

   Fase C (after Fase B validada):
                   + Add B4/G4/D4/A4 tasks no scaffold Rust
                   + B4 Recurrent: tokio task observa halt_trace stream
                   + G4 Generate: tokio task pre-compila context e para próximo call
                   + D4 Halting: tokio task monitora halt_score distribution p/ tuning τ
                   + A4 Evolution: tokio task agenda retrain quando threshold
                   16 tasks · full RDT integration · cluster-ready

   Total novo código Rust (Fase C):
     gateway/src/ooda/recurrent.rs  ~120 LOC
     gateway/src/ooda/evolution.rs  ~150 LOC
     gateway/src/ooda/halting.rs    ~80 LOC
     +12 unit tests

   Fase C não bloqueia o training enterprise-3b; pode ser paralelizada.


§2.5.10 Fleet position (how MTS-3B fits in the ecosystem)

                    ┌─ kimera-mts-founder-30b ─┐
                    │  (master orchestrator)    │
                    │  N_max=16, τ=0.85         │
                    │  VRAM 2-3GB (HW Founder)  │
                    └─────────────┬─────────────┘
                                  │ KCP routing
                 ┌────────────────┼────────────────┐
                 ▼                ▼                ▼
    ┌─ MTS-3B ENTERPRISE ─┐ ┌─ MTS-3B GOV ─┐ ┌─ MTS-7B DESIGN ─┐
    │  (THIS SPEC)        │ │  (next)       │ │  (after)        │
    │  v0.1.0             │ │  v0.1.0       │ │  v0.2.0         │
    │  130MB idle         │ │  130MB idle   │ │  130MB idle     │
    │  τ=0.80, N=4        │ │  τ=0.80, N=4  │ │  τ=0.80, N=8    │
    │  enterprise LoRAs:  │ │  governance   │ │  design +       │
    │  contracts, LGPD,   │ │  schemas,     │ │  morph 127D     │
    │  onboarding, CRM    │ │  ADR, compl.  │ │                 │
    └─────────┬───────────┘ └──────┬────────┘ └────────┬────────┘
              │                    │                   │
              └────────────────────┼───────────────────┘
                                   │ Resource Federation (IP-22)
                                   │ idle cycles shared via KCP
                                   ▼
                    ┌─ classifier-1.5b (AirLLM) ─┐
                    │  shared sub-agent for all   │
                    │  64MB VRAM · <50ms          │
                    └─────────────────────────────┘


═══════════════════════════════════════════════════════════════════
§3. QUANTIZAÇÃO Q-MIXED (target GGUF)
═══════════════════════════════════════════════════════════════════

  Prelude:       Q6_K  (reasoning-preserving, base knowledge preservado)
  Recurrent:     Q4_K  (LoRA absorbs precision loss)
  Coda:          Q5_K  (generation quality balance)
  LM head:       Q8_K  (logits fidelity)

  GGUF target size:   ~1.8GB (vs 6GB Qwen2.5-3B dense Q4_K_M)
  AirLLM per-layer:   ~7MB VRAM per layer em pico
  Idle VRAM:          130MB (só Prelude quente)
  Peak VRAM:          200MB (Prelude + 1 Recurrent layer + Coda)


═══════════════════════════════════════════════════════════════════
§4. DATASET — ENTERPRISE SCHEMA (primeiro teste)
═══════════════════════════════════════════════════════════════════

§4.1 Fonte do schema

  Base: SPEC-TRAIN-001 v1.0.0 §1.3 chatml format
  Domain: enterprise B2B (contracts, onboarding, LGPD, CRM)
  Previsão SPEC-034: `datasets/synthetic/v1.0.0/enterprise-onboarding.jsonl`

§4.2 Situações enterprise (8 required, 1250 pairs each = 10K)

    1. contract_review                Análise de cláusulas, red flags, compliance
    2. onboarding_new_client          Workflow B2B inicial, KYC, setup
    3. lgpd_compliance_check          Data residency, subject rights, DPIA
    4. crm_interaction_analysis       Sentimento, intent, next best action
    5. proposal_generation            Commercial proposal drafting
    6. risk_assessment                Financial/operational risk scoring
    7. document_classification        Contract types, policy docs, invoices
    8. b2b_negotiation_support        Concession analysis, counteroffer suggestions

§4.3 Pair format (idêntico ao governance para reuso do pipeline)

    ```json
    {
      "messages": [
        {"role": "system",    "content": "<enterprise system prompt>"},
        {"role": "user",      "content": "<situation + observation + loop_t>"},
        {"role": "assistant", "content": "<response + halt_decision + score>"}
      ],
      "capability": "enterprise",
      "boa_score": 0.91,
      "training_weight": 0.91,
      "complexity": "simple|medium|complex",
      "situation_key": "contract_review",
      "source": "synthetic|boa_commit|production",
      "include_in_training": true
    }
    ```

§4.4 Source balance

  40% real (se houver BOA commits enterprise históricos; zero hoje)
  60% synthetic via OODA simulation (usa `generate_governance_dataset.py`
  refatorado pra `generate_enterprise_dataset.py` com situations §4.2)

§4.5 Quality gates (§1.4 SPEC-TRAIN-001 aplicados)

  boa_score < 0.50     → mantém como negative, include_in_training=false
  duplicate rate > 30% → resample (gate)
  coverage < 8         → regenerate (gate)
  output < 5 chars     → exclude
  output > 2048 chars  → truncate


═══════════════════════════════════════════════════════════════════
§5. LoRA CONFIG
═══════════════════════════════════════════════════════════════════

  Target modules:     q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj
                      (MLA attention + MoE gate)
  rank r:             64 (Recurrent) · 16 (Coda)
  alpha α:            128 (Recurrent) · 32 (Coda)
  dropout:            0.05
  bias:               "none"
  task_type:          "CAUSAL_LM"
  Quantization:       4-bit NF4 (bnb) during training
  Gradient checkpoint: yes (reduce VRAM)
  Optimizer:          paged_adamw_8bit


═══════════════════════════════════════════════════════════════════
§6. BOA HALTING CONFIG
═══════════════════════════════════════════════════════════════════

  threshold τ:        0.80        (enterprise medium complexity default)
  n_max:              4           (matching SPEC-034 governance pattern)
  act_threshold:      0.99        (OpenMythos ACTHalting hyperparam)
  early_exit_ratio:   0.02        (stop if score delta < this)
  halting_head:       σ(W_boa · h_t + b_boa), W_boa trainable
  halting_loss:       cross-entropy em halt_true labels do dataset


═══════════════════════════════════════════════════════════════════
§7. SUB-AGENTES (AirLLM · hot-swap adapters)
═══════════════════════════════════════════════════════════════════

  Adapter pool (LRU cache max 3 em RAM):
    enterprise-contracts-lora    → contratos B2B
    enterprise-onboarding-lora   → onboarding new client
    enterprise-lgpd-lora         → compliance específico
    enterprise-crm-lora          → relacionamento

  Classifier (shared com governance-3b):
    classifier-1.5b (AirLLM layer-by-layer)
    Função: intent → pick adapter pool item
    VRAM: 64MB
    Status: FANTASMA hoje (próximo tier depois MTS-3B enterprise OK)

  Analyzer (optional):
    analyzer-3b (AirLLM)
    Função: deep doc analysis quando complexity=complex
    VRAM: 512MB peak


═══════════════════════════════════════════════════════════════════
§8. KOP MODES
═══════════════════════════════════════════════════════════════════

  text (primary)      → respostas em PT-BR, estrutura markdown
  hybrid (secondary)  → text + JSON structured (contracts: clauses array)
  NO particles        → enterprise is non-visual; delegates to design-7B
                        se visualization needed


═══════════════════════════════════════════════════════════════════
§9. KCP INTEGRATION (SPEC-PROTO-001)
═══════════════════════════════════════════════════════════════════

  Specialist ID routing:
    kimera:enterprise:progesta        (Founder tenant, L0)
    kimera:enterprise:<tenant_id>     (customer B2B, L1)

  KCP endpoints:
    GET  /kcp/v2/mts/enterprise-3b/infer
    POST /kcp/v2/mts/enterprise-3b/score-commit

  Mood threshold:    0.75 (enterprise precisa estabilidade emocional)
  Governance risk:   max 0.50 (rejeita decisões com risk > 0.50)
  Resource offer:    true (idle cycles → governance/pages at night)

  Headers (from Wave L tenancy):
    X-Kimera-Project-Id: kimera-llms
    X-Kimera-Tenant-Id:  internal | progesta | <customer>
    X-Kimera-Scope:      tenant | cross-tenant | global


═══════════════════════════════════════════════════════════════════
§10. VOCABULÁRIO IP-PROTEGIDO
═══════════════════════════════════════════════════════════════════

  Tokens internal-only (nunca em response customer-facing):
    Kimera, RDT, OODA, BOA, KCP, MLA, MTS, AirLLM, KOP, ACTHalting,
    LTIInjection, Prelude, Coda, RecurrentBlock, MoEFFN

  Permitidos customer-facing:
    contract_review, compliance, risk_assessment, proposal, etc.

  CI gate:  `ci/check-brand-leak.sh` enforce em toda build pública
           (task #121 done · expand para enterprise outputs).


═══════════════════════════════════════════════════════════════════
§11. EMPÍRICO vs ASPIRACIONAL (crítico — honesto)
═══════════════════════════════════════════════════════════════════

  REAL (validado):
    ✅ OpenMythos implementação PyTorch                  (2.5K LOC MIT)
    ✅ Qwen2.5-3B-Instruct weights públicos              (HF hub)
    ✅ Gateway :9225 rodando c/ audit chain Ed25519      (380+ events)
    ✅ Dataset pipeline (generate + convert chatml)       (governance-3b done)
    ✅ Vast.ai integration (/vast slash, task #115)
    ✅ /train endpoint read-only (task #118)
    ✅ Fleet cockpit design definido (esta sessão)

  ASPIRATIONAL (fantasma hoje, tracked pra close):
    ❌ Dataset enterprise 10K                            (gerar via §4)
    ❌ Weight mapping Qwen2.5 → OpenMythos Prelude       (helper script)
    ❌ Training script fork (3b_fine_web_edu → enterprise_mts_3b)
    ❌ Classifier-1.5b AirLLM sub-agent                  (após MTS-3B OK)
    ❌ GGUF exporter OpenMythos native                   (adapter from llama.cpp)
    ❌ Sidecar Python `/v1/mts/infer` endpoint           (gateway integration)
    ❌ KCP Resource Federation code                       (SPEC-019 §3.6)

  REASSURANCE:
    Nenhum aspirational item é research de meses. 
    Cada um cabe em 30min-2h trabalho após Passo N concluído.


═══════════════════════════════════════════════════════════════════
§12. GO/NO-GO GATES (ordem sequencial, cada um bloqueia o próximo)
═══════════════════════════════════════════════════════════════════

  G1. OpenMythos carrega + example.py roda em CPU local
      Evidência: `python example.py` produz logits shape (2, 16, 1000)
      + spectral radius ρ(A) < 1 confirmado

  G2. Weight transfer Qwen2.5-3B → Prelude MTS-3B funcional
      Evidência: forward pass random input produz logits sane
      (not NaN, not all zeros, entropy > 0.5 bits/token)

  G3. Dataset enterprise 10K gerado + quality gates pass
      Evidência: manifest.json com coverage=8, dup_rate<30%, SHA recorded

  G4. Calibration 500 pairs subset overfits
      Evidência: loss < 0.5 em 200 steps · ACTHalting ativa (N variável)

  G5. Full training 10K pairs converge
      Evidência: eval BOA mean ≥ 0.80 em holdout 100 pairs
      Custo: $0.50 Vast RTX 3090 · ~30min

  G6. GGUF export preserva qualidade
      Evidência: perplexity delta vs FP16 < 5% em 100 holdout prompts

  G7. Inference latency + VRAM targets
      Evidência: latência simples ≤ 160ms @ vs1 CPU AirLLM
                 VRAM peak ≤ 200MB

  G8. Zero brand leak em outputs customer-facing
      Evidência: `ci/check-brand-leak.sh` pass em 1000 amostras

  G9. Audit chain integration
      Evidência: cada /mts/infer call emite evento `mts.decision.emitted`
      com BOA score · chain verify ok


═══════════════════════════════════════════════════════════════════
§13. MONETIZAÇÃO
═══════════════════════════════════════════════════════════════════

§13.1 Primary — B2B SaaS Progesta

    Per-call pricing by tier:
      Tier 1 (classifier): R$0.10  (intent classification)
      Tier 2 (MTS-3B):     R$0.50  (enterprise decision standard)
      Tier 3 (complex):    R$2.00  (deep analysis + analyzer-3b)
      Tier 4 (master-30B): R$8.00  (Founder review only)

    Volume discounts B2B:
      <1K calls/month:    base rate
      1K-10K:            −20%
      10K-100K:          −40%
      >100K:             custom enterprise contract

§13.2 Secondary — Inference credits (Phase 3)

    Prepaid API credits (R$100 = 200-1000 calls depending tier)
    Integration: Stripe + kimera-pages SaaS

§13.3 Cost base

    Training: $0.50 one-time (per specialist variant)
    Serving:  ~$0.10/h vs1 CPU AirLLM (idle <$5/mo)
    Marginal per-call: ~$0 (CPU inference)

    Gross margin target: >90% at scale


═══════════════════════════════════════════════════════════════════
§14. DEPENDÊNCIAS (IPs, SPECs, external)
═══════════════════════════════════════════════════════════════════

  IPs relevant:
    #10  BOA Visual Scoring
    #13  Adaptive Semantic Resolution
    #14  OODA 12-Task Container
    #15  OODA-Fused Transformer Micro-LLM
    #16  KCP Protocol
    #17  OODA Phase Commits
    #22  KCP Resource Federation

  Kimera SPECs (public):
    SPEC-002   OODA 12-Task Topology
    SPEC-018   Governance Constitution
    SPEC-020   Qwen2.5 Training Recipe
    SPEC-032   Cluster Router (8 specialists)
    SPEC-034   Ecosystem Worktree
    SPEC-META-001  Kimera Control Plane
    SPEC-WAVE-L-001  Tenancy Core
    SPEC-TRAIN-001 Training Pipeline v1.1.0

  Kimera-LLMs SPECs (private repo):
    SPEC-CORE-001  RDT Architecture (v0.2 research track)
    SPEC-CORE-002  QLoRA + BOA Wrapper (v0.1 pragmatic)
    SPEC-PROTO-001 KCP Full
    SPEC-META-LLM-001 Cluster in Plane

  External:
    OpenMythos 0.1.0+ (MIT · Kye Gomez)
    Qwen2.5-3B-Instruct (Apache 2.0 · Alibaba)
    transformers >= 4.40.0
    peft >= 0.10.0
    datasets >= 2.18.0
    bitsandbytes >= 0.43.0
    accelerate >= 0.28.0
    llama-cpp-python (for GGUF export/serve)


═══════════════════════════════════════════════════════════════════
§15. EXECUTION PLAN (after this spec is approved)
═══════════════════════════════════════════════════════════════════

  Fase 1 — Dataset + infra (2-3h · $0):
    [1] Fork `generate_governance_dataset.py` → `generate_enterprise_dataset.py`
        com 8 situações §4.2 (templates compositionais core × qualifier × tail)
    [2] Gerar 10K pairs · manifest.json · SHA256
    [3] Convert to chatml via `convert_governance_to_chatml.py --specialist enterprise`
    [4] pip install open-mythos + rodar example.py CPU (G1 gate)

  Fase 2 — Weight transfer (1-1.5h · $0):
    [5] Script `scripts/weight_transfer_qwen_to_mythos.py`
        load Qwen2.5-3B → map layer[0,1] → Prelude · layer[-2,-1] → Coda
    [6] Smoke forward pass CPU (G2 gate)
    [7] Commit initial RDT checkpoint em kimera-mts-3b-enterprise/v0.1.0/pretrained/

  Fase 3 — Training (~40min · $0.50):
    [8] Fork `training/3b_fine_web_edu.py` → `governance_enterprise_mts_3b.py`
    [9] Calibration 500 pairs Vast RTX 3090 (G3+G4 gates)
    [10] Full 10K training (G5 gate)

  Fase 4 — Deploy (1-1.5h · $0):
    [11] Merge LoRA + export GGUF Q-mixed (G6 gate)
    [12] Sidecar Python `/v1/mts/infer` + gateway integration
    [13] First inference call via `/mts enterprise "contrato..."` (G7+G8+G9)

  Total: ~6-8h · $0.50 Vast.ai (one-time training)


═══════════════════════════════════════════════════════════════════
§16. REVISION HISTORY
═══════════════════════════════════════════════════════════════════

  v0.1.0  2026-04-22  Jeferson + Claude Opus 4.7
          Initial spec · template §1-§14 aplicado primeiro à MTS-3B base
          Primeiro teste: enterprise domain (customer-facing validation)
          Supersedes inicialmente governance-3b como first trained specialist
          Reconciliação: MTS-3B é nome canônico da família RDT-based
          (substitui "governance-3b" genérico · MTS-3B é arquitetura; especialidade é domínio)
