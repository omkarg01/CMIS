# Data Flow Diagrams — CMIS

**Version:** 1.0  
**Status:** Design (D4)  
**Date:** 2026-08-11

---

## Flow 1: Online Path — Memory Admission (Write Path)

```mermaid
sequenceDiagram
    participant User
    participant Gateway as API Gateway
    participant MF as Memory Formation
    participant PF as Privacy Filter
    participant CD as Conflict Detection
    participant CR as Conflict Resolver
    participant DB as Persistent Store
    participant VI as Vector Index
    
    User->>Gateway: POST "I switched to coffee every morning"
    Note over Gateway: Validate JWT<br/>Extract: tenant_id="acme"<br/>user_id="alice"<br/>Rate limit: 87/100
    
    Gateway->>MF: POST /memory/admit<br/>{content, memory_type, importance}
    Note over MF: Parse content<br/>Classify: PREFERENCE<br/>Assign: importance=0.8<br/>confidence=1.0<br/>Check: not query/filler
    
    MF->>PF: Candidate memory
    Note over PF: Scan for PII patterns<br/>No PII detected<br/>contains_pii=false<br/>sensitivity_level=INTERNAL
    
    PF->>CD: Memory candidate
    Note over CD: Query existing memories<br/>WHERE user_id='alice'<br/>AND memory_type='PREFERENCE'<br/>AND cosine_similarity > 0.8
    CD-->>CD: Found: "I prefer tea every morning"<br/>status=ACTIVE, created 2026-07-01<br/>Conflict detected!
    
    CD->>CR: Resolve conflict
    Note over CR: Check deterministic rules<br/>Temporal keyword: "switched to" → MATCH<br/>Decision: SUPERSEDE<br/>Mark old (tea) → SUPERSEDED<br/>Admit new (coffee) → ACTIVE
    
    CR->>DB: BEGIN TRANSACTION
    Note over DB: 1. UPDATE Memory<br/>SET status='SUPERSEDED'<br/>WHERE memory_id='uuid-123'<br/><br/>2. INSERT new Memory<br/>memory_id='uuid-456'<br/>status='ACTIVE'<br/>supersedes='uuid-123'<br/><br/>3. INSERT MemoryEvent<br/>event_type='SUPERSEDED'<br/><br/>4. INSERT MemoryEvent<br/>event_type='CREATED'<br/><br/>COMMIT
    
    DB-->>CR: Transaction complete
    
    CR->>VI: Async update
    Note over VI: Generate embedding<br/>Upsert new memory<br/>Mark old as inactive<br/>~500ms lag (acceptable)
    
    CR->>Gateway: 200 OK
    Gateway->>User: {"decision": "SUPERSEDED",<br/>"memory_id": "uuid-456",<br/>"trace_id": "trace-abc"}
    
    Note over User,VI: TOTAL LATENCY: ~40ms<br/>Extraction: 5ms | PII: 3ms<br/>Conflict: 15ms | DB: 12ms | API: 5ms<br/>Vector index: async (non-blocking)
```

**Observability:**
- Structured log: `MEMORY_ADMITTED`, `trace_id="trace-abc"`
- Metric: `memory_admission_total{decision="SUPERSEDED"}++`
- Audit: 2 `MemoryEvent` rows (SUPERSEDED, CREATED)

---

## Flow 2: Online Path — Memory Retrieval (Read Path)

```mermaid
sequenceDiagram
    participant User
    participant Gateway as API Gateway
    participant QE as Query Embedding
    participant VDB as Vector Index
    participant Filter as Post-Retrieval Filter
    participant Rank as Ranking Engine
    participant Ctx as Context Construction
    participant LLM
    
    User->>Gateway: "What do I drink in the morning?"
    Note over Gateway: Validate JWT<br/>tenant_id="acme"<br/>user_id="alice"
    
    Gateway->>QE: POST /memory/retrieve<br/>{query, top_k: 5, max_tokens: 2000}
    Note over QE: Embed query via OpenAI ada-002<br/>embedding_q = [0.234, -0.567, ...]<br/>Time: ~10ms
    
    QE->>VDB: Query MemoryIndex
    Note over VDB: Vector: embedding_q<br/>Filters: tenant_id='acme'<br/>AND user_id='alice'<br/>Top-K: 50 (over-fetch)<br/><br/>Results (top 5):<br/>1. score=0.9962 "coffee every morning"<br/>2. score=0.9850 "tea" (SUPERSEDED)<br/>3. score=0.8123 "gardening"<br/>4. score=0.7890 "door code 4455"<br/>5. score=0.6543 "project NEBULA"<br/>Time: ~15ms
    
    VDB-->>Filter: 50 candidates
    Note over Filter: Exclude status=SUPERSEDED<br/>→ Remove #2 (tea memory)<br/>Exclude valid_until < now<br/>→ None expired<br/>Exclude sensitivity=CONFIDENTIAL<br/>→ None confidential<br/><br/>After filter: 4 candidates<br/>Time: ~5ms
    
    Filter->>Rank: 4 filtered candidates
    Note over Rank: For each candidate:<br/>combined_rank = 0.6*similarity<br/>+ 0.3*importance + 0.1*recency<br/><br/>1. Coffee: 0.9377<br/>2. Door code: 0.8034<br/>3. Gardening: 0.7174<br/>4. NEBULA: 0.6936<br/><br/>Apply threshold (0.3): all PASS<br/>Time: ~8ms
    
    Rank->>Ctx: Sorted by rank
    Note over Ctx: Budget: max_tokens = 2000<br/>Reserve: 100 tokens for wrapper<br/>Available: 1900 tokens<br/><br/>Pack memories (descending):<br/>1. Coffee: ~9 tokens → total=9<br/>2. Door code: ~7 tokens → total=16<br/>3. Gardening: ~4 tokens → total=20<br/>4. NEBULA: ~7 tokens → total=27<br/><br/>All fit! overflow_truncated=false<br/>Time: ~5ms
    
    Ctx->>Gateway: Context block formatted
    Gateway->>User: 200 OK<br/>{memories: [...],<br/>context_block: {...},<br/>total_tokens: 127,<br/>injected_count: 4,<br/>trace_id: "trace-def"}
    
    Ctx->>LLM: Context block for LLM
    Note over LLM: LLM receives context<br/>generates response<br/>mentioning coffee
    
    Note over User,LLM: TOTAL LATENCY: ~43ms<br/>Query embed: 10ms | Vector search: 15ms<br/>Filtering: 5ms | Ranking: 8ms | Context: 5ms
```

**Observability:**
- Structured log: `MEMORY_RETRIEVED`, `injected_count=4`, `trace_id="trace-def"`
- Metric: `memory_retrieval_latency_seconds` histogram (43ms)
- Audit: 4 `MemoryEvent` rows with `event_type=RETRIEVED`

---

## Flow 3: Background Path — Lifecycle Consolidation

```mermaid
sequenceDiagram
    participant Cron as CRON Trigger
    participant Sched as Lifecycle Scheduler
    participant Worker as Consolidation Worker
    participant Merge as Merge Decision
    participant Gate as Admission Gate
    participant DB as Persistent Store
    participant VI as Vector Index
    
    Cron->>Sched: Every 24h at 02:00 UTC
    Note over Sched: Job: CONSOLIDATION<br/>Scope: All tenants, all users<br/>job_id: "job-consolidate-20260811"
    
    Sched->>Worker: Start job
    Note over Worker: Query duplicate candidates:<br/>SELECT m1.memory_id, m2.memory_id,<br/>cosine_similarity(m1.embedding, m2.embedding)<br/>FROM Memory m1, Memory m2<br/>WHERE m1.user_id = m2.user_id<br/>AND m1.memory_id < m2.memory_id<br/>AND m1.status = 'ACTIVE'<br/>AND m2.status = 'ACTIVE'<br/>AND cosine_similarity > 0.95<br/>LIMIT 1000
    
    Worker-->>Worker: Found duplicates:<br/>User alice:<br/>m1: "I prefer coffee" (2026-08-01)<br/>m2: "I like coffee every morning" (2026-08-10)<br/>similarity: 0.97
    
    Worker->>Merge: Process duplicates
    Note over Merge: Choose canonical: m2 (more recent)<br/>Create merged memory:<br/>"I prefer coffee every morning"<br/>(combine both meanings)<br/>Provenance:<br/>derived_from: [m1.memory_id, m2.memory_id]<br/>created_by: REFLECTION
    
    Merge->>Gate: Route through admission
    Note over Gate: Submit merged as new candidate<br/>Extraction: memory_type=PREFERENCE<br/>importance=0.8<br/>PII check: PASS<br/>Conflict detection: finds m1, m2<br/>Decision: ADMIT merged,<br/>mark m1/m2 SUPERSEDED
    
    Gate->>DB: BEGIN TRANSACTION
    Note over DB: 1. INSERT Memory (merged)<br/>memory_id='uuid-999'<br/>content='I prefer coffee every morning'<br/>status='ACTIVE'<br/>derived_from=['uuid-m1', 'uuid-m2']<br/>created_by='REFLECTION'<br/><br/>2. UPDATE Memory<br/>SET status='SUPERSEDED'<br/>WHERE memory_id IN ('uuid-m1', 'uuid-m2')<br/><br/>3. INSERT MemoryEvent<br/>(consolidation event)<br/><br/>COMMIT
    
    DB-->>Gate: Transaction complete
    
    Gate->>VI: Async update
    Note over VI: Embed merged memory<br/>Upsert new<br/>Mark old inactive
    
    VI-->>Sched: Job progress update
    
    Sched->>Sched: Log completion
    Note over Sched: Job completion log:<br/>{<br/>"job_id": "job-consolidate-20260811",<br/>"status": "COMPLETED",<br/>"start_time": "2026-08-11T02:00:00Z",<br/>"end_time": "2026-08-11T02:15:23Z",<br/>"memories_processed": 1523,<br/>"duplicates_merged": 47,<br/>"errors": 0<br/>}
    
    Note over Cron,Sched: TOTAL DURATION: ~15 minutes<br/>(batch processing)
```

**Observability:**
- Metric: `lifecycle_job_duration_seconds{job="consolidation"}` histogram
- Metric: `lifecycle_memories_merged_total` counter
- Audit: `MemoryEvent` rows for each merge (SUPERSEDED + CREATED)

---

## Flow 4: Background Path — Reflection Job

```mermaid
sequenceDiagram
    participant User
    participant API as API Endpoint
    participant Sched as Reflection Scheduler
    participant Worker as Reflection Worker
    participant LLM
    participant Mem as Create ReflectionMemory
    participant Gate as Admission Gate
    participant DB as Persistent Store
    participant VI as Vector Index
    
    User->>API: POST /memory/reflect<br/>{memory_ids: [...],<br/>reflection_type: "PATTERN"}
    
    API->>Sched: Queue job
    Note over Sched: Generate job_id:<br/>"reflect-alice-pattern-001"<br/>Status: PENDING<br/>Queue for async processing
    
    API->>User: 202 Accepted<br/>{job_id: "reflect-alice-pattern-001",<br/>status: "PENDING",<br/>message: "Reflection job queued"}
    
    Note over Sched,Worker: ... async processing begins ...
    
    Sched->>Worker: Start reflection job
    Note over Worker: Fetch recent memories for alice<br/>(last 50 turns)<br/>Analyze patterns:<br/>- 12 mentions "functional programming"<br/>- 8 mentions "TypeScript"<br/>- 5 mentions "Python" (older)<br/>Infer: User prefers functional style<br/>in TypeScript
    
    Worker->>LLM: Pattern detection prompt
    Note over LLM: Analyze these memories and infer<br/>high-level patterns:<br/><br/>- "Use functional approach for data transform"<br/>- "Avoid mutable state in TypeScript code"<br/>- "Prefer map/reduce over for loops"<br/>...<br/><br/>Generate a concise insight (1 sentence)
    
    LLM-->>Worker: Response
    Note over LLM: "User consistently prefers<br/>functional programming style<br/>with immutable data structures<br/>in TypeScript."
    
    Worker->>Mem: Create reflection memory
    Note over Mem: {<br/>content: "User prefers functional...",<br/>memory_type: REFLECTION,<br/>reflection_type: PATTERN,<br/>derived_from: [uuid1, ..., uuid50],<br/>importance: 0.9 (high-level insights),<br/>confidence: 0.7 (LLM-generated),<br/>created_by: REFLECTION<br/>}
    
    Mem->>Gate: Route through admission
    Note over Gate: Extraction: already structured<br/>PII check: PASS (no PII in pattern)<br/>Conflict detection: check existing<br/>REFLECTION memories<br/>Decision: ADMIT (no conflict with<br/>user-stated facts)
    
    Gate->>DB: Write memory
    Note over DB: INSERT ReflectionMemory<br/>(extends Memory schema)<br/>INSERT MemoryEvent<br/>(event_type=CREATED,<br/>actor=REFLECTION)<br/>Update job status: COMPLETED
    
    DB-->>Gate: Write complete
    
    Gate->>VI: Async update
    Note over VI: Embed reflection insight<br/>Add to MemoryIndex with metadata
    
    VI-->>Sched: Job complete
    
    User->>API: GET /memory/reflect/<br/>reflect-alice-pattern-001
    
    API->>User: 200 OK<br/>{<br/>"job_id": "reflect-alice-pattern-001",<br/>"status": "COMPLETED",<br/>"created_at": "2026-08-11T10:00:00Z",<br/>"completed_at": "2026-08-11T10:02:15Z",<br/>"generated_memories": ["uuid-reflection-001"]<br/>}
    
    Note over User,API: TOTAL DURATION: ~2 minutes<br/>Fetch memories: 5s | LLM reasoning: 60s<br/>Admission + write: 5s | Vector index: async 50s
```

**Future queries:** User asks "What's my coding style?" → Reflection memory retrieved with high rank.

---

## Flow 5: GDPR Hard Delete (Erasure Path)

```mermaid
sequenceDiagram
    participant User
    participant Gateway as API Gateway
    participant Handler as Hard Delete Handler
    participant Worker as Deletion Worker
    participant BL as Blocklist (Redis)
    participant VI as Vector Index
    participant DB as Structured DB
    participant Audit as DeletionAudit
    
    User->>Gateway: "Delete all my data"
    Note over Gateway: Validate JWT<br/>tenant_id="acme", user_id="alice"<br/>Check scope: memory:admin required
    
    Gateway->>Handler: DELETE /memory/all?hard_delete=true
    Note over Handler: Validate: admin scope present<br/>Generate deletion_job_id:<br/>"delete-alice-20260811"<br/>Queue async deletion job<br/>Return 202 Accepted (not blocking)
    
    Handler->>User: 202 Accepted<br/>{<br/>deletion_job_id: "delete-alice-20260811",<br/>message: "Hard deletion in progress. ETA: <24h",<br/>trace_id: "trace-ghi"<br/>}
    
    Note over Handler,Worker: ... async deletion begins ...
    
    Handler->>Worker: Start deletion job
    Note over Worker: Step 1: Mark all memories DELETED<br/>(soft delete first)<br/>UPDATE Memory<br/>SET status='DELETED'<br/>WHERE user_id='alice'<br/><br/>Step 2: Find derived memories<br/>SELECT memory_id FROM Memory<br/>WHERE 'alice-memory-id' = ANY(derived_from)<br/><br/>Found: 3 reflection memories<br/>derived from alice's data<br/>Mark derived memories DELETED<br/>(cascading)
    
    Worker->>BL: Add to blocklist
    Note over BL: Redis SET:<br/>deleted_users:alice → true<br/>(TTL: 7 days)<br/><br/>Retrieval checks blocklist<br/>before vector query:<br/>if user in deleted_users:<br/>return empty (no leak)
    
    Worker->>VI: Purge from vector index
    Note over VI: Query MemoryIndex:<br/>DELETE WHERE user_id='alice'<br/><br/>Pinecone/Weaviate delete<br/>by metadata filter<br/>Time: ~30 seconds<br/>(async batch delete)
    
    Note over Worker: Wait 30 days grace period<br/>(allow rollback window)
    
    Worker->>DB: Purge from structured DB
    Note over DB: After 30 days:<br/><br/>BEGIN TRANSACTION;<br/><br/>1. Zero out content in MemoryEvent:<br/>UPDATE MemoryEvent<br/>SET content_before=NULL,<br/>content_after=NULL<br/>WHERE user_id='alice'<br/>(Keep event metadata: deletion<br/>happened, when, why)<br/><br/>2. Hard delete Memory rows:<br/>DELETE FROM Memory<br/>WHERE user_id='alice'<br/><br/>3. Audit:<br/>INSERT INTO DeletionAudit (...)<br/><br/>COMMIT
    
    DB->>Audit: Log deletion
    Note over Audit: user_id='alice'<br/>deletion_time=NOW()<br/>records_deleted=142
    
    Audit-->>Worker: Deletion complete
    
    User->>Handler: GET /memory/erasure-status/<br/>delete-alice-20260811
    
    Handler->>User: 200 OK<br/>{<br/>"deletion_job_id": "delete-alice-20260811",<br/>"status": "COMPLETED",<br/>"started_at": "2026-08-11T10:00:00Z",<br/>"completed_at": "2026-08-11T10:05:23Z",<br/>"records_deleted": 142,<br/>"derived_memories_deleted": 3,<br/>"vector_index_purged": true,<br/>"structured_db_purged": true<br/>}
    
    Note over User,Handler: TOTAL DURATION: ~5 minutes<br/>Soft delete + derived: 1 min<br/>Vector index purge: 30s<br/>Structured DB purge: 3 min<br/>Verification: 30s<br/><br/>COMPLIANCE: GDPR Art. 17 satisfied
```

**Post-deletion test:**
- Query as alice → blocklist check → empty response (no data)
- Query retrieval candidates → 0 results (fully purged)

---

## Summary

These data flow diagrams trace the complete lifecycle of memory data through CMIS:

1. **Admission (Write):** Extraction → PII → Conflict → Store → Index (~40ms)
2. **Retrieval (Read):** Embed → Search → Filter → Rank → Budget → Context (~43ms)
3. **Consolidation (Background):** Find duplicates → Merge → Re-admit (15 min batch)
4. **Reflection (Background):** Analyze → LLM reason → Generate insight → Admit (~2 min)
5. **Hard Delete (GDPR):** Soft delete → Blocklist → Purge index → Purge DB (5 min)

**Key observations:**
- Online paths are **fast** (<50ms p95), meeting user experience requirements
- Background paths are **async**, not blocking user requests
- **Observability** at every step (trace_id, logs, metrics, audit events)
- **Privacy/isolation** enforced at multiple layers (gateway, application, storage)

**References:**
- system_design.md (§4: Component details)
- architecture.md (component diagrams)
- api_contracts.md (endpoint specs)
- threat_model.md (security analysis)

---

**Note:** These Mermaid sequence diagrams render automatically in most modern markdown viewers and can be exported to PDF or PNG for production documentation using tools like mermaid-cli or online services.
