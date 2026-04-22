# SPEC-PROTO-001 — KCP Full Engineering Specification
# Version: 1.0.0 | Source: SPEC-019 + DISC-027
# IP: #16 (KCP Protocol) + #18 (FLOW) + #22 (Resource Fed) + #27 (Mood)


> ⚠️ **AMEND PENDING · SPEC-META-LLM-001 tenant integration** — este spec será atualizado para suportar tenancy multi-projeto (project_id + tenant_id + LoRA hierarchy L0-L3). Ver SPEC-META-LLM-001 §11.

═══════════════════════════════════════════════════════════════════
§1. WIRE FORMAT (byte-exact)
═══════════════════════════════════════════════════════════════════

§1.1 Header Layout (133 bytes, big-endian)

  Offset  Size  Field              Type    Description
  ──────  ────  ─────────────────  ──────  ─────────────────────────
  0       1     version            u8      protocol version (=1)
  1       1     flags              u8      see §1.2
  2       8     sequence           u64     monotonic per-sender
  10      8     timestamp_ns       u64     Unix nanoseconds
  18      16    from_id            [u8;16] sender UUID v4
  34      16    to_id              [u8;16] receiver UUID (FF..=broadcast)
  50      1     source_task        u8      OODA task (1=B1..12=A3, 0=system)
  51      4     event_type         u32     typed event (see §1.3)
  55      1     urgency            u8      0=CRITICAL 1=ALERT 2=NORMAL 3=LOW
  56      4     payload_len        u32     bytes after header+AGG
  60      64    ed25519_sig        [u8;64] over bytes[0..60]+payload
  124     9     reserved           [u8;9]  must be zero

§1.2 Flags Byte

  Bit 7: compressed  (1 = zstd payload)
  Bit 6: encrypted   (1 = ChaCha20-Poly1305 payload)
  Bit 5: broadcast   (1 = to_id is ignored)
  Bit 4: ack_req     (1 = sender expects ACK)
  Bit 3: flow_chunk  (1 = AGG extension present)
  Bit 2-0: reserved

§1.3 Event Types (u32)

  Category     Value range  Examples
  ───────────  ───────────  ─────────────────────────────
  System       0x0000_xxxx  0x0001=Hello 0x0002=Heartbeat
  OODA         0x0001_xxxx  0x0001_0001=B1Observe
  KG           0x0002_xxxx  0x0002_0001=NodeUpsert
  Mood         0x0003_xxxx  0x0003_0001=MoodUpdate
  Resource     0x0004_xxxx  0x0004_0001=ResourceRequest
  Training     0x0005_xxxx  0x0005_0001=DeltaLoRA
  Audit        0x0006_xxxx  0x0006_0001=PhaseCommit
  LLM          0x0007_xxxx  0x0007_0001=InferenceRequest

§1.4 AGG Extension (12 bytes, present when flags.flow_chunk=1)

  Offset  Size  Field              Type    Description
  ──────  ────  ─────────────────  ──────  ─────────────────────────
  0       2     governance_risk    u16     0-65535 mapped [0.0, 1.0]
  2       1     sender_mood        u8      see Mood enum
  3       2     flow_chunk_id      u16     chunk sequence in FLOW
  5       1     flow_total_chunks  u8      total chunks in this FLOW
  6       6     reserved           [u8;6]


═══════════════════════════════════════════════════════════════════
§2. MOOD CASCADE SPECIFICATION (IP #27)
═══════════════════════════════════════════════════════════════════

§2.1 Mood Enum (u8)

  0 = CALM      CPU < 40%, BOA trend stable, all systems green
  1 = FOCUSED   CPU 40-70%, processing load, healthy
  2 = BUSY      CPU 70-85%, high load, degraded new requests
  3 = STRESSED  CPU > 85%, memory pressure, refuse donations
  4 = ALERT     Critical threshold crossed, peers notified
  5 = CRITICAL  Emergency, broadcast to all, escalate to Founder

§2.2 Mood Computation Algorithm

  Every 5 seconds (D3 Trigger schedule):

  system_score = weighted_average([
    cpu_score     = clamp(cpu_pct / 100.0, 0.0, 1.0) * 0.3,
    ram_score     = clamp(ram_used / ram_total, 0.0, 1.0) * 0.3,
    boa_trend     = boa_moving_avg(last_10_cycles) * 0.2,
    error_rate    = recent_errors / total_requests * 0.2
  ])

  mood = match system_score {
    0.0..0.4  => CALM,
    0.4..0.6  => FOCUSED,
    0.6..0.8  => BUSY,
    0.8..0.9  => STRESSED,
    0.9..0.95 => ALERT,
    _         => CRITICAL,
  }

§2.3 Mood Propagation

  On every heartbeat (every 10s):
    KCP broadcast {event_type: MoodUpdate, payload: current_mood}
    All peers update their cluster_mood estimate

  Cluster mood = exponential_moving_average(
    weights=[1.0/peer_latency for peer in peers],
    values=[peer.mood for peer in peers]
  )

§2.4 Mood Effects on System Behavior

  CALM:
    Resource donation: accept and offer freely
    FLOW throttle: 1.0× (full speed)
    New specialist spawning: allowed

  FOCUSED:
    Resource donation: continue
    FLOW throttle: 1.0×
    New specialist: allowed

  BUSY:
    Resource donation: pause offering (keep accepting)
    FLOW throttle: 0.8×
    New specialist: queue

  STRESSED:
    Resource donation: refuse all (reclaim offered)
    FLOW throttle: 0.4×
    New specialist: reject
    KCP: emit ResourceRelease for all active donations

  ALERT:
    Resource donation: immediate reclaim (120s notice)
    FLOW throttle: 0.1×
    LLM inference: emergency mode (N_max=1, no loops)
    Founder notification via all channels

  CRITICAL:
    Resource donation: immediate reclaim (10s notice)
    FLOW throttle: 0.0× (pause all non-critical)
    Governance: Layer 1 review triggered
    KCP: broadcast emergency to all cluster peers


═══════════════════════════════════════════════════════════════════
§3. FLOW PROTOCOL (IP #18)
═══════════════════════════════════════════════════════════════════

§3.1 Governance Risk Computation

  risk_score = model_evaluate(chunk_content, context)

  Thresholds and actions:
    risk < 0.20:    CALM     → transmit at full rate
    0.20 ≤ r < 0.50: FOCUSED  → transmit, append to audit log
    0.50 ≤ r < 0.70: CAUTIOUS → throttle 0.4-0.7×, audit all
    0.70 ≤ r < 0.90: ALERT    → hold in buffer, throttle=0
    r ≥ 0.90:        CRITICAL → Layer 1 review required

  Cognitive forgiveness (A3 Evolution):
    If pattern P observed N times with final_risk < 0.20:
      learned_safety_score[P] = 1.0 - (N * 0.01)  (decays risk)
      After 50 safe observations: risk capped at 0.15

§3.2 Chunking Protocol

  Max chunk size: 64KB (to fit in single KCP message)
  Chunk sequence: flow_chunk_id (0..flow_total_chunks)
  Reassembly timeout: 30s (drop incomplete)

  Sender algorithm:
    chunks = split(payload, 64KB)
    for i, chunk in enumerate(chunks):
      risk = evaluate_risk(chunk, context)
      send KCP {
        flags.flow_chunk=1,
        AGG.flow_chunk_id=i,
        AGG.flow_total_chunks=len(chunks),
        AGG.governance_risk=uint16(risk * 65535),
        payload=chunk
      }
      await receiver_mood_update()
      adjust_rate_based_on_mood()


═══════════════════════════════════════════════════════════════════
§4. RESOURCE FEDERATION (IP #22)
═══════════════════════════════════════════════════════════════════

§4.1 Message Payloads

```rust
#[derive(Serialize, Deserialize)]
pub struct ResourceRequest {
    pub request_id: Uuid,
    pub cpu_pct: f32,          // 0.0-1.0
    pub ram_gb: f32,
    pub gpu_gb: Option<f32>,
    pub duration_minutes: u32,
    pub purpose: ResourcePurpose,
    pub preemptible: bool,
    pub min_notice_seconds: u32,
}

#[derive(Serialize, Deserialize)]
pub enum ResourcePurpose {
    Training { model_id: String, dataset_version: String },
    Inference { specialist_id: String },
    Embedding { collection: String },
    Checkpoint { model_id: String },
}

#[derive(Serialize, Deserialize)]
pub struct ResourceOffer {
    pub request_id: Uuid,      // matches request
    pub offer_id: Uuid,        // unique offer ID
    pub cpu_pct_available: f32,
    pub ram_gb_available: f32,
    pub preemptible: bool,
    pub preempt_notice_seconds: u32,
    pub endpoint: SocketAddr,  // where to send work
}

#[derive(Serialize, Deserialize)]
pub struct ResourceRelease {
    pub offer_id: Uuid,
    pub reason: ReleaseReason,
    pub checkpoint_path: Option<String>,
}

#[derive(Serialize, Deserialize)]
pub enum ReleaseReason {
    Completed,
    Preempted { resume_from: String },
    Failed { error: String },
    Mood(MoodLevel),  // STRESSED/CRITICAL triggered release
}
```

§4.2 Negotiation State Machine

  States: IDLE → REQUESTING → NEGOTIATING → ACTIVE → RELEASED

  IDLE:
    Monitors: local_idle_cpu, local_mood
    If local_idle > 30% AND mood ≤ FOCUSED:
      broadcast ResourceOffer (preemptible)

  REQUESTING (initiated by A3 when retrain triggered):
    Send ResourceRequest to all peers
    Await ResourceOffer responses (timeout: 30s)
    Select: lowest_latency_peer with sufficient resources

  NEGOTIATING:
    Send ResourceAccept to selected peer
    Peer confirms: ResourceConfirm (or ResourceReject)

  ACTIVE:
    Heartbeat every 60s: {offer_id, progress_pct, mood}
    If donor mood → STRESSED: prepare checkpoint
    If donor sends Preempt notice: checkpoint in notice_seconds

  RELEASED:
    If Completed: log training success, distribute delta LoRA
    If Preempted: save checkpoint, re-request later
    If Failed: log error, retry with different peer


═══════════════════════════════════════════════════════════════════
§5. PHASE COMMIT WIRE FORMAT (IP #17)
═══════════════════════════════════════════════════════════════════

§5.1 Commit Structure

```rust
#[derive(Serialize, Deserialize)]
pub struct PhaseCommit {
    // Identification
    pub id: Uuid,              // commit UUID
    pub sequence: u64,         // monotonic per-node
    pub prev_hash: [u8; 32],   // SHA256 of previous commit

    // OODA context
    pub source_task: OodaTask, // B1..A3 (which task emitted)
    pub situation_key: String, // hashed situation identifier
    pub node_id: Uuid,         // which Kimera node

    // Classification
    pub class: CommitClass,
    pub boa_score: f32,        // 0.0-1.0

    // Content
    pub payload_hash: [u8; 32],// SHA256 of decision payload
    pub n_loops: u32,          // how many RDT loops
    pub adapter_id: String,    // which LoRA adapter

    // Timestamp + Auth
    pub timestamp_ns: u64,     // Unix nanoseconds
    pub ed25519_sig: [u8; 64], // signs all above fields
}

pub enum CommitClass {
    Novel,          // new pattern, include in training
    Normal,         // known pattern, reinforce
    RepeatVariant,  // same input, slightly different output (discard)
    RepeatExact,    // cache hit, skip LLM
    Noise,          // low BOA, unclear (exclude from training)
    AdapterUpdate,  // LoRA delta received and applied
}
```

§5.2 Hash Chain Verification

  For commit_N to be valid:
    hash_N = SHA256(
      commit_{N-1}.hash ||
      commit_N.payload_hash ||
      commit_N.timestamp_ns.to_be_bytes()
    )
    ed25519_verify(hash_N, commit_N.ed25519_sig, node_pubkey) == true
    commit_N.sequence == commit_{N-1}.sequence + 1

  Full chain verification:
    Start from genesis (sequence=0, prev_hash=[0u8;32])
    Verify each commit in sequence order
    Any break → log SECURITY_VIOLATION, alert Founder

§5.3 Redis 3-Cluster Topology

  Cluster 1 (Blue — Intelligence):
    Keys: kma:commits:blue:{sequence}
    Contains: B1/B2/B3 commits
    Retention: 7 days (hot), 30 days (archive)

  Cluster 2 (Green — Execution):
    Keys: kma:commits:green:{sequence}
    Contains: G1/G2/G3 commits
    Retention: 3 days (hot), 14 days (archive)

  Cluster 3 (Meta — Evaluation+Learning):
    Keys: kma:commits:meta:{sequence}
    Contains: D1-A3 commits + BOA scores
    Retention: 90 days (training data source)

  Waste ratio monitoring:
    waste_ratio = (RepeatExact + Noise) / total_commits
    If waste_ratio > 0.4: trigger A3 retrain
    Published: kma:metrics:waste_ratio:{specialist}
