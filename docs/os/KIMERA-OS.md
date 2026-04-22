# Kimera-OS — KS-5 Custom ISO

**Target:** OVH KS-5 BYOL (Bring Your Own Linux)
**Hardware:** Intel Xeon-E3 1270 v6 · 64GB ECC · 2×450GB NVMe

## Design Principles

```
Minimal:    Alpine Linux base (~50MB)
Static:     all Rust binaries statically linked (musl)
Embedded:   no Docker/containers — everything in-process
Sovereign:  full-disk encrypted (LUKS2)
Auditable:  Ed25519 hash chain on every write
```

## Storage Stack (Embedded Rust, no containers)

```
Redis    → redb 2.6      (~2MB binary)  kv + hot cache
MongoDB  → rusqlite 0.34 (~1MB binary)  structured + KG
Qdrant   → usearch 2.x   (~500KB)       vector search
Total RAM overhead: ~50MB (vs containers: ~2GB)
```

## Observability Stack

```
OpenTelemetry (OTel):
  Traces: KCP messages, OODA cycles, LLM calls
  Metrics: BOA scores, N_loops, VRAM, tok/s
  Logs: Phase Commits, governance events

Langfuse (self-hosted, Go binary):
  LLM call tracing: prompt + completion + latency
  BOA score correlation to output quality
  LoRA adapter performance comparison
  Port: 3000 (CF Access protected)

NOT included: LangChain (Python, 500MB, redundant with OODA)
```

## Security Architecture

```
Full-disk: LUKS2 (AES-256-XTS) on both NVMe
Boot:      Secure Boot + custom signing key
Network:   iptables DROP default
           explicit: 22 (SSH), 9100 (KCP), 3000 (Langfuse CF)
KCP:       TLS 1.3 + Ed25519 peer certificates
Audit:     blockchain-style hash chain (IP #17)
           append-only, tamper-evident, distributable via KCP
```

## KS-5 Performance Profile

```
CPU: Xeon-E3 1270 v6 (AVX2, no AVX512)
  governance-3b Q4_K: ~20 tok/s (llama.cpp AVX2)
  enterprise-7b Q4_K:  ~8 tok/s
  Both simultaneous:  ~12 tok/s (time-sharing)

RAM: 64GB ECC
  governance-3b idle: 130MB
  enterprise-7b idle: 130MB
  Langfuse + OTel:    500MB
  OS + kernel:        200MB
  Available for LLM:  ~63GB → runs multiple specialists

Cost efficiency:
  $30/month = $0.042/hour = $0.0000014/token
  vs Claude API: $0.003/token (2000× cheaper)
  vs Vast.ai spot: $0.00001/token but unstable
```

## ISO Build Commands

```bash
# Build static Rust binaries
cargo build --release --target x86_64-unknown-linux-musl \
  --features "embedded-storage,kcp,airllm,otel"

# Create Alpine rootfs
alpine-make-rootfs --packages "openrc,openssh,langfuse" rootfs/

# Copy Kimera binary
cp target/x86_64-unknown-linux-musl/release/kimera rootfs/usr/bin/

# Configure services
install -m 755 etc/init.d/kimera rootfs/etc/init.d/
install -m 644 etc/kimera/config.toml rootfs/etc/kimera/

# Generate ISO
mkisofs -R -b boot/grub/grub.img \
        -o kimera-os-ks5-v0.1.0.iso rootfs/

# Upload to OVH BYOL
# Dashboard → KS-5 → Reinstall → Custom → URL ISO
```
