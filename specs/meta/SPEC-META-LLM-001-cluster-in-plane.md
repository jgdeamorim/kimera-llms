---
id: SPEC-META-LLM-001
title: "Kimera-LLM Cluster Integration into Control Plane"
version: 1.0.0
priority_date: 2026-04-22
author: Jeferson Galote de Amorim
classification: PRIVATE
mirror_spec: KIMERA/spec-docs/spec/SPEC-META-001-kimera-control-plane.md
mirror_sha256: 3ba15168d5fea2525dfaf050480eacfb864eeb6a822d7419c36ca33eb96e5ddf
relationship: implements-contract-of-meta-001
last_sync: 2026-04-22
supersedes: —
depends: [SPEC-META-001, SPEC-CORE-001, SPEC-CORE-002, SPEC-PROTO-001, SPEC-TRAIN-001]
affects: [SPEC-CORE-001, SPEC-CORE-002, SPEC-PROTO-001, SPEC-TRAIN-001]
status: active
---

# SPEC-META-LLM-001 — Cluster Integration in Control Plane

═══════════════════════════════════════════════════════════════════
§1. PROPÓSITO
═══════════════════════════════════════════════════════════════════

Como Kimera-LLM Specialists (governance-3b, enterprise-7b, design-7b,
code-7b, voice-1b, trading-7b, pages-3b, founder-30b+) plugam no
Kimera Control Plane (SPEC-META-001 KIMERA public namespace).

Este SPEC é IP-sensível (PRIVATE). O mirror público (SPEC-META-001)
descreve o contrato sem expor detalhes de pesos, adapters, ou
training pipelines.


═══════════════════════════════════════════════════════════════════
§2. SPECIALIST IN PLANE
═══════════════════════════════════════════════════════════════════

§2.1 Specialist como Managed Entity

Cada specialist é registrado no Control Plane como entidade
tenant-aware:

```
Control Plane registry:
  /v1/registry/progesta:acme:governance
     → (resolves to) Kimera-LLM specialist: governance-3b
                     + LoRA: {domain, acme-client, notebook-device}
                     + Dataset: synthetic/governance-10k-v1 (sanitized for acme)
                     + KCP route: tenant_id=acme_hash_u64
```

§2.2 Binding Contract

Specialist consome contract do Control Plane:

```rust
pub struct SpecialistContext {
    pub project_id: String,        // "progesta" | "wowcapital" | ...
    pub tenant_id: String,         // "acme" | "internal"
    pub specialist: String,        // "governance-3b" | "enterprise-7b" | ...
    pub data_residency: String,    // "br-south" | "eu-central" | ...
    pub lora_hierarchy: Vec<String>, // ["domain", "client-acme", "device-notebook"]
    pub kcp_routing: KcpRoute,
    pub compliance_tags: ComplianceTags,
}
```


═══════════════════════════════════════════════════════════════════
§3. LORA ADAPTER HIERARCHY (amended from SPEC-CORE-001 §4)
═══════════════════════════════════════════════════════════════════

§3.1 Hierarquia expandida (multi-tenant aware)

```
Level 0 — Universal (~50MB, Kimera-wide)
  Target:  Recurrent Block layers all
  Shared:  across all projects and tenants
  Tag:     ip_class=shared
  Ex:      kimera-base-governance-v0.1.0.lora

Level 1 — Domain (~50MB, per project)
  Target:  Recurrent Block layers 0-5
  Shared:  across tenants within same project
  Tag:     ip_class=project-scoped
  Ex:      progesta-governance-v0.1.0.lora

Level 2 — Client (~8MB, per tenant) ← NEW primary isolation
  Target:  Recurrent Block layers 2-4 (middle)
  Scope:   single tenant only
  Tag:     ip_class=tenant-isolated
  Ex:      progesta-acme-governance-v0.1.0.lora

Level 3 — Device (~2MB, per device per tenant)
  Target:  Coda layers only
  Scope:   tenant × device
  Ex:      progesta-acme-notebook-governance-v0.1.0.lora
```

§3.2 Composition Rules

Inference time stack (applied bottom-up):
```
result = base_model(x)
       |> apply_lora(level_0_universal)
       |> apply_lora(level_1_domain[project])
       |> apply_lora(level_2_client[tenant])    // tenant isolation here
       |> apply_lora(level_3_device[tenant, device])
```

§3.3 Storage Isolation

```
/var/lib/kimera/adapters/
  universal/
    kimera-base-governance-v0.1.0.lora
  projects/
    progesta/
      domain/
        progesta-governance-v0.1.0.lora
      tenants/
        acme/                            ← FS-level isolation per tenant
          progesta-acme-governance-v0.1.0.lora
          devices/
            notebook/
              progesta-acme-notebook-governance-v0.1.0.lora
        bbb/
          progesta-bbb-governance-v0.1.0.lora
```

Cross-tenant read FORBIDDEN (Unix permissions + Kimera runtime check).


═══════════════════════════════════════════════════════════════════
§4. PHASE COMMITS PER TENANT
═══════════════════════════════════════════════════════════════════

§4.1 Stream Isolation (amended from SPEC-PROTO-001 §5.3)

```
Redis streams:
  kma:commits:{project}:{tenant}:blue:{sequence}      ← tenant-isolated
  kma:commits:{project}:{tenant}:green:{sequence}
  kma:commits:{project}:{tenant}:meta:{sequence}
  kma:commits:_founder:cross-project:{sequence}       ← Founder L0 only
```

§4.2 Cross-Tenant Phase Commits

PROIBIDO exceto:
  - Founder Level 0 opt-in (SPEC-018 Article 1)
  - Aggregated metrics com k-anonymity ≥ 5
  - Explicit Adapter Delta Sync signed by both tenant admins

§4.3 Dataset Source Restrictions

Phase Commits de tenant X NÃO podem entrar em training pairs de tenant Y.
Enforcement: `dataset_generator` lê APENAS `kma:commits:{project}:{target_tenant}:*`.


═══════════════════════════════════════════════════════════════════
§5. KCP TENANT ROUTING (amended from SPEC-PROTO-001 §1.1)
═══════════════════════════════════════════════════════════════════

§5.1 Header Extension (non-breaking)

Header KCP atual: 133 bytes com `reserved[u8;9]` em offset 124.
Usar 8 dos 9 bytes para tenant_id:

```
Offset  Size  Field              Type    Description
──────  ────  ─────────────────  ──────  ─────────────────────────
0       1     version            u8      =2 (bump from 1 — breaking in older peers)
1       1     flags              u8      see SPEC-PROTO-001 §1.2
2       8     sequence           u64
10      8     timestamp_ns       u64
18      16    from_id            [u8;16]
34      16    to_id              [u8;16]
50      1     source_task        u8
51      4     event_type         u32
55      1     urgency            u8
56      4     payload_len        u32
60      64    ed25519_sig        [u8;64]
124     8     tenant_id          u64     ← NEW: hash of tenant_id string
132     1     reserved           u8
```

§5.2 Version Negotiation

- version=1 peer ↔ version=2 peer: backwards compat (tenant_id=0 = internal)
- version=2 peer ↔ version=2 peer: full tenant routing

§5.3 Routing Enforcement

Receiver valida:
  - tenant_id no header ∈ tenants permitidos no current specialist
  - Se não: drop + log SECURITY_VIOLATION (ed25519 signed)


═══════════════════════════════════════════════════════════════════
§6. TRAINING PRIVACY (amended SPEC-TRAIN-001)
═══════════════════════════════════════════════════════════════════

§6.1 Per-Tenant Dataset Boundary

```
/datasets/
  synthetic/
    universal/                       ← shared across tenants (sanitized Kimera-base)
      governance-universal-v1.jsonl
    projects/
      progesta/
        domain/                      ← shared across tenants within project
          governance-progesta-v1.jsonl
        tenants/
          acme/                      ← tenant-specific
            governance-progesta-acme-v1.jsonl
          bbb/
            governance-progesta-bbb-v1.jsonl
```

§6.2 Sanitization Gates (reinforced)

Pré-upload Vast.ai / qualquer cloud:

Gate 1: Brand leak check (reusa `ci/check-brand-leak.sh`)
Gate 2: IP leak check (KCP, OODA, BOA, SLP, Particle-First terms)
Gate 3: **Cross-tenant leak check** ← NEW
  - Dataset de tenant X NÃO pode conter substrings de outros tenants
  - Validate via exact match + fuzzy (Levenshtein ≤ 3)
Gate 4: PII scrubbing per residency region
  - br-south: CPF, CNPJ, RG patterns
  - eu-central: EU national IDs, health records
  - us-west: SSN, driver's license

§6.3 Training Hardware Constraints

Por region:
  - br-south tenant → Vast.ai nodes BR ONLY OR compute local vs1/vs2
  - eu-central tenant → Vast.ai nodes DE/NL/FR (GDPR adequacy)
  - us-west tenant → Vast.ai nodes US

Cross-border training requer explicit consent log + SCCs signed.


═══════════════════════════════════════════════════════════════════
§7. FEDERATED LEARNING BOUNDARY
═══════════════════════════════════════════════════════════════════

§7.1 Delta Sync Policy (amended SPEC-CORE-001 §4.3)

Cross-tenant LoRA delta sync PROIBIDO por default.

Exceções:
  - Level 0 Universal adapter: deltas cross-project OK (não cross-customer data)
  - Level 1 Domain: delta OK dentro do mesmo project
  - Level 2 Client: delta NUNCA cross-tenant
  - Level 3 Device: delta NUNCA cross-tenant

§7.2 Ed25519 Multi-sig

Cross-project Level 1 delta requer:
  - Source tenant admin sig
  - Target tenant admin sig
  - Founder L0 sig
  - Audit chain entry irrevogável


═══════════════════════════════════════════════════════════════════
§8. OBSERVABILITY PER TENANT
═══════════════════════════════════════════════════════════════════

§8.1 Metrics Isolation

OTel/Langfuse metrics scoped:
  - `kimera_boa_score{project, tenant, specialist, ...}`
  - `kimera_n_loops{project, tenant, specialist}`
  - `kimera_phase_commits_total{project, tenant, class}`

Tenant admin vê APENAS suas métricas.
Founder L0 vê cross-project aggregate.

§8.2 Health Check

Per-specialist health endpoint:
```
GET /v1/specialists/:project/:tenant/:specialist/health
  → { status, last_inference_ts, boa_score_recent,
      vram_mb, adapter_cache_size, n_requests_24h }
```


═══════════════════════════════════════════════════════════════════
§9. CROSS-REPO SYNC (mirror discipline)
═══════════════════════════════════════════════════════════════════

§9.1 Mirror

Este SPEC espelha KIMERA `SPEC-META-001`. Toda mudança aqui requer update lá
(e vice-versa).

§9.2 Sync Log

Entrada em `kimera_memory.spec_meta_sync_log` a cada sync:
```
{
  kimera_spec: "SPEC-META-001", kimera_sha256: "...",
  kimera_llms_spec: "SPEC-META-LLM-001", kimera_llms_sha256: "...",
  synced_at, synced_by
}
```

§9.3 CI Check

Mesmo script `ci/check-spec-sync.sh` (escrito em KIMERA, aplica nos 2).


═══════════════════════════════════════════════════════════════════
§10. MIGRATION PATH (Kimera-LLM side)
═══════════════════════════════════════════════════════════════════

Fase 0 — hoje:
  - Specialists spec'd mas não treinados (só Governance tem config.yaml)
  - 0 LoRA adapters reais
  - Mono-tenant implícito

Fase 1 (junto com Control Plane Fase 1):
  - Tenant concept nos specs SPEC-CORE-001/002
  - Storage paths expandidos por tenant
  - KCP version bump 1→2 em spec (não deploy ainda)

Fase 2 (ao treinar primeiro specialist):
  - Level 0 Universal adapter
  - Level 1 Project (Progesta) adapter
  - Level 2 Tenant (internal — Founder como tenant inicial)
  - Validar isolation stack

Fase 3 (primeiro cliente B2B):
  - Level 2 Client adapter treinado
  - Per-tenant Phase Commits streams
  - Compliance DPIA approved

Fase 4 (cluster completo):
  - 8 specialists × N tenants × 3 adapter levels ativos
  - Federated learning boundary enforced
  - Master 30B+ coordenando (aguarda HW)


═══════════════════════════════════════════════════════════════════
§11. SPECS A AMENDAR (banner ⚠️ AMEND PENDING)
═══════════════════════════════════════════════════════════════════

  - SPEC-CORE-001 (RDT) — tenant-aware HiddenState + LoRA hierarchy expandida
  - SPEC-CORE-002 (QLoRA) — per-tenant adapter hot-swap
  - SPEC-PROTO-001 (KCP) — version bump 1→2, tenant_id u64 offset 124
  - SPEC-TRAIN-001 (pipeline) — 4 sanitization gates, per-tenant boundary


═══════════════════════════════════════════════════════════════════
§12. REFERÊNCIAS
═══════════════════════════════════════════════════════════════════

  - SPEC-META-001 (KIMERA public mirror)
  - SPEC-CORE-001 RDT Architecture
  - SPEC-CORE-002 QLoRA BOA Wrapper
  - SPEC-PROTO-001 KCP Full
  - SPEC-TRAIN-001 Training Pipeline
  - AUDIT-2026-04-22 Black Box Diagnosis
  - SPEC-018 (KIMERA) Governance Constitution
