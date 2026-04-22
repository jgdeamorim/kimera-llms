# Kimera-LLM RDT — Seleção Adaptativa Interna de Parâmetros
# Baseado em: /tmp/kimera-llm-rdt-engineering.md + DISC-042 + SPEC-033

═══════════════════════════════════════════════════════════════════
 PRINCÍPIO: COMPUTE ADAPTATIVO VIA BOA HALTING
═══════════════════════════════════════════════════════════════════

O Manager NÃO escolhe o tamanho do modelo antes de processar.
Ele COMEÇA com o mínimo e ESCALA conforme o BOA score converge.

  Request chega
       │
       ▼
  [Classifier 1.5B]  ← AirLLM, 64MB, <50ms
  Classifica: tipo + complexidade_estimada
       │
       ├── simples (score_pred > 0.85) ──→ Sub-agent 1.5B
       │                                   N=1-2 loops, 80ms
       │
       ├── médio (score_pred 0.65-0.85) ─→ Manager 3B/7B próprio
       │                                   N=2-6 loops, 80-320ms
       │
       ├── complexo (score_pred < 0.65) ─→ Escala internamente 7B→13B
       │                                   N=6-12 loops, 320-800ms
       │
       └── out-of-domain ──────────────→ KCP → specialist correto
                                          ou KCP → Master 30B


═══════════════════════════════════════════════════════════════════
 MECANISMO: BOA-DRIVEN ESCALATION
═══════════════════════════════════════════════════════════════════

Cada Kimera-LLM executa o Recurrent Block em loop.
Após cada loop, mede o BOA score predito:

  Loop t=0: h_1 = A·h_0 + B·e + Transformer(h_0, e)
    BOA_pred = score_head(h_1)
    se BOA_pred > 0.80 → HALT (converge, responde com h_1)

  Loop t=1: h_2 = A·h_1 + B·e + Transformer(h_1, e)
    BOA_pred = score_head(h_2)
    se BOA_pred > 0.80 → HALT

  Loop t=N_max:
    se BOA_pred ainda < 0.80 → ESCALA

ESCALATION TABLE por specialist:

  Governance-3B (N_max=4):
    N=1-2: BOA≥0.80 → responde com 3B (schema simples)
    N=3-4: BOA≥0.80 → responde com 3B (schema complexo)
    N=4, BOA<0.80  → delega ao sub-agent classifier-1.5b
                      para reclassificar + tenta novamente
    Ainda<0.80     → KCP → Master 30B

  Enterprise-7B (N_max=6):
    N=1-2: BOA≥0.80 → sub-agent 1.5B respondeu (classificação)
    N=3-4: BOA≥0.80 → Manager 7B respondeu (decisão padrão)
    N=5-6: BOA≥0.80 → Manager 7B com mais contexto (complexo)
    N=6, BOA<0.80  → sub-agent analyzer-3b (AirLLM deep analysis)
    Ainda<0.80     → KCP → Master 30B

  Design-7B (N_max=8):
    N=1-2: BOA≥0.80 → morph params rápidos (layout básico)
    N=3-5: BOA≥0.80 → morph params completos (design rico)
    N=6-8: BOA≥0.80 → particle_text + visual complexo
    N=8, BOA<0.80  → KCP → Master (design nunca visto)

  Voice-1B (N_max=2):
    N=1:   BOA≥0.85 → comando reconhecido (99% dos casos)
    N=2:   BOA≥0.85 → comando ambíguo (confirmação)
    N=2, BOA<0.85  → KCP → Master (não entendeu)


═══════════════════════════════════════════════════════════════════
 ARQUITETURA DE PESOS: BASE + LORA ADAPTERS
═══════════════════════════════════════════════════════════════════

Kimera-LLM NÃO escolhe entre "1.5B ou 3B ou 7B" como modelos separados.
Usa UM modelo base + adapters que mudam o comportamento:

  PRELUDE (86M params, FROZEN)
    ← base Qwen2.5, conhecimento geral
    ← igual em TODOS os Kimeras (economia de espaço)
    ← nunca fine-tunado (preserva base knowledge)

  RECURRENT BLOCK (43M params, DOMAIN FINE-TUNED via QLoRA)
    ← aqui está a especialidade do Kimera
    ← governance-lora.bin    (~50MB)  → raciocina sobre schemas
    ← enterprise-lora.bin   (~50MB)  → raciocina sobre contratos
    ← design-lora.bin       (~50MB)  → raciocina sobre 127D morph
    ← code-lora.bin         (~50MB)  → raciocina sobre Rust/TS
    ← voice-lora.bin        (~10MB)  → minimal (só 1B)

  CODA (remaining params, LIGHTLY ADAPTED)
    ← adapta saída ao KOP mode do specialist
    ← governance-coda.bin → emite text + hybrid
    ← design-coda.bin    → emite visual + particle_text

CARREGAMENTO (AirLLM layer-by-layer):
  Prelude:   sempre em memória (86M = 130MB) ← quente
  Recurrent: carrega layer por layer conforme N aumenta
             Layer 0:  load → compute → pode descarregar
             Layer 1:  load → compute → pode descarregar
             ...
             Pico:     só 1 layer por vez = 43M/6 = ~7M em VRAM!
  Coda:      carrega no final (quando h_N convergiu)

RESULTADO:
  IDLE:   86M (só Prelude) = 130MB VRAM
  PEAK:   86M + 7M (1 Recurrent layer) + Coda = ~200MB VRAM
  vs Qwen2.5-7B Q4 convencional: 4500MB VRAM constante
  Ganho: 95% menos VRAM em idle, 96% menos em peak!


═══════════════════════════════════════════════════════════════════
 HOT-SWAP DE ADAPTERS (sem reiniciar)
═══════════════════════════════════════════════════════════════════

Cada Kimera pode carregar múltiplos LoRA adapters e trocar em runtime.
Isso permite que 1 Kimera-Enterprise sirva múltiplos contextos:

  enterprise-7b Manager:
    Base loader: Prelude (86M) ← sempre carregado

    Adapter pool (carrega sob demanda, ~50MB cada):
      enterprise-contracts-lora    ← contratos B2B
      enterprise-onboarding-lora   ← onboarding novo cliente
      enterprise-crm-lora          ← gestão de relacionamento
      enterprise-lgpd-lora         ← compliance específico

  Request: "analise este contrato"
    → classifier-1.5b: "domain=contracts, complexity=medium"
    → load enterprise-contracts-lora (se não estiver em cache)
    → Recurrent Block com contracts-lora
    → N loops até BOA ≥ 0.80
    → Coda → KOP output

  Request seguinte: "onboarding Vivo"
    → classifier-1.5b: "domain=onboarding, complexity=high"
    → hot-swap para enterprise-onboarding-lora (contracts-lora fica em cache)
    → N=5 loops (complexo)
    → resposta

  Cache policy: LRU, max 3 adapters em RAM simultaneamente


═══════════════════════════════════════════════════════════════════
 TABELA DE EFICIÊNCIA POR SPECIALIST
═══════════════════════════════════════════════════════════════════

                   Idle    Peak    Custo     Latência    BOA
                   VRAM    VRAM    treino    típica      threshold
                   ──────  ──────  ────────  ─────────   ─────────
governance-3b      130MB   200MB   $0.33     80-160ms    0.80
enterprise-7b      130MB   200MB   $0.50     80-320ms    0.75
design-7b          130MB   200MB   $0.50     80-400ms    0.80
code-7b            130MB   200MB   $0.50     80-320ms    0.75
voice-1b            64MB    90MB   $0.10     50-100ms    0.85
trading-7b         130MB   200MB   $0.50     80-320ms    0.80
pages-3b           130MB   200MB   $0.33     80-160ms    0.75
master-30b        2000MB  3000MB   $5-10     200-800ms   0.85

COMPARAÇÃO COM QWEN CONVENCIONAL:
  Qwen2.5-7B Q4 convencional: 4500MB idle, 4500MB peak
  Kimera-7B RDT AirLLM:        130MB idle,  200MB peak
  Redução: 97% idle, 96% peak ← mesmo desempenho, 33× menos VRAM


═══════════════════════════════════════════════════════════════════
 AUTO-REFINAMENTO DO FINE-TUNING
═══════════════════════════════════════════════════════════════════

Cada Kimera-LLM aprende QUAL N_loops é ótimo para QUAL situação.
Isso vira training data para o próximo fine-tune:

  Sessão real:
    Situation: "novo cliente construção civil"
    Tentativa 1 (N=2): BOA = 0.65 → não convergiu
    Tentativa 2 (N=4): BOA = 0.71 → não convergiu
    Tentativa 3 (N=6): BOA = 0.88 → CONVERGIU

  Phase Commit emitido:
    {situation_key: "construcao_civil_onboarding",
     N_optimal: 6,
     final_score: 0.88,
     lora_used: "enterprise-onboarding-lora"}

  Próximo fine-tune inclui este pair:
    input:  {situation: "construção civil", complexity_pred: high}
    output: {N_suggest: 6, adapter: "onboarding"}
    weight: 0.88 (BOA score = peso do exemplo)

  Resultado: próxima vez, o classifier-1.5b JÁ SABE
    que "construção civil" → N=6, adapter=onboarding
    sem precisar tentar N=2 e N=4 primeiro.

  O sistema aprende a PREDIZER o N certo ANTES de tentar.
  Latência cai de 3 tentativas (480ms) para 1 (160ms).
