# Architecture Diagrams — CMIS

**Version:** 1.0  
**Status:** Design (D4)  
**Date:** 2026-08-11

---

## Diagram 1: High-Level System Architecture

```mermaid
graph TB
    subgraph "CONVERSATIONAL AI APPLICATION"
        UI[Chat UI<br/>Web/App]
        Voice[Voice<br/>Interface]
        API[API<br/>Clients]
    end
    
    UI --> Gateway
    Voice --> Gateway
    API --> Gateway
    
    Gateway[API GATEWAY<br/>Trust Boundary<br/>━━━━━━━━━━━━━━━<br/>• JWT validation<br/>• Extract tenant_id, user_id<br/>• Rate limiting 100 req/min<br/>• Request routing]
    
    Gateway -->|tenant_id, user_id| CMIS
    
    subgraph CMIS["CMIS APPLICATION LAYER (Trusted Zone)"]
        subgraph Online["ONLINE PATH"]
            MF[Memory Formation]
            PF[Privacy Filter]
            RP[Retrieval Pipeline]
            RE[Ranking Engine]
            CC[Context Construction]
            
            MF --> PF --> RP --> RE --> CC
        end
        
        subgraph Background["BACKGROUND PATH"]
            LS[Lifecycle Scheduler]
            Cons[Consolidation]
            Refl[Reflection]
            Decay[Decay / Expiration]
            Del[Hard Delete]
            
            LS --> Cons
            LS --> Refl
            LS --> Decay
            LS --> Del
        end
    end
    
    CMIS --> Storage
    
    subgraph Storage["PERSISTENT STORAGE LAYER"]
        DB[(Structured DB<br/>━━━━━━━━━━━━<br/>• Memory canonical<br/>• Relationships<br/>• ACID guarantees<br/>Postgres/MongoDB)]
        
        VDB[(Vector Index<br/>━━━━━━━━━━━━<br/>• MemoryIndex<br/>• Embeddings<br/>• Metadata filters<br/>• Cosine search<br/>Pinecone/Weaviate)]
        
        Audit[(Audit Log<br/>━━━━━━━━━━━━<br/>• MemoryEvent<br/>• append-only<br/>Same DB/Kafka)]
    end
    
    style Gateway fill:#f9f,stroke:#333,stroke-width:4px
    style CMIS fill:#bbf,stroke:#333,stroke-width:2px
    style Storage fill:#bfb,stroke:#333,stroke-width:2px
```

**Isolation Boundaries:**
- **Untrusted → Trusted:** API Gateway (JWT validation)
- **Trusted → Persistent:** Mandatory tenant_id + user_id filters on every query

---

## Diagram 2: Detailed Component Architecture

```mermaid
graph TB
    subgraph MF["MEMORY FORMATION"]
        UT[User Turn<br/>conversation text] --> EXT
        
        EXT[1. EXTRACTION<br/>━━━━━━━━━━━━<br/>• Parse memory-worthy facts<br/>• Classify memory_type<br/>• Assign importance, confidence<br/>• Reject queries, filler]
        
        EXT --> PII[2. PII DETECTION<br/>━━━━━━━━━━━━<br/>• Regex: SSN, CC, email, phone<br/>• Tag: contains_pii=true<br/>• sensitivity_level=CONFIDENTIAL]
        
        PII --> CONF[3. CONFLICT DETECTION<br/>━━━━━━━━━━━━<br/>• Query existing memories<br/>• Deterministic rules<br/>• LLM fallback async]
        
        CONF --> ADM[4. ADMISSION DECISION<br/>━━━━━━━━━━━━<br/>ADMIT | REJECT |<br/>SUPERSEDE | MERGE]
        
        ADM --> Store1[Persistent Store +<br/>Vector Index]
    end
    
    subgraph RP["RETRIEVAL PIPELINE"]
        UQ[User Query<br/>natural language] --> QE
        
        QE[1. QUERY EMBEDDING<br/>━━━━━━━━━━━━<br/>• Embed query<br/>same model as memories]
        
        QE --> CR[2. CANDIDATE RETRIEVAL<br/>━━━━━━━━━━━━<br/>• Vector index cosine search<br/>• Filters: tenant_id, user_id<br/>• Over-fetch top-50]
        
        CR --> PRF[3. POST-RETRIEVAL FILTER<br/>━━━━━━━━━━━━<br/>• Exclude SUPERSEDED<br/>• Exclude expired<br/>• Exclude CONFIDENTIAL]
        
        PRF --> RANK[4. RANKING<br/>━━━━━━━━━━━━<br/>combined_rank =<br/>α_sim*similarity +<br/>α_imp*importance +<br/>α_rec*recency<br/>• Drop if < threshold 0.3]
        
        RANK --> CTX[5. CONTEXT CONSTRUCTION<br/>━━━━━━━━━━━━<br/>• Token estimation chars/4<br/>• Pack into max_tokens 2000<br/>• Drop lowest-ranked if overflow]
        
        CTX --> LLM[ContextBlock → LLM Prompt]
    end
    
    style MF fill:#ffe,stroke:#333,stroke-width:2px
    style RP fill:#eff,stroke:#333,stroke-width:2px
```

---

## Diagram 3: Conflict Resolution Flow

```mermaid
graph TB
    NM[New Memory Candidate] --> Query
    
    Query[Query Existing:<br/>• same user_id<br/>• high similarity<br/>• same memory_type]
    
    Query -->|No Match| ADMIT[ADMIT]
    Query -->|Match Found| CR[CONFLICT RESOLUTION]
    
    CR --> Det[DETERMINISTIC<br/>Fast Path<br/>━━━━━━━━━━━━<br/>1. Temporal keywords<br/>'switched to'<br/>2. Recency<br/>latest wins<br/>3. Contradiction patterns<br/>veg vs meat<br/>4. Complementary<br/>'also like']
    
    CR --> LLM[LLM FALLBACK<br/>Async, Rare<br/>━━━━━━━━━━━━<br/>Prompt:<br/>'Do they conflict?'<br/>Options:<br/>A No conflict<br/>B Supersede old<br/>C Reject new<br/>D Human review]
    
    Det --> Decision
    LLM --> Decision
    
    Decision[ADMISSION DECISION<br/>━━━━━━━━━━━━<br/>ADMIT new memory<br/>SUPERSEDE mark old<br/>REJECT keep old<br/>MERGE both active]
    
    style Det fill:#afa,stroke:#333,stroke-width:2px
    style LLM fill:#ffa,stroke:#333,stroke-width:2px
    style Decision fill:#aaf,stroke:#333,stroke-width:2px
```

**Decision Routing:**
- 90% of conflicts: Deterministic (fast, <10ms)
- 10% of conflicts: LLM fallback (async, ~200ms)

---

## Diagram 4: Privacy & Isolation Layers

### PII Filtering (Layered Defense)

```mermaid
graph TB
    Input[User Input:<br/>'My SSN is 123-45-6789'] --> L1
    
    L1[LAYER 1: ADMISSION<br/>━━━━━━━━━━━━<br/>• Detect PII regex<br/>• Tag: contains_pii=true<br/>• sensitivity_level=CONFIDENTIAL<br/>• Decision: ADMIT+TAG]
    
    L1 --> DB[(Stored in DB<br/>tagged as CONFIDENTIAL)]
    
    DB --> Query[Query:<br/>'Tell me about my hobbies']
    
    Query --> L2[LAYER 2: RETRIEVAL FILTER<br/>━━━━━━━━━━━━<br/>• Check query intent<br/>• Intent: general hobbies<br/>• Filter: exclude<br/>sensitivity_level=CONFIDENTIAL]
    
    L2 --> Excluded[SSN memory excluded]
    
    Excluded --> L3[LAYER 3: CONTEXT CONSTRUCTION<br/>Failsafe<br/>━━━━━━━━━━━━<br/>• Final PII scan<br/>• If detected: REDACT or DROP<br/>• Log incident]
    
    L3 --> Output[LLM Context Block<br/>no PII present]
    
    style L1 fill:#faa,stroke:#333,stroke-width:2px
    style L2 fill:#ffa,stroke:#333,stroke-width:2px
    style L3 fill:#afa,stroke:#333,stroke-width:2px
    style Output fill:#aaf,stroke:#333,stroke-width:2px
```

### Tenant Isolation (Hard Invariant)

```mermaid
graph TB
    subgraph TenantA["Tenant A"]
        Alice[User: Alice<br/>━━━━━━━━━━━━<br/>Memories:<br/>• NEBULA<br/>• Coffee]
    end
    
    subgraph TenantB["Tenant B"]
        Bob[User: Bob<br/>━━━━━━━━━━━━<br/>Memories:<br/>• ORION<br/>• Tea]
    end
    
    Alice -->|JWT token<br/>tenant_id=A<br/>user_id=alice| Gateway
    Bob -->|JWT token<br/>tenant_id=B<br/>user_id=bob| Gateway
    
    Gateway[API GATEWAY<br/>━━━━━━━━━━━━<br/>• Extract tenant_id, user_id<br/>• Attach to request context]
    
    Gateway --> App[CMIS APPLICATION<br/>━━━━━━━━━━━━<br/>• Every DB query:<br/>WHERE tenant_id = ? AND user_id = ?<br/>• Vector index metadata filter:<br/>tenant_id == X AND user_id == Y]
    
    App --> Storage
    
    subgraph Storage["STORAGE LAYER"]
        AliceData[(Alice data<br/>Tenant A)]
        BobData[(Bob data<br/>Tenant B)]
    end
    
    Storage -->|Alice retrieval| AliceResults[NEBULA<br/>Coffee]
    Storage -->|Bob retrieval| BobResults[ORION<br/>Tea]
    
    AliceResults -.NEVER CROSSED.-> BobResults
    
    style TenantA fill:#e6f3ff,stroke:#333,stroke-width:2px
    style TenantB fill:#ffe6f3,stroke:#333,stroke-width:2px
    style Gateway fill:#f9f,stroke:#333,stroke-width:4px
```

**Enforcement:**
- API Gateway: Token validation
- Application: Mandatory filters
- Storage: Indexed for fast scoped queries

**Test:** D3 E-01 regression (Alice/Bob isolation)

---

## Diagram 5: Lifecycle Background Jobs

```mermaid
graph TB
    Trigger[Cron / Event-Driven Trigger] --> Router
    
    Router[JOB ROUTER<br/>━━━━━━━━━━━━<br/>• Consolidation every 24h<br/>• Decay every 7 days<br/>• Expiration every 1h<br/>• Reflection on-demand or weekly<br/>• Hard Delete every 24h]
    
    Router --> Cons[CONSOLIDATION<br/>━━━━━━━━━━━━<br/>Find dups<br/>cosine > 0.95<br/><br/>Merge →<br/>canonical<br/><br/>Mark old<br/>SUPERSEDED]
    
    Router --> Decay[DECAY<br/>━━━━━━━━━━━━<br/>Query:<br/>status=ACTIVE<br/>last_access > 1yr<br/>importance < 0.5<br/><br/>Mark:<br/>status=ARCHIVED]
    
    Router --> Exp[EXPIRATION<br/>━━━━━━━━━━━━<br/>Query:<br/>valid_until < now<br/><br/>Mark:<br/>status=SUPERSEDED]
    
    Router --> Refl[REFLECTION<br/>━━━━━━━━━━━━<br/>Analyze:<br/>Recent memories<br/><br/>Generate insight:<br/>'Prefers FP style'<br/><br/>Route via<br/>admission gate]
    
    Cons --> Update
    Decay --> Update
    Exp --> Update
    Refl --> Update
    
    Update[Update Canonical<br/>Store + Audit Log]
    
    style Router fill:#faa,stroke:#333,stroke-width:2px
    style Cons fill:#afa,stroke:#333,stroke-width:2px
    style Decay fill:#ffa,stroke:#333,stroke-width:2px
    style Exp fill:#aaf,stroke:#333,stroke-width:2px
    style Refl fill:#faf,stroke:#333,stroke-width:2px
```

**Observability:**
- Each job logs: start, end, memories processed, decisions
- Metrics: job duration, success/failure rate

---

## Diagram 6: Data Model (Entity-Relationship)

```mermaid
erDiagram
    Memory ||--o{ MemoryEvent : "1:N"
    Memory }o--o| Memory : "supersedes/superseded_by"
    ConversationTurn ||--o{ Memory : "source_turn_id"
    Memory ||--|| MemoryIndex : "memory_id"
    
    Memory {
        UUID memory_id PK
        UUID source_turn_id FK
        UUID supersedes FK
        UUID superseded_by FK
        String tenant_id "indexed"
        String user_id "indexed"
        Text content
        MemoryType memory_type
        MemoryStatus status
        Float importance "0-1"
        Float confidence "0-1"
        Timestamp valid_from
        Timestamp valid_until "nullable"
        Boolean contains_pii
        SensitivityLevel sensitivity_level
        Vector embedding
        String embedding_model
        Timestamp created_at
        Timestamp updated_at
        Int version
        List related_memories
    }
    
    MemoryEvent {
        UUID event_id PK
        UUID memory_id FK
        EventType event_type
        Timestamp event_time
        ActorType actor
        Text content_before "nullable"
        Text content_after "nullable"
        MemoryStatus status_before
        MemoryStatus status_after
        String reason
        JSON metadata
    }
    
    MemoryIndex {
        UUID memory_id "maps to Memory"
        Vector embedding "cosine searchable"
        String tenant_id "metadata filter"
        String user_id "metadata filter"
        MemoryStatus status "metadata filter"
        Timestamp valid_until "metadata filter"
        Float importance "metadata filter"
        MemoryType memory_type "metadata filter"
        Boolean contains_pii "metadata filter"
        SensitivityLevel sensitivity_level "metadata filter"
        Timestamp created_at
        Timestamp updated_at
    }
    
    ConversationTurn {
        UUID turn_id PK
        String tenant_id
        String user_id
        Text user_message
        Text assistant_response
        Timestamp turn_time
    }
```

---

## Diagram 7: Observability & Tracing

```mermaid
graph TB
    Request[User Request] --> TraceGen
    
    TraceGen[Generate trace_id UUID<br/>Attach to request context]
    
    TraceGen --> Components
    
    subgraph Components["CMIS Components instrumented"]
        MF[Memory Formation<br/>span: 'admission'<br/>├─ PII detection<br/>│  span: 'pii_check'<br/>└─ Conflict resolution<br/>   span: 'conflict_resolve']
        
        Ret[Retrieval<br/>span: 'retrieval'<br/>├─ Vector search<br/>│  span: 'vector_query'<br/>├─ Filtering<br/>│  span: 'post_retrieval_filter'<br/>└─ Ranking<br/>   span: 'ranking']
        
        Ctx[Context Construction<br/>span: 'context_build']
    end
    
    Components --> Logs
    Components --> Metrics
    Components --> Traces
    Components --> Audit
    
    Logs[STRUCTURED LOGS<br/>━━━━━━━━━━━━<br/>JSON format<br/>trace_id<br/>level<br/>event<br/>user_id<br/>latency_ms]
    
    Metrics[METRICS<br/>━━━━━━━━━━━━<br/>Prometheus<br/><br/>Counter:<br/>admission_total<br/><br/>Histogram:<br/>retrieval_latency]
    
    Traces[TRACES<br/>━━━━━━━━━━━━<br/>Jaeger<br/>Datadog<br/><br/>Distributed spans<br/>Full path trace]
    
    Audit[AUDIT LOG<br/>━━━━━━━━━━━━<br/>MemoryEvent DB<br/><br/>CREATED<br/>UPDATED<br/>RETRIEVED<br/>INJECTED<br/>DELETED]
    
    Logs --> Dashboard
    Metrics --> Dashboard
    Traces --> Dashboard
    Audit --> Dashboard
    
    Dashboard[Monitoring Dashboard<br/>Grafana]
    
    style TraceGen fill:#faa,stroke:#333,stroke-width:2px
    style Components fill:#aaf,stroke:#333,stroke-width:2px
    style Dashboard fill:#afa,stroke:#333,stroke-width:2px
```

**Debugging flow:**
1. User reports issue
2. Operator queries logs by `trace_id`
3. Full path from admission → retrieval → ranking → context
4. Identify failure point (e.g., ranking dropped relevant memory)

---

## Diagram 8: Deployment Architecture (Conceptual)

```mermaid
graph TB
    LB[Load Balancer / CDN<br/>━━━━━━━━━━━━<br/>HTTPS termination<br/>DDoS protection]
    
    LB --> Gateway
    
    subgraph GatewayCluster["API Gateway Cluster N instances"]
        Gateway[API Gateway<br/>━━━━━━━━━━━━<br/>• JWT validation<br/>• Rate limiting Redis<br/>• Routing]
    end
    
    Gateway --> AppCluster
    
    subgraph AppCluster["CMIS Application Cluster N instances"]
        App[CMIS Application<br/>━━━━━━━━━━━━<br/>• Memory formation<br/>• Retrieval pipeline<br/>• Stateless<br/>• Horizontally scalable]
    end
    
    AppCluster --> DB
    AppCluster --> VDB
    AppCluster --> BG
    AppCluster --> Cache
    
    DB[(Postgres<br/>━━━━━━━━━━━━<br/>Primary + Replica<br/><br/>Memory<br/>MemoryEvent)]
    
    VDB[(Vector DB<br/>━━━━━━━━━━━━<br/>Pinecone/Weaviate<br/><br/>MemoryIndex)]
    
    BG[Background Worker<br/>Cluster<br/>━━━━━━━━━━━━<br/>Lifecycle jobs<br/>Scheduler]
    
    Cache[(Redis<br/>━━━━━━━━━━━━<br/>Cache<br/>Session store<br/>Rate limit)]
    
    DB --> Monitor
    VDB --> Monitor
    BG --> Monitor
    Cache --> Monitor
    
    Monitor[Monitoring<br/>━━━━━━━━━━━━<br/>Datadog<br/>Grafana]
    
    style LB fill:#f9f,stroke:#333,stroke-width:4px
    style GatewayCluster fill:#faa,stroke:#333,stroke-width:2px
    style AppCluster fill:#aaf,stroke:#333,stroke-width:2px
    style Monitor fill:#afa,stroke:#333,stroke-width:2px
```

**Scalability:**
- API Gateway + CMIS App: Horizontal scaling (add instances)
- Postgres: Vertical + read replicas
- Vector DB: Sharding by tenant_id (if needed)
- Background workers: Queue-based (SQS, RabbitMQ)

---

## Summary

These diagrams illustrate the complete CMIS architecture from high-level system boundaries down to detailed component flows. Key takeaways:

1. **Trust boundaries** enforced at API Gateway (JWT → tenant_id extraction)
2. **Layered PII defense** (admission, retrieval, context construction)
3. **Dual representation** (canonical Memory + historical MemoryEvent)
4. **Multi-stage retrieval** (candidates → filter → rank → threshold → budget)
5. **Background lifecycle** (async consolidation, decay, reflection)
6. **Full observability** (structured logs, metrics, traces, audit log)

**References:**
- system_design.md (comprehensive spec)
- data_model.md (schema details)
- api_contracts.md (endpoint specs)
- threat_model.md (security analysis)

---

**Note:** These Mermaid diagrams render automatically in most modern markdown viewers and can be exported to PDF or PNG for production documentation using tools like mermaid-cli or online services.
