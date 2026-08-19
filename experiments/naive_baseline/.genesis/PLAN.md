# PLAN — naive_baseline

The machine-parseable implementation plan. Mirrors the milestone table in `DONE.html` (DONE.html is the
human/visual view; this is the one loops read). Sliced so each milestone ships in one L1 BUILD pass.

> Slicing rule: a milestone must have (a) a single clear outcome, (b) an exact **demo command** that
> proves it, and (c) a freeze boundary of files it may touch. If you can't write the demo command,
> the milestone is too vague — split it.

---

## Brainstorm (G0.5 — fill before slicing milestones)

### Approach A — In-memory list + brute-force cosine
Keep all candidate memories in a Python list with precomputed embedding vectors; retrieve by scanning
every memory and ranking cosine similarity. Inject top-k into a fixed prompt template.
- Strengths: smallest code surface; failures are obvious; fastest to iterate on scenarios.
- Weaknesses: no persistence across runs unless serialized; O(n) retrieval blows up as corpus grows.

### Approach B — SQLite file + embedding BLOB + SQL filter on user_id
Same naive similarity, but memories persist in SQLite with principal scoping columns; embeddings stored
as blobs; retrieval still brute-force in application code after SQL pre-filter.
- Strengths: durable store; closer to “real” apps; multi-user confusion tests map to rows.
- Weaknesses: more plumbing than A; still naive retrieval; schema migration overhead early.

### Approach C — Embedded vector DB (e.g. Chroma) with default similarity
Use an off-the-shelf local vector index with default embedding pipeline; minimal custom retrieval logic.
- Strengths: fast to stand up retrieval; less linear-algebra code to maintain.
- Weaknesses: hides failure modes behind library defaults; harder to attribute bugs to *our* naive design.

### Chosen: Approach A — In-memory list + brute-force cosine
**Rationale:** The goal is to *deliberately expose* naive-memory failures, not ship a product store; the
thinnest stack keeps retrieval and injection logic fully visible and easy to break in tests.

---

## Milestones

### M1 — Memory store API (candidate memories + principal scope)
- **Outcome:** CRUD for candidate memories with `user_id`, text, optional metadata; unit tests prove isolation fields exist.
- **Phase (swe-master):** Phase 6 (Memory Architecture) — tier separation stub
- **Files / freeze boundary:** `src/memory_store/**`, `tests/test_memory_store.py`, `pyproject.toml`
- **Demo command:** `python -m pytest tests/test_memory_store.py -q`
- **Success criteria:** Store/retrieve/delete by id; list by `user_id`; no retrieval logic yet.
- **Loops:** L1, L4
- **Skills:** canon + tdd + data-systems-engineering
- **Token budget:** 50000

### M2 — Naive similarity retriever
- **Outcome:** Embed query + memories (pluggable embedder stub); return top-k by cosine over full corpus.
- **Phase:** Phase 6 — naive “RAG” without hybrid/rerank
- **Files:** `src/embedder/**`, `src/retriever/**`, `tests/test_retriever.py`
- **Demo command:** `python -m pytest tests/test_retriever.py -q`
- **Success criteria:** Deterministic ranking on fixed vectors; k configurable; no injection yet.
- **Loops:** L1, L3, L4
- **Skills:** canon + tdd + llmops-ai-agents
- **Token budget:** 50000

### M3 — Context injection + single-turn chat loop
- **Outcome:** Build prompt with retrieved memories; optional mock LLM records what context was seen.
- **Phase:** Phase 5 (LLM layer) + Phase 6
- **Files:** `src/context_builder/**`, `src/chat_loop/**`, `scripts/demo_turn.py`, `scenarios/smoke.json`
- **Demo command:** `python scripts/demo_turn.py --scenario scenarios/smoke.json`
- **Success criteria:** stdout shows injected memory block; token/char budget flag when overflow.
- **Loops:** L1, L2, L4
- **Skills:** canon + tdd + llmops-ai-agents
- **Token budget:** 50000

### M4 — Failure scenario fixtures (the “measure failures” core)
- **Outcome:** Scripted scenarios for irrelevant retrieval, contradiction, preference drift, context overflow, sensitive retention, cross-user bleed.
- **Phase:** Phase 9 (Evaluation Systems)
- **Files:** `scenarios/**`, `tests/scenarios/**`
- **Demo command:** `python -m pytest tests/scenarios/ -q`
- **Success criteria:** Each scenario documents expected *failure signal* (assert naive behavior, not “fixed” behavior).
- **Loops:** L1, L3, L4
- **Skills:** canon + tdd + engineering-mindset
- **Token budget:** 50000

### M5 — Eval runner + baseline report
- **Outcome:** CLI runs all scenarios, writes JSON metrics (retrieval hit rate, contradiction injected, overflow truncated bytes, etc.).
- **Phase:** Phase 9 + Phase 10 (Observability)
- **Files:** `src/eval_runner/**`, `reports/**`, `tests/test_eval_runner.py`
- **Demo command:** `python -m eval_runner --out reports/baseline_metrics.json && python -c "import json; print(json.load(open('reports/baseline_metrics.json'))['scenario_count'])"`
- **Success criteria:** Report lists per-scenario signals; non-zero scenario_count; rerunnable idempotently.
- **Loops:** L1, L4
- **Skills:** canon + tdd + llmops-ai-agents
- **Token budget:** 50000

---

## Progress (loops append here on milestone completion — newest last)

- _(none yet — first loop fills this)_

- **2026-08-11 · M1 done (L4 APPROVE)** — `InMemoryMemoryStore` + `CandidateMemory` (`user_id`, `session_id`, metadata); demo `python -m pytest tests/test_memory_store.py -q` (8 tests).

- **2026-08-11 · M2 done (L4 APPROVE, iter 2)** — `NaiveSimilarityRetriever` + pluggable embedders; full user corpus by default, optional `session_id`; demo `python -m pytest tests/test_retriever.py -q` (9 tests). Independent verify: full suite 17 passed, ruff clean.

- **2026-08-11 · M3 done (L4 APPROVE)** — `ContextBuilder` + `run_turn` + `MockLLM`; demo `python scripts/demo_turn.py --scenario scenarios/smoke.json`; overflow flag + injected block on stdout; pytest 20 passed, ruff clean.

- **2026-08-11 · M4 done (L4 APPROVE)** — six `failure_*.json` fixtures + `tests/scenarios/`; demo `python -m pytest tests/scenarios/ -q` (12 passed); full suite 32 passed, ruff clean.

- **2026-08-11 · M5 done (L4 APPROVE)** — `python -m eval_runner --out reports/baseline_metrics.json`; `scenario_count` 6; idempotent CLI; pytest 35 passed, ruff clean. **All PLAN milestones complete.**
