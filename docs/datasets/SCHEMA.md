# Kimera-LLM Dataset Schema

**Version:** 1.0.0

## Training Pair Format

```jsonc
{
  "schema_version": "1.0.0",
  "pair_id": "uuid",
  "specialist": "governance|enterprise|design|code|voice|trading|pages",
  "source": "boa_commit|claude_design|synthetic|production",

  "input": {
    "situation_key": "brain_sync_error",
    "observation": {
      "redis_ok": false,
      "cpu": 45.2,
      "situation_key": "brain_sync_error"
    },
    "loop_iteration": 0,
    "complexity_class": "simple|medium|complex",
    "adapter_context": "governance-3b-v0.1.0"
  },

  "output": {
    "response": "text or KOP payload",
    "kop_mode": "text|visual|hybrid|particle_text|voice_only",
    "n_loops_used": 2,
    "adapter_used": "governance-lora",
    "halt_reason": "boa_converged"
  },

  "metadata": {
    "boa_score": 0.91,
    "training_weight": 0.91,
    "phase_commit_class": "Novel|Normal|RepeatVariant|RepeatExact|Noise",
    "timestamp": "ISO8601",
    "node_id": "ks5-node-01"
  }
}
```

## Dataset Versions

```
v1.0.0 — 2026-04-22
  boa-commits/brain_sync_error.jsonl  596 pairs (real, Redis)
  claude-design/session-001/          1 session output

v1.1.0 — target: 2026-04-29
  + synthetic/governance-7-situations.jsonl  3500 pairs
  + training-pairs/governance-3b-v1.jsonl    compiled

v2.0.0 — target: 2026-05-15
  + claude-design/ multiple sessions
  + enterprise-onboarding.jsonl
  + design-intents.jsonl
```

## Quality Gates

```
Minimum for training:   500 pairs per situation class
Target for v1:         3500 pairs total (governance)
BOA weight threshold:   0.70 (below = excluded)
Diversity requirement: max 30% same situation_key
Negative examples:     20% of total (low BOA, <0.50)
```
