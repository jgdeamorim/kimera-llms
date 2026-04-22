# SPEC-CORE-002 — Fase 1: QLoRA + BOA Rust Wrapper
# Version: 1.0.0 | Target: governance-3b-v0.1.0
# Status: IMPLEMENTAR AGORA


> ⚠️ **AMEND PENDING · SPEC-META-LLM-001 tenant integration** — este spec será atualizado para suportar tenancy multi-projeto (project_id + tenant_id + LoRA hierarchy L0-L3). Ver SPEC-META-LLM-001 §11.

═══════════════════════════════════════════════════════════════════
§1. DECISÃO ARQUITETURAL (realista)
═══════════════════════════════════════════════════════════════════

  Fase 1 (agora):    QLoRA em Qwen2.5-3B + BOA wrapper Rust
  Fase 4 (futuro):   RDT architecture (precisa de dados + budget)

  Razão:
    QLoRA Qwen2.5-3B → funciona hoje, $0.45, 1.5h
    RDT do zero      → precisa $50K+ compute, meses de pesquisa
    BOA halting      → implementado no wrapper, não no modelo

  O comportamento OODA-Fused (IP #15) é alcançado via:
    wrapper chama o modelo múltiplas vezes com contexto acumulado
    a cada chamada, avalia o BOA score
    para quando score > threshold
    isso simula o Recurrent Block sem modificar a arquitetura


═══════════════════════════════════════════════════════════════════
§2. FASE 1 PIPELINE
═══════════════════════════════════════════════════════════════════

§2.1 Dataset Generation (Semana 1, $0)

  Script: infra/train/generate_dataset.py
  Input:  OODA runtime simulation (8 situações)
  Output: datasets/synthetic/governance-10k-v1.1.0.jsonl

  Situações a simular:
    1. brain_sync_error      596 real + 654 synthetic  = 1250
    2. founder_input_text    1250 synthetic
    3. collection_switch     1250 synthetic
    4. metric_anomaly_cpu    1250 synthetic
    5. new_pattern_learned   1250 synthetic
    6. system_degraded       1250 synthetic
    7. startup_sequence      1250 synthetic
    8. schema_validation     1250 synthetic
    TOTAL:                  10000 pairs

  Pair format (simplificado para Fase 1):
  {
    "messages": [
      {"role": "system", "content": "Você é kimera-governance..."},
      {"role": "user", "content": "{situation_description}"},
      {"role": "assistant", "content": "{expected_response}"}
    ],
    "boa_score": 0.91,
    "weight": 0.91
  }

§2.2 Fine-tune (Semana 2, $0.45)

  Base model: Qwen/Qwen2.5-3B-Instruct (HuggingFace)
  Method: QLoRA (não modifica pesos base, só adapters)

  Configuração mínima funcional:
    lora_r: 16       (não 64 — suficiente para fase 1)
    lora_alpha: 32
    epochs: 2
    lr: 2e-4
    batch_size: 4
    max_seq: 1024    (não 2048 — suficiente para fase 1)

  Hardware: Vast.ai RTX 3090 24GB
    Tempo estimado: 1-1.5h
    Custo: $0.30-0.45

§2.3 Export (Semana 2, $0)

  Merge LoRA → GGUF Q4_K_M (simples, não Q-mixed ainda)
    Q4_K_M é padrão, funcional, ~2GB
    Q-mixed vem na v0.2.0 quando tiver validação

  Arquivo: governance-3b-v0.1.0.gguf
  SHA256 + GPG sign obrigatórios


═══════════════════════════════════════════════════════════════════
§3. BOA HALTING RUST WRAPPER
═══════════════════════════════════════════════════════════════════

§3.1 Arquitetura do Wrapper

  O BOA halting NÃO está no modelo.
  Está no OODA runtime que chama o modelo.

```
Request chega ao B3 (Decide)
         │
         ▼
  ┌──────────────────────────────┐
  │   BOA Halting Loop (Rust)    │
  │                              │
  │   loop {                     │
  │     output = llm.generate()  │ ← llama.cpp FFI
  │     score = boa.score()      │ ← heuristic em Fase 1
  │     if score > 0.80 { break }│
  │     if n >= n_max { break }  │
  │     context.append(output)   │ ← acumula contexto
  │     n += 1                   │
  │   }                          │
  └──────────────────────────────┘
         │
         ▼
  Phase Commit → Redis
```

§3.2 BOA Score (heurístico em Fase 1)

  Fase 1 usa heurísticas simples (sem modelo separado):
    score = weighted_average([
      length_ok:       len(output) in [20, 500] → 0.3,
      no_hallucination: not contains_unknown_terms → 0.3,
      situation_covered: situation_key in output → 0.2,
      confidence:       perplexity < threshold → 0.2
    ])

  Fase 2: modelo separado 1.5B para BOA scoring
  Fase 3: BOA integrado no treinamento (loss function)

§3.3 Rust Interface

```rust
pub struct GovernanceLlm {
    model: LlamaModel,           // llama.cpp FFI
    halting: HaltingConfig,      // threshold, n_max
    boa: BioScorer,              // fase 1: heurístico
    commit_tx: mpsc::Sender<PhaseCommit>,
}

impl GovernanceLlm {
    pub async fn decide(&self, obs: &Observation) -> Result<Decision> {
        let mut context = self.build_context(obs);
        let mut n = 0u32;

        loop {
            let output = self.model.generate(&context, 256)?;
            let score = self.boa.score(&output, obs)?;

            self.emit_phase_commit(obs, &output, score, n)?;

            if score > self.halting.threshold || n >= self.halting.n_max {
                return Ok(Decision::from(output, score));
            }

            context.append(&output);
            n += 1;
        }
    }
}
```


═══════════════════════════════════════════════════════════════════
§4. INTEGRAÇÃO NO VS1 (Semana 3)
═══════════════════════════════════════════════════════════════════

§4.1 Deployment (sem Kimera-OS ainda)

  OS: Ubuntu 22.04 LTS (o que já existe no vs1)
  Runtime: llama.cpp compiled from source (AVX2)
  Wrapper: cargo build --release kimera-llm-governance

  Estrutura no vs1:
    /opt/kimera-llm/
      governance-3b-v0.1.0.gguf
      kimera-governance (binary)
      config.toml

§4.2 Startup

  systemd service: kimera-governance.service
    ExecStart=/opt/kimera-llm/kimera-governance serve
    Restart=always
    MemoryLimit=4G
    CPUQuota=200%

§4.3 KCP Integration

  kimera-governance escuta na porta 9101
  Aceita: KcpMessage {event_type: InferenceRequest}
  Responde: KcpMessage {event_type: InferenceResponse}
  Emite: Phase Commits → Redis kma:commits:meta:*


═══════════════════════════════════════════════════════════════════
§5. EVOLUÇÃO FUTURA (NÃO FASE 1)
═══════════════════════════════════════════════════════════════════

  v0.2.0: Q-mixed quantization (SPEC-CORE-001 §6)
  v0.3.0: BOA scoring model (1.5B separado)
  v0.4.0: LoRA hot-swap múltiplos adapters
  v0.5.0: Speculative decoding (1.5B draft → 3B verify)
  v1.0.0: RDT architecture (quando tiver 50K+ pairs e budget)
  future:  Kimera-OS KS-5 (após todos specialists estáveis)

  Cada versão só avança quando a anterior está:
    - em produção no vs1/vs2
    - coletando Phase Commits reais
    - BOA score médio ≥ 0.80
