# Loop 3 — M3 Ranking + Context Budget

**Status:** CLOSED (L4 APPROVE 2026-08-12)

**Goal:** Multi-signal ranking with relevance threshold abstention; token/char-budget context construction (ADR-002).

**Freeze boundary:** `implementation/src/cmis/ranking/**`, `implementation/src/cmis/context/**`, `implementation/tests/test_m3_ranking.py`

**Demo command:**
```powershell
$env:DATABASE_URL="postgresql://cmis:cmis@localhost:5433/cmis"
cd implementation
python -m pytest tests/test_m3_ranking.py -q -v
```

**Pass criteria:** M3-T1 through M3-T5 (D3 A-01, G-02, D-01)

- [x] M3-T1: Door code outranks hiking (importance ranking)
- [x] M3-T2: Abstention when no relevant memories
- [x] M3-T3: Context budget overflow truncation
- [x] M3-T4: Threshold excludes low similarity
- [x] M3-T5: Observability counts on ContextBlock
- [x] L4 VERIFY: APPROVE by independent checker
