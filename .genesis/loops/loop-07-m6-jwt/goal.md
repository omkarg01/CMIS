# Loop 07 — M6 JWT Authentication

**Status:** **closed** — L4 APPROVE 2026-08-14  
**Type:** Feature M6  
**Decision:** D5-007, ADR-008  
**Checkpoint:** `checkpoints/M6.md`

**Goal:** JWT validation at HTTP boundary; authoritative tenant/user scope; dev bypass for tests.

**Freeze boundary:** `implementation/src/cmis/api/auth.py`, `api/server.py`, `tests/test_m6_auth.py`, `frontend/src/api.ts` (Bearer header)

**Demo command:**
```powershell
cd implementation
python -m pytest tests/test_m6_auth.py -q -v
```

**Pass criteria:** See `checkpoints/M6.md` — M6-T1…T3 + L4 APPROVE
