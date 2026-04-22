# Kimera Audit Chain — Blockchain-Style Security

**IP:** #17 (Phase Commits) + SPEC-014

## Structure

```
Genesis commit:
  hash_0 = SHA256("KIMERA" || node_id || timestamp || ed25519_pub)

Each Phase Commit:
  hash_N = SHA256(hash_{N-1} || payload || timestamp || ed25519_sig)

Properties:
  Immutable:    cannot modify past without invalidating all subsequent
  Verifiable:   any node can verify entire chain independently
  Distributed:  KCP broadcasts to all peers (no central authority)
  Sovereign:    Founder Ed25519 key signs genesis (Level 0)
```

## Phase Commit Classification

```
Novel:         new situation never seen (→ include in training)
Normal:        known situation, expected response (→ reinforce)
RepeatVariant: same input, slightly different output (→ discard)
RepeatExact:   cache hit (→ skip LLM, Tier1)
Noise:         low BOA, unclear output (→ exclude from training)
```

## KS-5 Implementation

```rust
pub struct PhaseCommit {
    pub id: Uuid,
    pub prev_hash: [u8; 32],
    pub situation_key: String,
    pub source_task: OodaTask,       // B1..A3
    pub class: CommitClass,
    pub boa_score: f32,
    pub payload_hash: [u8; 32],
    pub timestamp: i64,
    pub ed25519_sig: [u8; 64],
}

impl PhaseCommit {
    pub fn hash(&self) -> [u8; 32] {
        sha256(self.prev_hash || self.payload_hash || self.timestamp)
    }

    pub fn verify(&self, pub_key: &Ed25519PublicKey) -> bool {
        pub_key.verify(&self.hash(), &self.ed25519_sig)
    }
}
```

## Governance Layers

```
Layer 0 (IRREVOCÁVEL — silicon future):
  Anti-harm rules, burned in hardware
  Violation → immediate SHUTDOWN

Layer 1 (Constitutional):
  Founder Ed25519 signature required
  Can only ADD restrictions, never remove

Layer 2 (Policies):
  Admin-configurable within Layer 1 bounds

Layer 3 (Preferences):
  User/device within Layer 2 bounds
```
