# Design Backlog

Cumulative engineering backlog after Week 2 (Components 2–10). Week 1 memory-schema items remain open until SoT design lands in Component 5.

---

## High Priority

### Week 1 (carry forward)

- Design memory schema (types, provenance, confidence)
- Define read / write / update / delete interfaces on memory objects
- Specify memory addressing and tenant scoping fields

### Component 2 — Attention & Context

- Define `ContextPlan` schema: section floors, ceilings, ordering rules
- Working-memory ring buffer with max turn and max token limits
- Retrieve gate v0 (heuristic before index query)
- Edge-anchored placement for top-ranked memories
- 30-case position-sensitivity eval set (Lost-in-the-Middle style)

### Component 3 — Extraction & Admission

- `MemoryFact` extraction schema + provenance to source turn
- Admission resolver: ADD | MERGE | SUPERSEDE | DELETE | NOOP
- Prototype ConsistencyGate-style support check on high-risk types
- Persist importance at write (Generative Agents)

### Component 4 — Retrieval Augmentation

- Hybrid dense + sparse retriever with score fusion
- Episodic vs semantic query profiles (metadata filters)
- Post-retrieval candidate cap before ranker

### Component 5 — Index & Storage

- Relational SoT + tombstone/delete semantics
- HNSW vector index adapter with mandatory tenant/user filters
- Delete propagation integration test (handbook gate)

### Component 6 — Ranking & Conflict Resolution

- Multi-signal ranker: recency, importance, relevance (configurable α)
- Supersession filter before scoring
- Prototype BGE cross-encoder rerank on top-50

### Component 7 — Context Construction

- Rank-to-zone mapping (anchor / middle / drop)
- Wire ranked list into ContextPlan assembly
- Trace: memory_id → rank → prompt section → token count

### Component 8 — Reflection & Lifecycle

- Lifecycle scheduler (consolidate / reflect / decay / archive)
- Derived memory type with `derived_from` provenance
- Reflection outputs routed through admission (no bypass)
- Decay policy: retrieval weight + archive tier

### Component 9 — Evaluation & Observability

- Handbook-aligned regression dataset (contradictions, drift, isolation, PII, cold start)
- Per-stage metrics map (admit, retrieve, rank, context, e2e)
- Pipeline trace span schema with decision codes
- Failure taxonomy linked to violated assumptions
- Prototype RAGAS-class scores on fixed slice

### Component 10 — Privacy, Safety & Isolation

- PII guard at extraction (redact / block policies)
- Erasure workflow with derived-artifact dependency traversal
- Post-delete retrieval blocklist until index consistent
- Adversarial cross-tenant retrieval test cases
- Tamper-evident audit event stream (admit/retrieve/inject/delete)

---

## Medium Priority

- WM overflow async summarization with provenance back-links
- Model profile registry (context limit, placement sensitivity)
- Memory decay weights (MemoryBank-inspired)
- Query rewrite prototype on low gate confidence
- Optional graph edges for linked memories (A-MEM scope)
- Memory block sanitization for prompt injection
- GraphRAG offline pipeline for tenant corpus analytics

---

## Low Priority

- Per-tenant budget and ranker α profiles
- A/B placement policies per provider family
- Redis hot cache for frequent memories
- Compression quality metrics for tail summarization

---

## Deferred

- A-MEM fully agentic graph evolution
- LONGMEM SideNet / RETRO in-model retrieval
- RankGPT as online reranker
- Vector-only SoT
- Fine-tuned Self-RAG reflection tokens
- kNN-augmented transformer layers (Memorizing Transformers)
- LLM-only MemGPT paging without orchestrator
- Differentiable memory matrix (Week 1 reject)

---

## Week 2 Validation Milestones

| Stage | Acceptance |
|-------|------------|
| Context (C2/C7) | Never exceeds token ceiling; ranks 1–2 in anchor slots |
| Admission (C3) | Superseded preference inactive in store |
| Retrieval (C4) | Hybrid recall@10 beats dense-only on fixed set |
| Storage (C5) | Delete removes id from search within documented SLA |
| Ranking (C6) | Current preference outranks stale on same query |
| Lifecycle (C8) | Store growth bounded on long-horizon fixture with jobs enabled |
| Eval (C9) | Injected fault shifts expected stage metric before e2e move |
| Privacy (C10) | Zero cross-tenant hits; delete probe clean within SLA |

---

## References

1. Liu, N. F., et al. (2023). https://arxiv.org/abs/2307.03172  
2. Chhikara, P., et al. (2025). https://arxiv.org/abs/2504.19413  
3. Park, J. S., et al. (2023). https://arxiv.org/abs/2304.03442  
4. Karpukhin, V., et al. (2020). https://arxiv.org/abs/2004.04906  
