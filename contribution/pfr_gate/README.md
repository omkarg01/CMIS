# Productive-Failure Regression Gate (PFR-Gate)

Reusable Genesis pattern extracted from CMIS D3→D6 workflow.

## Problem

Build loops often verify **milestone demos** (pytest green) without proving **productive failures stay fixed**. Regressions slip in when D3 evidence is not linked to L4 VERIFY.

## Evidence (CMIS project)

- D3: 6/8 naive baseline failures (`experiments/baseline_results.csv`)
- D6: 9/9 eval PASS (`verification/results/eval_run.json`)
- Comparison: 7 D3 failure modes fixed vs naive (`verification/results/baseline_comparison.json`)
- Each Genesis loop verify-summary cites D3 test IDs (e.g. M3-T1 / D3 A-01)

## Design

```
D3 baseline run → failure IDs (D3-A-01 …)
       ↓
evaluation_dataset.jsonl (EV-D3-* rows + pass_criteria + milestone)
       ↓
Implementation milestones M1–M5
       ↓
L4 VERIFY checklist: "EV-D3-* for this milestone PASS"
       ↓
compare_baselines.py (system under test vs naive)
       ↓
PLAN complete only when eval pass_rate = 100% AND comparison documents fixes
```

## Files in this bundle

| File | Purpose |
|------|---------|
| `evaluation_dataset.schema.json` | JSON Schema for eval rows |
| `evaluation_dataset.template.jsonl` | Copy-paste starter (CMIS 9 scenarios) |
| `L4_PFR_CHECKLIST.md` | Verifier checklist for any project |
| `compare_baselines.template.py` | Minimal comparison script pattern |

## Adoption (3 steps)

1. Copy `evaluation_dataset.template.jsonl` → `verification/evaluation_dataset.jsonl`; map your D3 test IDs.
2. Add `L4_PFR_CHECKLIST.md` items to each loop's `verify-summary.md`.
3. Run comparison before declaring D6 complete.

## Trade-offs

| Pro | Con |
|-----|-----|
| Traceability from failure → fix | Fixed eval set can overfit |
| Portable across domains | Schema maintenance cost |
| Independent L4 can audit mapping | Naive baseline must stay frozen |

## Acceptance criteria (for adopting project)

- [ ] Every productive failure has `test_id` + `pass_criteria` in JSONL
- [ ] Each milestone L4 summary lists which `EV-*` rows it closes
- [ ] Eval harness exits non-zero if any row fails
- [ ] Baseline comparison JSON generated before final verification PDF

## License

Same as parent ANTERN Week-5 project handbook deliverables.
