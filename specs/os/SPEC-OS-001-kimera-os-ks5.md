# SPEC-OS-001 — Kimera-OS KS-5 [DEFERRED — Fase 4+]
# Version: 1.0.0 | Hardware: OVH KS-5 BYOL
# Status: DEFERRED. Ubuntu on vs1/vs2 first. KS-5 after specialists stable.
═══════════════════════════════════════════════════════════════════
§1. HARDWARE SPECIFICATION
═══════════════════════════════════════════════════════════════════

  CPU:     Intel Xeon-E3 1270 v6
           4 cores / 8 threads / 3.8GHz base / 4.2GHz turbo
           AVX2: YES · AVX512: NO
           TDP: 72W · ECC: YES

  llama.cpp throughput (AVX2, Q4_K_M):
    3B model: ~22 tok/s
    7B model:  ~9 tok/s
    Batch 4:  ~18 tok/s (7B, batched)

  RAM:     64 GB DDR4 2400 MHz ECC
  Storage: 2× 450 GB NVMe in Soft RAID-1
           Effective: 450 GB redundant
  Net:     500 Mbit/s unmetered


═══════════════════════════════════════════════════════════════════
§2. BASE OS SELECTION
═══════════════════════════════════════════════════════════════════

  Selected: Alpine Linux 3.21 (musl libc)
  Rationale:
    Binary size: ~50MB (vs Ubuntu 2GB)
    Attack surface: minimal packages
    musl libc: better static linking for Rust
    openrc: no systemd overhead (~100MB RAM saved)
    Kernel: 6.6 LTS (5-year support)

  Rejected: Ubuntu (too large), NixOS (complex BYOL),
            Debian (systemd overhead)


═══════════════════════════════════════════════════════════════════
§3. STORAGE STACK (Embedded Rust, no containers)
═══════════════════════════════════════════════════════════════════

§3.1 Component Mapping

  External     → Kimera Embedded      Library           RAM overhead
  ──────────   ─────────────────────  ────────────────  ────────────
  Redis        → redb 2.6             Rust, no deps     ~15MB
  MongoDB      → rusqlite 0.34        Rust + libsqlite  ~8MB
  Qdrant       → usearch 2.x          Rust + SIMD       ~12MB
  Total:                                                ~35MB
  vs containers:                                        ~2GB

§3.2 Data Paths

  /var/lib/kimera/
    hot.redb          → kv store (BOA scores, pattern cache, state)
    docs.sqlite       → structured (sessions, KG, decisions)
    vectors.usearch   → embeddings (semantic search)
    audit.chain       → append-only Ed25519 chain
    models/           → GGUF files (governance-3b, enterprise-7b)
    adapters/         → LoRA .safetensors (hot-swap pool)
    logs/             → structured JSON logs → OTel export


═══════════════════════════════════════════════════════════════════
§4. SECURITY ARCHITECTURE
═══════════════════════════════════════════════════════════════════

§4.1 Full-Disk Encryption

  LUKS2 on /dev/nvme0n1p2 (root partition):
    cipher: aes-xts-plain64
    key: 512-bit
    hash: sha512
    iter-time: 5000ms (brute-force resistant)

  Key derivation: Argon2id
    memory: 512MB
    iterations: 4
    parallelism: 4

  Unlock: SSH remote unlock (dropbear in initrd)
    Operator types passphrase over SSH on boot
    Alternative: TPM2 sealed key (Phase 2)

§4.2 Network Security

  iptables rules (applied at boot, persisted):
    -P INPUT DROP
    -P FORWARD DROP
    -P OUTPUT ACCEPT
    -A INPUT -i lo -j ACCEPT
    -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
    -A INPUT -p tcp --dport 22 -j ACCEPT    # SSH
    -A INPUT -p tcp --dport 9100 -j ACCEPT  # KCP
    -A INPUT -p tcp --dport 3000 -j ACCEPT  # Langfuse (CF tunnel only)

  fail2ban:
    sshd jail: 5 failures / 600s → ban 3600s
    kcp-auth jail: 10 failures / 60s → ban 7200s

§4.3 Ed25519 Key Management

  /etc/kimera/keys/
    node.key          → node identity (Ed25519 private, mode 400)
    node.pub          → node identity (public)
    governance.pub    → Founder governance key (verify Layer 0-1)
    peers/            → trusted peer public keys

  Key rotation: manual by Founder, triggers new Phase Commit


═══════════════════════════════════════════════════════════════════
§5. OBSERVABILITY STACK
═══════════════════════════════════════════════════════════════════

§5.1 OpenTelemetry (OTel)

  Collector: otelcol-contrib (single binary, ~50MB)
  Exporters: OTLP → Langfuse (port 4317 locally)

  Instrumentation:
    Traces:
      - KCP message handling (span per message)
      - RDT forward pass (span per request, N_loops as attribute)
      - LoRA adapter load/swap
      - BOA score computation

    Metrics (Prometheus format, scraped by Langfuse):
      kimera_boa_score{specialist, situation_key} gauge
      kimera_n_loops{specialist} histogram
      kimera_inference_duration_ms{specialist} histogram
      kimera_vram_mb{specialist} gauge
      kimera_kcp_messages_total{direction, event_type} counter
      kimera_mood{node_id} gauge (0-5)
      kimera_phase_commits_total{class} counter

    Logs:
      Structured JSON, sent to OTel via OTLP logs
      Level: ERROR always, WARN in prod, DEBUG on request

§5.2 Langfuse (self-hosted)

  Binary: langfuse-server (Go, single binary)
  Port: 3000 (behind CF Access Founder-only)
  Storage: SQLite on /var/lib/langfuse/

  What it tracks:
    LLM call tracing: prompt tokens, completion tokens, latency
    BOA score trend per specialist over time
    LoRA adapter comparison (which adapter → better BOA)
    Speculative decoding acceptance rate per situation class
    Cost estimation: tokens × $0.0000014 (KS-5 local)

  NOT used: LangChain (500MB Python, redundant with OODA Rust)


═══════════════════════════════════════════════════════════════════
§6. KIMERA-OS INIT SEQUENCE
═══════════════════════════════════════════════════════════════════

  Boot order (openrc):
    1. kernel + initrd
    2. LUKS2 decrypt (SSH dropbear)
    3. mount filesystems
    4. network (static IP, iptables)
    5. sshd
    6. kimera-redb (embedded KV)
    7. kimera-sqlite (structured store)
    8. kimera-usearch (vector store)
    9. kimera-audit (hash chain verifier)
    10. kimera-kcp (protocol daemon)
    11. kimera-llm (inference engine)
    12. otelcol (observability)
    13. langfuse (LLM tracing)

  Failure policy: if kimera-llm fails, restart 3×, then alert

§6.1 Runtime Dependencies DAG

  kimera-llm depends on:
    kimera-redb (pattern cache)
    kimera-sqlite (decision log)
    kimera-usearch (semantic context)
    kimera-kcp (peer communication)

  kimera-kcp depends on:
    kimera-audit (sign Phase Commits)
    kimera-redb (state)


═══════════════════════════════════════════════════════════════════
§7. ISO BUILD SPECIFICATION
═══════════════════════════════════════════════════════════════════

§7.1 Build Environment

  Host: Docker container (reproducible builds)
  Base: alpine:3.21
  Rust: stable (musl target)
  Output: kimera-os-ks5-v{version}.iso (~500MB)

§7.2 Build Steps

```makefile
ISO_VERSION ?= 0.1.0

build-iso:
  # 1. Build Rust static binaries
  cargo build --release \
    --target x86_64-unknown-linux-musl \
    --features "embedded-storage,kcp,airllm,otel,langfuse"

  # 2. Create Alpine rootfs
  docker run --rm -v $(PWD)/rootfs:/rootfs \
    alpine:3.21 /bin/sh -c " \
    apk add --root /rootfs --initdb \
      alpine-base openrc openssh dropbear \
      iptables fail2ban cryptsetup"

  # 3. Copy Kimera binaries
  cp target/x86_64-unknown-linux-musl/release/kimera \
     rootfs/usr/bin/kimera

  # 4. Install configs
  cp -r etc/kimera rootfs/etc/
  cp -r etc/init.d/kimera* rootfs/etc/init.d/
  chmod 755 rootfs/etc/init.d/kimera*

  # 5. Download Langfuse binary
  curl -L https://github.com/langfuse/langfuse/releases/latest/\
    download/langfuse-linux-amd64 -o rootfs/usr/bin/langfuse
  chmod 755 rootfs/usr/bin/langfuse

  # 6. Generate ISO (GRUB2 bootable)
  grub-mkrescue -o kimera-os-ks5-v$(ISO_VERSION).iso rootfs/

  # 7. Sign ISO
  sha256sum kimera-os-ks5-v$(ISO_VERSION).iso > \
    kimera-os-ks5-v$(ISO_VERSION).iso.sha256
  gpg --detach-sign kimera-os-ks5-v$(ISO_VERSION).iso

  # 8. Tag git
  git tag -s v$(ISO_VERSION)-os \
    -m "Kimera-OS KS-5 v$(ISO_VERSION)"
```

§7.3 OVH KS-5 Deployment

  1. Upload ISO to S3-compatible storage (CF R2)
     URL: https://iso.internal.progesta.com.br/kimera-os-ks5-v0.1.0.iso

  2. OVH Panel → KS-5 → Reinstall → Custom image → URL above

  3. Post-install verification:
     ssh admin@ks5-node-01.progesta.com.br
     kimera verify-chain
     kimera status
     langfuse health

§7.4 Resource Allocation on KS-5

  Process          RAM     CPU cores   Priority
  ────────────     ─────   ─────────   ────────
  kimera-llm       48 GB   6 threads   high
  kimera-kcp        512MB  1 thread    high
  kimera-stores     2 GB   1 thread    medium
  otelcol           256MB  0.5 thread  low
  langfuse          512MB  0.5 thread  low
  OS + sshd         512MB  0.5 thread  normal
  Available buffer:  12 GB             -
