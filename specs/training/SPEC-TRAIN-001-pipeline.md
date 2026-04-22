# SPEC-TRAIN-001 — Training Pipeline (Fase 1: QLoRA Qwen2.5)
# Version: 1.1.0 (realigned 2026-04-22) | Base: Qwen2.5 NOT RDT


> ⚠️ **AMEND PENDING · SPEC-META-LLM-001 tenant integration** — este spec será atualizado para suportar tenancy multi-projeto (project_id + tenant_id + LoRA hierarchy L0-L3). Ver SPEC-META-LLM-001 §11.

═══════════════════════════════════════════════════════════════════
§1. DATASET REQUIREMENTS (per specialist)
═══════════════════════════════════════════════════════════════════

§1.1 Minimum Dataset for First Fine-tune

  governance-3b (first target):
    Total:          10,000 pairs
    Per situation:  1,250 (8 situations minimum)
    Difficulty dist: 30% simple / 50% medium / 20% complex
    Negatives:      20% low-BOA examples (score < 0.50)
    Source balance: 40% real BOA commits / 60% synthetic OODA

  enterprise-7b, design-7b, code-7b:
    Total: 15,000 pairs each (larger domain)

  voice-1b:
    Total: 5,000 pairs (simpler domain)

§1.2 Situation Classes Required (governance-3b)

  1. brain_sync_error       → 596 real + 654 synthetic = 1250
  2. founder_input_text     → 1250 synthetic
  3. collection_switch      → 1250 synthetic
  4. metric_anomaly_cpu     → 1250 synthetic
  5. new_pattern_learned    → 1250 synthetic
  6. system_degraded        → 1250 synthetic
  7. startup_sequence       → 1250 synthetic
  8. schema_validation_fail → 1250 synthetic (governance-specific)

§1.3 Pair Format (v1.0.0)

```json
{
  "schema_version": "1.0.0",
  "specialist": "governance",
  "source": "boa_commit|synthetic|production",
  "complexity": "simple|medium|complex",
  "input": {
    "situation_key": "brain_sync_error",
    "observation": {"redis_ok": false, "cpu": 45.2},
    "loop_context": {"iteration": 0, "prev_boa": null}
  },
  "output": {
    "response": "Schema validation complete. Redis reconnecting.",
    "kop_mode": "text",
    "n_loops_optimal": 2,
    "adapter": "governance-3b-v0.1.0"
  },
  "labels": {
    "boa_score": 0.91,
    "training_weight": 0.91,
    "commit_class": "Normal",
    "include_in_training": true
  }
}
```

§1.4 Quality Gates (reject if fails)

  boa_score < 0.50:           exclude (noise)
  duplicate_hash rate > 30%:  resample
  situation_key coverage < 8: regenerate
  output length < 5 chars:    exclude
  output length > 2048 chars: truncate


═══════════════════════════════════════════════════════════════════
§2. TRAINING HYPERPARAMETERS
═══════════════════════════════════════════════════════════════════

§2.1 QLoRA Configuration

  Base model:      Qwen2.5-{1.5B|3B|7B} (OpenMythos RDT variant)
  Target modules:  q_proj, k_proj, v_proj, o_proj, gate_proj, up_proj
  LoRA rank r:     64 (domain adapter) | 16 (client) | 8 (device)
  LoRA alpha α:    128 | 32 | 16
  LoRA dropout:    0.05
  Quantization:    4-bit NF4 during training

§2.2 Training Loop

  Optimizer:       AdamW
  Learning rate:   2e-4 (domain) | 5e-5 (client/device)
  LR schedule:     cosine with warmup (3% steps)
  Batch size:      4 (Vast.ai RTX 3090) | 8 (RTX 4090)
  Gradient accum:  4 steps effective batch = 16|32
  Epochs:          1-3 (stop when eval BOA plateaus)
  Max sequence:    2048 tokens
  Warmup steps:    100

§2.3 BOA-Weighted Loss

  Standard cross-entropy weighted by BOA score:
    L = -Σ_i (w_i × log P(y_i | x_i))
    w_i = boa_score_i (higher quality → higher weight)

  This ensures model prioritizes high-quality patterns.
  Low-BOA examples contribute minimally to gradient.

§2.4 Spectral Regularization (for A matrix)

  During Recurrent Block training:
    loss_total = loss_CE + λ × max(0, ρ(A) - 0.99)
    λ = 0.01 (regularization strength)
  Prevents divergence in production deployment.


═══════════════════════════════════════════════════════════════════
§3. VAST.AI EXECUTION SPECIFICATION
═══════════════════════════════════════════════════════════════════

§3.1 Hardware Selection

  governance-3b: RTX 3090 (24GB VRAM) → $0.30/h × 1.5h = $0.45
  enterprise-7b: RTX 4090 (24GB VRAM) → $0.50/h × 3.0h = $1.50
  design-7b:     RTX 4090             → $0.50/h × 3.0h = $1.50

  Selection criteria:
    VRAM: 3B needs 8GB training, 7B needs 16GB
    Location: prefer CA/EU/US (latency to dataset)
    Reliability: bid_price ≥ 0.8 × ask_price (avoid eviction)

§3.2 Training Script (governance-3b example)

```bash
#!/bin/bash
# governance-3b fine-tune on Vast.ai RTX 3090

MODEL_ID="Qwen/Qwen2.5-3B-Instruct"  # or OpenMythos RDT variant
DATASET="datasets/training-pairs/governance-3b-v1.jsonl"
OUTPUT="outputs/governance-3b-lora-v0.1.0"

python3 train_qlora.py \
  --model_id $MODEL_ID \
  --dataset $DATASET \
  --output $OUTPUT \
  --lora_r 64 \
  --lora_alpha 128 \
  --learning_rate 2e-4 \
  --num_epochs 2 \
  --batch_size 4 \
  --gradient_accumulation_steps 4 \
  --max_seq_length 2048 \
  --boa_weighted_loss true \
  --spectral_reg_lambda 0.01 \
  --eval_steps 100 \
  --save_steps 500
```

§3.3 Export to GGUF

```bash
# Merge LoRA into base, quantize, export
python3 export_gguf.py \
  --base_model $MODEL_ID \
  --lora_adapter $OUTPUT \
  --output governance-3b-v0.1.0.gguf \
  --quantization_strategy "Q-mixed" \
  --embed_quant Q8_K \
  --reasoning_quant Q6_K \
  --generation_quant Q4_K_S \
  --output_quant Q8_K \
  --vocab_size 30000

# Verify integrity
sha256sum governance-3b-v0.1.0.gguf > governance-3b-v0.1.0.gguf.sha256
gpg --detach-sign governance-3b-v0.1.0.gguf
```


═══════════════════════════════════════════════════════════════════
§4. EVALUATION METRICS
═══════════════════════════════════════════════════════════════════

§4.1 Primary Metrics (must pass for release)

  BOA score mean:         ≥ 0.82 on eval set
  BOA score P90:          ≥ 0.78
  Situation coverage:     100% (all 8 classes)
  N_loops_mean:           ≤ 4 (efficiency)
  Acceptance rate (spec): ≥ 70% (speculative decoding test)

§4.2 Governance-Specific Metrics

  Schema validation accuracy: ≥ 95%
  LGPD classification F1:     ≥ 0.90
  ADR summarization ROUGE-L:  ≥ 0.65
  False positive governance:  ≤ 5% (benign flagged as risky)

§4.3 Release Checklist

  [ ] Training loss converged (eval plateau < 0.001 for 3 epochs)
  [ ] All evaluation metrics pass §4.1
  [ ] GGUF SHA256 + GPG signature verified
  [ ] Test on KS-5 hardware (not just training GPU)
  [ ] Phase Commit chain valid (genesis to current)
  [ ] BOA threshold calibration test (§8.1 test vector passes)
  [ ] Spectral radius ρ(A) < 0.99 confirmed
  [ ] git tag -s v0.1.0-{specialist} pushed
