# MTS Dataset Schema — Contract v1.0.0
# Priority date: 2026-04-22
# Classification: PRIVATE (shared contract entre todos specialists)
# Referenced by: SPEC-TRAIN-001, MTS-TEMPLATE-v0.1.0

═══════════════════════════════════════════════════════════════════
 PROPÓSITO
═══════════════════════════════════════════════════════════════════

Schema canônico compartilhado por TODOS os specialists MTS (governance,
enterprise, design, code, voice, trading, pages, founder). Garante:

  - Reuso de pipeline (generate → convert → train → eval)
  - Cross-specialist learning via shared fields
  - Audit trail consistente
  - Plug-and-play com APA 11-stage pipeline

Um specialist NÃO pode diverger do schema sem versão bump (v1.x.y).


═══════════════════════════════════════════════════════════════════
§1. RAW FORMAT (pre-chatml, SPEC-TRAIN-001 §1.3 compatible)
═══════════════════════════════════════════════════════════════════

Output de `generate_<specialist>_dataset.py`:

```json
{
  "schema_version": "1.0.0",
  "specialist": "enterprise",
  "source": "synthetic|boa_commit|production",
  "complexity": "simple|medium|complex",

  "input": {
    "situation_key": "contract_review",
    "observation": {
      "parties": 2,
      "clause_count": 23,
      "risk_class": "lgpd",
      "origin": "chat",
      "...specialist-specific fields"
    },
    "loop_context": {
      "iteration": 0,
      "prev_boa": null
    }
  },

  "output": {
    "response": "Decisão compact em PT-BR.",
    "kop_mode": "text|hybrid|visual|particle_text|voice_only",
    "n_loops_optimal": 2,
    "adapter": "<specialist>-<size>-v<semver>",
    "halt_decision": true,
    "halt_score": 0.83
  },

  "labels": {
    "boa_score": 0.91,
    "training_weight": 0.91,
    "commit_class": "Normal|Borderline|Reject",
    "include_in_training": true
  },

  "meta": {
    "generated_at": "2026-04-22T20:00:00Z",
    "seed": 20260422,
    "decision_id": null,
    "commit_source": null
  }
}
```

§1.1 Campos mandatory (gate fail se ausente):
  schema_version, specialist, source, complexity,
  input.situation_key, input.observation, input.loop_context,
  output.response, output.kop_mode, output.n_loops_optimal, output.adapter,
  labels.boa_score, labels.training_weight, labels.include_in_training

§1.2 Campos optional:
  output.halt_decision, output.halt_score (preenchidos post-training)
  labels.commit_class (derivado de boa_score)
  meta.* (telemetry)


═══════════════════════════════════════════════════════════════════
§2. CHATML FORMAT (post `convert_to_chatml.py`)
═══════════════════════════════════════════════════════════════════

Output consumido por training script (OpenMythos / transformers Trainer):

```json
{
  "messages": [
    {"role": "system",    "content": "<SPECIALIST_SYSTEM_PROMPT>"},
    {"role": "user",      "content": "<formatted situation + observation + loop_context>"},
    {"role": "assistant", "content": "<output.response>"}
  ],
  "capability": "enterprise",
  "boa_score": 0.91,
  "training_weight": 0.91,
  "complexity": "medium",
  "situation_key": "contract_review",
  "source": "synthetic",
  "include_in_training": true
}
```

§2.1 System prompt (SPECIALIST_SYSTEM_PROMPT) — ADR-020 compliant:
  Menciona APENAS vocabulário interno (OODA/BOA/KCP permitidos), NUNCA
  brand customer-facing leak. Hash SHA256 do system prompt gravado no
  manifest para auditoria.

§2.2 User content format:
  "Situação: `<situation_key>` (complexity=<level>)
   Observação: <json observation>
   Loop: <json loop_context>
   
   Qual a decisão <specialist> apropriada?"


═══════════════════════════════════════════════════════════════════
§3. MANIFEST FORMAT (per dataset file)
═══════════════════════════════════════════════════════════════════

```json
{
  "schema_version": "1.0.0",
  "specialist": "enterprise",
  "tenant_id": "internal",
  "project_id": "kimera-llms",
  "dataset_name": "enterprise-progesta-internal-v1",

  "stats": {
    "seed": 20260422,
    "total_pairs_pre_gates": 10000,
    "total_pairs_final": 10000,
    "per_situation_emitted": {"contract_review": 1250, ...},
    "per_source_emitted": {"synthetic": 9500, "boa_commit": 500},
    "real_examples_available": 500,
    "gates": {
      "situation_coverage": 8,
      "duplicate_rate": 0.00,
      "gate_coverage_pass": true,
      "gate_duplicate_rate_pass": true,
      "dropped_empty": 0,
      "truncated": 0
    },
    "difficulty_mix": {"simple": 0.30, "medium": 0.50, "complex": 0.20},
    "negative_ratio": 0.20,
    "generated_at": "2026-04-22T...",
    "output_file": "/mnt/dados2/kimera-llms/datasets/synthetic/v1.0.0/...",
    "sha256": "<64 hex>",
    "size_bytes": 6698861,
    "elapsed_seconds": 0.34
  },

  "produced_by": "infra/train/generate_<specialist>_dataset.py",
  "spec": "SPEC-TRAIN-001 v1.1.0 §1.3",
  "system_prompt_sha": "<16 hex>"
}
```


═══════════════════════════════════════════════════════════════════
§4. QUALITY GATES (SPEC-TRAIN-001 §1.4)
═══════════════════════════════════════════════════════════════════

  boa_score < 0.50        → keep as negative, include_in_training=false
  duplicate_hash > 30%    → REJECT dataset (resample)
  situation_coverage < 8  → REJECT dataset (regenerate)
  output < 5 chars        → exclude from output
  output > 2048 chars     → truncate
  missing mandatory field → REJECT line


═══════════════════════════════════════════════════════════════════
§5. SCOPE + TENANCY (Wave L compatibility)
═══════════════════════════════════════════════════════════════════

Manifest.json consumed por `/v1/mts/catalog` backend que carimba:
  project_id = "kimera-llms" (constante)
  tenant_id  = "internal" | "<customer>"
  scope      = derived from tenant_id + URI scope query param

Datasets para customer tenants NUNCA misturam com internal:
  /datasets/synthetic/v1.0.0/<specialist>-internal-v1.jsonl
  /datasets/customer/<tenant>/v1.0.0/<specialist>-<tenant>-v1.jsonl


═══════════════════════════════════════════════════════════════════
§6. REGISTRATION WORKFLOW (automated by APA)
═══════════════════════════════════════════════════════════════════

Ao fim de cada geração, a APA DatasetGen stage:

1. Escreve JSONL + manifest.json
2. Upsert em `kimera_memory.mts_catalog`:
   ```
   _id: "mts://kimera/<size>/<specialist>/v<semver>?schema=v1.0.0&scope=internal"
   schema.sha256: <computed>
   schema.pair_actual: <from stats>
   schema.gates_pass: <from gates>
   status: "dataset-ready"
   ```
3. Emit audit event `mts.dataset.generated` com Ed25519 signature
4. Signal RetrainCandidate quando registered
5. Alerta CopilotRail se gates failed


═══════════════════════════════════════════════════════════════════
§7. CROSS-SPECIALIST COMPATIBILITY
═══════════════════════════════════════════════════════════════════

Mesmo schema → reuso de pipeline entre specialists:

  generate_<specialist>_dataset.py    — só muda templates §4 de situações
  convert_to_chatml.py --specialist S — só muda system prompt
  training_mts_<size>_<specialist>.py — só muda dataset path + output dir
  eval_boa.py --specialist S           — idêntico

Trocar specialist = 1 flag ou 1 env var na APA pipeline.


═══════════════════════════════════════════════════════════════════
§8. VERSIONING POLICY
═══════════════════════════════════════════════════════════════════

  schema_version "1.x.y" (SemVer):
    MAJOR: breaking change no shape JSON (ex: renomear campo)
    MINOR: adicionar campo opcional
    PATCH: correção editorial (ex: docstring fix)

  Bump triggers audit event `mts.schema.updated` + require migration
  script `scripts/migrate_schema_<from>_to_<to>.py`.

  Current: v1.0.0 (this doc)
  Next planned: v1.1.0 (adicionar `loop_t, halt` no raw — RDT v0.2 prep)


═══════════════════════════════════════════════════════════════════
§9. EXEMPLO END-TO-END (governance real, shipped 2026-04-22)
═══════════════════════════════════════════════════════════════════

  Raw:     /mnt/dados2/kimera-llms/datasets/synthetic/v1.0.0/
             governance-progesta-internal-v1.jsonl            6.4MB 10000 pairs
             governance-progesta-internal-v1.manifest.json    SHA b3ec3356...

  ChatML:  /mnt/dados2/kimera-llms/datasets/training-pairs/
             governance-3b-chatml-v1.jsonl                    10MB  8120 pairs
             governance-3b-chatml-v1.manifest.json            SHA 157732d9...

  Gates:   coverage=8 · dup=0.00% · pairs=10000 · all pass ✅

  Produced by:
    /mnt/dados2/KIMERA/infra/train/generate_governance_dataset.py  (commit 4d1b1e44)
    /mnt/dados2/KIMERA/infra/train/convert_governance_to_chatml.py (commit pending)


═══════════════════════════════════════════════════════════════════
§10. REVISION HISTORY
═══════════════════════════════════════════════════════════════════

  v1.0.0  2026-04-22  Jeferson + Claude Opus 4.7
          Contract schema canônico · 8 specialists compatible
          Applied em governance-3b (primeiro example end-to-end)
          Applied em enterprise-3b (primeiro target test · SPEC-CORE-MTS-3B v0.1.0)
