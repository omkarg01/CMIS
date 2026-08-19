# CMIS Project Retrospective

**Project:** Conversational Memory Intelligence System (CMIS)  
**Deliverable:** D7 — Engineering Journal and Project Retrospective  
**Compiled:** 2026-08-12  
**Evidence basis:** Repository artifacts only (see § Evidence gaps)

---

## Executive summary

CMIS moved from first-principles problem reconstruction through a **productive-failure naive baseline**, evidence-driven **D4 design** (five ADRs), **Genesis-governed implementation** (M1–M5), and **independent D6 verification** (27/27 pytest, 9/9 eval scenarios). The engineering story is one of **beliefs disconfirmed by measurement**, then encoded as explicit architecture and verified by regression tests.

---

## 1. What did we initially believe?

| Belief | Source |
|--------|--------|
| Cosine similarity alone is enough to pick memories for injection | D3 naive baseline design (`baseline_protocol.md`) |
| Storing user utterances builds useful memory | D3 `run_turn` optional store path; failure C-01 |
| Active memories can coexist without status model | D3 B-01, C-01 — all peers `ACTIVE` |
| `user_id` scoping prevents cross-user leakage | D3 E-01 **passed** — belief partially validated |
| Empty store → empty context is acceptable | D3 G-01 **passed** |
| External memory is required despite growing context windows | D2 challenge notes Week 1 — belief **unchanged** after discussion |
| Structured memories beat raw transcript replay | D2 idea matrix — **Reject** store-every-turn |
| Fast local iteration favors SQLite for D5 kickoff | D5-001 v1 (`.genesis/wiki/log.md`) |

---

## 2. What evidence challenged those beliefs?

**D3 empirical evidence** (`baseline_results.csv`, `error_examples.jsonl`, run `20260810T212450Z`):

- **A-01:** Irrelevant hiking outranked door code (similarity 0.999 vs 0.251)
- **B-01:** Contradictory vegetarian + steak co-injected
- **C-01:** Query stored as memory; tea + coffee both injected
- **F-01:** SSN topped gardening for hobbies query
- **G-02:** Zero-similarity memories still injected (top-K fill)
- **D-01:** Tight char budget dropped **all** memories (no importance ranking)

**D6 verification evidence** (`eval_run.json`, `baseline_comparison.json`):

- CMIS passes all 9 eval scenarios; naive baseline reproduces 4/6 comparable failures
- CMIS fixes 7 D3-related failure modes on the comparison matrix

---

## 3. Which assumptions changed?

| Assumption | Changed to | Evidence |
|------------|------------|----------|
| Similarity-only ranking | Multi-signal rank + threshold abstention | D3 A-01, G-02 → ADR-002; M3 L4 PASS |
| Store everything | Gated extraction + admission | D3 C-01, F-01 → ADR-003; M2 L4 PASS |
| All memories equally active | Canonical ACTIVE + SUPERSEDED + event log | D3 B-01, C-01 → ADR-001, ADR-005; M4 L4 PASS |
| PII safe if "just stored" | Layered admit / retrieve / context defense | D3 F-01 → ADR-004; M2–M3 L4 PASS |
| SQLite for all M1–M5 | Postgres + pgvector | D5-001 revision; `implementation_notes.html` |
| Token-primary overflow tests | Char budget + len/4 token estimate in tests | M3 deviation; D3 D-01 still PASS |

**Unchanged (validated):** User-scoped retrieval (D3 E-01); cold-start empty abstention (G-01).

---

## 4. Which D3 failures had the largest architectural impact?

Ranked by ADR/design surface area and D6 milestone ownership:

1. **F-01 (PII in context)** — ADR-004 layered defense; M2–M3; threat T-02; highest severity in CSV
2. **C-01 (stale prefs + query pollution)** — ADR-001, ADR-003, ADR-005; M2 + M4
3. **B-01 (contradictions)** — ADR-005 conflict resolver; M4
4. **A-01 / G-02 (bad ranking / no abstention)** — ADR-002; M3
5. **D-01 (context overflow)** — Importance-aware budgeting in design; M3 PASS but naive failure severity **low**; naive did not reproduce failure in D6 comparison harness

---

## 5. Which design decisions changed because of evidence?

| Decision | Trigger evidence | Artifact |
|----------|------------------|----------|
| Dual representation | C-01 stale tea+coffee | ADR-001 |
| Multi-signal + abstention | A-01, G-02 | ADR-002 |
| Combined admission | C-01 query stored, F-01 SSN stored | ADR-003 |
| Layered PII | F-01 SSN in hobbies context | ADR-004 |
| Hybrid conflict resolution | B-01, C-01 | ADR-005 |
| Postgres stack | D4 alignment + user direction | ADR-006, D5-001 v2 |

Research **informed** but did not **prove** implementation outcomes: Generative Agents (importance), Self-RAG (abstention), MemGPT (tiered memory), Lost in the Middle (placement — **adopted in research, not fully implemented in M3**).

---

## 6. Which alternatives were rejected and why?

**D3:** Did not patch baseline before measurement (`baseline_protocol.md`).

**D4 ADRs:** Event-sourcing-only (latency); similarity-only (fails measured cases); store-and-filter PII (persistence risk); always-LLM conflict (cost/latency).

**D2 research matrix:** RETRO, SideNet LONGMEM, kNN-in-model (training scope); conversation replay (cost/contradiction); store-every-turn (index pollution).

**D5 implementation:** Pinecone/Weaviate split index (M1 complexity); SQLite retained only briefly then superseded.

---

## 7. What implementation trade-offs were made?

- **DeterministicEmbedder + MockLLM** in tests — fast, reproducible; not production-grade (`security_report.md` §6)
- **In-process CMISGateway** — no HTTP/OpenAPI/JWT wiring in D6 scope
- **Default ranking weights 0.6/0.3/0.1, threshold 0.3** — from ADR-002; no offline A/B in repo
- **Char budget in integration tests** vs token-primary design text — M3 deviation; D-01 eval still passes
- **REJECT admissions not audited** to MemoryEvent — M2 residual note
- **Edge-anchored context placement** (Lost in the Middle) — in research backlog, not shipped in M3

---

## 8. What did Genesis change about the engineering workflow?

- **Scoped loops** with explicit freeze boundaries per milestone (`.genesis/plan.md`)
- **L4 independent VERIFY** separate from BUILD — gate evidence in `loops/loop-*/gate-evidence.txt`
- **High-risk checkpoint** before M2 PII work (`pre-m2-admission-pii.md`) with rollback plan
- **Context graph invariants** (INV-01 tenant isolation, etc.) checked at verify
- **Append-only deviation log** in `implementation_notes.html`
- **Separation** of D3 baseline Genesis vs CMIS Genesis (D5-002)

**Partial gap:** Formal recovery/rollback not fully exercised (`KICKOFF.md` — recovery checklist incomplete).

---

## 9. What worked well?

- D3 → D4 traceability matrix (`design/README.md`) made every failure actionable
- Productive failure discipline — baseline left naive intentionally
- Milestone regression — each loop re-ran prior milestones (6 → 11 → 16 → 21 → 27 tests)
- Layered PII caught F-01 in eval and security report
- Single Postgres store simplified GDPR delete (M5-T2)
- Fixed eval dataset (`verification/evaluation_dataset.jsonl`) enables baseline comparison

---

## 10. What did not work well?

- **Missing contemporaneous D1/D2 journals** — session dates not recorded; D7 reconstructs from artifacts
- **`productive_failure_report.pdf` absent** — CSV/JSONL substitute; ADRs reference PDF
- **Git checkpoint tag** for pre-M2 recommended but not done
- **Ranking weight tuning** deferred but defaults shipped without empirical sweep
- **Lost in the Middle placement policy** adopted in research but not implemented in context builder
- **Git history** not usable for timeline reconstruction during D7 (command hung / unavailable)

---

## 11. What technical risks remain?

From `verification/security_report.md`, `final_verification.html`, ADR open questions:

1. Deterministic embedder — swap before external deployment
2. HTTP API + JWT enforcement not wired
3. Ranking α/threshold optimality unvalidated beyond fixed eval set
4. Regex PII false negatives/positives — no NER production eval
5. LLM conflict fallback quality — MockLLM in tests only
6. pgvector scale/latency at high memory counts — no load test evidence
7. Consolidation/reflection jobs — partial lifecycle coverage per M4/M5 notes

---

## 12. Second iteration — concrete architectural changes

### 12.1 Replace embedder + add hybrid retrieval

- **Component:** `implementation/src/cmis/retrieval/`, embedder module
- **Why:** D3 A-01 used adversarial MapEmbedder; production embeddings may still rank distractors high; research backlog specifies hybrid dense+BM25 (`design_backlog.md` Component 4)
- **Evidence:** A-01 failure mode; research **Adopt** hybrid fusion
- **Trade-off:** Index complexity, fusion tuning, latency
- **Validation experiment:** Offline precision@k on expanded eval set with real embedder + BM25 baseline vs dense-only

### 12.2 Cross-encoder rerank on top-50

- **Component:** New `ranking/reranker.py` between retrieval and combined_rank
- **Why:** ADR-002 defers LLM rerank for latency; BGE cross-encoder is middle ground
- **Evidence:** ADR-002 Alternative A2 rejected for full LLM; design_backlog prototype BGE
- **Trade-off:** +10–30ms p95 latency
- **Validation:** Threshold sweep + precision@5 on D3 fixture set

### 12.3 Edge-anchored context placement

- **Component:** `context/builder.py` section ordering
- **Why:** Research **Adopt** Lost in the Middle placement; current builder packs by rank/budget only
- **Evidence:** Liu et al. adopted in `research_landscape.md`; not in M3 changes
- **Trade-off:** Prompt template complexity; model-family variance
- **Validation:** 30-case position-sensitivity eval (design_backlog item)

### 12.4 HTTP gateway with JWT tenant binding

- **Component:** New API layer; wire `admin/errors.py` auth paths
- **Why:** D6 deferred; threat model assumes gateway enforcement
- **Evidence:** `security_report.md` residual #2–3
- **Trade-off:** Deployment complexity
- **Validation:** Adversarial test suite against HTTP boundary (extend M5-T1 pattern)

### 12.5 Adaptive relevance threshold

- **Component:** `ranking/ranker.py` policy module
- **Why:** ADR-002 fixed 0.3 may false-abstain or inject junk; marked open in D4
- **Evidence:** G-02 fixed by threshold; no per-user calibration data
- **Trade-off:** Cold-start users lack calibration signal
- **Validation:** A/B on abstention rate vs user satisfaction proxy on held-out queries

---

## 13. Decisions validated by evidence

| Decision | Validation |
|----------|------------|
| ADR-003 query rejection | M2-T1; D3 C-01 eval PASS |
| ADR-004 PII tag + retrieval filter | M2-T2/T3; D3 F-01 eval PASS |
| ADR-002 abstention | M3-T2; G-02 eval PASS |
| ADR-002 importance ranking | M3-T1; A-01 eval PASS |
| ADR-005 supersession | M4-T1/T2; B-01, C-01 eval PASS |
| ADR-001 dual-write + events | M1-T2, M4-T4; audit tests |
| Tenant isolation INV-01 | M1 + M5 100 adversarial queries |
| GDPR erasure | M5-T2; EV-DELETE-01 PASS |

---

## 14. Decisions remaining hypotheses

| Decision | Why still hypothetical |
|----------|------------------------|
| Ranking weights 0.6/0.3/0.1 | No A/B or offline sweep in repo |
| Threshold 0.3 | ADR-002 "D6 validation TBD" — defaults pass fixed eval only |
| ADMIT+TAG vs BLOCK PII policy | Legal review noted in ADR-004; not documented as complete |
| LLM conflict fallback accuracy | MockLLM only in M4-T3 |
| pgvector at scale | No load test |
| Edge-anchored placement | Research adopt, not implemented |
| Hybrid BM25+dense | Research adopt, not implemented |

---

## Research connection (separated)

| Type | Example |
|------|---------|
| **Research-supported insight** | Context is finite (Vaswani); placement matters (Liu); tiered memory (MemGPT); abstention (Self-RAG) |
| **D3 empirical evidence** | A-01, B-01, C-01, F-01, G-02 measured in baseline CSV |
| **Engineering inference** | Combined extraction+admission co-dependent; layered PII needed after F-01 |
| **Final project decision** | ADR-001–006; verified by M1–M5 pytest + D6 eval |

We do **not** claim papers proved CMIS outcomes — only that research motivated design options subsequently tested on our fixed eval set.

---

## Evidence gaps (explicit)

- `experiments/productive_failure_report.pdf` — referenced, not in repo
- `reconstruction/problem_reconstruction.pdf`, `historical_timeline.pdf` — referenced in todo, not in repo
- D1/D2 **session journal dates** — not recorded contemporaneously
- D4 PDF exports (`system_design.pdf`, etc.) — markdown sources exist; PDFs not found
- Git commit history for engineering timeline — unavailable during D7 compilation
- Ranking weight A/B experiments — not run
- Production LLM/embedder behavior — not tested

---

## Journal index

| Date | Focus | File |
|------|-------|------|
| 2026-08-10 | D3 productive failure baseline | `journal/2026-08-10.md` |
| 2026-08-11 | D4 design + D6 verification | `journal/2026-08-11.md` |
| 2026-08-12 | D5 Genesis M1–M5 implementation | `journal/2026-08-12.md` |

## ADR index

| ADR | Scope | Status |
|-----|-------|--------|
| ADR-001–005 | D4 architecture | Accepted 2026-08-11 — preserved |
| ADR-006 | D5/D6 Postgres + pgvector | Accepted 2026-08-12 — added D7 |

---

*This document is the source for `journal/project_retrospective.pdf`.*
