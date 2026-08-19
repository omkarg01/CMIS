# Loop 06 — I1 BGE Production Embedder

**Status:** **closed** — L4 APPROVE 2026-08-12  
**Type:** Enhancement I1 — no new milestone  
**Decision:** D5-003, ADR-007

**Goal:** Replace runtime embedder with `BAAI/bge-small-en-v1.5`; migrate to `vector(384)`; re-embed; tune threshold. Keep `DeterministicEmbedder` for pytest.

**Freeze boundary:** `implementation/src/cmis/embedder.py`, `retrieval/service.py`, `config.py`, `migrations/002_*`, `scripts/reembed_memories.py`, `api/server.py`, `pyproject.toml`

**Demo command:**
```powershell
$env:DATABASE_URL="postgresql://cmis:cmis@localhost:5433/cmis"
$env:CMIS_EMBEDDER="bge"
cd implementation
pip install -e ".[dev,api,embeddings]"
python scripts/migrate.py
python scripts/reembed_memories.py
python -m pytest tests/ -q
python scripts/serve_api.py
# UI: evening-drink query — no Mumbai / morning tea
```

**Pass criteria:**

- [x] I1-T1: Migration `vector(384)` applies
- [x] I1-T2: Re-embed script updates all rows
- [x] I1-T3: 33/33 pytest pass (deterministic in tests)
- [x] I1-T4: Manual evening-drink scenario improved (document before/after)
- [x] I1-T5: Threshold documented with evidence
- [x] L4 VERIFY: APPROVE
