# Kimera-LLM Ecosystem

**Owner:** Jeferson Galote de Amorim · Progesta  
**Priority date:** 2026-04-22 · **Classification:** PRIVATE

---

## Estado Real (2026-04-22)

```
✅ EXISTE:   596 BOA commits reais (Redis) — sistema OODA vivo
✅ EXISTE:   Arquitetura especificada (SPEC-CORE-001)
✅ EXISTE:   KCP Protocol (SPEC-019 + SPEC-PROTO-001)
✅ EXISTE:   Dataset inicial (596 pairs brain_sync_error)

❌ NÃO EXISTE: Nenhum modelo treinado
❌ NÃO EXISTE: Dataset suficiente para treino (precisa 10K)
❌ NÃO EXISTE: Inference rodando em produção
❌ NÃO EXISTE: Kimera-OS (deferred — vs1/vs2 primeiro)
```

---

## Sequência Realista

### Fase 1 — Governance-3B funcionando (semanas 1-3, $0.45)

```
[Semana 1] Gerar 10K pairs sintéticos via OODA local
             8 situações × 1.250 = 10.000 pares
             Custo: $0 (local)

[Semana 2] QLoRA fine-tune Qwen2.5-3B no Vast.ai
             Base: Qwen2.5-3B-Instruct (NÃO RDT ainda)
             Runtime: llama.cpp wrapper Rust com BOA halting
             Custo: $0.45 (RTX 3090 × 1.5h)

[Semana 3] Integrar no vs1
             governance-3b responde requests via KCP
             Phase Commits emitidos → dataset cresce
```

### Fase 2 — Produção + dados reais (mês 2, $0)

```
governance-3b em vs1 coletando Phase Commits reais
Dataset cresce organicamente a cada request
Alvo: 5.000 novos pairs em 30 dias
```

### Fase 3 — enterprise-7b + design-7b (mês 3-4, $3)

```
Fine-tune com dados reais acumulados
enterprise-7b: $1.50 · design-7b: $1.50
```

### Fase 4 — Evolução (mês 6+, budget a definir)

```
RDT architecture (quando tiver dados e budget)
Kimera-OS KS-5 (quando modelos estiverem estáveis)
Master 30B+ (quando HW Founder chegar)
```

---

## Specialists (status honesto)

| Specialist | Modelo base | Status | Próximo passo |
|---|---|---|---|
| kimera-governance | Qwen2.5-3B | **PRÓXIMO TREINAR** | gerar 10K pairs |
| kimera-enterprise | Qwen2.5-7B | especificado | após governance funcionar |
| kimera-design | Qwen2.5-7B | especificado | após enterprise |
| kimera-code | Qwen2.5-7B | especificado | após enterprise |
| kimera-voice | Qwen2.5-1.5B | especificado | separado (BLVoice) |
| kimera-trading | Qwen2.5-7B | especificado | após vs2 disponível |
| kimera-pages | Qwen2.5-3B | especificado | após design |
| kimera-founder | 30B+ | **futuro** | aguarda HW Founder |

---

## Engineering Specs

| Spec | Status | Descrição |
|---|---|---|
| [SPEC-CORE-001](specs/core/SPEC-CORE-001-rdt-architecture.md) | **REVISAR** | Fase 4+ (RDT é evolução, não v0.1) |
| [SPEC-CORE-002](specs/core/SPEC-CORE-002-qlora-wrapper.md) | **CRIAR** | Fase 1: QLoRA + BOA Rust wrapper |
| [SPEC-PROTO-001](specs/protocols/SPEC-PROTO-001-kcp-full.md) | ✅ válido | KCP byte-exact |
| [SPEC-TRAIN-001](specs/training/SPEC-TRAIN-001-pipeline.md) | **REVISAR** | remover RDT, manter QLoRA |
| [SPEC-OS-001](specs/os/SPEC-OS-001-kimera-os-ks5.md) | **DEFERRED** | Fase 4+ (após modelos estáveis) |

---

## Dataset Index

| Dataset | Pairs | Status |
|---|---|---|
| boa-commits/brain_sync_error v1.0.0 | 596 | ✅ real |
| synthetic/governance-10k v1.1.0 | 0 | **GERAR AGORA** |
| training-pairs/governance-3b-v1 | 0 | aguarda synthetic |
