# Naive baseline — conversational memory

Minimal store → similarity retrieval → context injection, with scripted failure scenarios and a JSON eval report.

## Commands

```bash
python -m pytest -q
python -m pytest tests/scenarios/ -q
python scripts/demo_turn.py --scenario scenarios/smoke.json
python -m eval_runner --out reports/baseline_metrics.json
```

Genesis spine: `.genesis/` (PLAN milestones M1–M5 complete).
