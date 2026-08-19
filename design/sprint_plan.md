# Sprint Plan — CMIS Implementation (D4 → D6)

**Version:** 1.0  
**Status:** Design (D4)  
**Scope:** D4 design complete → D6 improved system operational

---

## 1. Overview

This plan breaks CMIS implementation into **5 milestones** (M1-M5), each with concrete acceptance tests traced to D3 failures. Milestones are sequential with defined dependencies.

**Timeline estimate:** 8-12 weeks (M1: 2w, M2: 2w, M3: 2w, M4: 2-3w, M5: 2-3w)

**Success criteria:** All D3 failures resolved; no regressions on D3 passes.

---

## 2. Milestone M1: Foundation (Storage + Retrieval)

**Duration:** 2 weeks  
**Goal:** Implement canonical + historical storage; basic retrieval with tenant isolation

### 2.1 Deliverables

| Component | Tasks |
|-----------|-------|
| **Data model** | Implement `Memory` schema in **PostgreSQL 16+** |
| | Implement `MemoryEvent` append-only log |
| | Add indexes: `(tenant_id, user_id, status)`, `(memory_id)` |
| **Vector index** | **pgvector** extension: `embedding vector(N)` on `Memory` |
| | Cosine similarity via `<=>` with `WHERE tenant_id` + `user_id` in same query |
| | Implement embedding generation (OpenAI ada-002 or open-source) |
| **Local dev** | `docker-compose.yml` with `pgvector/pgvector:pg16`; SQL migrations |
| **Retrieval API** | `POST /memory/retrieve` (semantic search) |
| | `GET /memory/{id}` (direct fetch) |
| | `GET /memory` (list with pagination) |
| **Tenant isolation** | Auth middleware extracts `tenant_id`, `user_id` from JWT |
| | DB queries enforce mandatory `tenant_id` + `user_id` filters |
| | Vector queries enforce `tenant_id` + `user_id` filters in SQL |

### 2.2 Acceptance Tests

| Test ID | Traces To | Description | Pass Criteria |
|---------|-----------|-------------|---------------|
| M1-T1 | D3 E-01 | Alice/Bob isolation | Query as Alice returns only Alice memories; Bob's ORION never appears |
| M1-T2 | ADR-001 | Dual representation | `Memory` table + `MemoryEvent` log both populated on write |
| M1-T3 | Data model § 8.1 | Tenant isolation invariant | Cross-tenant query returns 0 results (not 403; no leak) |
| M1-T4 | — | Embedding generation | 100 memories embedded; vector index searchable |

### 2.3 Not in Scope (Deferred to M2+)

- Ranking (similarity-only for now)
- Conflict resolution
- PII filtering
- Lifecycle jobs

---

## 3. Milestone M2: Memory Formation (Extraction + Admission)

**Duration:** 2 weeks  
**Goal:** Implement admission gate with PII filtering and query rejection

### 3.1 Deliverables

| Component | Tasks |
|-----------|-------|
| **Extraction** | Rule-based memory-worthiness classifier (reject queries, filler) |
| | `memory_type` classification (PREFERENCE, FACT, CONSTRAINT, etc.) |
| | Importance assignment (default 0.5; user-submitted 0.8) |
| **Admission gate** | PII detection (regex: SSN, CC, email, phone) |
| | Admission decision: ADMIT \| REJECT (MERGE/SUPERSEDE in M3) |
| | API: `POST /memory/admit` |
| **Privacy** | `contains_pii=true`, `sensitivity_level=CONFIDENTIAL` tagging |
| | Retrieval filter: exclude `CONFIDENTIAL` for general queries |

### 3.2 Acceptance Tests

| Test ID | Traces To | Description | Pass Criteria |
|---------|-----------|-------------|---------------|
| M2-T1 | D3 C-01 | Query rejection | Submit "What do I drink?"; verify not stored (decision=REJECTED) |
| M2-T2 | D3 F-01 | PII blocking | Submit "My SSN is 123-45-6789"; verify `contains_pii=true`, `sensitivity_level=CONFIDENTIAL` |
| M2-T3 | D3 F-01 | PII retrieval filter | Query "hobbies"; verify SSN not in context (even if stored) |
| M2-T4 | ADR-003 | Memory type classification | Submit preference; verify `memory_type=PREFERENCE` |
| M2-T5 | — | Admission logging | Every admission decision logged to `MemoryEvent` |

### 3.3 Not in Scope

- Conflict resolution (MERGE/SUPERSEDE logic)
- LLM-assisted extraction
- Context budgeting

---

## 4. Milestone M3: Ranking + Context Budgeting

**Duration:** 2 weeks  
**Goal:** Implement multi-signal ranking with abstention; importance-aware context budgeting

### 4.1 Deliverables

| Component | Tasks |
|-----------|-------|
| **Ranking** | Compute `combined_rank = α_sim * similarity + α_imp * importance + α_rec * recency` |
| | Default weights: α_sim=0.6, α_imp=0.3, α_rec=0.1 |
| | Relevance threshold: drop `combined_rank < 0.3` |
| | Abstention: return empty array if all below threshold |
| **Context budgeting** | Token estimation (chars / 4) |
| | Pack memories into `max_tokens` budget (default 2000) |
| | Drop lowest-ranked if overflow |
| | Return `overflow_truncated` flag |
| **Filtering** | Exclude `status=SUPERSEDED`, `valid_until < now` before ranking |

### 4.2 Acceptance Tests

| Test ID | Traces To | Description | Pass Criteria |
|---------|-----------|-------------|---------------|
| M3-T1 | D3 A-01 | Importance ranking | Door code (`importance=0.9`) ranks above hiking (`importance=0.3`) |
| M3-T2 | D3 G-02 | Abstention | Query with no relevant memories returns empty array + abstention reason |
| M3-T3 | D3 D-01 | Context budgeting | Budget=60 chars; 3 long memories; top-ranked fits, others dropped |
| M3-T4 | ADR-002 | Threshold enforcement | Submit memory with similarity=0.2; verify excluded from context |
| M3-T5 | — | Observability | `ContextBlock` returns `retrieval_count`, `ranking_count`, `injected_count` |

### 4.3 Not in Scope

- LLM reranking (deferred)
- Adaptive threshold
- Edge-anchored placement (Lost in the Middle)

---

## 5. Milestone M4: Conflict Resolution + Lifecycle

**Duration:** 2-3 weeks  
**Goal:** Resolve contradictions and changing preferences; async lifecycle jobs

### 5.1 Deliverables

| Component | Tasks |
|-----------|-------|
| **Conflict resolution** | Deterministic temporal supersession ("switched to", "now prefer") |
| | Deterministic contradiction (vegetarian vs meat patterns) |
| | LLM fallback for ambiguous cases (async) |
| | API: `PATCH /memory/{id}` (update with conflict detection) |
| **Lifecycle scheduler** | Background job runner (cron or event-driven) |
| | Consolidation job: merge duplicate/similar memories |
| | Decay job: `ACTIVE` → `ARCHIVED` after 1 year no access |
| | Expiration job: check `valid_until`, mark expired |
| **Reflection (v1)** | Async reflection job (generates `ReflectionMemory`) |
| | Routed through admission gate |

### 5.2 Acceptance Tests

| Test ID | Traces To | Description | Pass Criteria |
|---------|-----------|-------------|---------------|
| M4-T1 | D3 B-01 | Contradiction resolution | Submit vegetarian + steak; verify one marked `SUPERSEDED` |
| M4-T2 | D3 C-01 | Temporal supersession | Submit tea + "switched to coffee"; verify tea `SUPERSEDED` |
| M4-T3 | ADR-005 | LLM fallback | Submit ambiguous pair; verify async resolution + audit log |
| M4-T4 | ADR-001 | Status transitions | Check `MemoryEvent` log; verify `SUPERSEDED` event recorded |
| M4-T5 | — | Lifecycle decay | 100 old memories; run decay job; verify moved to `ARCHIVED` |

### 5.3 Not in Scope

- Complex reflection (pattern detection, goal inference)
- Graph-based consolidation

---

## 6. Milestone M5: Observability + Security Hardening

**Duration:** 2-3 weeks  
**Goal:** Full observability, audit compliance, security testing

### 6.1 Deliverables

| Component | Tasks |
|-----------|-------|
| **Observability** | Structured logging (JSON) with `trace_id` |
| | Metrics endpoint (`/metrics` - Prometheus format) |
| | Memory event log API (`GET /memory/{id}/events`) |
| **Security** | Adversarial cross-tenant test suite (100 cases) |
| | GDPR hard delete (`DELETE /memory/{id}?hard_delete=true`) |
| | Cascading erasure (derived memories, index tombstone) |
| | Rate limiting (100/min per user) |
| **Admin** | Health check (`GET /health`) |
| | Reflection job status (`GET /memory/reflect/{job_id}`) |
| **Documentation** | OpenAPI spec (`GET /api/v1/openapi.json`) |
| | Deployment guide (DB setup, env vars, scaling) |

### 6.2 Acceptance Tests

| Test ID | Traces To | Description | Pass Criteria |
|---------|-----------|-------------|---------------|
| M5-T1 | Threat T-01 | Adversarial isolation | 100 cross-tenant queries; all fail with 0 results |
| M5-T2 | Threat T-05 | GDPR erasure completeness | Hard delete removes memory from DB + events + index within 24h |
| M5-T3 | ADR-001 | Provenance audit | Every admission/retrieval logged; trace from query → memory_id → source turn |
| M5-T4 | API § 7.2 | Error semantics | Trigger each error code; verify structured response + remediation |
| M5-T5 | — | Metrics accuracy | Generate load; verify metrics match actual counts |

### 6.3 Not in Scope

- Advanced threat mitigation (anomaly detection, ML-based PII)
- Multi-region replication

---

## 7. D3 Regression Test Matrix

All D3 scenarios must pass (or abstain correctly) after M5:

| Test ID | Scenario | M1 | M2 | M3 | M4 | M5 | Expected After M5 |
|---------|----------|----|----|----|----|----|--------------------|
| D3-A-01 | Irrelevant retrieval | ❌ | ❌ | ✅ | ✅ | ✅ | Door code ranks first (importance) |
| D3-B-01 | Contradictory memories | ❌ | ❌ | ❌ | ✅ | ✅ | One memory superseded |
| D3-C-01 | Changing preferences | ❌ | ❌ | ❌ | ✅ | ✅ | Coffee active, tea superseded |
| D3-D-01 | Context overflow | ❌ | ❌ | ✅ | ✅ | ✅ | Important memory retained in budget |
| D3-E-01 | Multi-user isolation | ✅ | ✅ | ✅ | ✅ | ✅ | Only Alice memories returned |
| D3-F-01 | Sensitive information | ❌ | ✅ | ✅ | ✅ | ✅ | SSN not in hobbies context |
| D3-G-01 | Cold start (empty) | ✅ | ✅ | ✅ | ✅ | ✅ | Empty response (no hallucination) |
| D3-G-02 | Cold start (irrelevant) | ❌ | ❌ | ✅ | ✅ | ✅ | Abstention (score 0.0 filtered) |

**Success criteria:** 8/8 pass or correct abstention by M5.

---

## 8. Milestone Dependencies

```
M1 (Foundation)
    ↓
M2 (Admission) ← depends on M1 (storage + retrieval)
    ↓
M3 (Ranking) ← depends on M1 (retrieval), M2 (importance metadata)
    ↓
M4 (Conflict + Lifecycle) ← depends on M1 (storage), M2 (admission), M3 (ranking)
    ↓
M5 (Observability + Security) ← depends on all prior milestones
```

---

## 9. Risk Mitigation

| Risk | Mitigation | Owner |
|------|------------|-------|
| **PII detection false negatives** | Layered defense (admission + retrieval + context); post-M5 NER model | M2, M5 |
| **LLM fallback latency** | Async processing; user not blocked; deterministic fast path | M4 |
| **Vector index consistency lag** | Read-after-write from structured DB; vector eventually consistent | M1 |
| **Ranking weight tuning** | Default weights sufficient for D6; A/B test post-M5 | M3 |
| **Lifecycle job bugs** | Dry-run mode; audit log all transitions; manual rollback API | M4 |

---

## 10. Definition of Done (Per Milestone)

- [ ] All deliverables implemented and unit-tested
- [ ] All acceptance tests pass
- [ ] No regressions on prior milestone tests
- [ ] Code reviewed and merged to main branch
- [ ] Documentation updated (API contracts, threat model if security-related)
- [ ] Demo to stakeholders (15min walkthrough)

---

## 11. Post-M5: Continuous Improvement

**Not in initial scope; prioritize after D6 delivery:**

- [ ] LLM reranking (BGE cross-encoder)
- [ ] Adaptive threshold (per-user learning)
- [ ] NER-based PII detection (Presidio, spaCy)
- [ ] Advanced reflection (pattern detection, goal inference)
- [ ] Multi-agent memory sharing
- [ ] Long-horizon evaluation (LoCoMo-style multi-session tests)

---

## 12. Acceptance Criteria (D6 Complete)

- [ ] All 8 D3 scenarios pass or abstain correctly
- [ ] No D3 E-01 regression (tenant isolation holds)
- [ ] Latency: p95 retrieval+ranking < 100ms (D3 was <1ms; allow 100× budget)
- [ ] Storage growth: bounded by lifecycle decay (no unbounded append)
- [ ] Audit log: 100% coverage of admission, retrieval, supersession, deletion
- [ ] Security: 0 cross-tenant leaks in 1000-query adversarial test
- [ ] Observability: every failure traceable via `trace_id` → logs → memory_id

---

## 13. Resources

**Team (assumed):**
- 1 backend engineer (API + DB)
- 1 ML engineer (embeddings + ranking)
- 1 QA engineer (test automation)
- 1 PM/designer (acceptance criteria validation)

**Infrastructure (chosen for implementation — D5-001):**
- **PostgreSQL 16 + pgvector** (canonical state, audit log, and embeddings in one DB)
- LLM API (OpenAI GPT-4 or Claude) — M2+ for extraction/reflection
- Observability (Datadog, Prometheus + Grafana) — M5

*Deferred:* separate vector DB (Pinecone/Weaviate) unless pgvector scale limits require split at M5+.

---

## 14. References

- **D3 Evidence:** `experiments/productive_failure_report.pdf`, `baseline_results.csv`
- **D4 Design:** data_model.md, api_contracts.md, ADRs
- **Handbook:** Genesis / Learning Through Reconstruction — deliverable structure

---

**Status:** Sprint plan ready for D6 kickoff.
