
| Idea                                              | Source Paper                                            | Benefit                                       | Engineering Cost                  | Decision      | Reason                                                                                       |
| ------------------------------------------------- | ------------------------------------------------------- | --------------------------------------------- | --------------------------------- | ------------- | -------------------------------------------------------------------------------------------- |
| Section-level token budgets                       | Lost in the Middle; first-principles context constraint | Predictable cost; reduces middle-clutter      | Low                               | **Adopt**     | Hard caps are pure orchestration; directly mitigates U-shaped attention failure              |
| Salience-based prompt ordering (edges first)      | Lost in the Middle                                      | Improves recall of top-ranked memories        | Low–Medium                        | **Adopt**     | No model change; pairs with future ranker                                                    |
| Working vs external context tiers                 | MemGPT                                                  | Matches Week 1 WM/LTM split; enables eviction | Medium                            | **Adopt**     | Aligns architecture naming with operational paging policy                                    |
| Deterministic paging API (load/evict)             | MemGPT (adapted)                                        | Auditable context changes vs LLM-only paging  | Medium                            | **Adapt**     | MemGPT uses LLM tool calls; Genesis v1 uses rule+score driven paging for safety              |
| Inference-time RAG prompt sections                | Lewis et al., RAG                                       | Grounds answers in stored memories            | Medium                            | **Adopt**     | Core Genesis path; already assumed in reconstruction                                         |
| Retrieve-on-demand gate                           | Self-RAG                                                | Cuts latency when memory not needed           | Medium                            | **Adapt**     | Use lightweight classifier/LLM call at orchestration layer, not fine-tuned reflection tokens |
| Post-retrieval relevance check                    | Self-RAG                                                | Reduces distractor injection                  | Medium                            | **Prototype** | Validate with fixed eval set before production default                                       |
| Chunked cross-attention inside LM                 | RETRO                                                   | Strong grounding at train time                | Very High                         | **Reject**    | Requires model training stack; outside Genesis application scope                             |
| kNN-augmented transformer layer                   | Memorizing Transformers                                 | Long-range access within model                | Very High                         | **Reject**    | Custom architecture; conflicts with provider-hosted LLM assumption                           |
| KV cache of recent (key,value) pairs              | Memorizing Transformers                                 | Faster reuse of recent turns                  | High                              | **Defer**     | Provider manages KV; revisit if self-hosted inference                                        |
| Million-token native context                      | LongRoPE                                                | Larger working buffer                         | Low (vendor) / High (self-extend) | **Defer**     | Shifts budget constant; does not replace memory system or placement policy                   |
| Conversation transcript replay as primary context | — (anti-pattern)                                        | Simple implementation                         | Low                               | **Reject**    | Violates extraction/admission goals; cost and contradiction risk                             |
| Dynamic context compression (summarize WM)        | MemGPT; lifecycle papers                                | Frees tokens for retrieval                    | Medium                            | **Prototype** | Async summarization job with provenance links before default-on                              |
| Citation blocks per injected memory               | Self-RAG; observability reqs                            | Auditability and user trust                   | Low                               | **Adopt**     | Supports provenance invariant from first-principles doc                                      |

### Component 3 — Memory Extraction & Admission

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| LLM atomic fact extraction | Mem0 | Structured candidates from dialogue | Medium | **Adopt** | Required before admission |
| ADD/UPDATE/DELETE/NOOP resolver | Mem0 | Dedup and corrections | Medium | **Adapt** | Deterministic rules + optional LLM for ambiguous merges |
| Importance score at write | Generative Agents | Better later ranking | Low–Medium | **Adopt** | Persist metadata once |
| Ebbinghaus decay strength | MemoryBank | Human-like forgetting | Medium | **Adapt** | Use as retrieval weight, not silent delete in v1 |
| Self-consistency admission gate | ConsistencyGate | Reduces contamination | Medium | **Prototype** | Latency on implicit facts; validate τ |
| Zettelkasten note linking | A-MEM | Multi-hop relationships | High | **Defer** | Graph evolution costly; start with manual/typed links |
| Trainable SideNet memory | LONGMEM | Long history in weights | Very High | **Reject** | Incompatible with API LLM MVP |
| Store every turn | — | Simple | Low | **Reject** | Index pollution; contradicts Mem0/MemoryBank evidence |

### Component 4 — Retrieval Augmentation

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| Dense dual-encoder retrieval | DPR; RAG | Semantic recall | Medium | **Adopt** | First-stage default |
| Hybrid dense + BM25 fusion | DPR replication (Lin) | Entity/name recall | Medium | **Adopt** | Replication shows hybrid gains |
| Retrieve-on-demand | Self-RAG | Latency | Medium | **Adapt** | Already Component 2 gate |
| Query rewriting | IR practice | Paraphrase coverage | Medium | **Prototype** | Cost vs gain on short queries |
| Episodic vs semantic index profiles | Engineering inference | Correct memory class | Medium | **Adapt** | Metadata filters at query |
| GraphRAG community summaries | Edge et al. | Global corpus QA | High | **Defer** | Wrong default for per-user memory |
| RETRO in-model cross-attention | Borgeaud et al. | Grounding | Very High | **Reject** | Training stack scope |
| Memorizing Transformers kNN layer | Wu et al. | — | Very High | **Reject** | Same as Component 2 |

### Component 5 — Index & Storage Layer

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| Relational SoT for memory records | Handbook gates; Mem0 pattern | Delete, provenance, audit | Medium | **Adopt** | Non-negotiable for verification |
| HNSW ANN index | Malkov & Yashunin | Recall/latency tradeoff | Medium | **Adopt** | Default ANN structure |
| Faiss-class index adapter | Johnson et al. | Scale, GPU option | Medium | **Adapt** | Implementation behind interface |
| Filtered vector search (tenant/user/type) | Multi-tenant practice | Isolation | Low | **Adopt** | Mandatory filter on every query |
| Vector DB as sole SoT | — | Fast MVP | Low | **Reject** | Deletion/consistency failure |
| Optional graph store (Neo4j-class) | A-MEM; Mem0g | Multi-hop | High | **Defer** | Phase 2 if link density justifies |
| Redis hot cache | Engineering pattern | Latency | Low–Medium | **Defer** | After baseline latency measured |
| Managed Pinecone/Weaviate/Milvus | Vendor | Ops ease | Medium | **Prototype** | Choose via non-functional reqs, not architecture lock-in |

### Component 6 — Ranking & Conflict Resolution

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| Recency + importance + relevance score | Generative Agents | Stale preference mitigation | Low–Medium | **Adopt** | Reference multi-signal design |
| Configurable α weights | Generative Agents | Tenant tuning | Low | **Adopt** | Equal weights as default only |
| Supersession / invalidation filter | Mem0 update; handbook | Conflict resolution | Medium | **Adopt** | Required for preference updates |
| Cross-encoder rerank (BGE) | Xiao et al., C-Pack | Precision on top-N | Medium | **Prototype** | p95 budget validation |
| LLM permutation rerank (RankGPT) | Sun et al. | High nDCG | High | **Defer** | Cost and determinism |
| Merge vs replace by attribute key | Engineering | Clear corrections | Medium | **Adopt** | Schema-dependent facts |
| Diversity penalty (near-dup snippets) | IR practice | Prompt efficiency | Low | **Adapt** | Avoid redundant injection |
| Rank without rerank | — | Lower latency | Low | **Reject** as sole strategy | Stale/similarity-only failures |

### Component 7 — Context Construction

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| Rank-to-zone mapping (anchor/middle/drop) | Lost in the Middle + ranker output | Uses both rank and placement | Medium | **Adopt** | Closes Week 2 pipeline |
| Hard token ceiling enforcement | Component 2 | Cost, reliability | Low | **Adopt** | Unchanged |
| Tail summarization under budget | MemGPT lifecycle | Frees tokens | Medium | **Prototype** | Provenance risk |
| Static prompt template sections | Engineering | Model compliance | Low | **Adopt** | System vs memory vs user |
| Dump all ranked snippets | — | Simple | Low | **Reject** | Budget and middle-clutter |
| Provider LongRoPE window | Ding et al. | Larger middle fill | Env-dependent | **Defer** | Does not remove placement policy |
| Conflict metadata in prompt | Ranking + CAS | User trust | Low | **Adapt** | Show valid_until / supersedes |

### Component 8 — Reflection & Lifecycle

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| Scheduled reflection jobs | Generative Agents | Higher-level user model | Medium | **Adopt** | Out-of-band; distinct from atomic facts |
| Derived memory type w/ lineage | Generative Agents; MemGPT | Auditable consolidation | Medium | **Adopt** | Must re-enter admission |
| Async WM→LTM summarization | MemGPT | Frees working context | Medium | **Prototype** | Drift risk; validate before default |
| Access-based decay weights | MemoryBank | Noise reduction | Medium | **Adapt** | Prefer weight+archive over silent delete |
| Lifecycle scheduler | Handbook; Mem0 async | Bounded store | Medium | **Adopt** | Required for long horizons |
| Auto-admit all reflections | — | Faster “learning” | Low | **Reject** | Hallucinated insights as facts |
| Weight-level continual learning | De Lange survey | — | Very High | **Reject** | Wrong substrate for API LLM memory |

### Component 9 — Evaluation & Observability

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| Component-level metrics | RAGAS; handbook | Localize regressions | Medium | **Adopt** | End-to-end F1 insufficient |
| Faithfulness / context relevance scores | RAGAS | Retrieval vs generation blame | Medium | **Prototype** | Reference-free; judge cost |
| Long-horizon regression set | LoCoMo | Multi-session signal | Medium | **Adapt** | Add handbook adversarial cases |
| Structured pipeline traces | Handbook observability | Debuggability | Low–Medium | **Adopt** | Pairs with C7 trace motif |
| Failure taxonomy | Productive failure D3 | Ties metric to assumption | Low | **Adopt** | Deliverable 3 alignment |
| Cost/token monitoring | Ops practice | FinOps | Low | **Adopt** | Context budget invariant |
| End-to-end accuracy only | — | Simple | Low | **Reject** | Cannot satisfy handbook gates |

### Component 10 — Privacy, Safety & Isolation

| Idea | Source | Benefit | Engineering Cost | Decision | Reason |
|------|--------|---------|------------------|----------|--------|
| Mandatory tenant filter on all reads | Handbook; C5 | Prevents cross-tenant leak | Low | **Adopt** | Catastrophic failure mode |
| PII redaction at extraction | Enterprise practice | Compliance | Medium | **Adopt** | Block before LTM |
| Erasure w/ derived-artifact purge | Agentic Unlearning | Stops backflow | High | **Adopt** | Memory-path transferable slice |
| Retrieval blocklist after delete | Agentic Unlearning | Prevents zombie recall | Medium | **Adapt** | Until index rebuild completes |
| Consent / retention policy fields | GDPR-class reqs | Legal operation | Medium | **Prototype** | Tenant-specific rules |
| Parametric machine unlearning | Agentic Unlearning | Weight erasure | Very High | **Defer** | Not applicable to default API LLM |
| Optional tenant isolation | — | Faster MVP | Low | **Reject** | Handbook non-negotiable |
| Memory poisoning tests | Adversarial retrieval | Safety | Medium | **Prototype** | Pair with admission + inject sanitization |
| Tamper-evident audit log | Compliance | Forensics | Medium | **Adopt** | Supports operator trust |

