# Kimera-LLM Ecosystem — Index

**Owner:** Jeferson Galote de Amorim · Progesta  
**Priority date:** 2026-04-22  
**Classification:** PRIVATE — EMBARGADO

---

## Quick Navigation

| Document | Description |
|---|---|
| [Architecture](docs/architecture/OVERVIEW.md) | System architecture + RDT + AirLLM |
| [Specialists](docs/specialists/) | Each Kimera-LLM specialist |
| [Protocol](docs/protocols/KCP.md) | KCP + Mood + FLOW + Resource Federation |
| [Kimera-OS](docs/os/KIMERA-OS.md) | ISO + KS-5 deployment |
| [Datasets](docs/datasets/SCHEMA.md) | Training data schema + versioning |
| [Security](docs/security/AUDIT-CHAIN.md) | Ed25519 + blockchain-style audit |

## Specialists Index

| Specialist | Version | Size | Capabilities | Status |
|---|---|---|---|---|
| [kimera-founder](kimera-founder/) | v0.1.0 | 30B+ | ALL | planned |
| [kimera-governance](kimera-governance/) | v0.1.0 | 3B | text, hybrid | **NEXT TRAIN** |
| [kimera-enterprise](kimera-enterprise/) | v0.1.0 | 7B | text, hybrid, visual | planned |
| [kimera-design](kimera-design/) | v0.1.0 | 7B | visual, particle, hybrid | planned |
| [kimera-code](kimera-code/) | v0.1.0 | 7B | text | planned |
| [kimera-voice](kimera-voice/) | v0.1.0 | 1B | voice, hybrid | planned |
| [kimera-trading](kimera-trading/) | v0.1.0 | 7B | text, visual | planned |
| [kimera-pages](kimera-pages/) | v0.1.0 | 3B | visual, hybrid | planned |

## Version Tags

| Tag | Date | Description |
|---|---|---|
| `v0.1.0-ecosystem` | 2026-04-22 | Initial structure + governance config |
| `v0.1.0-governance` | TBD | governance-3b first trained model |
| `v0.1.0-design` | TBD | design-7b first trained model |
| `v1.0.0` | TBD | All specialists operational |

## Dataset Index

| Dataset | Version | Size | Source | Status |
|---|---|---|---|---|
| boa-commits/brain_sync_error | v1.0.0 | 596 pairs | Redis kma: live | ✅ |
| claude-design/session-001 | v1.0.0 | 1 session | Claude Design | ✅ |
| synthetic/governance | v1.0.0 | TBD | OODA synthetic | pending |
| training-pairs/governance-3b | v1.0.0 | TBD | compiled | pending |

## Engineering Specs (spec-driven)

| Spec | Lines | Description |
|---|---|---|
| [SPEC-CORE-001](specs/core/SPEC-CORE-001-rdt-architecture.md) | 416 | RDT math + Rust types + state machine + test vectors |
| [SPEC-PROTO-001](specs/protocols/SPEC-PROTO-001-kcp-full.md) | 342 | KCP byte-exact format + Mood + FLOW + Resource Fed |
| [SPEC-TRAIN-001](specs/training/SPEC-TRAIN-001-pipeline.md) | 203 | Dataset requirements + hyperparams + Vast.ai + eval |
| [SPEC-OS-001](specs/os/SPEC-OS-001-kimera-os-ks5.md) | 272 | Alpine + embedded storage + LUKS2 + OTel + ISO build |

**Total engineering documentation: 1,233 lines of spec-level detail**
