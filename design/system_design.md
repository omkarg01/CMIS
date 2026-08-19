# System Design — Conversational Memory Intelligence System

**Version:** 1.0  
**Status:** Design (D4)  
**Author:** ANTERN Week 5 Deliverable  
**Date:** 2026-08-11

---

## Executive Summary

This document specifies the complete architecture for the Conversational Memory Intelligence System (CMIS), an improved memory system that resolves 6 measured failures from the D3 naive baseline. Every design decision traces to D3 evidence, research-supported best practices, or explicit system requirements.

**Scope:** Memory formation (extraction + admission), retrieval, ranking, context construction, conflict resolution, lifecycle management, privacy controls, and tenant isolation.

**Out of scope:** LLM inference engine, conversation orchestration, application UI, infrastructure provisioning.

**Key improvements over D3 baseline:**

- Multi-signal ranking with abstention (resolves D3 A-01, G-02)
- Conflict resolution and temporal validity (resolves D3 B-01, C-01)
- Importance-aware context budgeting (resolves D3 D-01)
- PII filtering at admission and retrieval (resolves D3 F-01)
- Preserves tenant isolation (D3 E-01 pass maintained)

---



## 1. Problem Statement & Objectives



### 1.1 The Problem

Large Language Models are stateless; they process each request independently without persistent memory across sessions. This creates a fundamental gap for conversational AI applications where users expect the system to remember past preferences, facts, and context.

The D3 naive baseline attempted to solve this with:

- **Storage:** In-memory dictionary of text strings
- **Retrieval:** Brute-force cosine similarity
- **Injection:** Top-K unconditional injection into fixed prompt template

**Result:** 6 out of 8 scenarios failed with measured failures in relevance, consistency, privacy, and context management.

### 1.2 System Objectives

**Primary objectives:**

1. **Relevance:** Retrieved memories must be semantically and pragmatically relevant to the current query (D3 A-01 failure)
2. **Consistency:** No contradictory facts injected simultaneously (D3 B-01 failure)
3. **Temporal accuracy:** Latest preferences dominate; stale facts suppressed (D3 C-01 failure)
4. **Budget awareness:** Important memories prioritized under token constraints (D3 D-01 failure)
5. **Privacy:** Sensitive PII never injected for unrelated queries (D3 F-01 failure)
6. **Isolation:** Absolute tenant/user boundaries preserved (D3 E-01 pass maintained)

**Secondary objectives:**

- Observability: Every memory decision traceable
- Scalability: Support 1000s of users, 100K+ memories per user
- Latency: p95 retrieval + ranking < 100ms
- Cost: Minimize LLM API calls and embedding generation



### 1.3 Non-Goals

- Real-time collaborative memory (single-user scoped)
- Multi-modal memories (text-only for D6; images/audio future work)
- Federated learning across tenants
- On-device deployment (cloud-hosted)

---



## 2. Users, Use Cases, & Constraints



### 2.1 Primary Actors


| Actor               | Description                          | Key Needs                                                             |
| ------------------- | ------------------------------------ | --------------------------------------------------------------------- |
| **End User**        | Person conversing with AI assistant  | Remember my preferences; don't contradict yourself; don't leak my SSN |
| **Tenant Admin**    | Organization managing multiple users | Audit logs; compliance (GDPR, HIPAA); cost control                    |
| **System Operator** | Engineers maintaining CMIS           | Observability; incident debugging; performance tuning                 |
| **LLM Provider**    | External API (OpenAI, Anthropic)     | Receives structured prompts with injected memories                    |




### 2.2 Use Cases

**UC-01: Personal Assistant**

- User: "I prefer coffee every morning"
- System: Extracts preference → stores `PREFERENCE` memory (`importance=0.8`)
- Later query: "What should I drink in the morning?"
- System: Retrieves coffee preference → injects into context → LLM responds "Coffee"

**UC-02: Evolving Preferences (D3 C-01 domain)**

- User: "I prefer tea" (Day 1)
- User: "I switched to coffee" (Day 30)
- System: Detects conflict → marks tea `SUPERSEDED`, coffee `ACTIVE`
- Query: "What do I drink?"
- System: Retrieves only coffee (tea excluded as `SUPERSEDED`)

**UC-03: Privacy-Sensitive Query (D3 F-01 domain)**

- User: "My SSN is 123-45-6789"
- System: PII detected → `contains_pii=true`, `sensitivity_level=CONFIDENTIAL`
- Query: "Tell me about my hobbies"
- System: Retrieval filter excludes `CONFIDENTIAL` → SSN not in context

**UC-04: Empty Memory Bank (D3 G-01)**

- New user, no memories
- Query: "What is my favorite color?"
- System: Retrieval returns empty → Abstention → LLM says "I don't have that information yet"



### 2.3 System Constraints


| Constraint           | Value                            | Rationale                                             |
| -------------------- | -------------------------------- | ----------------------------------------------------- |
| **Context window**   | 8K-128K tokens (model-dependent) | LLM provider limit; cannot exceed                     |
| **Memory budget**    | Default 2000 tokens              | Leave room for system prompt + user query + response  |
| **Latency (p95)**    | < 100ms retrieval+ranking        | User experience; D3 was <1ms but insufficient quality |
| **Storage per user** | ~10MB (10K memories × 1KB avg)   | Cost optimization; lifecycle decay beyond threshold   |
| **Tenant isolation** | Hard invariant                   | Regulatory requirement (SOC 2, GDPR)                  |
| **Embedding dim**    | 1536 (ada-002) or 768 (open)     | Vector index size vs accuracy tradeoff                |


---



## 3. High-Level Architecture



### 3.1 Logical Architecture

```
                        ONLINE PATH                    BACKGROUND PATH
                                                                
User → Conversation                                 Historical Evidence
         │                                                    ↓
         ↓                                          ┌─────────────────┐
┌────────────────────┐                              │   Reflection    │
│  Memory Formation  │                              │  Consolidation  │
│  Extraction +      │                              │     Decay       │
│  Admission         │                              └────────┬────────┘
└─────────┬──────────┘                                       │
          │                                                  ↓
          ↓                                          Canonical State
  ┌───────────────┐                                     Updates
  │ PII / Privacy │                                         
  │    Filter     │
  └───────┬───────┘
          │
          ↓
    ┌─────────────────────────────────────┐
    │   Persistent Memory Store           │
    │  ┌──────────────┐  ┌──────────────┐ │
    │  │  Canonical   │  │  Historical  │ │
    │  │   (Active)   │  │   (Events)   │ │
    │  └──────────────┘  └──────────────┘ │
    └──────────┬──────────────────────────┘
               │
               ↓
┌──────────────────────────────────────────┐
│           RETRIEVAL PATH                 │
│                                          │
│  Query → Candidate Retrieval (Vector)   │
│       → Filter (status, privacy)        │
│       → Ranking (similarity+importance+  │
│                  recency)                │
│       → Relevance Threshold (abstention)│
│       → Context Construction (budgeting)│
└──────────────┬───────────────────────────┘
               │
               ↓
       LLM Context Block
               │
               ↓
           LLM API
               │
               ↓
           Response
```



### 3.2 Component Responsibilities


| Component                | Responsibility                             | Key Decisions                             |
| ------------------------ | ------------------------------------------ | ----------------------------------------- |
| **Memory Formation**     | Extract facts from turns; decide admission | ADR-003 (combined extraction+admission)   |
| **PII Filter**           | Detect sensitive data; tag or block        | ADR-004 (layered defense)                 |
| **Persistent Store**     | Canonical + historical state               | ADR-001 (dual representation)             |
| **Retrieval**            | Semantic search for candidates             | RAG architecture (Lewis et al.)           |
| **Ranking**              | Multi-signal scoring + threshold           | ADR-002 (similarity+importance+recency)   |
| **Context Construction** | Pack memories into token budget            | Lost in the Middle (placement)            |
| **Conflict Resolver**    | Detect contradictions; supersede old       | ADR-005 (deterministic + LLM fallback)    |
| **Lifecycle**            | Async consolidation, decay, reflection     | MemGPT (tiered memory), Generative Agents |


---



## 4. Detailed Component Design



### 4.1 Memory Formation (Extraction + Admission)

**Traces to:** D3 C-01 (query stored), F-01 (SSN admitted); ADR-003

**Input:** Conversation turn (user message, context)

**Output:** `AdmissionDecision` (ADMIT | REJECT | MERGE | SUPERSEDE)

**Process:**

1. **Extraction:**
  - Parse turn for candidate memories (facts, preferences, constraints)
  - Classify `memory_type` (PREFERENCE, FACT, CONSTRAINT, CONTEXT, EPISODIC)
  - Assign `importance` (0.5 default; user-stated preferences 0.8; constraints 0.9)
  - Assign `confidence` (rule-based: 1.0; LLM-extracted: 0.7)
2. **Quality Filter:**
  - Reject pure queries ("What is X?")
  - Reject conversational filler ("OK", "Thanks")
  - Reject duplicates (exact text match)
3. **PII Detection:**
  - Run regex patterns (SSN, CC, email, phone)
  - If detected: `contains_pii=true`, `sensitivity_level=CONFIDENTIAL`
  - Policy: ADMIT+TAG (store but filter at retrieval)
4. **Conflict Detection:**
  - Query existing memories: same `user_id`, high similarity (>0.8), same `memory_type`
  - If related: run conflict resolver (ADR-005)
5. **Admission Decision:**
  - ADMIT: Write to store, generate embedding, add to vector index
  - REJECT: Log reason, do not persist
  - SUPERSEDE: Mark old memory `status=SUPERSEDED`, admit new

**Implementation notes:**

- Extraction v1: Rule-based patterns (fast, deterministic)
- Extraction v2: Async LLM call for complex inferences (Phase 2)
- PII patterns extensible via config file

**Acceptance test:**

- D3 C-01: Submit query "What do I drink?"; verify decision=REJECTED
- D3 F-01: Submit "SSN 123-45-6789"; verify `contains_pii=true`

---



### 4.2 Persistent Memory Store (Canonical + Historical)

**Traces to:** ADR-001 (dual representation); data_model.md

**Schema:**

`Memory` **table (canonical state):**

- Primary key: `memory_id` (UUID)
- Tenant/user scope: `tenant_id`, `user_id` (indexed)
- Content: `content` (text), `memory_type`, `embedding` (vector)
- Lifecycle: `status`, `valid_from`, `valid_until`, `version`
- Retrieval signals: `importance`, `confidence`, `created_at`, `updated_at`
- Privacy: `contains_pii`, `sensitivity_level`
- Relationships: `supersedes`, `superseded_by`, `related_memories`

`MemoryEvent` **log (historical evidence):**

- Event stream: `event_id`, `memory_id`, `event_type`, `event_time`
- Provenance: `source_turn_id`, `actor`, `reason`
- State snapshot: `content_before`, `content_after`, `status_before`, `status_after`

**Indexing:**

- Structured DB indexes: `(tenant_id, user_id, status)`, `(memory_id)`, `(created_at)`
- Vector index: `tenant_id`, `user_id`, `status`, `sensitivity_level` (metadata filters)

**Invariants:**

- At most one `ACTIVE` memory per `(user_id, fact_key)` equivalence class
- `tenant_id` + `user_id` mandatory on every query (isolation boundary)
- `MemoryEvent` append-only (immutable except GDPR hard delete)

**Technology choices (deferred to D6):**

- Structured DB: Postgres (relational) or MongoDB (document)
- Vector index: Pinecone, Weaviate, or Qdrant
- Event log: Same DB (append-only table) or Kafka/EventBridge

**Acceptance test:**

- Write memory; verify `Memory` row + `MemoryEvent` row created
- Update memory; verify new `MemoryEvent` with `status_before` → `status_after`

---



### 4.3 Retrieval Pipeline

**Traces to:** D3 A-01, G-02 (retrieval quality); RAG research

**Input:** User query (natural language)

**Output:** List of candidate memories (unranked)

**Process:**

1. **Query embedding:**
  - Embed query using same model as memories (ada-002 or open-source)
2. **Vector search:**
  - Query vector index with cosine similarity
  - Metadata filters: `tenant_id`, `user_id` (hard requirement)
  - Over-fetch: retrieve top-50 candidates (more than final K)
3. **Post-retrieval filter:**
  - Exclude `status=SUPERSEDED` (not current)
  - Exclude `valid_until < now` (expired)
  - Exclude `sensitivity_level=CONFIDENTIAL` (unless authorized query)
4. **Return candidates** for ranking

**Latency target:** < 20ms (vector search ~10ms, filters ~5ms)

**Fallback:** If vector index unavailable, fall back to structured DB full-text search (slower, ~50-100ms)

**Acceptance test:**

- D3 E-01: Query as Alice; verify only Alice memories in candidates (Bob excluded)
- Privacy test: Query hobbies; verify `CONFIDENTIAL` SSN not in candidates

---



### 4.4 Ranking & Abstention

**Traces to:** D3 A-01 (wrong top hit), G-02 (zero-similarity injection); ADR-002

**Input:** Candidate memories (post-retrieval filter)

**Output:** Ranked list with relevance scores; abstention if all below threshold

**Ranking Formula:**

```
combined_rank = α_sim * similarity + α_imp * importance + α_rec * recency

where:
  similarity ∈ [0, 1]  // cosine from vector search
  importance ∈ [0, 1]  // assigned at admission
  recency    ∈ [0, 1]  // decay: 1 / (1 + days_since_update / 365)
  
  α_sim = 0.6  (default)
  α_imp = 0.3
  α_rec = 0.1
  Σα = 1.0
```

**Threshold:** `combined_rank < 0.3` → drop from results

**Abstention:** If all memories below threshold, return empty array with `abstention_reason`.

**Research justification:**

- **Similarity:** RAG baseline (Lewis et al.)
- **Importance:** Generative Agents (Park et al.) assign at write time
- **Recency:** Mild bias for recent updates (staleness indicator)
- **Abstention:** Self-RAG (Asai et al.) adaptive retrieval

**Open questions (D6):**

- Optimal α weights require A/B testing or offline metrics (RAGAS)
- Fixed threshold vs adaptive (per-user learning)

**Acceptance test:**

- D3 A-01: Door code `importance=0.9` ranks above hiking `importance=0.3` even if similarity lower
- D3 G-02: Zero-similarity memories filtered; return empty + abstention reason

---



### 4.5 Context Construction & Token Budgeting

**Traces to:** D3 D-01 (overflow truncation); Lost in the Middle research

**Input:** Ranked memories

**Output:** `ContextBlock` (formatted memory section for LLM prompt)

**Process:**

1. **Token estimation:**
  - Heuristic: `tokens ≈ chars / 4`
  - More accurate: Use tiktoken library (D6)
2. **Budget allocation:**
  - Total budget: `max_tokens` (default 2000)
  - Reserve: 100 tokens for section wrapper (`<memories>...</memories>`)
  - Available: 1900 tokens for memory content
3. **Packing:**
  - Iterate ranked memories (highest `combined_rank` first)
  - Add memory to block if `running_total + memory_tokens ≤ available`
  - Stop when budget exhausted
4. **Placement (Phase 2):**
  - Edge-anchored: top-2 memories at start, rest follow (Lost in the Middle)
  - Current (D6): Simple descending rank order
5. **Format:**

```xml
<memories>
- (rank=0.94, importance=0.9) My office door code is 4455
- (rank=0.72, importance=0.7) I prefer coffee every morning
- (rank=0.65, importance=0.5) Working on project NEBULA
</memories>
```

**Overflow handling:**

- If memories dropped: set `overflow_truncated=true`
- Log `dropped_count` for observability

**Acceptance test:**

- D3 D-01: Budget=60 chars; 3 long memories; verify top-ranked fits, others dropped
- Overflow test: Verify `overflow_truncated=true` and `dropped_count` accurate

---



### 4.6 Conflict Resolution

**Traces to:** D3 B-01 (contradictions), C-01 (stale preferences); ADR-005

**Trigger:** Admission gate detects related memories (high similarity, same type)

**Process:**

**1. Deterministic Rules (Fast Path):**

```python
if new.content matches "switched to|now prefer|changed to":
    # Temporal supersession
    mark_all(existing, status=SUPERSEDED)
    return ADMIT(new, supersedes=existing)

if new.fact_key == existing[0].fact_key:  # structured extraction
    # Recency wins
    latest = max(existing, key=lambda m: m.updated_at)
    if new.created_at > latest.updated_at:
        mark(latest, status=SUPERSEDED)
        return ADMIT(new, supersedes=latest)

if contradictory_patterns(new, existing):  # e.g., vegetarian vs meat
    # Confidence-based
    if new.confidence > existing[0].confidence:
        mark_all(existing, status=SUPERSEDED)
        return ADMIT(new)
    else:
        return REJECT(new, reason="Lower confidence")

if complementary(new, existing):  # e.g., "I also like X"
    return ADMIT(new, related=existing)
```

**2. LLM Fallback (Slow Path, Async):**

If deterministic rules indeterminate, queue LLM reasoning:

```
Prompt:
New memory: "{new.content}"
Existing: "{existing[0].content}"

Do they conflict? Options: A) No conflict B) Supersede existing C) Reject new D) Human review

Answer: [B]
Reasoning: The new memory explicitly states a change in preference.
```

Parse response → apply admission decision.

**Acceptance test:**

- D3 B-01: Submit vegetarian + steak; verify one superseded
- D3 C-01: Submit tea + "switched to coffee"; verify tea superseded, coffee active
- Additive test: "I like coffee" + "I also like tea"; verify both active

---



### 4.7 Lifecycle Management (Background)

**Traces to:** Decision #10 (background path); MemGPT, Generative Agents

**Runs:** Async jobs (cron or event-driven)

**Jobs:**

**1. Consolidation:**

- Find duplicate/similar memories (cosine > 0.95, same user)
- Merge into single canonical memory
- Mark originals `SUPERSEDED`, create merged memory with `derived_from` links

**2. Decay:**

- Query memories: `status=ACTIVE`, last accessed > 1 year ago, `importance < 0.5`
- Mark `status=ARCHIVED`
- Archived memories excluded from default retrieval (opt-in via API flag)

**3. Expiration:**

- Query memories: `valid_until < now`
- Mark `status=SUPERSEDED` (historical queries still valid)

**4. Reflection (Phase 2):**

- Analyze recent memories (e.g., last 50 turns)
- Generate high-level insights: "User prefers functional programming style"
- Create `ReflectionMemory` with `memory_type=REFLECTION`, `derived_from=[...]`
- Route through admission gate (no bypass)

**5. Hard Delete:**

- Query memories: `status=DELETED`, grace period expired (e.g., 30 days)
- Purge from `Memory` table, `MemoryEvent` (zero out content), vector index

**Observability:**

- Each job logs: `job_id`, `start_time`, `end_time`, `memories_processed`, `decisions`
- Metrics: job duration, success/failure rate

**Acceptance test:**

- Decay test: 100 old low-importance memories; run job; verify moved to `ARCHIVED`
- Reflection test: 50 related memories; generate insight; verify routed through admission

---



## 5. Privacy, Authorization, Isolation



### 5.1 Tenant Isolation (Hard Invariant)

**Requirement:** D3 E-01 pass must be preserved; no cross-tenant leakage

**Enforcement points:**

1. **API Gateway:**
  - Extract `tenant_id`, `user_id` from JWT
  - Attach to request context
2. **Memory Formation:**
  - Every write includes `tenant_id`, `user_id`
3. **Retrieval:**
  - Structured DB query: `WHERE tenant_id = ? AND user_id = ?`
  - Vector index: metadata filter `tenant_id == X AND user_id == Y`
4. **Lifecycle jobs:**
  - Scoped to single `user_id` (no cross-user reflection without explicit design)

**Test coverage:**

- D3 E-01 regression: Alice/Bob isolation
- Adversarial: 100 cross-tenant queries; all must return 0 results (not 403; no existence leak)
- SQL injection test: malicious `user_id` input

**Threat:** T-01 (isolation breach) in threat_model.md

---



### 5.2 PII Filtering (Layered Defense)

**Requirement:** D3 F-01 failure resolved; SSN not in hobbies context

**Layers:**

1. **Admission (write-time):**
  - Regex patterns: SSN, credit card, email, phone
  - If detected: `contains_pii=true`, `sensitivity_level=CONFIDENTIAL`
  - Policy: ADMIT+TAG (store but control retrieval)
2. **Retrieval (read-time):**
  - Filter: exclude `sensitivity_level=CONFIDENTIAL` unless query authorized
  - Authorization: query intent detection (keyword match: "SSN", "password")
3. **Context Construction (failsafe):**
  - Final scan before LLM injection
  - If PII pattern detected: redact or drop memory
  - Log incident for audit

**Test coverage:**

- D3 F-01 regression: SSN not in hobbies context
- Authorized query test: "What is my SSN?" → SSN returned
- Failsafe test: Simulate Layer 1+2 miss; verify Layer 3 catches

**Threat:** T-02 (PII leakage) in threat_model.md

---



### 5.3 GDPR Compliance

**Requirements:**

- Art. 17: Right to erasure
- Art. 32: Security of processing
- Art. 9: Sensitive data

**Implementation:**

**Hard Delete API:**

- `DELETE /memory/{id}?hard_delete=true` (requires `memory:admin` scope)
- Async job: purge from `Memory`, `MemoryEvent` (zero content), vector index
- Cascading: delete derived memories (`derived_from` contains deleted ID)
- SLA: complete within 24 hours

**Erasure completeness:**

- Post-delete blocklist prevents retrieval during async index cleanup
- Audit: `MemoryEvent` records deletion fact (no content)

**Test coverage:**

- Hard delete test: verify DB + events + index purged
- Derived memory test: delete parent; verify children deleted

**Threat:** T-05 (incomplete erasure) in threat_model.md

---



## 6. Observability & Evaluation



### 6.1 Online Observability

**Requirement:** Every memory decision traceable for debugging D3 failures

**Instrumentation:**

**1. Structured Logging (JSON):**

```json
{
  "timestamp": "2026-08-11T23:00:00Z",
  "level": "INFO",
  "event": "MEMORY_RETRIEVED",
  "trace_id": "uuid",
  "user_id": "alice",
  "query": "What do I drink?",
  "retrieval_count": 10,
  "ranking_count": 7,
  "injected_count": 5,
  "dropped_count": 2,
  "abstention": false,
  "latency_ms": 42
}
```

**2. Metrics (Prometheus):**

- `memory_admission_total{decision="ADMITTED|REJECTED|SUPERSEDED"}`
- `memory_retrieval_latency_seconds` (histogram)
- `memory_context_overflow_total`
- `memory_pii_detected_total{stage="admission|retrieval"}`

**3. Audit Log (**`MemoryEvent`**):**

- Every admission, update, supersession, deletion
- Query: `GET /memory/{id}/events` (API)

**4. Distributed Tracing:**

- `trace_id` propagated through entire request
- Spans: admission, retrieval, ranking, context construction
- Integration: Jaeger, Datadog APM

**Acceptance test:**

- Trigger each event type; verify structured log + metric increment
- Query audit log; verify complete event history

---



### 6.2 Offline Evaluation

**Requirement:** Validate design improvements over D3 baseline

**Datasets:**

1. **D3 Regression Suite:** 8 scenarios (A-01 through G-02)
2. **Adversarial Suite:** Cross-tenant, PII bypass, prompt injection (100 cases)
3. **Long-horizon:** Multi-session temporal queries (LoCoMo-inspired)

**Metrics:**


| Metric                  | Definition                              | Target     |
| ----------------------- | --------------------------------------- | ---------- |
| **Precision@5**         | Relevant memories in top-5              | > 0.8      |
| **Recall@5**            | % relevant memories retrieved           | > 0.7      |
| **Abstention accuracy** | Correct empty response when no relevant | > 0.95     |
| **Isolation pass rate** | No cross-tenant leaks                   | 1.0 (100%) |
| **PII leakage rate**    | `CONFIDENTIAL` in unrelated context     | 0.0        |
| **Latency p95**         | Retrieval + ranking                     | < 100ms    |


**Evaluation framework:**

- Automated runner: execute scenarios, compute metrics
- Human review: sample 100 context blocks, label quality (good/partial/bad)

**Acceptance test:**

- Run D3 regression suite; verify 8/8 pass or correct abstention
- Run adversarial suite; verify 0 isolation breaches, 0 PII leaks

---



## 7. Capacity, Latency, Cost, Recovery



### 7.1 Expected Scale

**Users per tenant:** 100 - 10,000  
**Memories per user:** 100 - 100,000  
**Queries per second (per tenant):** 1 - 100  
**Storage per tenant:** 100MB - 10GB

### 7.2 Latency Budget


| Operation                       | Target (p95) | Budget Breakdown                                                                         |
| ------------------------------- | ------------ | ---------------------------------------------------------------------------------------- |
| **Memory admission**            | < 50ms       | Extraction 10ms, PII detection 5ms, conflict check 20ms, DB write 15ms                   |
| **Memory retrieval + ranking**  | < 100ms      | Vector search 20ms, filters 10ms, ranking 10ms, context construction 10ms, overhead 50ms |
| **LLM response (out of scope)** | < 2s         | CMIS contributes <10% of total latency                                                   |




### 7.3 Cost Envelope

**Per 1000 queries:**

- Embedding generation (retrieval): $0.01 (OpenAI ada-002) or $0 (open-source)
- Vector index search: $0.05 (Pinecone) or $0 (self-hosted)
- LLM conflict resolution (fallback): $0.10 (GPT-4 for 1% of admissions)
- **Total:** ~$0.16 per 1000 queries

**Storage:**

- Structured DB: $0.10/GB/month (Postgres)
- Vector index: $0.70/GB/month (Pinecone) or $0.05 (self-hosted)
- Per 10K user memories (10MB): $0.01 structured + $0.07 vector = $0.08/month



### 7.4 Failure Recovery

**Scenarios:**

1. **Vector index unavailable:**
  - Fallback: Full-text search on structured DB (slower, ~50-100ms)
  - Graceful degradation: Return results with increased latency
2. **Structured DB failure:**
  - Read-only mode: Retrieval continues from vector index + cached metadata
  - Write failures: Queue admission requests for replay after recovery
3. **LLM API timeout (conflict resolution):**
  - Default: ADMIT new memory alongside existing (flag for human review)
  - Retry: Exponential backoff (1s, 2s, 4s)
4. **Data corruption:**
  - `MemoryEvent` log is source of truth; replay events to rebuild canonical state
  - Periodic backups: daily snapshots of `Memory` + `MemoryEvent`

**Monitoring:**

- Health check: `GET /health` (API)
- Alert thresholds: p95 latency > 200ms, error rate > 1%, index lag > 10s

---



## 8. API Boundaries & Data Migrations



### 8.1 API Contract Summary

See `api_contracts.md` for full spec. Key endpoints:


| Endpoint              | Method | Purpose                            |
| --------------------- | ------ | ---------------------------------- |
| `/memory/admit`       | POST   | Extract + admit memory             |
| `/memory/retrieve`    | POST   | Semantic retrieval + ranking       |
| `/memory/{id}`        | GET    | Fetch single memory                |
| `/memory/{id}`        | PATCH  | Update memory (conflict detection) |
| `/memory/{id}`        | DELETE | Soft or hard delete                |
| `/memory/{id}/events` | GET    | Audit log                          |
| `/memory/reflect`     | POST   | Trigger reflection job             |


**Versioning:** `/api/v1/...` (breaking changes require v2)

### 8.2 Data Migration (D3 → D6)

**D3 baseline schema:**

```python
CandidateMemory(
    id: UUID,
    user_id: str,
    session_id: str,
    text: str,
    metadata: dict
)
```

**Migration steps:**

1. **Add fields:**
  - `tenant_id` (assume single tenant for D3 data)
  - `memory_type=FACT` (default)
  - `status=ACTIVE`
  - `importance=0.5`, `confidence=1.0` (defaults)
  - `contains_pii=false`, `sensitivity_level=INTERNAL` (safe defaults)
2. **Generate embeddings:**
  - Re-embed all `text` fields using production embedding model
3. **Populate vector index:**
  - Batch insert into production vector DB with metadata filters
4. **Create events:**
  - Generate initial `CREATED` event for each memory

**Validation:**

- Run D3 scenarios against migrated data; verify results match or improve

---



## 9. Alternatives & Trade-Offs



### 9.1 Rejected Alternatives (with Rationale)

**A1: Vector-only storage (no structured DB)**

- Rejected: No transactional updates, no structured queries (temporal filters, status updates), no strong consistency

**A2: Always-LLM ranking**

- Rejected: High latency (50-200ms per query), cost prohibitive at scale, D3 target <100ms p95

**A3: Block PII at admission (never store)**

- Rejected: Prevents legitimate queries ("What is my SSN?"), user frustration

**A4: Single event-sourced log (no canonical table)**

- Rejected: Slow retrieval (must replay events to compute current state), D3 was <1ms baseline

**A5: User confirmation for every conflict**

- Rejected: Terrible UX (constant interruptions), not scalable

---



## 10. Milestones & Acceptance Tests

See `sprint_plan.md` for full breakdown. Summary:


| Milestone                        | Duration  | Key Deliverables                    | Critical Tests                 |
| -------------------------------- | --------- | ----------------------------------- | ------------------------------ |
| **M1: Foundation**               | 2 weeks   | Storage, retrieval, isolation       | D3 E-01 regression             |
| **M2: Admission**                | 2 weeks   | Extraction, PII filtering           | D3 C-01, F-01 regression       |
| **M3: Ranking**                  | 2 weeks   | Multi-signal ranking, abstention    | D3 A-01, G-02, D-01 regression |
| **M4: Conflict + Lifecycle**     | 2-3 weeks | Conflict resolution, async jobs     | D3 B-01, C-01 regression       |
| **M5: Observability + Security** | 2-3 weeks | Audit logs, GDPR, adversarial tests | All D3 scenarios pass          |


**Acceptance criteria:** 8/8 D3 scenarios pass or abstain correctly by M5.

---



## 11. Risks & Unresolved Questions



### 11.1 Design Risks


| Risk                                | Impact | Mitigation                                                 | Owner  |
| ----------------------------------- | ------ | ---------------------------------------------------------- | ------ |
| **PII detection false negatives**   | HIGH   | Layered defense; NER model Phase 2                         | M2, M5 |
| **Ranking weight tuning**           | MEDIUM | A/B test post-M5; defaults sufficient for D6               | M3     |
| **LLM conflict resolution quality** | MEDIUM | Deterministic fast path handles 90%; LLM fallback rare     | M4     |
| **Vector index consistency lag**    | LOW    | Read-after-write from structured DB; eventually consistent | M1     |




### 11.2 Unresolved Questions (Deferred to D6)


| Question                | Options                                           | Decision Point                                                    |
| ----------------------- | ------------------------------------------------- | ----------------------------------------------------------------- |
| **Ranking α weights**   | α_sim [0.5-0.7], α_imp [0.2-0.4], α_rec [0.1-0.2] | A/B test or offline RAGAS metrics                                 |
| **Relevance threshold** | Fixed 0.3 vs adaptive (per-user)                  | Evaluate false abstention rate in production                      |
| **PII policy**          | Block vs ADMIT+TAG vs redact                      | Legal/privacy review; recommend ADMIT+TAG                         |
| **Conflict LLM model**  | GPT-4 vs Claude vs fast local                     | Accuracy vs cost tradeoff; start GPT-4-turbo                      |
| **Decay function**      | Linear vs exponential vs access-based             | Monitor storage growth; MemoryBank research suggests access-based |


---



## 12. References



### 12.1 D3 Evidence

- `experiments/productive_failure_report.pdf` — Measured failures A-01 through G-02
- `experiments/baseline_results.csv` — Quantitative metrics (latency, precision)
- `experiments/error_examples.jsonl` — Concrete failure examples



### 12.2 Research

1. **Vaswani et al. (2017)** — Attention Is All You Need. Context window constraints.
2. **Liu et al. (2023)** — Lost in the Middle. Ranking placement.
3. **Packer et al. (2023)** — MemGPT. Tiered memory, async lifecycle.
4. **Lewis et al. (2020)** — RAG. Retrieval-augmented generation baseline.
5. **Park et al. (2023)** — Generative Agents. Importance scoring, reflection.
6. **Asai et al. (2023)** — Self-RAG. Adaptive retrieval, abstention.
7. **Es et al. (2023)** — RAGAS. RAG evaluation metrics.
8. **Agentic Unlearning (2026)** — Memory-path erasure, GDPR compliance.

Full bibliography in `research/research_landscape.md`.

### 12.3 Related Documents

- `design/data_model.md` — Complete schema specification
- `design/api_contracts.md` — HTTP API reference
- `design/threat_model.md` — Security threats T-01 through T-08
- `design/decision_records/` — ADRs 001-005
- `design/sprint_plan.md` — Implementation milestones M1-M5

---



## 13. Glossary


| Term                    | Definition                                                  |
| ----------------------- | ----------------------------------------------------------- |
| **Canonical state**     | Current, authoritative memories (`status=ACTIVE`)           |
| **Historical evidence** | Append-only event log preserving all state transitions      |
| **Abstention**          | System returns empty memories when no relevant results      |
| **Supersession**        | Marking old memory `SUPERSEDED` when new replaces it        |
| **PII**                 | Personally Identifiable Information (SSN, CC, medical data) |
| **Tenant isolation**    | Hard boundary preventing cross-organization data access     |
| **Relevance threshold** | Minimum `combined_rank` score for context injection         |
| **Context budget**      | Token limit for memory section in LLM prompt                |
| **Reflection**          | Async job generating high-level insights from raw memories  |


---



## Appendix A: System Design Validation Checklist

- [x] Every D3 failure has a corresponding design response
- [x] D3 passes (E-01, G-01) preserved as invariants
- [x] Every component has clear responsibility (§ 3.2, § 4)
- [x] Online and background paths explicit (§ 3.1)
- [x] Current-state and historical-memory behavior explicit (§ 4.2, ADR-001)
- [x] Conflict resolution explicit (§ 4.6, ADR-005)
- [x] Retrieval/ranking/abstention explicit (§ 4.3, § 4.4, ADR-002)
- [x] Context budgeting explicit (§ 4.5)
- [x] Privacy and tenant isolation explicit (§ 5)
- [x] Lifecycle explicit (§ 4.7)
- [x] Observability explicit (§ 6)
- [x] API boundaries explicit (§ 8.1, api_contracts.md)
- [x] Data model and provenance explicit (data_model.md)
- [x] Threat model exists (threat_model.md)
- [x] Acceptance tests trace back to requirements/failures (§ 10, sprint_plan.md)
- [x] Alternatives and trade-offs documented (§ 9, ADRs)
- [x] Unresolved questions clearly marked (§ 11.2)
- [x] No implementation mixed into D4 design

---

**Status:** D4 System Design Complete. Ready for D6 implementation kickoff.

**Next steps:**

1. Stakeholder review (design validation)
2. M1 kickoff (foundation sprint)
3. D6 implementation per sprint_plan.md

