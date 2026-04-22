# Claude Design Playbook — Plano Versionado
# v1.0.0 · 2026-04-22

## Visão

Cada sessão Claude Design é um par de treino:
  `brief + codebase_context → UI_gerada`

Capturar sistematicamente → dataset versionado → Kimera-LLM Enterprise 7B.

---

## Pipeline

```
Brief (DESIGN.md + prompt)
        │
        ▼
claude-design-auto.py  ←── playbook versionado (YAML)
        │
        ▼
Claude Design gera artefatos
        │
        ▼
claude-design-monitor.py  ←── polling real-time
        │
        ▼
Artefatos salvos: screenshot + HTML + chat + components
        │
        ▼
schema-capture.py  ←── normaliza → registro versionado JSON
        │
        ▼
/mnt/dados2/KIMERA/datasets/claude-design/
  v1.0.0/  v1.1.0/  v2.0.0/ ...
        │
        ▼  (a cada 50 pares)
Vast.ai training job → Kimera-LLM Enterprise 7B fine-tune
```

---

## Schema de Captura (v1)

```json
{
  "schema_version": "1.0.0",
  "session_id": "uuid",
  "timestamp": "ISO8601",
  "playbook_version": "1.0.0",
  "brief": {
    "text": "...",
    "tokens": 860,
    "components_requested": ["NarrativeCard","CopilotRail","AlertLane","PatchCard"]
  },
  "codebase": {
    "files": ["DESIGN.md","NarrativeCard.tsx","CopilotRail.tsx","tokens.css"],
    "total_bytes": 18420
  },
  "output": {
    "files_generated": ["Founder Panel.html"],
    "html_bytes": 0,
    "screenshot_path": "design_20260422_011800.png",
    "chat_turns": 4,
    "claude_summary": "Built the Founder Panel cockpit..."
  },
  "quality": {
    "score": null,
    "ip_safe": true,
    "portuguese_narrative": true,
    "urgency_system_correct": true,
    "dark_mode": true,
    "components_present": []
  },
  "training_eligible": false
}
```

---

## Playbook Versions

| Version | Brief Focus | Components | Status |
|---------|-------------|------------|--------|
| v1.0.0  | Founder Panel full (4 components) | NarrativeCard+CopilotRail+AlertLane+PatchCard | ✅ done |
| v1.1.0  | Refine dark mode + urgency pulse | NarrativeCard crítico pulse animation | planned |
| v1.2.0  | Client Panel variant | Same components, brand neutral | planned |
| v2.0.0  | Agent Lane + full shell | NavRail+HomeDashboard+4 Lanes | planned |
| v2.1.0  | Light mode parity | All components | planned |
| v3.0.0  | Investor demo pack | Hero+Feature+Dashboard screenshot | planned |

---

## Dataset Path

```
/mnt/dados2/KIMERA/datasets/claude-design/
├── README.md
├── schema-v1.json          # schema canônico
├── v1.0.0/
│   ├── session-001/
│   │   ├── brief.txt
│   │   ├── design.md       # codebase context
│   │   ├── output.html
│   │   ├── screenshot.png
│   │   ├── chat.json
│   │   └── record.json     # schema acima preenchido
│   └── session-002/
├── v1.1.0/
└── training-pairs/         # formato final para fine-tune
    ├── pairs-v1.jsonl       # {"prompt": ..., "completion": ...}
    └── pairs-v2.jsonl
```

---

## Comandos

```bash
# Rodar playbook completo (sem humano)
python3 claude-design-auto.py \
  --tab-url "claude.ai/design/p/..." \
  --codebase /tmp/progesta-panel-ui \
  --brief briefs/v1.0.0.txt \
  --output /mnt/dados2/KIMERA/datasets/claude-design/v1.0.0/session-001

# Só monitorar sessão ativa
python3 claude-design-monitor.py \
  --tab-url "4bf08679" \
  --output /mnt/dados2/KIMERA/datasets/claude-design/v1.0.0/session-001

# Capturar + validar schema
python3 schema-capture.py \
  --session /mnt/dados2/KIMERA/datasets/claude-design/v1.0.0/session-001 \
  --playbook-version 1.0.0

# Gerar training pairs
python3 build-training-pairs.py \
  --dataset /mnt/dados2/KIMERA/datasets/claude-design \
  --min-score 7.0 \
  --output training-pairs/pairs-v1.jsonl
```

---

## Training Gate

- Mínimo **50 pares** qualificados (score ≥ 7.0) antes de disparar treino
- Cada par = `{ "prompt": brief+context, "completion": html_output }`
- Target: Kimera-LLM Enterprise 7B (design system specialist)
- Plataforma: Vast.ai RTX 4090 via `/train slash`
