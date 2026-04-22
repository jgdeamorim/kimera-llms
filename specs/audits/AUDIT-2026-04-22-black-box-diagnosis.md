# AUDIT-2026-04-22 — Kimera-LLM Black Box Diagnosis
# Priority date: 2026-04-22 · Author: Jeferson Galote de Amorim + Claude Opus 4.7
# Classification: PRIVATE (IP-sensitive — kimera-llms repo scope)
# Supersedes: — · Depends: SPEC-020, SPEC-032, SPEC-033, SPEC-034, DISC-017, DISC-021, DISC-042

═══════════════════════════════════════════════════════════════════
 PROPÓSITO
═══════════════════════════════════════════════════════════════════

Auditoria cirúrgica do estado real do corpus Kimera-LLM antes de
escrever as "Kimera Cores" (specs definitivas por specialist).

Cruzamento entre:
  - Specs formais em /mnt/dados2/KIMERA/spec-docs/spec/
  - Discoveries em /mnt/dados2/KIMERA/discoveries/
  - Repo privado /mnt/dados2/kimera-llms/
  - KGs (kg_kimera + kg_founder) — turn summaries
  - Código ao vivo (gateway :9225, OODA 12 tasks, 596 BOA commits)

═══════════════════════════════════════════════════════════════════
§1. CORPUS INVENTÁRIO
═══════════════════════════════════════════════════════════════════

§1.1 Specs formais Kimera-LLM-específicas (4 localizadas)

  /mnt/dados2/KIMERA/spec-docs/spec/
    SPEC-020  Qwen2.5 training recipe (v1.0.0)       SPEC formal
    SPEC-032  Cluster router (8 specialists)          SPEC v0 2026-04-22
    SPEC-033  RDT engineering diagram                 SPEC recomendação
    SPEC-034  Ecosystem worktree                      SPEC arq. fractal

  /mnt/dados2/kimera-llms/specs/
    SPEC-CORE-001  RDT architecture                   ASPIRATIONAL (deferred)
    SPEC-CORE-002  QLoRA + BOA wrapper                Fase 1 pragmática
    SPEC-PROTO-001 KCP byte-exact                     REAL (validado)
    SPEC-TRAIN-001 Training pipeline                  SPEC Fase 1
    SPEC-OS-001    Kimera-OS KS-5                     DEFERRED

§1.2 Discoveries (25 com referência kimera-llm/qwen/rdt/specialist)

  Top críticos:
    DISC-017  1.5B quantitative analysis        REAL empírico
              → 344MB GGUF (não 250MB otimista)
              → SNR 20.6dB compound (borderline)
              → 61.5ms full OODA cycle
    DISC-021  3B founder plan locked            DECISÃO trancada
              → notebook + Lambda H100 + $6
              → Qwen2.5 base
    DISC-042  OODA × Mythos RDT crossref        PROVA empírica
              → 596 commits convergência spectral
              → mapeamento 1:1 OODA ↔ RDT stage

§1.3 Código ao vivo

  Real:
    596 BOA commits em Redis (brain_sync_error only, score 0.91±0.0025)
    Phase Commits Ed25519 chain no gateway :9225 (380+ eventos)
    OODA 12 tasks tokio (12 tasks · 4 subscribers · 64 decisions tail)
    Simulações matemáticas: kimera_llm_1_5b_dense_simulation.py ✅
                            kimera_llm_1_5b_moe_simulation.py     ✅

  Ausente (FANTASMA):
    infra/train/generate_dataset.py     referenciado, não existe
    infra/train/train_qlora.py          referenciado, não existe
    infra/train/export_gguf.py          referenciado, não existe
    core/rdt/*.rs                       só 2 .md, zero Rust
    Sub-agente classifier-1.5b          referenciado, não existe
    KCP Resource Federation             conceitual, sem código


═══════════════════════════════════════════════════════════════════
§2. MAPA DE COBERTURA (8 specialists × 7 dimensões)
═══════════════════════════════════════════════════════════════════

  Specialist     Spec  Config  Dataset   Rust  KCP  Vocab  Status
  ─────────────  ────  ──────  ────────  ────  ───  ─────  ──────────────
  Governance-3B  ✅    ✅      596+9404  ❌    ⚠️   ❌     PRÓXIMO TREINAR
  Enterprise-7B  ✅    ❌      0         ❌    ❌   ❌     espera gov
  Design-7B      ✅    ❌      2         ❌    ❌   ❌     espera gov
  Code-7B        ✅    ❌      0         ❌    ❌   ❌     Q3 2026
  Voice-1.5B     ✅    ❌      0         ❌    ❌   ❌     separado (BLVoice)
  Trading-7B     ✅    ❌      0         ❌    ❌   ❌     vs2 livre
  Pages-3B       ✅    ❌      0         ❌    ❌   ❌     após design
  Founder-30B+   ✅    ❌      0         ❌    ❌   ❌     aguarda HW

  Legenda: ✅ implementado · ⚠️ parcial/teórico · ❌ ausente/fantasma


═══════════════════════════════════════════════════════════════════
§3. IP CROSS-REFERENCE
═══════════════════════════════════════════════════════════════════

  IP    Título                              Spec              Status
  ────  ─────────────────────────────────   ──────────────    ─────────────
  #14   OODA 12-Task Container              SPEC-002          ✅ REAL rodando
  #15   OODA-Fused Transformer Micro-LLM    SPEC-002, ADR-010 ❌ FANTASMA
  #17   OODA Phase Commits                  DISC-024, SPEC-002 ✅ REAL (596)
  #22   KCP Resource Federation             SPEC-019 §3.6     ❌ FANTASMA
  #27   KCP Mood Cascade                    SPEC-019 amend    ⚠️ SPEC só
  #10   BOA Visual Scoring                  SPEC-005          ⚠️ SPEC + parcial
  #19   Physics-Native Visualization        DISC-029          ✅ SPEC + partículas


═══════════════════════════════════════════════════════════════════
§4. CONTRADIÇÕES EXPLÍCITAS (6 encontradas)
═══════════════════════════════════════════════════════════════════

  #  Contradição                            Reconciliação
  ── ─────────────────────────────────────  ────────────────────────
  1  SPEC-020 projeta 200-300MB GGUF ·      DISC-017 prevalece
     DISC-017 mede 344MB empírico           (empírico > projeção)
  2  SPEC-034 prescreve RDT v0.1.0 ·        INDEX.md prevalece
     INDEX.md diz RDT é Fase 4              (QLoRA v0.1 primeiro)
  3  config.yaml aponta 596 pares ·         SPEC-TRAIN prevalece
     SPEC-TRAIN exige 10K                   (gerar synthetic)
  4  SPEC-CORE-001 usa AirLLM Python ·      SPEC-CORE-002 prevalece
     SPEC-CORE-002 usa llama.cpp Rust       (produção Rust real)
  5  README claim 130MB idle ·              Recalibrar:
     SPEC-OS-001 aloca 48GB kimera-llm      130MB = pico ideal single
                                            48GB = orçamento cluster
  6  DISC-021 diz 3B notebook local ·       Ambos válidos por fase
     SPEC-032 diz Vast.ai RTX 3090          (exploração vs produção)


═══════════════════════════════════════════════════════════════════
§5. FANTASMAS IDENTIFICADOS (7)
═══════════════════════════════════════════════════════════════════

  Fantasma                           Referenciado em         Realidade
  ────────────────────────────────   ─────────────────────   ────────────
  core/rdt/*.rs                      SPEC-034, config.yaml   Vazio (2 .md)
  infra/train/*.py                   SPEC-020 §7             Não existe
  kimera-llm-1.5b.gguf               SPEC-020, DISC-017      Nunca treinado
  Sub-agente classifier-1.5b         config.yaml             Não existe
  RDT v0.1.0 em produção             SPEC-034                QLoRA será v0.1
  KCP Resource Fed code              SPEC-019 §3.6           Conceitual
  Kimera-OS KS-5 ISO                 SPEC-OS-001             Deferred Fase 4+


═══════════════════════════════════════════════════════════════════
§6. DEPENDENCY GRAPH
═══════════════════════════════════════════════════════════════════

  SPEC-020 (Qwen training recipe)
    ├─→ DISC-017 (quantization validation)     ✅ REAL
    ├─→ DISC-021 (execution plan)              ✅ LOCKED
    ├─→ infra/train/generate_dataset.py        ❌ FANTASMA
    ├─→ infra/train/train_qlora.py             ❌ FANTASMA
    └─→ infra/train/export_gguf.py             ❌ FANTASMA

  SPEC-032 (Cluster router)
    └─→ SPEC-033 (RDT spec)                    ⚠️ CONCEPTUAL
         └─→ config.yaml files                 ⚠️ só governance
              └─→ datasets/*                   ⚠️ 596 real + resto fantasma

  SPEC-034 (Ecosystem worktree)
    ├─→ core/*                                  ❌ VAZIO (2 .md)
    ├─→ kimera-{specialist}/                    ⚠️ só governance/v0.1.0
    └─→ datasets/                               ⚠️ BOA real, resto fantasma

  IP#15 (OODA-Fused Transformer)
    ├─→ SPEC-020 layer-to-task mapping         ✅ CONCEITUAL
    ├─→ SPEC-002 OODA tasks                    ✅ REAL (tokio)
    └─→ Code implementation                     ❌ FANTASMA

  IP#17 (Phase Commits)
    ├─→ Redis 596 commits                      ✅ REAL
    ├─→ DISC-024                                ✅ SPEC
    └─→ Waste classification                    ⚠️ PARCIAL (fórmula ausente)


═══════════════════════════════════════════════════════════════════
§7. TOP 10 GAPS CRÍTICOS
═══════════════════════════════════════════════════════════════════

  1. Treinar Governance-3B (10K pares synthetic + QLoRA Vast.ai $0.50)
     BLOQUEADOR IMEDIATO — destrava toda a cadeia

  2. Implementar infra/train/*.py (3 scripts skeleton SPEC-020)
     FANTASMA → REAL, pré-requisito pra #1

  3. Reconciliar config.yaml governance (dataset real vs target 10K)
     Flag SYNTHETIC obrigatório se ainda não tem 10K

  4. Implementar core/rdt/*.rs OR marcar como research aspirational
     Decisão: Rust code ou deferred_research/ ?

  5. Remover "RDT v0.1.0" de SPEC-034 (promover QLoRA a v0.1, RDT a v0.2)
     Alinhar com INDEX.md do repo privado

  6. Validar SNR 20.6dB em device real (não só simulação)
     KS-5 benchmark pendente

  7. Schema JSON training pairs canônico (governance + 7 specialists)
     Formato único = reutilização cross-specialist

  8. KCP Resource Federation proof-of-concept
     Qual specialist doa pra qual = base da auto-evolução

  9. Fórmula waste_ratio > 0.4 trigger A3 retrain
     Referenciado em SPEC-PROTO-001 §5.3, ausente em código

  10. Master 30B+ roadmap concreto
      Hardware Founder ETA, training cost, timing release


═══════════════════════════════════════════════════════════════════
§8. VEREDITO ESTRUTURAL
═══════════════════════════════════════════════════════════════════

  Camada 1 — Specs formais:       ✅ ROBUSTA
    4 SPECs core + 5 SPECs repo privado + 25 DISCs
    Documentação spec-driven massiva

  Camada 2 — Dados + código:      ⚠️ PARCIAL
    596 BOA commits REAIS (única situação)
    2 pares Claude Design (minimal)
    Simulações com artifacts reais
    Phase Commits chain ao vivo

  Camada 3 — Produção:            ❌ VAZIA
    0 modelos treinados
    0 scripts Python de produção (só simulations)
    7/8 specialists sem config.yaml
    0 inference servers rodando
    0 deployments validados

  Composição: ~40% real coeso · ~40% spec sem código · ~20% fantasia


═══════════════════════════════════════════════════════════════════
§9. PRÓXIMO PASSO — ABRIR CAIXA PRETA POR SPECIALIST
═══════════════════════════════════════════════════════════════════

Esta auditoria é o pré-requisito pra escrever 8 "Kimera Cores"
definitivas (SPEC-CORE-GOVERNANCE, -ENTERPRISE, -DESIGN, -CODE,
-VOICE, -TRADING, -PAGES, -FOUNDER).

Template canônico §1-§14 definido na sessão 2026-04-22 inclui:
  §1  Identidade           §8  KOP Modes
  §2  Arquitetura base     §9  KCP Integration
  §3  Quantização Q-mixed  §10 Vocabulário IP-protegido
  §4  Dataset              §11 Empírico vs aspiracional
  §5  LoRA config          §12 Go/No-Go gates
  §6  BOA halting          §13 Monetização
  §7  Sub-agentes          §14 Dependências (IPs, SPECs)

Sequência sugerida:
  Sessão A: reconciliar corpus (mover /tmp/ → repo, resolver 6 contradições)
  Sessão B: escrever SPEC-CORE-GOVERNANCE-v0.1.0 como prova do template
  Sessão C: multiplicar por 7 specialists restantes
  Sessão D: treinar Governance (destrava Enterprise + Design + ...)


═══════════════════════════════════════════════════════════════════
§10. REFERÊNCIAS CRUZADAS
═══════════════════════════════════════════════════════════════════

  Originadores desta auditoria:
    - SPEC-020 (Qwen2.5 training recipe)
    - SPEC-032 (Cluster router)
    - SPEC-033 (RDT engineering)
    - SPEC-034 (Ecosystem worktree)
    - DISC-017 (1.5B quantitative analysis — REAL)
    - DISC-021 (3B founder plan locked)
    - DISC-042 (OODA × Mythos RDT crossref — REAL 596 commits)
    - SPEC-CORE-001 (aspirational RDT)
    - SPEC-CORE-002 (pragmatic QLoRA)
    - SPEC-PROTO-001 (KCP byte-exact)
    - SPEC-TRAIN-001 (pipeline)
    - /tmp/kimera-llm-rdt-engineering.md (EFÊMERO — precisa migrar)

  IPs vinculados:
    #14 OODA 12-Task · #15 OODA-Fused Transformer · #17 Phase Commits
    #22 KCP Resource Fed · #27 Mood cascade · #10 BOA · #19 Physics-Native

  Specialists cobertos:
    Governance-3B · Enterprise-7B · Design-7B · Code-7B
    Voice-1.5B · Trading-7B · Pages-3B · Founder-30B+

  Última atualização: 2026-04-22
