# KCP — Kimera Communication Protocol

**Source:** SPEC-019 · **IP:** #16 · **Status:** Implemented

## Message Structure (145 bytes total)

```
Header (133 bytes):
  version       u8       protocol version
  flags         u8       compression, encryption, priority
  sequence      u64      monotonic counter
  timestamp     u64      Unix nanoseconds
  from_id       [16]u8   sender node UUID
  to_id         [16]u8   receiver node UUID (or broadcast)
  source_task   u8       OODA task (B1=1...A3=12)
  event_type    u32      typed event identifier
  urgency       u8       CRITICAL=0 ALERT=1 NORMAL=2 LOW=3
  payload_len   u32      bytes following header
  ed25519_sig   [64]u8   signature over header+payload

AGG Extension (12 bytes):
  governance_risk  u16   0-65535 mapped to 0.0-1.0
  sender_mood      u8    CALM=0 FOCUSED=1 BUSY=2 STRESSED=3 ALERT=4 CRITICAL=5
  flow_chunk_id    u16   for FLOW Protocol chunking
  reserved         [7]u8
```

## Transport Hierarchy

```
tokio mpsc:    <1μs    intra-process (sub-agents ↔ manager)
Unix socket:   <100μs  intra-machine
Contabo LAN:   3.3ms   brain-to-brain (vs1 ↔ vs2 ↔ ks5)
CF Tunnel:     50-100ms external fallback (auto-failover)
```

## Mood Cascade (IP #27)

```
4 layers propagated in every heartbeat:

System Mood:     CPU/RAM/thermal health
  CALM(<40%) → FOCUSED(40-70%) → BUSY(70-85%) → STRESSED(>85%)

Cognitive Mood:  BOA score trend
  IMPROVING(+0.05/cycle) → STABLE → DEGRADING(-0.05/cycle)

Cluster Mood:    aggregate of all peer moods (no coordinator)
  Kimera-A mood + Kimera-B mood → emergent cluster mood

Device Mood:     battery, thermal, user presence
  FULL → MEDIUM → LOW → CRITICAL

Effect on cluster:
  STRESSED → FLOW throttle 0.4× · refuse new resource donations
  CRITICAL → emergency mode · KCP broadcast to all peers
```

## FLOW Protocol (IP #18)

```
Data chunk governance:
  risk < 0.20  → CALM     (full speed)
  0.20-0.50    → FOCUSED  (audit log, full speed)
  0.50-0.70    → CAUTIOUS (throttle 0.4-0.7×, audit all)
  0.70-0.90    → ALERT    (hold buffer, throttle 0.0)
  > 0.90       → CRITICAL (Layer 1 governance review)

Cognitive forgiveness: risk score decays for benign patterns
  A3 Evolution learns: "this pattern is safe" → lower risk
```

## Resource Federation (IP #22)

```
KCP Messages:
  ResourceRequest  { cpu_pct, ram_gb, duration_min, purpose }
  ResourceOffer    { cpu_pct, ram_gb, preemptible, notice_sec }
  ResourceAccept   { offer_id, start_ts }
  ResourceRelease  { reason: Completed|Preempted|Failed }

Priority Stack (managed by IP #14 Self-Regulation):
  1. Local inference
  2. Local embedding refresh
  3. Local μTask processing
  4. Peer resource donation
  5. Background training
  6. Precompute cache
```

## Security

```
Ed25519:      every message signed (64 bytes)
TLS 1.3:      all transport channels
Peer auth:    certificate pinning per node
Phase Commits: append-only hash chain
  commit_hash = SHA256(prev_hash || payload || timestamp || sig)
```
