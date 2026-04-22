# Kimera-LLM Architecture Overview

**Version:** 1.0.0 · **Date:** 2026-04-22

## Core Principle

Every Kimera-LLM shares immutable DNA via Kimera Protocol:

```
DNA (shared, irrevocable):
  KCP Protocol    → communication + Mood + Resource Federation
  Governance      → Layer 0-3 (hardware-enforceable)
  BOA Halting     → score threshold stops RDT loops
  Phase Commits   → immutable decision records (IP #17)
```

## RDT Architecture (all specialists)

```
INPUT observation
      │
      ▼
┌─────────────┐
│  PRELUDE    │  86M params · FROZEN · identical in all Kimeras
│  (B1 + B2)  │  Encodes observation → h_0 latent
└──────┬──────┘
       │
       ▼
┌───────────────────────────────────────────┐
│  RECURRENT BLOCK · 43M · weight-shared   │
│                                           │
│  h_{t+1} = A·h_t + B·e + T(h_t, e)      │
│  ρ(A) < 1 → guaranteed convergence       │
│                                           │
│  BOA Halting: stops when score > 0.80    │
│  N=2 simple · N=4 medium · N=8 complex  │
│                                           │
│  AirLLM: layer-by-layer loading          │
│  MLA LoRA KV rank=64: 97% VRAM saved    │
└──────┬────────────────────────────────────┘
       │  h_N (converged)
       ▼
┌─────────────┐
│    CODA     │  Specialist output via KOP protocol
│  (B3 + G1)  │  text | visual | hybrid | particle_text | voice
└─────────────┘
```

## LoRA Adapter Stack

```
Base Prelude (86M) → FROZEN in all Kimeras
  + Domain LoRA (~50MB) → specialist training
  + Client LoRA (~8MB)  → per-client fine-tune
  + Device LoRA (~2MB)  → per-device adaptation

Hot-swap: load/unload adapters without restart
Cache: LRU 3 adapters max in RAM simultaneously
```

## Adaptive Parameter Selection

```
Request arrives
      │
      ▼
Classifier-1.5B (AirLLM, 64MB, 50ms)
Predicts: domain + complexity
      │
      ├── simple (pred > 0.85) → Sub-agent 1.5B, N=1-2
      ├── medium (0.65-0.85)   → Manager 3B/7B, N=2-6
      ├── complex (< 0.65)     → Manager + more loops, N=6-12
      └── out-of-domain        → KCP → correct specialist
```

## Efficiency Numbers

```
                  Idle VRAM   Peak VRAM   Train cost   Latency
governance-3b     130MB       200MB       $0.33        80-160ms
enterprise-7b     130MB       200MB       $0.50        80-320ms
design-7b         130MB       200MB       $0.50        80-400ms
voice-1b           64MB        90MB       $0.10        50-100ms

vs Qwen-7B conv:  4500MB      4500MB      $2.00        150ms fixed
Reduction:        97%         96%         75%          variable
```

## Speculative Decoding (horizontal scaling)

```
Voice-1B drafts 8 tokens (50ms)
Enterprise-7B verifies batch (30ms)
Acceptance rate target: >70%
Effective throughput: 4-6× vs 7B standalone
```

## Federated Learning via KCP

```
Instance A learns new pattern → Phase Commit
Phase Commit → KCP broadcast (Ed25519 signed)
All instances receive delta LoRA update (~50KB)
All instances improve without retraining

N instances sharing: performance ≈ √N × solo
4 instances: 2× better · 9 instances: 3× better
```
