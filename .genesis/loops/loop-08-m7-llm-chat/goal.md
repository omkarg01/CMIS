# Loop 08 — M7 LLM Chat Orchestration

**Status:** **closed** — L4 APPROVE 2026-08-14  
**Type:** Feature M7  
**Decision:** D5-008, ADR-009  
**Checkpoint:** `checkpoints/M7.md`

**Goal:** `POST /api/chat` — query → CMIS context (I4 pipeline stages 1–5) → LLM answer with provenance (stage 6).

**Prerequisite:** I4 hybrid retrieval (loop-12) L4 APPROVE before M7 BUILD.

**Freeze boundary:** `implementation/src/cmis/chat/**`, `api/server.py`, `tests/test_m7_chat.py`

**Demo command:**
```powershell
cd implementation
python -m pytest tests/test_m7_chat.py -q -v
```

**Pass criteria:** See `checkpoints/M7.md` — M7-T1…T3 + L4 APPROVE
