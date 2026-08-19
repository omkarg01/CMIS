# Pre-M2 Checkpoint — Admission + PII (HIGH RISK)

**Status:** COMPLETE — snapshot taken before M2 BUILD  
**Risk:** PII false negatives leak sensitive data into context (D3 F-01); false positives block valid memories.

## Required before M2 BUILD starts

1. **Snapshot passing M1 state**
   - [x] `python -m pytest implementation/tests/test_m1_foundation.py -q` → exit 0
   - [x] Copy gate evidence to `loops/loop-01-m1-foundation/gate-evidence.txt`
   - [ ] Git commit or tag: `checkpoint-pre-m2` (recommended — not done)

2. **Record baseline metrics**
   - [x] Tenant isolation test count: 6 M1 tests
   - [x] Memory table row count in test DB: 0 after truncate (per-test isolation)

3. **Rollback plan**
   - Revert files under `implementation/src/cmis/formation/**` and `implementation/src/cmis/privacy/**` only
   - M1 storage/retrieval must remain unchanged
   - Re-run M1 demo command to confirm rollback

4. **Risk review**
   - [x] Read ADR-004 layered PII defense
   - [x] Read `design/threat_model.md` T-02
   - [x] Confirm M2 freeze boundary does not touch storage query filters without tests

## Approval

- [x] Checkpoint created by: BUILD agent (Loop 2)
- [x] Date: 2026-08-12
- [x] M2 BUILD authorized: yes
