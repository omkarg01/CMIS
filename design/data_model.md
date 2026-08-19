# Data Model — Conversational Memory Intelligence System

**Version:** 1.0  
**Status:** Design (D4)  
**Traces to:** D3 productive failure report; Components 1–10 research scan

---

## 1. Overview

This document specifies the canonical data model for the Conversational Memory Intelligence System (CMIS). Every field traces to a measured D3 failure, an explicit system requirement, or a research-supported architectural need.

The model supports:

- Dual representation (canonical + historical)
- Conflict resolution and temporal validity
- Privacy filtering and tenant isolation
- Provenance tracking and auditability
- Lifecycle management and reflection

---



## 2. Core Memory Object



### 2.1 `Memory` (Canonical State)

Represents the current, authoritative state of a memory.

```
Memory {
  // Identity
  memory_id: UUID (primary key)
  tenant_id: String (indexed, mandatory isolation boundary)
  user_id: String (indexed, scoped to tenant)
  
  // Content
  content: String (the memory text)
  memory_type: MemoryType (enum)
  
  // Provenance (D3 F-01 requirement: traceability)
  source_turn_id: UUID (foreign key to conversation turn)
  created_at: Timestamp
  created_by: ActorType (user | system | reflection)
  
  // Lifecycle (D3 C-01, D-01: temporal validity, importance)
  updated_at: Timestamp
  valid_from: Timestamp (when this memory became active)
  valid_until: Timestamp? (null = indefinite; non-null = expired)
  status: MemoryStatus (active | superseded | archived | deleted)
  version: Int (monotonic counter for updates)
  
  // Retrieval signals (D3 A-01, G-02: ranking beyond similarity)
  importance: Float [0.0, 1.0] (assigned at admission)
  confidence: Float [0.0, 1.0] (certainty of extraction)
  
  // Indexing (D3 A-01 failure: semantic retrieval alone insufficient)
  embedding: Vector<Float> (dense semantic representation)
  embedding_model: String (e.g., "text-embedding-ada-002")
  
  // Privacy (D3 F-01 failure: sensitive data in context)
  contains_pii: Boolean (flagged by PII guard)
  sensitivity_level: SensitivityLevel (public | internal | restricted | confidential)
  
  // Relationships (conflict resolution, D3 B-01)
  supersedes: UUID? (memory_id this replaced)
  superseded_by: UUID? (memory_id that replaced this)
  related_memories: List<UUID> (same topic cluster)
}
```

**Field Justifications:**


| Field                               | Traces To                                                                        |
| ----------------------------------- | -------------------------------------------------------------------------------- |
| `tenant_id`, `user_id`              | D3 E-01 pass (isolation must be preserved); Component 10 invariant               |
| `memory_type`                       | Extraction/admission design; types below                                         |
| `valid_from`, `valid_until`         | D3 C-01 failure (stale preferences); temporal validity architecture decision #8  |
| `status`                            | D3 B-01, C-01 (conflicts, staleness); lifecycle decision #10                     |
| `importance`, `confidence`          | D3 A-01, D-01 (ranking, context budgeting); Generative Agents research           |
| `contains_pii`, `sensitivity_level` | D3 F-01 failure (SSN in context); privacy decision #11                           |
| `supersedes`, `superseded_by`       | D3 B-01, C-01 (conflicts, changing preferences); conflict resolution decision #7 |
| `embedding`                         | D3 A-01 (retrieval); RAG / dense retrieval research                              |


---



### 2.2 `MemoryType` (Enum)

Categorizes memories for admission policy and lifecycle rules.

```
MemoryType:
  - PREFERENCE       // "I prefer coffee" (D3 C-01 domain)
  - FACT             // "My office code is 4455" (D3 A-01 domain)
  - CONSTRAINT       // "Never use recursion" (operational rules)
  - CONTEXT          // "Working on project NEBULA" (session context)
  - REFLECTION       // High-level behavioral insight (generated async)
  - EPISODIC         // Specific event "We discussed X on Tuesday"
```

**Not stored:** Raw queries (D3 C-01 issue: query stored as memory, retrieved at score 1.0).

**Admission policy:** Extraction must classify type; queries rejected unless they contain memory-worthy facts.

---



### 2.3 `MemoryStatus` (Enum)

```
MemoryStatus:
  - ACTIVE          // Current, canonical state for retrieval
  - SUPERSEDED      // Replaced by newer version; historical evidence only
  - ARCHIVED        // Low-value, aged out by lifecycle; queryable but not retrieved by default
  - DELETED         // Hard delete or user erasure; not retrievable
```

**Invariant (D3 B-01, C-01):** At most one `ACTIVE` memory per `(user_id, fact_key)` equivalence class. Conflict resolver must transition old memory to `SUPERSEDED` when admitting replacement.

**Temporal validity interpretation (decision #8):** `SUPERSEDED` memories are invalid for current-state queries but valid for historical queries ("What did I prefer last year?").

---



### 2.4 `SensitivityLevel` (Enum)

```
SensitivityLevel:
  - PUBLIC           // Safe for any context
  - INTERNAL         // User facts, not secret
  - RESTRICTED       // Contact info, preferences (default for most user data)
  - CONFIDENTIAL     // SSN, passwords, medical (D3 F-01 domain)
```

**Privacy rule (decision #11):** `CONFIDENTIAL` memories filtered from retrieval unless query explicitly requests secrets (requires authorization check).

**PII guard:** Admission inspects content; if PII detected, sets `contains_pii=true` and assigns `CONFIDENTIAL` level. Policy TBD: block admission vs redact vs store-but-never-retrieve.

---



## 3. Historical Evidence Model



### 3.1 `MemoryEvent` (Append-Only Log)

Records every state transition for provenance and audit.

```
MemoryEvent {
  event_id: UUID (primary key)
  memory_id: UUID (foreign key to Memory)
  tenant_id: String (denormalized for isolation)
  user_id: String (denormalized)
  
  event_type: EventType (created | updated | superseded | archived | deleted)
  event_time: Timestamp
  actor: ActorType (user | system | reflection | admin)
  
  // State snapshot
  content_before: String?
  content_after: String?
  status_before: MemoryStatus?
  status_after: MemoryStatus
  
  // Provenance
  source_turn_id: UUID? (turn that triggered this event)
  reason: String (human-readable explanation)
  metadata: JSON (extensible)
}
```

**Traces to:** Decision #6 (canonical + historical); observability decision #13; provenance requirement from first principles.

**Why separate table:** Canonical `Memory` is fast-path for retrieval; `MemoryEvent` is audit/analysis path. D3 did not test historical queries, but design must support "What did I drink last year?"

---



### 3.2 `ActorType` (Enum)

```
ActorType:
  - USER            // Direct user statement
  - SYSTEM          // Extraction/admission pipeline
  - REFLECTION      // Async lifecycle/reflection job
  - ADMIN           // Manual intervention (e.g., GDPR delete)
```

---



### 3.3 `EventType` (Enum)

```
EventType:
  - CREATED         // New memory admitted
  - UPDATED         // Content/metadata changed
  - SUPERSEDED      // Status → SUPERSEDED (D3 C-01 domain)
  - ARCHIVED        // Lifecycle moved to archive tier
  - DELETED         // Hard delete or erasure
  - RETRIEVED       // Included in top-K (observability only)
  - INJECTED        // Placed in context block (observability only)
```

**Observability (decision #13):** `RETRIEVED` and `INJECTED` events log every retrieval decision for debugging D3 A-01, G-02 failures.

---



## 4. Retrieval Index Model



### 4.1 `MemoryIndex` (Vector Index View)

Logical view for retrieval; maps to vector database collection.

```
MemoryIndex {
  memory_id: UUID (maps to Memory.memory_id)
  tenant_id: String (mandatory filter)
  user_id: String (mandatory filter)
  embedding: Vector<Float>
  
  // Retrieval metadata (denormalized for speed)
  status: MemoryStatus (filter: only ACTIVE for default retrieval)
  valid_until: Timestamp? (filter: null OR > query_time)
  importance: Float (ranking signal)
  memory_type: MemoryType (retrieval profile filter)
  contains_pii: Boolean (privacy filter)
  sensitivity_level: SensitivityLevel (privacy filter)
  
  created_at: Timestamp (recency signal)
  updated_at: Timestamp (recency signal)
}
```

**Invariant (decision #12):** `tenant_id` + `user_id` filtering enforced at index query time. D3 E-01 passed; regression test required.

**Indexing strategy (decision #3):** Semantic retrieval uses vector index; canonical state lives in structured store (relational or document DB). Index is derived view, not SoT.

---



## 5. Context Construction Model



### 5.1 `RetrievedMemory` (Transient)

Runtime object returned by retrieval + ranking; inputs to context construction.

```
RetrievedMemory {
  memory_id: UUID
  content: String
  memory_type: MemoryType
  
  // Ranking signals (decision #5)
  similarity_score: Float [0.0, 1.0] (cosine from retrieval)
  importance: Float [0.0, 1.0]
  recency_score: Float [0.0, 1.0] (derived from created_at/updated_at)
  combined_rank: Float (weighted combination; weights TBD in D6)
  
  // Context budgeting (D3 D-01)
  estimated_tokens: Int (content length / 4 heuristic)
  
  // Provenance (observability)
  source_turn_id: UUID
  created_at: Timestamp
}
```

**Ranking decision (decision #5):** Initial signals: similarity, importance, recency. Exact formula deferred to D6 validation. D3 A-01, G-02 failures show similarity-only is insufficient.

**Relevance threshold (decision #5):** Abstention policy TBD; placeholder: `combined_rank < threshold` → drop from context. D3 G-02: score 0.0 memories should not inject.

---



### 5.2 `ContextBlock` (Transient)

Final memory block injected into prompt.

```
ContextBlock {
  memories: List<RetrievedMemory> (ordered by rank descending)
  total_tokens: Int
  overflow_truncated: Boolean (D3 D-01 signal)
  abstention_reason: String? (e.g., "No memories above threshold 0.5")
  
  // Metadata for observability
  retrieval_count: Int (how many candidates before ranking)
  ranking_count: Int (how many after ranking)
  injected_count: Int (how many fit in budget)
  dropped_count: Int (ranking_count - injected_count)
}
```

**Context budget (decision #9):** `max_memory_tokens` parameter (e.g., 2000). D3 D-01 failure: all 3 memories dropped with budget 60 chars. Improved system must prioritize by importance, not arrival order.

---



## 6. Lifecycle & Reflection Model



### 6.1 `ReflectionMemory` (Derived)

High-level insights generated by async reflection (decision #10).

```
ReflectionMemory extends Memory {
  derived_from: List<UUID> (source memory_ids)
  reflection_type: ReflectionType (pattern | summary | goal_inference)
  confidence: Float (lower than direct user statements)
}
```

**Traces to:** Generative Agents (reflection loops); decision #10 (background lifecycle). Not tested in D3; included for completeness.

**Admission routing (decision #10):** Reflection outputs routed through admission gate (no bypass); `created_by=REFLECTION`.

---



### 6.2 `ReflectionType` (Enum)

```
ReflectionType:
  - PATTERN          // "User prefers functional style"
  - SUMMARY          // "Project goals: X, Y, Z"
  - GOAL_INFERENCE   // "User working toward certification"
```

---



### 6.3 Lifecycle Scheduler (Conceptual)

Not a data model; operational component. Async jobs:

- **Consolidation:** Merge related memories (e.g., multiple coffee preferences → single canonical)
- **Reflection:** Generate `ReflectionMemory` from patterns
- **Decay:** Move `ACTIVE` → `ARCHIVED` based on age + access frequency
- **Expiration:** Check `valid_until`; mark expired
- **Deletion:** Hard delete `DELETED` status after grace period

**Traces to:** Decision #10 (background path); MemGPT paging; decay research.

---



## 7. API Data Transfer Objects (DTOs)



### 7.1 `MemoryCreateRequest`

```
MemoryCreateRequest {
  user_id: String (derived from auth token)
  content: String
  memory_type: MemoryType
  importance: Float? (default 0.5 if not specified)
  source_turn_id: UUID (conversation context)
}
```

Tenant ID implicit from auth context (isolation boundary).

---



### 7.2 `MemoryRetrievalRequest`

```
MemoryRetrievalRequest {
  user_id: String (derived from auth)
  query: String (natural language)
  top_k: Int (default 5; max 20)
  memory_types: List<MemoryType>? (filter)
  include_archived: Boolean (default false; historical queries)
  max_tokens: Int (context budget)
}
```

---



### 7.3 `MemoryRetrievalResponse`

```
MemoryRetrievalResponse {
  memories: List<RetrievedMemory>
  context_block: ContextBlock
  trace_id: UUID (observability; links to logs)
}
```

---



## 8. Privacy & Isolation Constraints



### 8.1 Tenant Isolation Invariant

**Hard constraint (D3 E-01 pass; decision #12):**

```
∀ query Q with tenant T, user U:
  retrieved_memories ⊆ { m ∈ Memory | m.tenant_id = T AND m.user_id = U }
```

Enforced at:

1. Retrieval index query (vector DB filter)
2. Structured store query (WHERE clause)
3. API boundary (auth token → tenant_id extraction)

**Test coverage:** D3 E-01 regression test + adversarial cross-tenant queries (decision #12).

---



### 8.2 PII Filtering Invariant

**Privacy constraint (D3 F-01 failure; decision #11):**

```
∀ memory m where m.sensitivity_level = CONFIDENTIAL:
  m NOT IN context_block UNLESS query explicitly_requests_secrets AND authorized(user, m)
```

**Implementation options (deferred to D6):**

1. Block at admission (reject SSN strings)
2. Store but filter at retrieval (never return `CONFIDENTIAL` for general queries)
3. Redact at context construction (replace with `[REDACTED]`)

D3 F-01 failure: SSN retrieved for hobbies query. Design choice: retrieval filter (option 2) as baseline.

---



### 8.3 Deletion Semantics

**Canonical state:** `status=DELETED`, `content` optionally zeroed.

**Historical evidence:** `MemoryEvent` retains fact of deletion (`event_type=DELETED`) but no content.

**Index:** Removed from `MemoryIndex` immediately (async consistency).

**GDPR/erasure:** Admin can hard-delete all rows where `memory_id=X` across all tables. Derived memories (`derived_from` contains X) also deleted (cascading erasure).

---



## 9. Unresolved Design Decisions

These require validation in D6 or operational tuning:


| Decision                       | Options                                    | Deferral Reason                                            |
| ------------------------------ | ------------------------------------------ | ---------------------------------------------------------- |
| Ranking weights                | α_sim, α_imp, α_rec (0 ≤ α ≤ 1, Σα=1)      | No D3 evidence for optimal values; requires live A/B test  |
| Relevance threshold            | Fixed (e.g., 0.5) vs adaptive              | D3 G-02 shows need for threshold; value TBD                |
| PII admission policy           | Block vs store-and-filter vs redact        | F-01 shows problem; solution requires privacy/legal review |
| Conflict resolution automation | Deterministic (timestamp) vs LLM reasoning | B-01, C-01 failures; start deterministic, LLM fallback     |
| Decay function                 | Linear vs exponential vs access-based      | No D3 evidence; MemoryBank research suggests access-based  |
| `memory_type` granularity      | 6 types (above) vs more specific           | Current set covers D3 scenarios; expand if needed          |


---



## 10. Migration & Versioning

**Schema version:** `1.0` (D4 design)

**Backward compatibility:** D3 naive baseline uses `CandidateMemory(id, user_id, session_id, text, metadata)`. Migration:

- `text` → `content`
- Add `tenant_id` (assume single tenant for D3 data)
- Add `memory_type=FACT` (default)
- Add `status=ACTIVE`
- Generate embeddings if not present

**Forward compatibility:** `metadata: JSON` field on Memory for extensibility (additional signals, custom fields).

---



## 11. References

- **D3 Evidence:** `experiments/productive_failure_report.pdf`, `baseline_results.csv`
- **Architecture Decisions:** D4 specification (13 core decisions)
- **Research:** `research/research_landscape.md` (Generative Agents, MemGPT, RAG, Lost in the Middle)
- **First Principles:** `reconstruction/first_principles.md` (15 capabilities)
- **Failure Analysis:** `reconstruction/failure_anaylsis.md` (10 stages)

---



## 12. Acceptance Criteria

- [x] Every field traces to D3 failure, requirement, or research
- [x] Tenant isolation enforceable at DB query level (E-01 invariant)
- [x] Conflict resolution supported via `status`, `supersedes`, `valid_until`
- [x] PII filtering supported via `contains_pii`, `sensitivity_level`
- [x] Provenance traceable via `source_turn_id`, `MemoryEvent`
- [x] Context budgeting supported via `importance`, token estimation
- [x] Historical vs canonical queries distinguishable via `status`, `valid_until`
- [x] Lifecycle operations map to status transitions
- [x] No invented fields without justification

---

**Status:** Design complete pending D6 implementation and validation.