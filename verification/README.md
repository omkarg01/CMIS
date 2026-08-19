# Verification — CMIS (D6)

Independent verification artifacts. Tests run against `implementation/`; evidence stored in `results/`.

## Artifacts

| File | Purpose |
|------|---------|
| `test_plan.md` | Test strategy mapped to D6 acceptance checks |
| `evaluation_dataset.jsonl` | Fixed evaluation scenarios (from D3 productive failures) |
| `security_report.md` | Tenant isolation, PII, erasure findings |
| `results/` | pytest output, eval JSON, baseline comparison |
| `final_verification.html` | Full D6 summary report |
| `final_verification.pdf` | Executive summary (print-ready) |
| `scripts/` | `run_d6_eval.py`, `compare_baselines.py`, `generate_final_report.py` |

## Run verification (full D6)

```bash
docker compose -f implementation/docker-compose.yml up -d
python implementation/scripts/migrate.py
cd implementation && pip install -e ".[dev]"

# Full pytest suite (27 tests)
python -m pytest tests/ -q -v

# Evaluation + baseline comparison
cd ..
python verification/scripts/run_d6_eval.py
python verification/scripts/compare_baselines.py
python verification/scripts/generate_final_report.py
python verification/scripts/write_pdf_summary.py
```

## Status (2026-08-12)

| Check | Result |
|-------|--------|
| Pytest M1–M5 | **27/27 pass** |
| L4 VERIFY Loops 1–5 | **APPROVE** |
| Eval dataset | **9/9 pass** |
| vs naive baseline | **7 D3 failures fixed** (6 comparable scenarios) |
| Security report | v0.5 — M1–M5 verified |

Evidence: `results/d6_full_pytest_20260812.txt`, `results/eval_run.json`, `results/baseline_comparison.json`
