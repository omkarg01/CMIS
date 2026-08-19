# Loop 4 — M4 Conflict + Lifecycle

**Status:** CLOSED (L4 APPROVE 2026-08-12)

**Goal:** Deterministic conflict resolution with LLM async fallback; lifecycle decay/expiration jobs (ADR-005).

**Freeze boundary:** `implementation/src/cmis/conflict/**`, `implementation/src/cmis/lifecycle/**`, `implementation/src/cmis/formation/admission.py`, `implementation/tests/test_m4_conflict_lifecycle.py`

**Demo command:**
```powershell
$env:DATABASE_URL="postgresql://cmis:cmis@localhost:5433/cmis"
cd implementation
python -m pytest tests/test_m4_conflict_lifecycle.py -q -v
```

**Pass criteria:** M4-T1 through M4-T5 (D3 B-01, C-01)

- [x] M4-T1: Contradiction resolution (veg vs steak)
- [x] M4-T2: Temporal supersession (tea→coffee)
- [x] M4-T3: LLM fallback async queue
- [x] M4-T4: SUPERSEDED audit event
- [x] M4-T5: Lifecycle decay job
- [x] L4 VERIFY: APPROVE by independent checker
