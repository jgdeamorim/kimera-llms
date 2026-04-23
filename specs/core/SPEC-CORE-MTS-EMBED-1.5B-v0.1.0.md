# SPEC-CORE-MTS-EMBED-1.5B — Kimera Mythos Embedder (Infrastructure Specialist)
# Version: 0.1.0 | Priority date: 2026-04-22
# Classification: PRIVATE · PLACEHOLDER · ROADMAP-ONLY
# Supersedes: (new · infrastructure variant of MTS family)
# Depends: MTS-TEMPLATE-v0.1.0, SPEC-CORE-MTS-3B-v0.1.0, SPEC-META-LLM-001


> ⚠️ **PLACEHOLDER SPEC** — não treinar. Roadmap-only. Training dispara
> após MTS-3B enterprise validar gates G1-G9. Antes disso usar baseline
> `intfloat/multilingual-e5-large` (1024d, fastembed local) via
> `infra/memory/kg_schema_v2.py`.

> ⚠️ **AMEND PENDING · SPEC-META-LLM-001 tenant integration** — mesmo que
> MTS-3B, ganhará LoRA hierarchy L0-L3 + tenant-aware embedding streams
> quando Control Plane aterrissar.

═══════════════════════════════════════════════════════════════════
§1. IDENTIDADE
═══════════════════════════════════════════════════════════════════

  Nome canônico URI:    `mts://kimera/1.5b/embed/v0.1.0?schema=v1.0.0&scope=internal`
  Família:              Kimera-MTS (Mythos Transformer Series · infrastructure tier)
  Arquitetura:          **Encoder-only** (distinct de MTS-3B/7B que são decoders)
  Base candidata:       BGE-M3 · Qwen3-Embed-1.5B · Nomic-Embed-Text-v2 · E5-large
                        (decisão pós-audit comparativa)
  Primeiro variant:     `kimera-mts-embed-1.5b-v0.1.0`
  Specialty tier:       infrastructure-specialist (não domain-specialist)

  IP claims candidatos:
    #13  Adaptive Semantic Resolution   (sparse vocab specialized para Kimera)
    #15  OODA-Fused Transformer         (embedder 8-task OODA variant)
    #17  OODA Phase Commits             (retrieval BOA score emission)
    #22  KCP Resource Federation        (share embeddings entre specialists)

  Brand discipline (ADR-020):
    - Internal code: "Kimera-MTS-EMBED", "RDT-encoder", "BOA-retrieval" permitidos
    - Customer-facing: "text embedder" sanitized via CI brand-leak gate


═══════════════════════════════════════════════════════════════════
§2. DIFERENÇA vs MTS-3B DECODER (crítico)
═══════════════════════════════════════════════════════════════════

§2.1 Arquitetura divergente

  MTS-3B enterprise (decoder):
    Prelude (2L Qwen) → RecurrentBlock (looped) → Coda (2L Qwen) → LM head
    Output: token logits (autoregressive generation)
    Training: QA pairs, causal LM loss
    Halting: ACTHalting σ(W·h_t+b) threshold

  MTS-EMBED-1.5B (encoder-only):
    Token embeddings → Transformer encoder (bidirectional) → Pooling → Dense projection
    Output: 768d or 1024d vector (single pass)
    Training: contrastive (InfoNCE) + Matryoshka multi-resolution
    Halting: N/A (single forward pass, sem recurrent loop)

§2.2 Por que NÃO reusar OpenMythos RDT

  OpenMythos RDT arquitetura recurrent-depth é ótima para reasoning
  (multi-step inference) mas **redundante para embedding** onde:
    - Single-pass é suficiente (BERT pattern)
    - Recurrence aumenta latência sem ganho semântico
    - Pooling strategies (CLS, mean, last) não interagem bem com loop

  Alternativa certa: fork modelo **encoder-only** existente e LoRA finetune
  com vocabulary privada Kimera (OODA, BOA, KCP, SLP tokens).


═══════════════════════════════════════════════════════════════════
§3. TRAINING RECIPE (decisão pós-audit)
═══════════════════════════════════════════════════════════════════

§3.1 Dataset necessário (ainda não existe)

  Contrastive pairs (anchor, positive, negatives):
    - anchor: query natural PT-BR/EN
    - positive: spec/section content relevante
    - negatives: 8-16 hard negatives (outros specs mesmo namespace)

  Volume target: 100K pairs minimum · 500K-1M ideal
  Fontes:
    - Mined from founder_conversations (query + Claude response → pair)
    - Synthetic via Claude (generate query per spec section)
    - Phase Commits (boa_score ≥ 0.80 = positive)
    - Cross-KG (kimera-llms → founder-panel hard negatives)

§3.2 Training target

  Método:    LoRA fine-tune (encoder-only base · r=32 · α=64)
  Loss:      InfoNCE contrastive + Matryoshka (multi-resolution 128/256/512/768/1024)
  Hardware:  Vast.ai RTX 3090 · ~2h · $0.50-1.00
  Base:      decisão pós-audit de 4 candidatos:
               BGE-M3             1024d · multilingual · MIT
               Qwen3-Embed-1.5B   1024d · multilingual · Apache 2.0
               Nomic-Embed-Text-v2 768d · english-primary · Apache 2.0
               intfloat/e5-large  1024d · multilingual · MIT

§3.3 Quality gates

  G1. Retrieval P@10 on holdout ≥ 0.85 em Kimera-specific queries
  G2. Kimera-token awareness: "OODA" query retrieves ≥ 8/10 OODA-relevant docs
  G3. PT-BR parity com EN (±5% MRR)
  G4. Latency ≤ 50ms CPU (AirLLM-compatible)
  G5. Dimension ≤ 1024d (Qdrant budget)
  G6. Zero brand leak em embedding output (binary model não vaza)


═══════════════════════════════════════════════════════════════════
§4. OODA 8-TASK TOPOLOGY (infrastructure specialist variant)
═══════════════════════════════════════════════════════════════════

§4.1 Por que 8, não 12 nem 16

  MTS decoders usam 12 tasks (4 grupos × 3 fases Observe/Orient/Decide) ou
  16 (upgrade + Recur). Embedder não "decide" — encoder → pooling → vector.
  Topologia adequada: **2 fases × 4 grupos = 8 tasks**:

          BLUE          GREEN         DELTA         ALPHA
          (input)       (output)      (meta)        (memory)
  ─────────────────────────────────────────────────────────────
  Encode  B1 Encode     G1 Encode     D1 Encode     A1 Encode
          text → h_i    query → h_q   spec → h_s    hist → h_a

  Score   B2 Score      G2 Score      D2 Score      A2 Score
          BOA embed_q   BOA retrieval BOA drift     BOA mem-recall
          0-1           P@10 quality  spec-staleness cross-session

§4.2 Como integra com MTS-3B decoder

  MTS-3B enterprise recebe query → antes de gerar resposta,
  delega para MTS-EMBED semantic search em seu próprio contexto via KCP:

    Query → KCP → MTS-EMBED.B1.Encode → K-NN search kma_kimera_llms
         → top-K sections → MTS-3B.B3.Decide(augmented_context)
         → response

  MTS-EMBED também emite Phase Commits quando retrieval BOA < 0.70
  → signal para A3 Evolution retrain.


═══════════════════════════════════════════════════════════════════
§5. RUST RUNTIME (post-training)
═══════════════════════════════════════════════════════════════════

§5.1 Fork Candle embeddings (#65 shipped)

  `gateway/src/ooda/embed_server.rs` (new):
    - Load GGUF Q6_K quantized kimera-mts-embed-1.5b
    - Serve HTTP `/v1/embed` single-batch
    - Serve `/v1/embed/batch` multi-query
    - Emit Phase Commits `mts.embed.retrieval.*` com BOA

§5.2 Swap determinístico (quando model validado)

  ```python
  # infra/memory/kg_schema_v2.py (line ~30)
  VECTOR_SIZE = 1024         # mantém ou ajusta
  EMBED_MODEL = "kimera-mts-embed-1.5b"   # antes: multilingual-e5-large
  EMBED_ENDPOINT = "http://127.0.0.1:9228/v1/embed"   # gateway sidecar
  ```

  Nenhum outro código muda. Parser re-embeda quando script re-roda.


═══════════════════════════════════════════════════════════════════
§6. MIGRATION PATH
═══════════════════════════════════════════════════════════════════

  Fase 0 (hoje):
    - Baseline `intfloat/multilingual-e5-large` 1024d via fastembed
    - Zero kimera-mts-embed existente
    - kg_registry marca mts://kimera/1.5b/embed/v0.1.0 com status="placeholder"

  Fase 1 (pós MTS-3B enterprise validado):
    - Audit 4 encoder candidates (1h benchmark)
    - Selecionar base
    - Gerar dataset contrastive (mine founder_conversations + synthetic) — ~2-3h
    - LoRA finetune Vast ~$0.50-1.00
    - Eval G1-G6

  Fase 2 (post-training):
    - GGUF quantize
    - Rust runtime embed_server.rs
    - Swap line em kg_schema_v2.py
    - Re-ingest todos namespaces

  Fase 3 (ecosystem integration):
    - MTS-3B enterprise consulta MTS-EMBED via KCP antes de B3.Decide
    - Phase Commits para A3 Evolution retrain


═══════════════════════════════════════════════════════════════════
§7. GATES CONSOLIDADOS (G1-G6 do §3.3 + delivery)
═══════════════════════════════════════════════════════════════════

  G1-G6: training quality (ver §3.3)
  G7. Rust sidecar launches clean + integration test passes
  G8. Re-ingest kimera-llms + founder-panel com novo embedder
  G9. Qdrant query latency not regressed vs baseline (±10ms)


═══════════════════════════════════════════════════════════════════
§8. DEPENDÊNCIAS
═══════════════════════════════════════════════════════════════════

  Kimera specs:
    MTS-TEMPLATE-v0.1.0          (este sigue template §1-§16)
    SPEC-CORE-MTS-3B-v0.1.0      (consumidor downstream)
    SPEC-META-LLM-001            (tenant integration)
    SPEC-PROTO-001               (KCP routing)
    SPEC-META-001                (kg_registry entry)

  External:
    BGE-M3 / Qwen3-Embed-1.5B / Nomic-v2 / e5-large (base decision pending)
    fastembed (baseline until trained)
    llama-cpp-python (GGUF serve)
    Candle (Rust runtime fork from #65)


═══════════════════════════════════════════════════════════════════
§9. EMPÍRICO vs ASPIRACIONAL (honest)
═══════════════════════════════════════════════════════════════════

  REAL (hoje):
    ✅ Baseline `intfloat/multilingual-e5-large` funcional (fastembed 0.8.0)
    ✅ Parser kg_schema_v2.py pronto pra ingerir via qualquer embedder
    ✅ Candle Rust embedder shipped (#65)
    ✅ Gateway :9225 com audit chain pronto pra embedder route

  ASPIRATIONAL (fantasma hoje):
    ❌ Dataset contrastive 100K+ pairs (~2-3h work)
    ❌ Selected encoder base (decision pending audit)
    ❌ LoRA checkpoint (~$0.50-1 Vast)
    ❌ GGUF export
    ❌ Rust embed_server.rs
    ❌ KCP routing MTS-3B → MTS-EMBED


═══════════════════════════════════════════════════════════════════
§10. KG REGISTRY ENTRY (placeholder hoje)
═══════════════════════════════════════════════════════════════════

  ```json
  {
    "_id": "kimera-llms:internal:mts:1.5b:embed",
    "parent": "kimera-llms:internal:mts:1.5b",
    "project_id": "kimera-llms",
    "tenant_id": "internal",
    "specialty": "mts-embed",
    "db": "kimera_memory",
    "nodes_coll": "kg_nodes",
    "edges_coll": "kg_edges",
    "version": "v0.1.0",
    "tags": {
      "urgency": "normal",
      "specialty": "embedder",
      "niche": "kimera-vocab-aware",
      "ip_class": "tenant-isolated",
      "data_residency": "br-south",
      "mts_size": "1.5b",
      "mts_status": "placeholder",
      "placeholder": true,
      "tier": "infrastructure-specialist"
    },
    "policy": {
      "access_level": "founder-l0",
      "retention_days": 365,
      "export_policy": "never"
    }
  }
  ```


═══════════════════════════════════════════════════════════════════
§11. REVISION HISTORY
═══════════════════════════════════════════════════════════════════

  v0.1.0  2026-04-22  Jeferson + Claude Opus 4.7
          PLACEHOLDER spec · roadmap-only · não treina ainda
          Substitui provisoriamente por intfloat/multilingual-e5-large baseline
          Trigger para ativação: MTS-3B enterprise passa G1-G9
