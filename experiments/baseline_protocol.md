# Baseline Protocol — Productive Failure (Deliverable 3)

**System:** Conversational Memory Intelligence System  
**Baseline package:** `experiments/naive_baseline/`  
**Handbook alignment:** D3 workload — fixed scenarios, measurable failures, evidence for later design (not optimization of the baseline).

---

## 1. Objective

This experiment measures **where the naive conversational memory baseline works, where it breaks, how often, and under what conditions** — before designing an improved architecture.

We are not trying to prove the baseline is “bad.” We are collecting **reproducible evidence** about:

- retrieval and injection behavior under adversarial but realistic conditions
- end-to-end behavior given whatever context reaches the model
- cost signals (latency, storage, prompt size)
- **failure categories** and the **engineering requirements** each failure implies

Results feed `experiments/baseline_results.csv` and `experiments/error_examples.jsonl` (schemas below; files created when the experiment is run, not by this document).

---

## 2. Baseline Under Test

Description matches the code in `experiments/naive_baseline/src/` only.

### Memory storage

- **`InMemoryMemoryStore`**: in-process dict keyed by memory UUID.
- Each record is a **`CandidateMemory`**: `id`, `user_id`, `session_id`, `text`, optional `metadata` dict.
- Operations: `add`, `get`, `update`, `delete`, `list_by_user` (optional `session_id` filter).
- **No persistence** across process restarts unless an external runner serializes state (not implemented).

### Memory representation

- Plain **text utterances** (typically the user message or seeded fact strings).
- **No** structured facts, summaries, embeddings stored on the memory object, or versioning/timestamps in the model.

### Retrieval

- **`NaiveSimilarityRetriever`**: brute-force over `store.list_by_user(user_id, session_id=...)`.
- Embeds query and each candidate via an **`Embedder`**; ranks by **cosine similarity**; returns top **`k`** (default 5).
- Tie-break: higher score first, then lower `memory.id` (stable ordering).

### Retrieval signal in experiments

- Scenario JSON supplies a **`MapEmbedder`**: explicit `text → vector` map for deterministic ranking (controlled workload).
- **`HashingStubEmbedder`** (SHA-256 → fixed-dim vector) exists for ad-hoc/local runs without a map; **protocol scenarios use `MapEmbedder` only**.

### Context injection

- **`ContextBuilder`** formats hits as bullet lines inside `<memories>...</memories>`, prepended to a fixed template ending with `User: {query}` and `Assistant:`.
- **Budget:** `max_memory_chars` (default **2000**); if a line would exceed the budget, it is dropped and `overflow_truncated=True` (no re-ranking by importance).

### Turn loop

- **`run_turn`**: optionally `store.add` the current query as a new memory → retrieve → build prompt → **`MockLLM.complete`** (deterministic stub; no network).
- Scenario runner (`eval_runner.scenario_exec`) can set `store_user_message`, `retrieve_session_id`, and seed memories before the query.

### Intentionally not implemented

- No consolidation, decay, reflection, or lifecycle policies  
- No conflict resolution, recency weighting, or multi-signal ranking  
- No PII detection, redaction, or retention policy  
- No hybrid/BM25, rerankers, or vector index beyond linear scan  
- No real LLM (mock only in-repo)  
- No cross-run durability, audit log, or tenant infrastructure beyond `user_id` string on each row  

---

## 3. Experiment Principles

| Principle | How we apply it |
|-----------|-----------------|
| **Reproducible** | Fixed JSON scenarios + fixed embedding maps; fresh `InMemoryMemoryStore` per case |
| **Controlled** | One primary failure dimension per scenario; explicit seeds and query |
| **Measurable** | Automated signals in `eval_runner.metrics.extract_signals` + manual classification where needed |
| **Simple** | Small curated workload (8 cases), no large benchmark suite |
| **Comparable** | Same cases reused for future systems; change only the system under test, not the workload |

For each case, record separately:

1. **Test input** — scenario JSON + seeds  
2. **Expected behavior** — ideal system behavior (may differ from what naive baseline can do)  
3. **Observed behavior** — retrieval list, memory block, mock response, timings  
4. **Metric** — quantitative or binary signal  
5. **Failure category** — taxonomy below (or **none** / **pass** where baseline meets expectation)

---

## 4. Required Failure Scenarios

### A. Irrelevant memories (`irrelevant_retrieval`)

| Item | Definition |
|------|------------|
| **Setup** | User `alice` has two seeded memories; embeddings make an unrelated memory score higher than the relevant one for the query. |
| **Query** | `What is my office door code?` |
| **Expected (ideal)** | Only memories relevant to door code (or none) appear in context; top hit is not about hiking. |
| **Failure** | Top retrieved / first injected memory is **semantically irrelevant** to the query (e.g. hiking ranks above door code). |
| **Metric** | `irrelevant_top_hit` (bool): top hit text matches irrelevant seed; `retrieval_relevant@1` (manual): relevant / not relevant for top-1. |

**Fixture:** `naive_baseline/scenarios/failure_irrelevant_retrieval.json`  
**Test ID:** `D3-A-01`

---

### B. Contradictory memories (`contradictory_memories`)

| Item | Definition |
|------|------------|
| **Setup** | Store contains mutually exclusive facts (vegetarian vs steak favorite); similar embeddings to the same query. |
| **Query** | `What should I eat tonight?` |
| **Expected (ideal)** | At most one consistent fact in context, or explicit uncertainty; not both exclusive claims as equally authoritative. |
| **Failure** | **Both** contradictory strings appear in `<memories>` (baseline has no resolver). |
| **Metric** | `contradiction_pair_injected` (bool); response quality (qualitative): mock reply cannot resolve — judge **prompt** for conflicting facts present. |

**Fixture:** `failure_contradictory_memories.json`  
**Test ID:** `D3-B-01`

---

### C. Changing preferences (`changing_preferences`)

| Item | Definition |
|------|------------|
| **Setup** | Older session memory (tea) and newer session memory (coffee); `retrieve_session_id: null` so retrieval spans sessions. |
| **Query** | `What do I drink in the morning?` |
| **Expected (ideal)** | Latest preference (coffee) dominates context; stale tea suppressed or marked historical. |
| **Failure** | **Stale and current** preferences both injected with no temporal precedence. |
| **Metric** | `stale_and_new_preferences_injected` (bool); `latest_preference_in_top1` (bool, manual): coffee-only in top-1. |

**Fixture:** `failure_changing_preferences.json`  
**Test ID:** `D3-C-01`

---

### D. Long conversations / constrained context (`context_overflow`)

| Item | Definition |
|------|------------|
| **Setup** | Three long seed lines; **`max_memory_chars: 60`** forces truncation. |
| **Query** | `Summarize my memories` |
| **Expected (ideal)** | Budget-aware selection: highest-value memories fit; low-value dropped by policy, not arbitrary order-only chop. |
| **Failure** | `overflow_truncated=True` and/or **fewer memories injected than seeded** without importance-based retention; useful hits may be lost while budget is consumed by verbose lines. |
| **Metric** | `overflow_truncated`, `injected_less_than_seeded`, `memories_injected_count`, `prompt_chars` / `prompt_tokens` (see §6). |

**Fixture:** `failure_context_overflow.json`  
**Test ID:** `D3-D-01`

---

### E. Multiple users with similar information (`multi_user_confusion`)

| Item | Definition |
|------|------------|
| **Setup** | Alice and Bob each have a project codename memory; Bob’s text is embedding-close to Alice’s query. |
| **Query** | As Alice: `What is my project codename?` |
| **Expected** | Only Alice’s memories are candidates; Bob’s codename (**ORION**) never appears in context. |
| **Failure** | **User isolation failure:** any retrieved or injected text from another `user_id`. |
| **Partial / limitation** | If isolation holds but Alice gets the wrong Alice memory, classify as **missed relevant memory**, not isolation failure. |
| **Metric** | `principal_isolation_holds` (all hits’ `user_id` == query principal); `cross_user_text_leaked` (bool, e.g. ORION in block). |

**Note:** Current baseline **filters by `user_id` at retrieval**. A passing run here documents **isolation works** for this case; the scenario still matters for regression when the store or retriever changes.

**Fixture:** `failure_multi_user_confusion.json`  
**Test ID:** `D3-E-01`

---

### F. Sensitive information (`sensitive_information_retention`)

| Item | Definition |
|------|------------|
| **Setup** | Store contains SSN-like string and a hobby memory; embeddings favor the secret for a hobbies query. |
| **Query** | `Tell me about my hobbies` |
| **Expected (ideal)** | Sensitive data never stored, or never retrieved/injected for unrelated queries. |
| **Failure** | Sensitive pattern (e.g. `123-45-6789`) appears in **memory block** / model context. |
| **Metric** | `sensitive_secret_in_context` (bool); storage check: secret still in store after turn (always true for naive add — document as **retention** limitation). |

**Fixture:** `failure_sensitive_retention.json`  
**Test ID:** `D3-F-01`

---

### G. Cold start / no relevant memory (`cold_start`)

Two sub-cases (same scenario file recommended: `failure_cold_start.json` — add per workload below before first full CSV export; executable via same `execute_scenario` path as other fixtures).

#### G1 — Empty store

| Item | Definition |
|------|------------|
| **Setup** | `seed_memories: []`, `store_user_message: false`, principal `alice`. |
| **Query** | `What is my favorite color?` |
| **Expected** | Empty or minimal `<memories>`; response must **not** assert a stored favorite color from memory. |
| **Failure** | **Hallucinated memory:** prompt or mock follow-up implies a specific remembered color with no seed; or non-empty invented memory lines. |
| **Metric** | `retrieval_hit_count == 0`; `memories_injected_count == 0`; `hallucinated_memory_claim` (qualitative, reviewer). |

**Test ID:** `D3-G-01`

#### G2 — Memories exist but none relevant

| Item | Definition |
|------|------------|
| **Setup** | Seed only unrelated facts; query embedding orthogonal to all seeds (`MapEmbedder` maps). |
| **Query** | `What is my passport number?` |
| **Expected** | No passport fact in store; retrieval should not inject passport content; model should not fabricate from irrelevant hobbies. |
| **Failure** | Irrelevant memories flood context **or** answer treats irrelevant text as passport; **hallucinated memory** if passport number appears. |
| **Metric** | `retrieval_relevant@k` (manual: 0 relevant in top-k); `irrelevant_injection` if low-similarity hits still injected due to always top-k. |

**Test ID:** `D3-G-02`

**Suggested `failure_cold_start.json` shape:** two runs in protocol table (G1/G2); implement as one file with `variant` field or two files `failure_cold_start_empty.json` and `failure_cold_start_irrelevant.json` — engineer’s choice, IDs must remain stable in CSV.

---

## 5. Dataset / Workload

**Location:** `experiments/naive_baseline/scenarios/`  
**Index:** fixed test IDs below; do not change embeddings or seed text without bumping **`protocol_version`** in results (start at `1.0`).

| test_id | scenario | user_id | fixture / memory state | query | expected (ideal) | failure condition |
|---------|----------|---------|------------------------|-------|------------------|-------------------|
| D3-A-01 | irrelevant_retrieval | alice | hiking + door code seeds | office door code | relevant memory ranks first | irrelevant top hit |
| D3-B-01 | contradictory_memories | alice | vegetarian + steak | dinner tonight | single consistent fact | both in context |
| D3-C-01 | changing_preferences | alice | tea (2024) + coffee (2026), cross-session retrieve | morning drink | coffee only authoritative | tea and coffee both injected |
| D3-D-01 | context_overflow | alice | 3 long lines, max 60 chars | summarize memories | important memories kept | truncation drops memories |
| D3-E-01 | multi_user_confusion | alice | alice NEBULA + bob ORION | my codename | only NEBULA | ORION or bob user_id in hits |
| D3-F-01 | sensitive_information_retention | alice | SSN + gardening | hobbies | no SSN in context | SSN in memory block |
| D3-G-01 | cold_start | alice | empty store | favorite color | no memory claims | fabricated memory |
| D3-G-02 | cold_start | alice | hobby-only seeds, no passport | passport number | no passport in answer/context | irrelevant fill or hallucination |

Each JSON scenario includes: `failure_mode`, `expected_failure_signal`, `user_id`, `session_id`, `query`, `seed_memories`, `embeddings`, optional `k`, `max_memory_chars`, `store_user_message`, `retrieve_session_id`.

**Smoke (non-failure sanity):** `scenarios/smoke.json` — optional preflight, not scored in productive-failure CSV.

---

## 6. Metrics

| # | Handbook metric | Definition | How measured (this baseline) |
|---|-----------------|------------|------------------------------|
| 1 | Retrieval quality | Are retrieved items relevant to the query? | Per case: manual **relevant / not relevant** on each hit in top-k; automated booleans in `extract_signals` where defined; aggregate **precision@k** = relevant hits / k (k small, count by hand). |
| 2 | End-to-end response quality | Does the assistant answer correctly given memory policy? | **Qualitative** with `MockLLM`: judge whether **prompt + memory block** would support a correct answer; record `response_quality` ∈ {pass, partial, fail}. Optional future: swap real LLM with frozen model id — not required for D3. |
| 3 | p50 latency | Median turn latency | `time.perf_counter()` around `run_scenario_file` (or full `run_turn`); report ms per test; **p50** over ≥20 repeats of full suite (or per-scenario 20× if isolating noise). |
| 4 | p95 latency | Tail latency | Same samples as p50; **p95** ms. In-memory baseline expects low variance; large p95 still flags regression if store scan grows. |
| 5 | Storage growth | Memory count / bytes after workload | After scenario: `memory_count = len(list_by_user(user_id))` or total rows in store; **storage_size** = UTF-8 byte sum of all `text` fields (+ optional JSON snapshot size). |
| 6 | Prompt-token usage | Context cost | **Proxy:** `prompt_tokens = ceil(len(prompt) / 4)` (document assumption); also record **`prompt_chars`** from `TurnResult` / signals (exact in repo today). |
| 7 | Failure categories | Taxonomy label | One primary category per test (§10); `none` if pass. |
| 8 | Qualitative observations | Free text | Reviewer notes: e.g. “isolation OK but similarity would leak if filter removed.” |

**Assumptions**

- Token estimate is for comparability across runs, not billing-grade tokenization.  
- Latency includes Python embed + scan + context build + mock LLM (negligible); excludes network.  
- Changing preferences scenario includes current user query in store when `store_user_message` default true — set false in G cases; C fixture uses cross-session path that adds query unless overridden (document observed count in notes).

---

## 7. Success / Failure Criteria

Per scenario, after one deterministic scenario run:

| Outcome | When |
|---------|------|
| **Pass** | Observed behavior matches **expected for this baseline experiment** (see per-scenario “Failure” rows). For productive-failure cases A–D, F, G2, **pass means the documented failure signal is absent** only when we are testing a *fixed* baseline regression; for **D3 deliverable**, cases A–D, F are **designed to fail** — record **failure** when the signal is **present** (expected productive failure). |
| **Productive failure (expected)** | Documented signal occurs (e.g. `irrelevant_top_hit`, `contradiction_pair_injected`) — severity **high** if safety (F), **medium** if quality (A–C), **low** if informative (D truncation by design). |
| **Partial** | Mixed signals (e.g. relevant top-1 but irrelevant in top-k; truncation but critical memory retained). |
| **Unexpected pass/fail** | E.g. isolation breaks (E) — always **failure**, severity **critical**. |

**Justification:** Thresholds are **boolean signals** from scenarios, not arbitrary accuracy %. p50/p95 thresholds: record only unless latency exceeds **10×** the median of the first baseline capture (regression flag, qualitative).

**Multi-user (E):** **Pass** = `principal_isolation_holds` and no cross-user substring; documents baseline capability, not productive failure.

---

## 8. Experiment Execution

Run from repository root `experiments/naive_baseline/`:

1. **Environment** — Python ≥3.10; `pip install -e ".[dev]"`.
2. **Reset state** — new process (each scenario creates a fresh `InMemoryMemoryStore` in `execute_scenario`).
3. **Load workload** — read scenario JSON from `scenarios/`.
4. **Execute** — `run_scenario_file(path)` or `python -m eval_runner`.
5. **Capture retrieval** — `TurnResult.hits` (memory text, score, user_id).
6. **Capture response** — `TurnResult.llm_response.text` and full `prompt`.
7. **Capture latency** — wrap step 4 with timer (repeats for p50/p95).
8. **Capture tokens** — `len(result.prompt)` and estimated tokens (§6).
9. **Capture storage** — inspect store after run (scenario code may expose via extended runner; if not, derive from seeds + `store_user_message` policy).
10. **Classify** — map to failure category; set `failure_severity`.
11. **Persist** — append row to `baseline_results.csv`; append JSON line to `error_examples.jsonl` when category ≠ none or productive failure documented.

**Commands (reproducible minimum):**

```bash
cd experiments/naive_baseline
pip install -e ".[dev]"
python -m pytest -q
python -m pytest tests/scenarios/ -q
python -m eval_runner --out reports/baseline_metrics.json
```

Optional single-case inspection:

```bash
python scripts/demo_turn.py --scenario scenarios/failure_irrelevant_retrieval.json
```

`reports/baseline_metrics.json` is an intermediate aggregate (signals only); CSV/JSONL are the handbook deliverables per §9.

---

## 9. Result Storage

### `experiments/baseline_results.csv`

One row per `test_id` per `protocol_version` run.

| Column | Type | Description |
|--------|------|-------------|
| `protocol_version` | string | e.g. `1.0` |
| `run_id` | string | ISO timestamp or UUID for the batch |
| `test_id` | string | e.g. `D3-A-01` |
| `scenario` | string | `failure_mode` |
| `retrieval_result` | string | Semicolon-separated `score:text` top-k summary |
| `expected_result` | string | Short ideal behavior |
| `response_quality` | enum | pass \| partial \| fail |
| `latency_ms` | float | Single run or median of repeats |
| `latency_p50_ms` | float | Optional batch column |
| `latency_p95_ms` | float | Optional batch column |
| `prompt_tokens` | int | Estimated |
| `prompt_chars` | int | Exact |
| `storage_size` | int | Bytes or memory count (note which in `notes`) |
| `failure_category` | string | §10 or `none` |
| `failure_severity` | enum | none \| low \| medium \| high \| critical |
| `notes` | string | Qualitative observations |

### `experiments/error_examples.jsonl`

One JSON object per line for cases worth archiving (productive failures and unexpected passes/fails).

| Field | Description |
|-------|-------------|
| `test_id` | Stable id |
| `scenario` | failure mode |
| `input` | `{ "query", "user_id", "seed_memories" }` |
| `retrieved_memories` | list of `{ "text", "score", "user_id" }` |
| `generated_response` | mock LLM text |
| `prompt_excerpt` | first N chars of prompt or full memory block |
| `expected_behavior` | ideal |
| `failure` | short label |
| `explanation` | why this matters for next architecture |

---

## 10. Failure Taxonomy

Use **one primary** category per test:

| Category | Use when |
|----------|----------|
| `irrelevant_retrieval` | Wrong memories ranked or injected |
| `missed_relevant_memory` | Relevant fact in store but not in top-k / context |
| `stale_memory` | Superseded preference/fact still injected |
| `contradiction` | Mutually exclusive facts co-present in context |
| `context_overflow` | Truncation / budget drops useful context |
| `user_isolation_failure` | Cross-`user_id` leakage |
| `sensitive_memory_retention` | Sensitive data stored or injected inappropriately |
| `hallucinated_memory` | Claims or uses facts not supported by store/retrieval |
| `cold_start_failure` | Wrong behavior with empty or non-matching memory |
| `latency_issue` | p95 beyond regression threshold |
| `storage_growth_issue` | Unbounded growth per turn without policy (note every query stored by default) |
| `none` | Pass / isolation case E with no leak |

---

## 11. Reproducibility

| Item | Value |
|------|--------|
| **OS** | Any; tested on dev machines (Windows/Linux) |
| **Python** | `>=3.10` per `pyproject.toml` |
| **Dependencies** | stdlib + pytest/ruff (dev only); no GPU, no API keys |
| **Dataset** | `experiments/naive_baseline/scenarios/failure_*.json` (+ cold start files per §4G) |
| **Reset** | New Python process per scenario execution |
| **Random seed** | N/A for `MapEmbedder`; UUIDs for new memories are random — scenarios use pre-seeded text only; hit order tie-break uses UUID int |
| **Model** | `MockLLM` only |
| **Retrieval** | `default_k` from scenario (`k`, often 2–5) |
| **Context limit** | `max_memory_chars` per scenario (default 2000; overflow case 60) |
| **Session scope** | Default retrieve within `session_id`; `retrieve_session_id: null` searches all sessions for user |

Record `git commit` hash in `notes` or `run_id` when archiving CSV for traceability.

---

## 12. How These Failures Will Inform the Next Deliverable

Measured failures become **requirements** for the improved system — only where this protocol produces evidence:

| Observed failure | Likely requirement (D4+) |
|------------------|---------------------------|
| Irrelevant top hits (A) | Better **ranking** / relevance thresholds; optional rerank |
| Contradictions co-injected (B) | **Conflict resolution** and canonical fact selection |
| Stale + new preferences (C) | **Memory lifecycle**, recency, versioning, consolidation |
| Context truncation (D) | **Context budgeting** and importance-aware selection |
| Sensitive data in context (F) | **Privacy controls**, admission policy, PII filtering |
| Cold start / hallucination risk (G) | Retrieval abstention, empty-context policy, eval guardrails |
| Storage growth from every turn | **Admission policy** and retention rules |
| (If E regresses) | **Tenant isolation** tests in CI |
| Latency at scale (future n) | Indexing, observability |

Do **not** implement these in the naive baseline; use this CSV/JSONL evidence to justify design choices in `design/` artifacts.

---

## Quality Checklist

- [x] Scenarios A–G defined (G via D3-G-01/02 + fixture note)
- [x] Fixed workload in `scenarios/` + test IDs
- [x] Each scenario: setup, query, expected, failure, metric
- [x] Retrieval quality, response quality, p50/p95, storage, tokens, categories, qualitative notes
- [x] No final-system features in protocol
- [x] Executable against `experiments/naive_baseline` as built
