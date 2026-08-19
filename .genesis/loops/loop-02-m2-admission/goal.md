# Loop 2 — M2 Admission + PII

**Status:** CLOSED (L4 APPROVE 2026-08-12)

**Goal:** Memory formation gate — reject queries/filler, classify memory types, tag PII at admission, filter CONFIDENTIAL from general retrieval (ADR-003, ADR-004 Layer 2).

**Freeze boundary:** `implementation/src/cmis/formation/**`, `implementation/src/cmis/privacy/**`, `implementation/src/cmis/retrieval/service.py` (privacy filter only), `implementation/tests/test_m2_admission.py`

**Demo command:**
```powershell
$env:DATABASE_URL="postgresql://cmis:cmis@localhost:5433/cmis"
cd implementation
python -m pytest tests/test_m2_admission.py -q -v
```

**Pass criteria:** M2-T1 through M2-T5 (see plan.md)

- [x] M2-T1: Query rejection
- [x] M2-T2: PII tagged CONFIDENTIAL
- [x] M2-T3: Confidential hidden from general retrieval
- [x] M2-T4: Preference classification
- [x] M2-T5: Audit event on admit
- [x] L4 VERIFY: APPROVE by independent checker
