# Loop 13 — M8 Episodic Memory

**Status:** closed L4 APPROVE  
**Type:** Feature M8  
**Decision:** ADR-014  
**Checkpoint:** `checkpoints/M8.md`

**Goal:** Sequential episodic memories linked at admission; temporal queries retrieve full routine context.

**Freeze boundary:** `implementation/src/cmis/episodic/**`, `migrations/004_episode_links.sql`, conflict/admission/retrieval updates, `tests/test_m8_episodic.py`

**Demo command:**
```powershell
cd implementation
python -m pytest tests/test_m8_episodic.py -q -v
```

**Pass criteria:** M8-T1…T3 + M8-R1…R4 + unit semantics + full suite 70/70
