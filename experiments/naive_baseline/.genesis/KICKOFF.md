# KICKOFF — paste this to start or resume naive_baseline (Conversational Memory naive baseline)

**Repo:** `C:\Users\omkar\Documents\ANTERN\ANTERN-Deliverables\Week-5\project\experiments\naive_baseline`  
**Status:** Genesis PLAN **complete** (M1–M5, all L4-approved)  
**Models:** driver `composer-2.5` · verifier `claude-opus-5-thinking-high` · EXPLAIN_DIFF off

**Quick commands:**
- Full tests: `python -m pytest -q`
- Failure scenarios: `python -m pytest tests/scenarios/ -q`
- Baseline report: `python -m eval_runner --out reports/baseline_metrics.json`
- Smoke turn: `python scripts/demo_turn.py --scenario scenarios/smoke.json`
