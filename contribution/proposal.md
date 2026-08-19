# Genesis Improvement Proposal — Productive-Failure Regression Gate (PFR-Gate)

**Type:** Reusable Genesis workflow improvement + evaluation dataset bundle  
**Author:** CMIS Week-5 project (ANTERN)  
**Date:** 2026-08-12  
**Patch location:** `contribution/pfr_gate/` (portable; no external PR URL — local bundle)

---

## 1. Problem

Genesis BUILD loops optimize for **milestone demo commands** (e.g. `pytest tests/test_m3_ranking.py`). Without an explicit gate, teams can pass L4 VERIFY while **reintroducing D3-class failures** — irrelevant retrieval, PII leakage, stale preferences — because productive failures are not linked to verification rows.

**Who is affected:** Any handbook project following D3 → D4 → D5 → D6 sequence.

---

## 2. Evidence

### CMIS project (this repository)

| Observation | Source |
|-------------|--------|
| Naive baseline failed 6/8 D3 scenarios | `experiments/baseline_results.csv` |
| CMIS eval 9/9 PASS | `verification/results/eval_run.json` |
| 7 D3 failure modes fixed vs naive | `verification/results/baseline_comparison.json` |
| Loop verify summaries cite D3 IDs | `.genesis/loops/loop-03-m3-ranking/verify-summary.md` (M3-T1 / D3 A-01) |
| Invariants maintained across M1–M5 | `.genesis/context_graph/invariants.md` |

### Gap PFR-Gate closes

M5 verify-summary initially noted "baseline comparison JSON not yet generated" before D6 closed the loop — showing the **comparison step is easy to skip** without a checklist gate.

---

## 3. Design

### PFR-Gate workflow

```
D3 productive failures (IDs + CSV)
        ↓
evaluation_dataset.jsonl  ← each row: test_id, pass_criteria, milestone
        ↓
Milestone BUILD loops
        ↓
L4 VERIFY + L4_PFR_CHECKLIST.md  ← EV rows for milestone must PASS
        ↓
compare_baselines.py → baseline_comparison.json
        ↓
PLAN complete only if eval 100% + comparison documents fixes
```

### Deliverables in `contribution/pfr_gate/`

| Artifact | Purpose |
|----------|---------|
| `README.md` | Adoption guide |
| `evaluation_dataset.schema.json` | Validate eval rows in CI |
| `evaluation_dataset.template.jsonl` | CMIS 9-scenario starter |
| `L4_PFR_CHECKLIST.md` | Verifier gate checklist |
| `compare_baselines.template.py` | Minimal comparison pattern |

### Integration with Genesis spine

Add to `.genesis/plan.md` D5 Loop Targets:

```markdown
- PFR-Gate: eval_dataset.jsonl mapped to M1–M5; L4 cites EV-* PASS
- PLAN close: run compare_baselines; attach baseline_comparison.json to done.html
```

---

## 4. Trade-offs

| Benefit | Cost |
|---------|------|
| Failure-to-fix traceability auditable in L4 | Maintaining JSONL when scenarios change |
| Portable across domains (see healthcare CL-* in falsification doc) | Fixed eval can overfit — need holdout set |
| Independent verifier has explicit PASS rows | Requires frozen naive baseline package |
| Reuses existing CMIS scripts as reference impl | Not a standalone pip package yet |

**Alternative rejected:** Rely on pytest alone — pytest tests do not automatically document **which D3 failure** each test closes for handbook reviewers.

---

## 5. Acceptance criteria

Proposal is **accepted** when an adopting project demonstrates:

1. [ ] `evaluation_dataset.jsonl` with ≥1 row per productive failure category
2. [ ] JSONL validates against `evaluation_dataset.schema.json`
3. [ ] Each loop `verify-summary.md` lists EV IDs checked
4. [ ] Eval harness exits non-zero on any FAIL
5. [ ] `baseline_comparison.json` generated before D6/final verification
6. [ ] At least one milestone L4 APPROVE cites PFR-Gate checklist

**CMIS project status:** Criteria 1–6 **met** (reference implementation in `verification/`).

---

## 6. Contribution link / patch

**Local bundle (this repo):**

```
contribution/pfr_gate/
├── README.md
├── evaluation_dataset.schema.json
├── evaluation_dataset.template.jsonl
├── L4_PFR_CHECKLIST.md
└── compare_baselines.template.py
```

**Reference implementation (already live):**

- `verification/evaluation_dataset.jsonl`
- `verification/scripts/run_d6_eval.py`
- `verification/scripts/compare_baselines.py`
- `verification/results/baseline_comparison.json`

**Suggested upstream:** Genesis handbook appendix or agentic-swe-kit template — submit as documentation PR when handbook repo is available. **Evidence not available in repository** for external handbook git remote.

---

## 7. Reviewability

Reviewers should verify:

- Problem is tied to measured D3 failures, not opinion
- Schema + template are copy-pasteable without CMIS code
- Checklist is usable by independent L4 verifier without BUILD context
- Trade-offs and rejection of pytest-only approach documented
- Acceptance criteria are testable

---

## 8. Useful beyond this repository

- Healthcare transfer (`transfer/falsification_experiment.md`) extends EV-* to CL-* using same schema
- Any memory/RAG/agent project with productive-failure baseline
- Genesis loops for non-CMIS domains if `test_id` prefix changed (EV-CL-*)
