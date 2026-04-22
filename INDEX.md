# Kimera-LLM Ecosystem

**Owner:** Jeferson Galote de Amorim · Progesta
**Priority date:** 2026-04-22 · **Classification:** PRIVATE
**Last major update:** 2026-04-22 — MTS arquitetura canônica definida

---

## Estado Real (2026-04-22 · atualizado após audit + MTS architecture decision)

```
✅ EXISTE:   596 BOA commits reais (Redis) — sistema OODA vivo
✅ EXISTE:   Arquitetura especificada (SPEC-CORE-001 RDT · SPEC-CORE-002 QLoRA)
✅ EXISTE:   KCP Protocol (SPEC-PROTO-001 byte-exact)
✅ EXISTE:   10K pairs governance synthetic (SHA b3ec3356) + chatml convertido (SHA 157732d9)
✅ EXISTE:   OpenMythos PyTorch (3rd party MIT) — RDT architecture pronta
✅ EXISTE:   Panel Gateway :9225 + /v1/train + /v1/builders + audit Ed25519
✅ EXISTE:   SPEC-CORE-MTS-3B-v0.1.0 (primeira caixa preta §1-§16 com 10 diagramas)
✅ EXISTE:   MTS-TEMPLATE-v0.1.0 (blackbox-mts:v=3b canonical)
✅ EXISTE:   MTS-DATASET-SCHEMA-v1.0.0 (contract cross-specialist)

⚠️ PARCIAL:  Qwen2.5-0.5B + LoRA checkpoint-72 (4.2MB adapter · GGUF 761MB compiled)
             → NUNCA TESTADO em inference — artefato archival, não produção

❌ NÃO EXISTE: Nenhum specialist MTS treinado em produção
❌ NÃO EXISTE: Dataset enterprise (próxima geração via APA)
❌ NÃO EXISTE: Weight transfer script Qwen2.5 → OpenMythos
❌ NÃO EXISTE: Sidecar Python `/v1/mts/infer` (gateway integration)
❌ NÃO EXISTE: core/rdt/*.rs native (deferred — v0.2, post-enterprise validation)
❌ NÃO EXISTE: Kimera-OS (deferred — vs1/vs2 primeiro)
```

---

## Decisão Arquitetural (2026-04-22 · post-audit reconciliação)

### Família canônica: Kimera-MTS (Mythos Transformer Series)

URI pattern: `mts://kimera/{size}/{specialist}/v{semver}?schema={sv}&scope={tenant}`

### Arquitetura adotada: OpenMythos PyTorch + Qwen2.5 weight transfer

```
Prelude (frozen) ← Qwen2.5 layers [0,1]           (330M from HF · zero training)
     ↓
RecurrentBlock (shared, NEW) ← OpenMythos          (43M · QLoRA r=64)
     loop N=1..4 · BOA halting τ=0.80             (ACTHalting head)
     ↓
Coda (LoRA-adapted) ← Qwen2.5 layers [-2,-1]      (330M base + 5M LoRA r=16)
     ↓
LM head (frozen) ← Qwen2.5                        (zero training)
```

### Custo real validado (adaptive_selection.md lines 153-163)

| Specialist | Idle VRAM | Peak VRAM | **Custo treino** | Latência |
|---|---|---|---|---|
| kimera-mts-1b-voice | 64MB | 90MB | **$0.10** | 50-100ms |
| kimera-mts-3b-governance | 130MB | 200MB | **$0.33** | 80-160ms |
| **kimera-mts-3b-enterprise** (first target) | 130MB | 200MB | **$0.50** | 80-160ms |
| kimera-mts-7b-{enterprise,design,code,trading} | 130MB | 200MB | $0.50 each | 80-400ms |
| kimera-mts-30b-founder | 2000MB | 3000MB | $5-10 (HW wait) | 200-800ms |

**Total cluster 7 specialists: ~$2.75 one-time** (Founder master deferred)

### vs Qwen2.5-7B convencional: 33× menos VRAM (97% redução idle)

---

## Sequência Revisada (2026-04-22 · Enterprise primeiro, não Governance)

### Fase 1 — MTS-3B Enterprise (primeiro teste, ~6-8h · $0.50)

```
[Passo 1] pip install open-mythos · rodar example.py CPU         ← G1 gate
[Passo 2] Generate enterprise dataset (10K pairs, 8 situações)    ← G3 gate
           contract_review · onboarding · lgpd · crm
           proposal · risk · doc_class · negotiation
[Passo 3] Weight transfer script Qwen2.5-3B → MTS-3B              ← G2 gate
[Passo 4] Calibration 500 pairs Vast RTX 3090                     ← G4 gate ($0.15)
[Passo 5] HITL Founder approve · se OK:                           ← gate manual
[Passo 6] Full training 10K pairs                                  ← G5 gate ($0.50)
[Passo 7] GGUF export Q-mixed                                      ← G6 gate
[Passo 8] Sidecar Python `/v1/mts/infer` + integração gateway      ← G7-G9 gates
```

### Fase 2 — MTS Fleet Cockpit (Founder Panel integration)

Aba **Kimera-LLMs Fleet** integrada cross-cutting com:
- AlertSurface (+ canal `mts.*`)
- PatchLane (+ blue/green promotions)
- AgentTree (+ APA 11-stage spawn)
- InspectorDrawer (+ filter chip MTS)
- RegistryDrawer (+ tab MTS Catalog)
- CopilotRail (+ proactive findings)
- HomeDashboard (+ MTS Cluster tile)
- ArtifactsPanel (+ model artifacts per URI)
- SettingsModal (+ MTS Runtime tab)
- Nova FleetMTSView dedicada

### Fase 3 — APA 11-stage pipeline automation

Governance L0 alert → Founder approve → automated spawn:
```
[1]  SpecAuthor    · [2]  SchemaAuthor   · [3]  DatasetGen
[4]  WeightTx      · [5]  Calibration    · [6]  HITL gate
[7]  FullTrain     · [8]  GGUFExport     · [9]  BluePromote
[10] RegistryUpsert · [11] CatalogPublish
```

### Fase 4 — Escalar pra 7 specialists (~$2.75 total)

Após enterprise-3b validado, reuso do APA pipeline para:
- governance-3B (dataset já pronto!)
- voice-1B · design-7B · code-7B · trading-7B · pages-3B

### Fase 5 — RDT v0.2 research (quando enterprise-3b estável)

```
core/rdt/*.rs Rust native implementation
Weight transfer Python → Rust port
OODA 12→16 tasks upgrade (B4/G4/D4/A4 novos tokio tasks)
Master 30B+ (aguarda HW Founder)
Kimera-OS KS-5 (deferred Fase 4+)
```

---

## Specialists Catalog (status 2026-04-22)

| URI canônica | Base | Status | Dataset | Próximo passo |
|---|---|---|---|---|
| `mts://kimera/3b/enterprise/v0.1.0` | Qwen2.5-3B | **PRIMEIRO TESTE** | ⚠ gerar (§4.2 SPEC-CORE-MTS-3B) | Fase 1 Passo 2 |
| `mts://kimera/3b/governance/v0.1.0` | Qwen2.5-3B | **dataset-ready** | ✅ 10K pairs SHA b3ec3356 | após enterprise validado |
| `mts://kimera/1b/voice/v0.1.0` | Qwen2.5-1.5B | spec only | ❌ | após governance |
| `mts://kimera/7b/enterprise/v0.2.0` | Qwen2.5-7B | scale-up track | ❌ | após 3b validado |
| `mts://kimera/7b/design/v0.1.0` | Qwen2.5-7B | spec only | ❌ | após enterprise-7B |
| `mts://kimera/7b/code/v0.1.0` | Qwen2.5-7B | spec only | ❌ | Q3 2026 |
| `mts://kimera/7b/trading/v0.1.0` | Qwen2.5-7B | spec + paper ref NJIT | ❌ | após design |
| `mts://kimera/3b/pages/v0.1.0` | Qwen2.5-3B | spec only | ❌ | após design-7B |
| `mts://kimera/30b/founder/v1.0.0` | Qwen2.5-32B ou custom | **HW wait** | ❌ | aguarda EVO-X2 HW |

---

## Engineering Specs

| Spec | Status | Descrição |
|---|---|---|
| [SPEC-CORE-MTS-3B](specs/core/SPEC-CORE-MTS-3B-v0.1.0.md) | ✅ **NOVA** | Primeira blackbox-mts com §1-§16 + 10 diagramas · enterprise first test |
| [MTS-TEMPLATE](specs/meta/MTS-TEMPLATE-v0.1.0.md) | ✅ **NOVA** | Template reusável para 8 specialists |
| [MTS-DATASET-SCHEMA](datasets/schemas/MTS-DATASET-SCHEMA-v1.0.0.md) | ✅ **NOVA** | Contract schema cross-specialist |
| [SPEC-CORE-001](specs/core/SPEC-CORE-001-rdt-architecture.md) | **REVISAR** | RDT Rust native Fase 5 research |
| [SPEC-CORE-002](specs/core/SPEC-CORE-002-qlora-boa-wrapper.md) | ✅ válido | Fase 1 QLoRA (aplicado via OpenMythos) |
| [SPEC-PROTO-001](specs/protocols/SPEC-PROTO-001-kcp-full.md) | ✅ válido | KCP byte-exact |
| [SPEC-TRAIN-001](specs/training/SPEC-TRAIN-001-pipeline.md) | ✅ válido | Training pipeline v1.1.0 |
| [SPEC-META-LLM-001](specs/meta/SPEC-META-LLM-001-cluster-in-plane.md) | ✅ válido | Control Plane integration |
| [SPEC-OS-001](specs/os/SPEC-OS-001-kimera-os-ks5.md) | **DEFERRED** | Fase 5+ |
| [AUDIT-2026-04-22](specs/audits/AUDIT-2026-04-22-black-box-diagnosis.md) | ✅ reference | Black box diagnosis · baseline |

---

## Dataset Index

| Dataset | Pairs | SHA256 | Status |
|---|---|---|---|
| boa-commits/brain_sync_error v1.0.0 | 596 real | (redis source) | ✅ real |
| synthetic/governance-progesta-internal-v1 | 10,000 | `b3ec3356...` | ✅ gerado 2026-04-22 |
| training-pairs/governance-3b-chatml-v1 | 8,120 | `157732d9...` | ✅ chatml converted |
| synthetic/enterprise-progesta-internal-v1 | 0 | — | ⚠ **PRÓXIMO GERAR** (§4.2 MTS-3B spec) |
| training-pairs/enterprise-3b-chatml-v1 | 0 | — | ⚠ aguarda synthetic |

---

## External Dependencies

```
OpenMythos 0.1.0+         MIT · Kye Gomez           ← RDT PyTorch implementation
Qwen2.5-{1.5B,3B,7B}      Apache-2.0 · Alibaba      ← base weights
transformers >=4.40       Apache-2.0                ← HF training
peft >=0.10               Apache-2.0                ← LoRA
bitsandbytes >=0.43       MIT                       ← NF4 quantization
accelerate >=0.28         Apache-2.0                ← multi-GPU
llama-cpp-python          MIT                       ← GGUF inference
```

---

## IP Cross-Reference (status real)

| IP | Título | Status |
|---|---|---|
| #10 | BOA Visual Scoring | ⚠ SPEC + parcial |
| #13 | Adaptive Semantic Resolution | ⚠ nomic emb parcial |
| #14 | OODA 12-Task Container | ✅ REAL (gateway 12 tokio tasks rodando) |
| #15 | OODA-Fused Transformer | ⚠ agora resolvido via OpenMythos RecurrentBlock |
| #16 | KCP Protocol | ⚠ SPEC only (código parcial) |
| #17 | OODA Phase Commits | ✅ REAL (596 commits Ed25519) |
| #22 | KCP Resource Federation | ❌ FANTASMA (conceptual) |
| #11 | BLVoice | ⚠ separate roadmap |
| #19 | Physics-Native Viz | ✅ SPEC + WGSL partial |
| #24 | Morph Engine Param Space | ✅ SPEC |

---

## Handoff Notes (para próxima sessão)

### Decisão locked 2026-04-22:
1. **Nomenclatura canônica:** `mts://kimera/{size}/{specialist}/v{semver}?schema={sv}&scope={tenant}`
2. **Arquitetura:** OpenMythos (MIT) + Qwen2.5 weight transfer · não reimplementar RDT do zero
3. **Primeiro teste:** `mts://kimera/3b/enterprise/v0.1.0` (não governance)
4. **Custo validado:** $0.50 primeiro specialist (não $100-500 especulativo)
5. **Aba Fleet:** cross-cutting integration com 10 componentes existentes do Panel (não card isolado)
6. **APA 11-stage pipeline:** automação de spawn novo specialist com HITL gate no stage 6

### Próximos passos executáveis:
1. Install OpenMythos + smoke test CPU (G1 gate)
2. Gerar enterprise dataset (10K pairs via `generate_enterprise_dataset.py`)
3. Weight transfer script Qwen2.5-3B → MTS-3B
4. Calibration run 500 pairs Vast ($0.15)
5. Aba Fleet Cockpit (paralelizável com passos 1-4)

### Docs técnicos a ler primeiro:
- `specs/core/SPEC-CORE-MTS-3B-v0.1.0.md` — caixa preta §1-§16 + 10 diagramas
- `specs/meta/MTS-TEMPLATE-v0.1.0.md` — template reusável
- `datasets/schemas/MTS-DATASET-SCHEMA-v1.0.0.md` — contract cross-specialist
- `core/rdt/adaptive_selection.md` — custo empírico $0.33-0.50 per specialist
- `specs/audits/AUDIT-2026-04-22-black-box-diagnosis.md` — baseline auditoria

### Referências externas críticas:
- `/home/webforge/Downloads/OpenMythos-main/` — PyTorch RDT implementation (MIT)
- `/tmp/kimera-llm-rdt-engineering.md` — simulação comparativa RDT vs Qwen dense
- `/mnt/dados2/KIMERA/ROADMAP-2026-04-22-enterprise-pivot.md` — contexto pivot

### KG collection (ingestada automaticamente):
- `kimera_memory.kimera_llms_nodes` — specs como nodes (17 → 20+ após este update)
- `kimera_memory.kimera_llms_edges` — dependency graph (50+ edges)
- Qdrant `kma_kimera_llms` — semantic search do corpus
