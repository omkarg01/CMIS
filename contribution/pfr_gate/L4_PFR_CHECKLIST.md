# L4 VERIFY — Productive-Failure Regression Checklist (PFR-Gate)

Use in every Genesis loop `verify-summary.md` before APPROVE.

## Pre-verify

- [ ] `verification/evaluation_dataset.jsonl` exists and validates against `evaluation_dataset.schema.json`
- [ ] Each row `milestone` field matches the loop under review
- [ ] D3 (or domain) baseline remains frozen — no post-hoc scenario edits

## Per-milestone mapping

| Milestone | Required EV rows PASS |
|-----------|-------------------------|
| M1 | EV-D3-E-01, EV-D3-G-01 |
| M2 | EV-D3-F-01 |
| M3 | EV-D3-A-01, EV-D3-D-01, EV-D3-G-02 |
| M4 | EV-D3-B-01, EV-D3-C-01 |
| M5 | EV-DELETE-01 + full suite |

Adjust rows for your project; **do not delete** failure-to-fix traceability.

## L4 independent checks

1. [ ] Run eval harness: `python verification/scripts/run_d6_eval.py` (or project equivalent) — exit 0
2. [ ] Run baseline comparison — `baseline_comparison.json` shows fixes for each reproduced naive failure
3. [ ] For this milestone: list each EV row ID and PASS/FAIL in verify-summary
4. [ ] Confirm context graph invariants (project `.genesis/context_graph/invariants.md`) not violated
5. [ ] Regression: all prior milestone pytest/demo commands still pass

## APPROVE criteria

**APPROVE** only if:

- All EV rows for this milestone **PASS**
- No invariant violations documented
- Gate evidence file updated with eval output snippet

## REJECT triggers

- Any EV row for milestone FAIL
- Eval pass rate < 100% on full dataset at PLAN close
- Baseline comparison missing or shows CMIS/system regresses to naive failure

## CMIS reference evidence

- `verification/results/eval_run.json` — 9/9 pass
- `verification/results/baseline_comparison.json` — 7 naive failures fixed
- `.genesis/loops/loop-03-m3-ranking/verify-summary.md` — example citing D3 A-01
