# Kimera-LLM Ecosystem

**Private** — Jeferson Galote de Amorim / Progesta

Cluster de Kimeras-LLMs especialistas com DNA compartilhado via Kimera Protocol.

## DNA obrigatório em TODOS os Kimeras
- KCP Protocol (comunicação, Mood, Resource Federation, FLOW)
- Governance Layer 0-3 (irrevogável)
- BOA Halting (score threshold → para loops RDT)
- Phase Commits (IP #17)

## Specialists
| Specialist | Tamanho | Capabilities |
|---|---|---|
| kimera-founder | 30B+ | ALL — cérebro central |
| kimera-governance | 3B | text, hybrid |
| kimera-enterprise | 7B | text, hybrid, visual |
| kimera-design | 7B | visual, particle_text, hybrid |
| kimera-code | 7B | text |
| kimera-voice | 1B | voice_only, hybrid |
| kimera-trading | 7B | text, visual |
| kimera-pages | 3B | visual, hybrid |

## Arquitetura
Cada specialist: Manager (RDT) + Sub-agentes (AirLLM)
Comunicação interna: tokio mpsc <1μs
Comunicação externa: KCP LAN 3.3ms
Resource sharing: CPU/MEM/TRAINING via KCP IP #22

## Specs
Ver: `/mnt/dados2/KIMERA/spec-docs/spec/SPEC-034-kimera-llm-ecosystem-worktree.md`
