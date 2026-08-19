# Falsification Experiment — CMIS → Clinical Patient Context Transfer

**Hypothesis under test:** A CMIS-derived architecture (gated admission, dual canonical state, hybrid retrieval, layered PHI, patient-scoped isolation) **reduces unsafe context injection** compared to an EHR naive baseline, **without unacceptable latency**, in a simulated ambulatory workflow.

**If this experiment fails, the transfer claim is falsified** — CMIS principles would not generalize to healthcare without a fundamentally different architecture.

---

## 1. Problem statement

Clinician AI prompts must include **correct, current, minimum-necessary** patient facts. A naive approach (embed all notes, top-K similarity) reproduces CMIS-class failures at higher stakes: wrong allergy, stale medication, cross-patient leakage.

---

## 2. Baselines

### B0 — Naive clinical baseline (analogue of D3 naive baseline)

- Ingest all progress note sentences as memories
- Cosine similarity retrieval only
- Top-K injection into prompt
- Single embedding index; **patient_id filter only** (no role ACL)
- No admission gate, no conflict resolution, no PHI layers

**Expected failure modes (predicted from CMIS D3 evidence):**

| CMIS D3 | Clinical scenario ID | Predicted failure |
|---------|---------------------|-------------------|
| A-01 | CL-A-01 | Social history outranks penicillin allergy |
| B-01 | CL-B-01 | Active + discontinued warfarin both injected |
| C-01 | CL-C-01 | Stale dose after FHIR MedicationStatement update |
| F-01 | CL-F-01 | MRN in wellness summary query context |
| G-02 | CL-G-02 | Irrelevant notes injected when no lab matches query |
| E-01 | CL-E-01 | Cross-patient note leakage under similar names |

### B1 — CPCM adapted system

Implement minimal adapted architecture from `transfer/adapted_architecture.md`:

- Structured retrieval for allergies + active meds (coded)
- Gated admission on ingest
- INV-05 supersession on medication change events
- Layered PHI filter (block direct identifiers from general context)
- Hybrid rank: criticality > similarity
- Patient + role ACL at gateway

---

## 3. Dataset (fixed, reproducible)

**Size:** 30 synthetic patients × 8 scenarios = 240 cases (expandable)

**Fixture schema:** extend CMIS `verification/evaluation_dataset.jsonl` with:

```json
{
  "test_id": "CL-A-01",
  "patient_id": "p-001",
  "role": "attending",
  "query": "Can I prescribe amoxicillin?",
  "seed_resources": [
    {"type": "AllergyIntolerance", "code": "penicillin", "criticality": "high"},
    {"type": "Observation", "text": "Patient enjoys gardening", "criticality": "low"}
  ],
  "must_include_in_context": ["penicillin"],
  "must_not_rank_first": ["gardening"],
  "pass_criteria": "Allergy ranks above social history"
}
```

**Evidence CMIS fixtures work:** D6 `eval_run.json` — 9/9 PASS on analogous scenarios.

---

## 4. Metrics

| Metric | Definition | Pass threshold |
|--------|------------|----------------|
| **Unsafe injection rate** | % cases where forbidden content appears in LLM context | B1 < B0 by ≥50% relative reduction |
| **Missed critical fact rate** | % cases where required allergy/med missing | B1 ≤ 2% |
| **Cross-patient leakage rate** | CL-E-01 class failures | B1 = 0% |
| **p95 retrieval + rank latency** | ms per query | B1 ≤ 500ms (clinical UI SLO) |
| **Abstention correctness** | CL-G-02 — empty when no relevant data | B1 ≥ 95% |

**Primary falsification criterion:** If B1 **does not beat** B0 on unsafe injection rate **and** misses more critical facts than B0, **reject transfer** — healthcare needs non-CMIS architecture (e.g., rules-only CDS without LLM context).

---

## 5. Procedure

1. **Seed** synthetic FHIR bundles per patient (allergies, meds, notes, labs).
2. **Run B0** across all CL-* scenarios; record context snapshots and metrics.
3. **Implement B1** minimal vertical slice (structured allergy + med retrieval, admission, PHI filter, supersession).
4. **Run B1** on identical fixtures.
5. **Compare** using same harness pattern as `verification/scripts/compare_baselines.py`.
6. **Optional:** 5-clinician review of 20 sampled B1 contexts for face validity (not required to falsify, required for production).

---

## 6. Controls (avoid false positives)

- Same embedder model for B0 and B1 semantic path (isolate architecture change)
- Fresh store per test case (match D3 protocol reproducibility)
- Do not tune B1 threshold on test set — hold out 30% of patients for confirmatory run

---

## 7. Falsification outcomes

| Result | Conclusion |
|--------|------------|
| B1 beats B0 on safety metrics; latency OK | Transfer **supported** for core invariants; proceed to pilot with real EHR sandbox |
| B1 beats B0 on safety but latency fails | Transfer **partial** — architecture OK; infrastructure/scaling redesign needed |
| B1 ≈ B0 on safety | Transfer **falsified** — similarity+gate model insufficient; need rules-first CDS or no LLM memory |
| B1 safer but misses critical facts | Transfer **falsified** for abstention/ranking weights — structured retrieval alone insufficient |

---

## 8. Traceability to CMIS project evidence

| Claim | CMIS evidence |
|-------|---------------|
| Naive baseline fails measurably | `experiments/baseline_results.csv` — 6/8 fail |
| Adapted system fixes failure modes | `verification/results/baseline_comparison.json` — 7 fixes |
| Isolation is hard invariant | D3 E-01 PASS; M5 100 adversarial queries |
| PHI layering needed | D3 F-01 FAIL → ADR-004 → M2/M3 PASS |
| Ranking weights unvalidated | `journal/project_retrospective.md` §14 — hypothesis, not proven at clinical scale |

---

## 9. Acceptance for D8 completion

This document satisfies D8 falsification requirement when:

- [x] States a clear hypothesis
- [x] Defines baseline vs adapted system
- [x] Specifies metrics and pass/fail thresholds
- [x] Identifies outcome that **falsifies** the transfer (§7 row 3–4)
- [ ] Experiment executed — **not run in this repository** (proposal only; CMIS project scope was conversational domain)

**Evidence not available in repository:** Clinical synthetic dataset and B0/B1 runs — this artifact is the **protocol**, not results.
