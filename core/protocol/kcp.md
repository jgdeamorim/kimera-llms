# KCP Protocol — Kimera Communication Protocol
# Source: SPEC-019

## Obrigatório em TODOS os Kimeras-LLM

Message structure: 133 bytes header
  + 12 bytes AGG extension (governance_risk, sender_mood)

Transport hierarchy:
  tokio mpsc:  <1μs   (intra-process)
  Unix socket: <100μs (intra-machine)
  LAN:          3.3ms  (brain-to-brain, Contabo)
  CF Tunnel:   50-100ms (fallback)

Components:
  - Mood propagation (4 layers: system/cognitive/cluster/device)
  - FLOW Protocol (chunk-rate governance)
  - Resource Federation IP #22 (CPU/MEM/TRAINING sharing)
  - Ed25519 signing (tamper-evident)
  - Governance risk score per message
