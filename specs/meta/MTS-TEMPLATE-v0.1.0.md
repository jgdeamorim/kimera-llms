# MTS-TEMPLATE — Blackbox-MTS §1-§14 Specialist Template
# Version: 0.1.0 | Priority date: 2026-04-22
# Classification: PRIVATE (meta)
# Scope: template de reuso para TODOS specialists MTS (3B, 7B, 1B)


> ⚠️ **AMEND PENDING · SPEC-META-LLM-001 tenant integration** — template
> ganha project_id + tenant_id + LoRA hierarchy L0-L3 quando Control Plane
> aterrissar.

═══════════════════════════════════════════════════════════════════
 PROPÓSITO
═══════════════════════════════════════════════════════════════════

Template canônico para escrever a **caixa preta** (blackbox-mts) de cada
specialist novo na família Kimera-MTS. Substitui spec ad-hoc por
contract §1-§14 reprodutível + §2.5 diagrams + §12 gates G1-G9.

Uso: APA SpecAuthor stage consome este template → gera
`kimera-llms/specs/core/SPEC-CORE-MTS-<size>-v<semver>.md`
com placeholders preenchidos via domain metadata.

═══════════════════════════════════════════════════════════════════
 NOMENCLATURA CANÔNICA (blackbox-mts URI)
═══════════════════════════════════════════════════════════════════

  Formato RFC-3986:
    mts://kimera/<size>/<specialist>/v<semver>?schema=v<sv>&scope=<tenant>

  Exemplos:
    mts://kimera/3b/enterprise/v0.1.0?schema=v1.0.0&scope=internal
    mts://kimera/3b/governance/v0.1.0?schema=v1.0.0&scope=internal
    mts://kimera/7b/trading/v0.2.0?schema=v1.1.0&scope=progesta:acme
    mts://kimera/1b/voice/v0.1.0?schema=v1.0.0&scope=device:watch
    mts://kimera/30b/founder/v1.0.0?schema=v2.0.0&scope=global

  Fields:
    scheme:      "mts://"  (fixed — Mythos Transformer Series)
    realm:       "kimera"  (fixed — Kimera ecosystem namespace)
    size:        "1b" | "3b" | "7b" | "10b" | "30b" | "50b" | "100b"
    specialist:  governance | enterprise | design | code | voice | trading | pages | founder
    semver:      v<major>.<minor>.<patch>  (SemVer)
    schema:      dataset schema version (data contract)
    scope:       tenant scope (matches Wave L tenancy)

  Query adicional (opcional):
    slot=blue | green    (deployment slot)
    adapter=<lora-name>  (runtime LoRA selection)


═══════════════════════════════════════════════════════════════════
§1. IDENTIDADE (preencher por specialist)
═══════════════════════════════════════════════════════════════════

  Nome canônico URI:    mts://kimera/<size>/<specialist>/v<semver>?schema=<sv>&scope=<tenant>
  Família:              Kimera-MTS (Mythos Transformer Series)
  Arquitetura:          Recurrent-Depth Transformer (RDT) · OpenMythos-based
  Base:                 Qwen2.5-<size>-Instruct + OpenMythos MIT
  Primeiro variant:     v0.1.0 (always weight-transfer era)

  IP claims (marcar aplicáveis do specialist):
    [ ] #13  Adaptive Semantic Resolution
    [ ] #14  OODA 12-Task Container
    [ ] #15  OODA-Fused Transformer
    [ ] #17  OODA Phase Commits
    [ ] #22  KCP Resource Federation
    [ ] #10  BOA Visual Scoring
    [ ] #11  BLVoice                   (só voice specialist)
    [ ] #19  Physics-Native Viz        (só design specialist)
    [ ] #24  Morph Engine Param Space  (só design specialist)


═══════════════════════════════════════════════════════════════════
§2. ARQUITETURA BASE (template — OpenMythos config)
═══════════════════════════════════════════════════════════════════

§2.1 Stack composicional (fixo por size)

  Size   dim    prelude  coda  n_experts  n_heads  max_loop_iters
  ───────────────────────────────────────────────────────────────
  1b     2048   2        2     64         16       16
  3b     3072   2        2     64         16       16
  7b     4096   2        2     128        32       16
  10b    5120   3        3     128        32       24
  30b    6144   4        4     256        40       32
  50b    7168   5        5     256        48       32
  100b   8192   6        6     512        64       48

§2.2 Attention (MLA — fixed for all)

  attn_type:         "mla"
  kv_lora_rank:      256
  q_lora_rank:       512
  qk_rope_head_dim:  32
  qk_nope_head_dim:  64
  v_head_dim:        64

§2.3 Halting (preencher por specialist/complexity)

  threshold τ:       0.75 | 0.80 | 0.85     (domain complexity)
  n_max:             2 | 4 | 8 | 12 | 16    (scales with size)
  act_threshold:     0.99                    (OpenMythos default)


═══════════════════════════════════════════════════════════════════
§2.5 ENGINEERING FLOW DIAGRAMS (required — see canonical MTS-3B)
═══════════════════════════════════════════════════════════════════

Cada specialist DEVE ter 10 diagramas (mesma sequência do SPEC-CORE-MTS-3B):

  §2.5.1  Stack anatomy (static)
  §2.5.2  Inference flow (dynamic halting)
  §2.5.3  Training flow (BPTT + LoRA)
  §2.5.4  OODA ↔ RDT mapping (1:1)
  §2.5.5  Weight transfer Qwen2.5-<size> → MTS-<size>
  §2.5.6  Sub-agent hot-swap (adapter pool)
  §2.5.7  OODA 12→16 tasks grid + BOA commit
  §2.5.8  BOA commit lineage (self-improvement)
  §2.5.9  Upgrade path (backward-compat)
  §2.5.10 Fleet position (cluster fit)

Copy-paste from SPEC-CORE-MTS-3B-v0.1.0 + replace specialist-specific
terms (domains, sub-agents, KOP modes).


═══════════════════════════════════════════════════════════════════
§3. QUANTIZAÇÃO Q-MIXED (target GGUF)
═══════════════════════════════════════════════════════════════════

  Prelude:       Q6_K   (reasoning-preserving)
  Recurrent:     Q4_K   (LoRA absorbs loss)
  Coda:          Q5_K   (generation quality)
  LM head:       Q8_K   (logits fidelity)

  Target sizes:
    1b  → ~600MB GGUF
    3b  → ~1.8GB
    7b  → ~4.2GB
    30b → ~18GB (Founder HW required)


═══════════════════════════════════════════════════════════════════
§4. DATASET (preencher por specialist — SPEC-TRAIN-001 v1.0.0)
═══════════════════════════════════════════════════════════════════

§4.1 Fonte do schema

  Base: SPEC-TRAIN-001 v1.0.0 §1.3 chatml format
  Total target: 10K pairs (1250 × 8 situations)
  Source mix: 40% real / 60% synthetic

§4.2 Situações (preencher 8 por domínio)

  [Per-specialist — ex governance: 8 situations]
    1. brain_sync_error
    2. founder_input_text
    3. collection_switch
    4. metric_anomaly_cpu
    5. new_pattern_learned
    6. system_degraded
    7. startup_sequence
    8. schema_validation_fail

  [Per-specialist — ex enterprise: 8 situations]
    1. contract_review
    2. onboarding_new_client
    3. lgpd_compliance_check
    4. crm_interaction_analysis
    5. proposal_generation
    6. risk_assessment
    7. document_classification
    8. b2b_negotiation_support

  [Per-specialist — ex design: TBD]

§4.3 Pair format (fixo — identity para reuso do pipeline)

  Ver MTS-DATASET-SCHEMA-v1.0.0.md — contract schema canônico.


═══════════════════════════════════════════════════════════════════
§5. LoRA CONFIG (template — ajustar por size)
═══════════════════════════════════════════════════════════════════

  rank r:             64 (Recurrent) · 16 (Coda)      (3B+ default)
                       32 (Recurrent) · 8  (Coda)      (1B)
                      128 (Recurrent) · 32 (Coda)      (7B+)
  alpha α:            2× rank
  dropout:            0.05
  target_modules:     q_proj,k_proj,v_proj,o_proj,gate_proj,up_proj
  quantization:       4-bit NF4 (bnb)
  optimizer:          paged_adamw_8bit


═══════════════════════════════════════════════════════════════════
§6. BOA HALTING CONFIG (por complexity domain)
═══════════════════════════════════════════════════════════════════

  [Preencher per specialist]
    governance:  τ=0.80 · N_max=4   (schemas medium complexity)
    enterprise:  τ=0.75 · N_max=6   (contracts complex reasoning)
    design:      τ=0.80 · N_max=8   (visual spec generation)
    code:        τ=0.75 · N_max=6   (code gen medium)
    voice:       τ=0.85 · N_max=2   (short commands simple)
    trading:     τ=0.80 · N_max=6   (market analysis medium)
    pages:       τ=0.75 · N_max=4   (template generation)
    founder:     τ=0.85 · N_max=16  (master coordination deep)


═══════════════════════════════════════════════════════════════════
§7. SUB-AGENTES (AirLLM · hot-swap LoRA adapters)
═══════════════════════════════════════════════════════════════════

  Shared classifier (all specialists):
    classifier-1.5b (AirLLM, 64MB VRAM) — intent routing

  Domain-specific sub-agents (preencher per specialist):
    [specialist name]-contract-lora    ~50MB
    [specialist name]-onboarding-lora  ~50MB
    ...

  Cache policy: LRU, max 3 adapters em RAM


═══════════════════════════════════════════════════════════════════
§8. KOP MODES (output capabilities)
═══════════════════════════════════════════════════════════════════

  text        — plain PT-BR response (all specialists)
  hybrid      — text + struct JSON (enterprise/governance/trading)
  visual      — structured visual spec (design only)
  particle_text — particle rendering hints (design only)
  voice_only  — audio token output (voice only)


═══════════════════════════════════════════════════════════════════
§9. KCP INTEGRATION (per specialist routing)
═══════════════════════════════════════════════════════════════════

  Specialist URI:    mts://kimera/<size>/<specialist>/v<semver>
  KCP endpoints:
    GET  /kcp/v2/mts/<specialist>-<size>/infer
    POST /kcp/v2/mts/<specialist>-<size>/score-commit

  Mood threshold:    0.70 (default) · adjust per specialist
  Governance risk:   max 0.50 default
  Resource offer:    true (federation enabled)


═══════════════════════════════════════════════════════════════════
§10. VOCABULÁRIO IP-PROTEGIDO (brand discipline)
═══════════════════════════════════════════════════════════════════

  Internal-only (never in customer-facing output):
    Kimera, RDT, OODA, BOA, KCP, MLA, MTS, AirLLM, KOP, ACTHalting,
    LTIInjection, Prelude, Coda, RecurrentBlock, MoEFFN, Mythos

  Customer-facing vocab: domain-specific only (contracts, schemas,
  design, code, etc). CI gate `ci/check-brand-leak.sh` enforce.


═══════════════════════════════════════════════════════════════════
§11. EMPÍRICO vs ASPIRACIONAL (honest audit per specialist)
═══════════════════════════════════════════════════════════════════

  Divida em REAL | ASPIRATIONAL, marcar cada item.
  Forbidden: listar algo como REAL sem evidência file/commit/audit event.


═══════════════════════════════════════════════════════════════════
§12. GO/NO-GO GATES (ordem sequencial)
═══════════════════════════════════════════════════════════════════

  G1. OpenMythos boot + example.py forward pass CPU
  G2. Weight transfer Qwen2.5 → MTS successful (non-NaN logits)
  G3. Dataset quality gates pass (coverage=8, dup<30%)
  G4. Calibration 500 pairs overfits (loss <0.5 em 200 steps)
  G5. Full training converge (BOA holdout ≥ threshold_domain)
  G6. GGUF export quality (perplexity delta <5%)
  G7. Inference latency + VRAM targets met
  G8. Zero brand leak (CI gate pass)
  G9. Audit chain integration (mts.* events emitted)


═══════════════════════════════════════════════════════════════════
§13. MONETIZAÇÃO (B2B SaaS tiering)
═══════════════════════════════════════════════════════════════════

  Per-call pricing (BRL):
    Tier 1 (classifier):       R$0.10
    Tier 2 (MTS-3B decision):  R$0.50
    Tier 3 (MTS-7B complex):   R$2.00
    Tier 4 (MTS-30B founder):  R$8.00

  Volume discounts: 20% (1K-10K), 40% (10K-100K), custom (>100K)

  Cost base: $0.33-0.50 one-time training + ~$0.10/h serving
  Gross margin target: >90% at scale


═══════════════════════════════════════════════════════════════════
§14. DEPENDÊNCIAS
═══════════════════════════════════════════════════════════════════

  Specs referenced (always):
    SPEC-CORE-001, SPEC-CORE-002, SPEC-TRAIN-001, SPEC-META-LLM-001
    SPEC-META-001 (public mirror), SPEC-WAVE-L-001 (tenancy)

  External:
    OpenMythos MIT (Kye Gomez)
    Qwen2.5-<size>-Instruct Apache-2.0 (Alibaba)
    transformers >=4.40, peft >=0.10, bitsandbytes >=0.43

  Audit reference:
    AUDIT-2026-04-22-black-box-diagnosis.md


═══════════════════════════════════════════════════════════════════
§15. EXECUTION TEMPLATE (reuse APA 11-stage pipeline)
═══════════════════════════════════════════════════════════════════

  Fase 1 — Dataset + infra (2-3h · $0):
    [1] SpecAuthor agent    generate this spec
    [2] SchemaAuthor agent  define 8 situations
    [3] DatasetGen agent    produce 10K pairs

  Fase 2 — Weight transfer (1h · $0):
    [4] WeightTransfer agent  Qwen2.5 → MTS mapping

  Fase 3 — Training (~40min · $0.15-0.50):
    [5] Calibration run        500 pairs
    [6] HITL gate              Founder approve
    [7] FullTrain              10K pairs
    [8] GGUFExport             Q-mixed

  Fase 4 — Deploy (1-1.5h · $0):
    [9] BluePromote            active slot
    [10] RegistryUpsert        mts_catalog
    [11] CatalogPublish        fleet card active


═══════════════════════════════════════════════════════════════════
§16. REVISION HISTORY
═══════════════════════════════════════════════════════════════════

  v0.1.0  2026-04-22  Jeferson + Claude Opus 4.7
          Initial MTS template · blackbox-mts:v=3b canonical source
          Baseline para 8 specialists + founder master
          Primeiro application: MTS-3B enterprise (SPEC-CORE-MTS-3B-v0.1.0)
