# Component Scan: Attention & Context

## Component Overview

This component governs how Genesis allocates finite model attention across three competing sources: the live user turn, recent dialogue in the working buffer, and retrieved long-term memories. It defines token budgets, context ordering, compression tradeoffs, and when retrieval should replace raw conversation replay.

Week 1 established external memory with explicit read/write interfaces. Week 2 answers the next bottleneck: **even with perfect retrieval, the downstream LLM still receives a constrained prompt window whose utilization is non-uniform and cost-sensitive.**

---

# Current Architecture

After Week 1 decisions, Genesis assumes:

| Layer | Role | Status |
|-------|------|--------|
| Working memory | Recent turns in the active session | Named, not budgeted |
| Long-term memory | Persisted facts with read/write APIs | Named, not injected |
| LLM context | Single flat prompt | Unspecified layout |

Missing from the design:

- Token budget policy per section (system, memories, history, user)
- Context ordering rules
- Compression or summarization triggers
- Paging between working buffer and external store
- Query-time decision: retrieve vs replay recent turns

```mermaid
flowchart TB
  subgraph current["Current Genesis Context (Week 1 baseline)"]
    WM[Working Memory]
    LTM[Long-Term Memory]
    LLM[LLM Prompt — undefined layout]
    WM --> LLM
    LTM -.->|read API exists| LLM
  end
```

---

# Confidence

**Medium**

Reason:

Week 1 validated external memory and interfaces. Context construction is still implicit. Production risk concentrates here: wrong ordering and over-stuffing produce silent quality loss before retrieval metrics move.

---

# Current Assumptions

- A larger provider context window reduces the need for external memory management.
- Retrieved memories can be concatenated in similarity order.
- Recent dialogue should always fill remaining tokens after system instructions.
- One global token cap is sufficient for all tenants and use cases.

None of these assumptions survive controlled long-context evidence without qualification.

---

# Known Gaps

- No section-level token budget
- No placement policy for high-salience memories (beginning vs end)
- No working-memory eviction when turns exceed budget
- No selective retrieval gate (always retrieve vs skip)
- No latency model for context assembly on the hot path
- No fallback when retrieval returns empty
- No protection against prompt injection via retrieved memory text

---

# Failure Modes

| Failure | Mechanism | User impact |
|---------|-----------|-------------|
| Lost-in-the-middle recall | Critical memory buried mid-prompt | Wrong or generic answers despite correct retrieval |
| Context stuffing | Top-K memories fill budget | Latency and cost spike; model ignores user turn |
| Stale replay | Full transcript replay instead of structured memory | Contradictions and preference drift |
| Empty retrieval panic | No policy when LTM miss | Hallucinated personalization |
| Injection via memory | Untrusted text in memory blocks | Policy bypass |
| KV cost blowup | Long raw history every turn | p95 latency unacceptable at scale |

---

# Research Questions

1. How should Genesis partition a fixed token budget across system, memories, working history, and user input?
2. Where should highest-importance memories appear in the prompt given U-shaped attention utilization?
3. When should the system replay recent turns vs retrieve structured memories?
4. What paging policy moves data between working memory and long-term storage (MemGPT analogy)?
5. Can selective retrieval be implemented at orchestration layer without fine-tuning Self-RAG-style models?
6. Does extending base model context (LongRoPE-class methods) change Genesis architecture or only shift the budget constant?
7. How do we measure context quality independently of end-to-end answer quality?

---

# Cross-Component Landscape Glimpse (Week 2)

Handbook requirement: scan all components; deep validation on Attention & Context.

| Component | Glimpse (Week 2) | Relevance to context |
|-----------|------------------|----------------------|
| Memory model | Week 1: external memory adopted | Defines what gets injected |
| Extraction & admission | A-MAC, ConsistencyGate (2026) | Reduces junk entering context |
| Retrieval | RAG, RETRO | Supplies candidates for ranking |
| Index & storage | FAISS/HNSW (deferred detail) | Latency bound on assembly |
| Ranking | Multi-signal (deferred) | Orders candidates before injection |
| Context construction | **Primary focus this week** | Final prompt layout |
| Reflection & lifecycle | MemGPT, Generative Agents | Background paging and summaries |
| Evaluation | Lost in the Middle protocols | Position-sensitivity tests |
| Privacy & isolation | Tenant filters on retrieval | Must precede injection |

---

# Papers Reviewed

- Vaswani et al., *Attention Is All You Need* (2017)
- Liu et al., *Lost in the Middle* (2023, TACL 2024)
- Packer et al., *MemGPT* (2023)
- Lewis et al., *RAG* (2020)
- Borgeaud et al., *RETRO* (2022)
- Wu et al., *Memorizing Transformers* (2022)
- Asai et al., *Self-RAG* (2023)
- Ding et al., *LongRoPE* (2024)

---

# Key Findings

## Attention Is All You Need

Self-attention makes every token attend to every other token within the window. Complexity scales with context length; attention is the scarce resource Genesis must budget explicitly.

## Lost in the Middle

Relevant information at the start or end of the prompt is used reliably; middle placement degrades performance on multi-document QA and key-value retrieval, including models marketed as long-context.

**Engineering implication:** ranking alone is insufficient; **placement policy** is a first-class design artifact.

## MemGPT

Virtual context management pages between **main context** (in-window) and **external context** (out-of-window) using explicit control flow. Long-term chat agents benefit from eviction and reload of context tiers.

**Engineering implication:** Genesis working vs long-term split maps cleanly to main vs external tiers; paging should be **deterministic orchestration**, not LLM-only control in v1.

## RAG & RETRO

RAG decouples parametric knowledge from retrieved passages at inference. RETRO conditions generation on chunked cross-attention to retrieved documents at train time.

**Engineering implication:** Genesis adopts RAG-style **inference-time** retrieval into prompt sections; RETRO-style fused cross-attention is **out of scope** for the application layer.

## Memorizing Transformers

kNN-augmented attention over a cache of past (key, value) pairs improves long-document modeling inside the transformer stack.

**Engineering implication:** useful metaphor for **vector cache of recent turns**; not adoptable as custom model architecture in Genesis v1.

## Self-RAG

Adaptive retrieve / generate / critique via reflection tokens reduces unnecessary retrieval and improves grounding.

**Engineering implication:** adopt **orchestration-level** retrieve-on-demand and post-retrieval relevance checks; reject requirement to fine-tune reflection tokens into the base model for MVP.

## LongRoPE

Extends positional embeddings to very long windows with non-uniform RoPE rescaling.

**Engineering implication:** shifts the budget constant upward but does not remove Lost-in-the-Middle utilization limits or cost scaling; external memory remains required.

---

# Engineering Assessment

Genesis should treat context assembly as a **policy engine** with:

1. **Fixed budgets** per prompt section (hard caps, tenant-configurable).
2. **Salience-ordered injection** with high-value memories at start and end slots.
3. **Working-memory ring buffer** with summarization or eviction to LTM (async).
4. **Retrieve gate** on the hot path (skip retrieval when working memory suffices).
5. **Observability** of final token counts and section hashes per request.

Reject for MVP:

- Custom transformer layers (Memorizing Transformers, RETRO cross-attention inside model weights).
- LLM-only paging without deterministic guardrails (full MemGPT autonomy).

Prototype:

- Position-aware context builder unit tests using Lost-in-the-Middle key-value tasks adapted to memory snippets.

---

# Priority

**High**

Context policy sits on the critical path between Week 1 memory interfaces and Week 3+ retrieval/ranking quality. Errors here mask retrieval improvements and inflate cost.

---

## References

1. Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). *Attention Is All You Need.* NeurIPS. https://arxiv.org/abs/1706.03762
2. Liu, N. F., Lin, K., Hewitt, J., et al. (2023). *Lost in the Middle: How Language Models Use Long Contexts.* TACL. https://arxiv.org/abs/2307.03172
3. Packer, C., Wooders, S., Lin, K., et al. (2023). *MemGPT: Towards LLMs as Operating Systems.* https://arxiv.org/abs/2310.08560
4. Lewis, P., Perez, E., Piktus, A., et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* NeurIPS. https://arxiv.org/abs/2005.11401
5. Borgeaud, S., Mensch, A., Hoffmann, J., et al. (2022). *Improving Language Models by Retrieving from Trillions of Tokens.* ICML. https://arxiv.org/abs/2112.04426
6. Wu, Y., Rabe, M. N., Hutchins, D., Szegedy, C. (2022). *Memorizing Transformers.* ICLR. https://arxiv.org/abs/2203.08913
7. Asai, A., Wu, Z., Wang, Y., Sil, A., Hajishirzi, H. (2023). *Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection.* https://arxiv.org/abs/2310.11511
8. Ding, Y., Zhang, L. L., Zhang, C., et al. (2024). *LongRoPE: Extending LLM Context Window Beyond 2 Million Tokens.* ICML. https://arxiv.org/abs/2402.13753

---

# Week 2 — Architectural Evolution (Components 3–7)

Component 2 established that attention is finite and context must be budgeted. The scans below record how each subsequent component exposed a new bottleneck and what capability the design **motivates next**—not a final implementation spec.

---

# Component Scan: Memory Extraction & Admission

## Component Overview

Once context is treated as a scarce resource, storing every utterance into long-term memory becomes index pollution. This component decides **what** becomes a durable memory object, **when** it is written, and **how** updates supersede or merge prior facts.

## Current Problem (after Component 2)

Token budgeting reduces prompt cost but does not prevent low-value, duplicate, or unsupported facts from entering the store. A productive-failure pattern: contradictory preferences accumulate because admission is implicit.

## Current Architecture State

| Capability | Status after Component 2 |
|------------|-------------------------|
| WM/LTM tiers + token budgets | Motivated |
| Memory write API (Week 1) | Named, no admission policy |
| Extraction pipeline | Not specified |
| Deduplication / merge | Not specified |
| Confidence / provenance on write | Gap from Week 1 schema |

```mermaid
flowchart LR
  T[Turn stream] --> EXT[Extraction — open]
  EXT --> ADM[Admission — open]
  ADM --> LTM[Long-term store]
  WM[Working memory] --> EXT
```

## Missing Capabilities

- Atomic fact extraction from dialogue
- Typed memory objects (preference, episodic event, profile attribute)
- Admission scoring (utility, novelty, support)
- Write-time contamination control
- Merge vs replace vs noop on near-duplicates
- TTL / decay hooks at admission time

## Failure Modes

| Failure | Mechanism | Impact |
|---------|-----------|--------|
| Store-everything | No gate | Retrieval noise; ranking cost |
| Memory contamination | Hallucinated extract admitted | Persistent wrong premises |
| Duplicate explosion | No dedup | Wasted storage; ranker confusion |
| Stale preference retained | Replace policy missing | User corrections ignored |
| Sensitive retention | No PII admission rules | Compliance risk |

## Research Questions

1. Should extraction be LLM-only, rules-only, or hybrid?
2. Can utility-based admission run without unacceptable write latency?
3. How does ConsistencyGate-style support checking interact with user corrections?
4. What memory types need different admission thresholds?
5. Should importance be assigned at write time (Generative Agents) or at read time only?

## Papers Reviewed

- Chhikara et al., *Mem0* (2025)
- Zhong et al., *MemoryBank* (2023, AAAI)
- Wang et al., *LONGMEM* (2023, NeurIPS)
- Xu et al., *A-MEM* (2025)
- ConsistencyGate (2026)
- Park et al., *Generative Agents* (2023) — importance at creation

## Engineering Findings

**Mem0:** Two-phase extract → update with ADD/UPDATE/DELETE/NOOP against similar memories; reports large token/latency savings vs full-context on LOCOMO. **Transfers:** explicit update operations and dedup-by-similarity. **Does not transfer wholesale:** vendor-specific tool-calling without tenant audit hooks.

**MemoryBank:** Ebbinghaus-inspired decay on memory strength; reinforcement on access. **Transfers:** time-based decay as ranking/admission input. **Does not transfer:** companion-tuned empathy stack as requirement.

**LONGMEM:** SideNet + KV cache bank inside model weights. **Transfers:** decoupled encoder/retriever idea. **Does not transfer:** trainable SideNet for API-hosted Genesis MVP.

**A-MEM:** Zettelkasten-style notes with dynamic linking and memory evolution. **Transfers:** typed note metadata and graph links for multi-hop recall. **Risk:** LLM-driven graph mutation needs deterministic bounds in production.

**ConsistencyGate:** Write-time self-consistency support threshold (τ≈0.7) reduces contamination vs write-everything. **Transfers:** orthogonal to utility scoring—addresses factual support, not salience.

**Generative Agents:** Importance score (1–10) assigned when memory is created. **Transfers:** persist `importance` metadata at admission for later ranking.

## Architecture Changes Motivated

- **Extraction service** producing candidate `MemoryFact` records with provenance pointer to source turn.
- **Admission controller** combining: type prior, novelty vs nearest neighbors, optional support gate, tenant policy.
- **Update resolver** with explicit operations: ADD, MERGE, SUPERSEDE, DELETE, NOOP.

## Remaining Unknowns

- Default thresholds per memory type without over-rejecting implicit user facts
- Async vs sync admission on hot path
- Human-in-the-loop correction bypass rules

## Priority

**High** — upstream of retrieval quality; errors here are not fixable by better ranking alone.

### Evolution snapshot (after Component 3)

```mermaid
flowchart TB
  WM --> EXT[Extraction]
  EXT --> ADM[Admission + update ops]
  ADM --> LTM[(LTM)]
  LTM -.->|not yet indexed| RET[Retrieval — next]
```

---

# Component Scan: Retrieval Augmentation

## Component Overview

Given admitted memories, the system must fetch a small candidate set relevant to the current query. This component covers semantic and hybrid retrieval, episodic vs semantic recall paths, and when retrieval runs relative to the Component 2 retrieve gate.

## Current Problem (after Component 3)

Clean memories still require a **search mechanism**. Dense-only retrieval misses exact entities and names; sparse-only misses paraphrase. Always retrieving wastes latency when WM already holds the answer.

## Current Architecture State

| Capability | Status |
|------------|--------|
| Retrieve gate (Component 2) | Adapt — prototype |
| Vector search | Not chosen |
| Lexical / hybrid | Not chosen |
| Query rewriting | Open |
| Episodic vs semantic indexes | Undifferentiated |

## Missing Capabilities

- Dual-index or fused hybrid retrieval
- Tenant-scoped query embedding
- Provenance-preserving retrieval results
- Optional graph expansion (multi-hop)
- Grounding metadata returned with each hit

## Failure Modes

| Failure | Mechanism |
|---------|-----------|
| Semantic miss | Embedding gap on rare tokens |
| Lexical miss | Paraphrased user query |
| Over-retrieval | Ignoring Self-RAG / gate signals |
| Wrong memory class | Episodic event retrieved for profile query |

## Research Questions

1. Is hybrid dense+BM25 required for conversational memory (replication studies suggest often yes)?
2. When should GraphRAG-style community summaries augment user memory (global vs personal scope)?
3. Does RETRO add anything at application layer vs RAG prompt injection?

## Papers Reviewed

- Lewis et al., *RAG* (2020)
- Karpukhin et al., *DPR* (2020); Lin, *Replication Study of DPR* (2021)
- Borgeaud et al., *RETRO* (2022)
- Asai et al., *Self-RAG* (2023)
- Wu et al., *Memorizing Transformers* (2022)
- Edge et al., *GraphRAG* (2024)

## Engineering Findings

**RAG / DPR:** Dual-encoder dense retrieval strong; replication work argues BM25 is stronger than originally reported and **hybrid fusion often beats dense alone** on QA retrieval. **Transfers:** two-stage retrieve → rerank pipeline.

**Self-RAG:** On-demand retrieval reduces unnecessary context. **Transfers:** gate before index query (aligns with Component 2).

**GraphRAG:** Excels at **global** corpus sensemaking; builds entity graph + community summaries. **Transfers:** optional batch job over tenant corpus—not default for per-user memory atoms. **Does not replace:** vector lookup for “what is user’s allergy?”

**RETRO / Memorizing Transformers:** Model-internal retrieval. **Reject** for MVP application path (same as Component 2).

## Architecture Changes Motivated

- **Retrieval orchestrator:** WM check → (optional) query rewrite → hybrid recall (dense ∪ sparse) → candidate list with scores
- Separate **episodic** (time-stamped events) and **semantic** (profile/preferences) search profiles
- Cap `recall_k` before ranking stage

## Remaining Unknowns

- Query rewriting cost vs benefit on short conversational queries
- GraphRAG incremental update cost for enterprise tenants

## Priority

**High**

### Evolution snapshot (after Component 4)

```mermaid
flowchart LR
  Q[Query] --> GATE[Retrieve gate]
  GATE --> HY[Hybrid retriever]
  HY --> CAND[Candidates k=50-100]
  CAND --> RANK[Ranking — next]
```

---

# Component Scan: Index & Storage Layer

## Component Overview

Memories need a **source of truth** (relational/document) and a **retrieval index** (vector, optional graph). This component covers recall/latency tradeoffs, metadata filtering, incremental updates, deletion consistency, and tenant isolation at the index.

## Current Problem (after Component 4)

Hybrid retrieval assumes fast approximate nearest neighbor search with **mandatory metadata filters** (tenant_id, user_id, memory_type, valid_until). Without a storage split, deletion and updates cannot guarantee retrieval consistency.

## Current Architecture State

| Store | Role | Status |
|-------|------|--------|
| SoT for memory records | Undefined | Gap |
| Vector index | Undefined | Gap |
| Graph edges (optional) | Undefined | Deferred |

## Missing Capabilities

- ANN index choice (HNSW vs IVF) with recall@k SLO
- Filtered vector search (tenant + type + time)
- Tombstone / hard delete propagation to index
- Relational schema for provenance and versioning
- Optional Redis cache for hot memories

## Failure Modes

| Failure | Mechanism |
|---------|-----------|
| Ghost memories | Index not updated on delete |
| Cross-tenant leak | Missing filter on ANN query |
| Recall collapse | Wrong HNSW ef / quantization |
| Write amplification | Re-embed entire corpus on schema change |

## Research Questions

1. Single vector DB vs PostgreSQL + pgvector vs dedicated engine (Milvus/Weaviate)?
2. Is graph storage (Neo4j) required for A-MEM-style links or can edges live in SoT?
3. What consistency window is acceptable between SoT delete and index visibility?

## Papers / Systems Reviewed

- Johnson et al., *Faiss* (2017); Douze et al., *The Faiss library* (2024)
- Malkov & Yashunin, *HNSW* (2018)
- Production patterns: Milvus, Weaviate, Chroma (filtered ANN); PostgreSQL row store; Redis hot cache (engineering literature + vendor docs)

## Engineering Findings

**Faiss / HNSW:** HNSW offers strong ANN recall/latency tradeoff; `ef` tunes accuracy vs speed. Faiss provides GPU scale and IVF variants for larger corpora per user/tenant shard. **Transfers:** treat index as **replaceable adapter** behind retrieval API.

**Hybrid storage pattern (Mem0, Mem0 product descriptions):** vector + graph + KV for different access paths. **Transfers:** SoT in relational/JSON; vector index derived; graph optional for linked memories.

**Does not transfer:** picking a vendor as architecture—Genesis needs **interface** (upsert, delete, search with filters) independent of engine.

## Architecture Changes Motivated

- **Memory SoT** (PostgreSQL-class): canonical record, provenance, version, tombstone timestamp
- **Vector index adapter**: HNSW-backed, filtered by tenant/user
- **Index worker**: async embed + upsert; sync delete path with documented SLA (handbook gate)

## Remaining Unknowns

- Per-tenant sharding vs shared index with strict filters
- Embedding model versioning and reindex strategy

## Priority

**High** (blocks reproducible deletion/isolation tests)

### Evolution snapshot (after Component 5)

```mermaid
flowchart TB
  ADM[Admission writes] --> SOT[(SoT DB)]
  SOT --> IDX[Vector index adapter]
  SOT --> GIX[Optional graph index]
  DEL[Delete/Correct] --> SOT
  DEL --> IDX
```

---

# Component Scan: Ranking & Conflict Resolution

## Component Overview

Retrieval returns many candidates; ranking selects what may enter the token budget. Conflict resolution decides **merge vs replace** when memories disagree on the same slot (e.g., current city, dietary preference).

## Current Problem (after Component 5)

Fast ANN recall optimizes similarity, not **temporal validity** or **user intent**. Without multi-signal ranking, stale preferences outrank fresh corrections—a handbook non-negotiable gate.

## Current Architecture State

| Signal | Status |
|--------|--------|
| Relevance (embedding) | From retriever |
| Recency | Not formalized |
| Importance | Motivated (Generative Agents) |
| Confidence | Open |
| Cross-encoder rerank | Not chosen |

## Missing Capabilities

- Weighted multi-signal score with tunable α per tenant
- Second-stage cross-encoder rerank on top-N
- Temporal validity / supersession links
- Conflict detector on same `(entity, attribute)` key
- Diversity penalty for near-duplicate snippets

## Failure Modes

| Failure | Mechanism |
|---------|-----------|
| Stale wins | High embedding similarity to old phrasing |
| Duplicate slots in prompt | No diversity control |
| Latency spike | LLM rerank on large N |

## Research Questions

1. Generative Agents equal weights vs learned α?
2. Cross-encoder (BGE) vs RankGPT-style LLM rerank for p95 budget?
3. Should supersession be resolved at admission or at rank time?

## Papers Reviewed

- Park et al., *Generative Agents* (2023)
- Xiao et al., *C-Pack / BGE reranker* (2023)
- Sun et al., *RankGPT* (2023, EMNLP)
- Mem0 update phase (merge/replace semantics)

## Engineering Findings

**Generative Agents:** `score = α_r·recency + α_i·importance + α_rel·relevance` with min-max normalization. **Transfers:** default multi-signal ranker v0 with configurable weights.

**BGE reranker:** Cross-encoder on query–passage pairs; accurate but O(N) forward passes. **Transfers:** rerank top 50 → top 8, not entire corpus.

**RankGPT:** Strong zero-shot ranking via permutation prompting; costly and less deterministic. **Prototype** for offline eval; **defer** as default online ranker.

**Mem0 / A-MEM:** Update and link operations imply **structural conflict handling** at write time; ranking must respect `supersedes` pointers.

## Architecture Changes Motivated

- **Ranker v0:** weighted recency + importance + retrieval score
- **Ranker v1 (prototype):** cross-encoder rerank on top-50
- **Conflict policy:** explicit SUPERSEDE edges; ranker deprioritizes invalidated records

## Remaining Unknowns

- Calibrating α without per-tenant overfitting
- LLM importance scoring drift across model versions

## Priority

**High**

### Evolution snapshot (after Component 6)

```mermaid
flowchart LR
  CAND[Candidates] --> MS[Multi-signal score]
  MS --> CE[Optional cross-encoder]
  CE --> OUT[Ordered list for context]
```

---

# Component Scan: Context Construction

## Component Overview

After ranking, the system must **assemble** the prompt: section layout, token budgeting (Component 2), compression of lower-ranked material, and final ordering including edge placement for top memories.

## Current Problem (after Component 6)

Ranking produces an ordered list; Component 2 policies (budgets, edge anchoring) were defined **before** ranker and storage existed. Context construction integrates ranked output with WM, system policy, and compression fallbacks.

## Current Architecture State

| Element | Status |
|---------|--------|
| Section token budgets | Adopt (Component 2) |
| Edge placement | Adopt (Component 2) |
| Input: ranked memories | New dependency |
| Compression of tail ranks | Prototype |
| Final prompt layout spec | Open |

## Missing Capabilities

- Mapping rank positions → prompt zones (anchor vs middle vs tail)
- Drop or summarize tail when over budget
- Stable layout template per provider
- Injection of conflict metadata (“supersedes id=…”)
- End-to-end trace: retrieval id → rank score → prompt offset

## Failure Modes

| Failure | Mechanism |
|---------|-----------|
| Budget overrun | Sum of ranked snippets > cap |
| Lost anchors | Top rank placed only in middle block |
| Over-compression | Summary loses corrective details |

## Research Questions

1. Does edge placement apply to rank positions 1–2 or to importance threshold?
2. When to compress WM vs drop low-ranked LTM?
3. LongRoPE—does provider window change section ratios?

## Papers Reviewed

- Liu et al., *Lost in the Middle* (2023)
- Packer et al., *MemGPT* (2023)
- Asai et al., *Self-RAG* (2023)
- Ding et al., *LongRoPE* (2024)

## Engineering Findings

Component 2 decisions remain valid; Component 7 **binds them to ranked inputs**. Research indicates placement and budgeting dominate end-user recall once recall@k is reasonable. MemGPT motivates explicit paging of ranked chunks into main context under OS-like control—not unbounded concatenation.

## Architecture Changes Motivated

- **Context assembly policy** consuming: `ContextPlan` + `RankedMemory[]` + WM ring
- Rules: ranks 1–2 → edge slots; 3–k → middle block until budget; overflow → drop with trace event
- Optional one-line compression for dropped high-importance items (async follow-up)

## Remaining Unknowns

- Provider-specific template compatibility
- Measuring context construction quality separately from retrieval MRR

## Priority

**High** (closes Week 2 online path: write → retrieve → rank → prompt)

### Evolution snapshot (end of Week 2)

```mermaid
flowchart TB
  subgraph ingest
    WM[Working memory] --> EXT[Extraction]
    EXT --> ADM[Admission]
    ADM --> SOT[(SoT + indexes)]
  end
  subgraph online
    Q[Query] --> GATE[Retrieve gate]
    GATE --> RET[Hybrid retrieval]
    RET --> RANK[Multi-signal + rerank]
    RANK --> CAS[Context assembly]
    CAS --> LLM[LLM]
  end
  SOT --> RET
```

---

## References (Components 3–7)

9. Chhikara, P., et al. (2025). *Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory.* https://arxiv.org/abs/2504.19413  
10. Zhong, W., et al. (2023). *MemoryBank.* AAAI. https://arxiv.org/abs/2305.10250  
11. Wang, W., et al. (2023). *Augmenting Language Models with Long-Term Memory (LONGMEM).* NeurIPS. https://arxiv.org/abs/2306.07174  
12. Xu, W., et al. (2025). *A-MEM: Agentic Memory for LLM Agents.* https://arxiv.org/abs/2502.12110  
13. ConsistencyGate (2026). *Preventing Memory Contamination in LLM Agents via Self-Consistency Admission Control.* https://arxiv.org/abs/2607.22962  
14. Park, J. S., et al. (2023). *Generative Agents.* https://arxiv.org/abs/2304.03442  
15. Karpukhin, V., et al. (2020). *Dense Passage Retrieval.* EMNLP. https://arxiv.org/abs/2004.04906  
16. Lin, J., et al. (2021). *A Replication Study of Dense Passage Retriever.* https://arxiv.org/abs/2104.05740  
17. Edge, D., et al. (2024). *GraphRAG.* https://arxiv.org/abs/2404.16130  
18. Johnson, J., Douze, M., Jégou, H. (2019). *Billion-scale similarity search with GPUs (Faiss).* IEEE TBD. https://arxiv.org/abs/1702.08734  
19. Malkov, Y. A., Yashunin, D. A. (2018). *HNSW.* IEEE TPAMI. https://arxiv.org/abs/1603.09320  
20. Xiao, S., et al. (2023). *C-Pack.* https://arxiv.org/abs/2309.07597  
21. Sun, W., et al. (2023). *Is ChatGPT Good at Search? (RankGPT).* EMNLP. https://arxiv.org/abs/2304.09542  

---

# Component Scan: Reflection & Lifecycle

## Component Overview

The online path (Components 2–7) reads and writes memories under latency pressure. Reflection and lifecycle cover **out-of-band** work: consolidating raw observations into higher-level summaries, decaying low-utility records, and preventing unbounded store growth without blocking the user turn.

## Current Problem (after Component 7)

Admission and ranking keep the hot path usable, but the store still **accumulates** episodic noise, redundant atoms, and stale summaries. Raw logs alone do not support behavioral generalization (Generative Agents). Without scheduled maintenance, retrieval recall stays high while **signal-to-noise** drops over weeks.

## Current Architecture State

| Capability | Status |
|------------|--------|
| Async WM summarization (Component 2/7) | Prototype idea only |
| Reflection → new memory objects | Not specified |
| Decay / TTL enforcement | MemoryBank motif in C3, no scheduler |
| Consolidation jobs | Not specified |

## Missing Capabilities

- Background reflection that emits **derived** memories with lineage to source ids
- Policy for when reflections may be auto-admitted vs human-reviewed
- Lifecycle scheduler (decay, archive, hard delete)
- Consolidation that merges duplicate clusters without breaking supersession
- Metrics on store growth and reflection drift

## Failure Modes

| Failure | Mechanism |
|---------|-----------|
| Reflection hallucination | Derived “insights” admitted as facts |
| Stale summary dominates | Old consolidation outranks fresh atomic facts |
| Unbounded growth | No decay → slower ANN, higher cost |
| Over-aggressive forgetting | Decay removes still-relevant preferences |

## Research Questions

1. Should reflections be a separate memory type with lower default injection priority?
2. How often should consolidation run relative to conversation velocity?
3. Does decay operate on storage (delete) or retrieval weight only?

## Papers Reviewed (synthesized)

**Insight A — Reflection as higher-level memory (Generative Agents):** Periodic synthesis turns observations into inferences that guide behavior; distinct from atomic extraction.

**Insight B — OS-style paging & async summary (MemGPT):** External tier holds bulk history; main context holds working set; background movement between tiers.

**Insight C — Forgetting curves (MemoryBank):** Retention strength decays with time and rises with access—maps to **lifecycle policy**, not model weight updates.

**Insight D — Continual learning literature (De Lange et al., survey):** Catastrophic forgetting is a **training-time** phenomenon; external memory systems avoid weight overwrite but still need **explicit** replay/consolidation policies to prevent store-level interference.

*Generative Agents and MemGPT are not re-summarized here; see Components 2–6. MemoryBank decay overlaps Component 3—lifecycle owns scheduling and enforcement.*

## Engineering Findings

Research converges on one idea: **memory quality is a time-series problem**. The architecture needs asynchronous jobs that compress, link, and retire records while preserving provenance. Reflection outputs must not bypass admission rules (Component 3).

## Architecture Changes Motivated

- **Lifecycle scheduler** (queue-driven): consolidate, reflect, decay, archive
- **Derived memory type** with `derived_from[]` provenance and lower default rank weight
- **Decay as retrieval weight + optional archive**, aligned with MemoryBank; hard delete only via privacy/lifecycle policy

## Remaining Unknowns

- Optimal reflection frequency per tenant tier
- Whether graph-style memory evolution (A-MEM) belongs in lifecycle vs deferred graph store

## Priority

**Medium–High** (not on critical path for first end-to-end demo, but required for long-horizon correctness and cost)

### Evolution snapshot (after Component 8)

```mermaid
flowchart TB
  SOT[(SoT + indexes)]
  SOT --> LIFE[Lifecycle scheduler]
  LIFE --> REF[Reflection / consolidation]
  REF --> ADM[Admission — reuses C3]
  ADM --> SOT
```

## Research Decision Summary

### Guiding Question

How does the system stay accurate and bounded **without** blocking the online memory path?

### Engineering Insight

Treat memory maintenance as **async consolidation with provenance**, not as more context in every turn.

### Design Decision

**Adopt** scheduled reflection/consolidation jobs with derived-memory lineage; **prototype** decay policies; **reject** applying continual-learning weight updates as the primary forgetting mechanism (wrong substrate for API-hosted LLMs).

### Validation Hypothesis

On a multi-session fixture, store size and retrieval precision remain stable over N synthetic days when lifecycle jobs run, vs monotonic growth without jobs.

### Deferred Questions

- System design: job orchestration, idempotency, backpressure (Deliverable 4)
- Productive failure: measure summary drift vs atomic facts (Deliverable 3)
- Implementation: queue choice, retry semantics (Deliverable 6)
- Evaluation: metrics for consolidation quality (Deliverable 6 / verification)

### One-minute Summary

| Question | Decision |
|----------|----------|
| What problem does this solve? | Long-horizon noise, stale summaries, unbounded store growth |
| Should the architecture adopt it? | **Adopt** (async lifecycle + derived memories) |
| Why? | Hot path cannot carry all history; reflection/decay are established agent-memory patterns |
| Deferred Questions | Job design, drift measurement, consolidation eval metrics |

---

# Component Scan: Evaluation & Observability

## Component Overview

Components 2–7 define behavior; evaluation and observability define **how we know** each stage failed. Handbook gates require reproducible benchmarks, component-level signals, and traces—not end-to-end answer accuracy alone.

## Current Problem (after Component 8)

Without decomposed metrics, a wrong answer could stem from admission, retrieval, ranking, or context assembly, and operators cannot tell which invariant broke. End-to-end QA on LoCoMo-style data shows gaps remain even with RAG, especially temporal reasoning—so **component attribution** is mandatory for iteration.

## Current Architecture State

| Capability | Status |
|------------|--------|
| Position-sensitivity eval (Lost in the Middle) | Planned in C2 backlog |
| RAG-style faithfulness/context metrics | Not selected |
| Long-horizon conversational benchmark | LoCoMo identified in memory literature |
| Distributed traces per memory id | Motivated in C7, not specified |

## Missing Capabilities

- Fixed regression dataset with distractors, preference flips, tenant isolation cases
- Per-stage metrics: admission precision, recall@k, MRR after rerank, context budget compliance
- Failure taxonomy mapping symptom → component → violated assumption
- Cost/latency monitoring per stage (tokens, embed calls, rerank calls)
- Offline vs online eval separation

## Failure Modes

| Failure | Mechanism |
|---------|-----------|
| False confidence | High answer score despite retrieval miss |
| Untraceable regression | No versioned eval set when ranker α changes |
| Component blame shift | Only logging final prompt hash |
| Eval–prod skew | Benchmark lacks multi-session temporal cases |

## Research Questions

1. Which RAGAS-style metrics map 1:1 to memory pipeline stages?
2. Is LoCoMo sufficient or must we add tenant/adversarial cases from handbook?
3. What is the minimum trace span set for audit without PII leakage in logs?

## Papers Reviewed (synthesized)

**RAG evaluation decomposition (RAGAS, Es et al.):** Faithfulness, answer relevance, and context relevance can be estimated reference-free—maps to **retrieval quality**, **generation grounding**, and **context construction** respectively.

**Long-horizon agent memory benchmark (LoCoMo, Maharana et al.):** Very long multi-session dialogs with QA categories including temporal and multi-hop; RAG improves but remains far below human—supports **end-to-end** regression plus category breakdown.

*Lost in the Middle eval protocol already assigned to context component; not repeated.*

## Engineering Findings

Evaluation must mirror pipeline stages: **store → retrieve → rank → assemble → generate**. Observability is the runtime counterpart: same boundaries, emitted as structured spans with memory ids and decision codes (gate skip, supersede filter, budget drop).

## Architecture Changes Motivated

- **Regression dataset** aligned to handbook scenarios (contradictions, preference drift, cold start, isolation, sensitive data)
- **Metric suite:** recall@k, nDCG@k (ranker), context utilization, faithfulness-style grounding checks where labels exist
- **Trace schema:** `extract.admit`, `retrieve`, `rank`, `context.assemble`, `inject` with token counts

## Remaining Unknowns

- LLM-as-judge cost envelope for continuous eval vs batch nightly
- How to score temporal validity without gold timelines on proprietary chats

## Priority

**High** (handbook non-negotiable: compare to naive baseline, test isolation/deletion)

### Evolution snapshot (after Component 9)

```mermaid
flowchart LR
  PIPE[Memory pipeline]
  PIPE --> MET[Component metrics]
  PIPE --> TR[Traces]
  MET --> REG[Regression suite]
  TR --> OPS[Operator debug]
```

## Research Decision Summary

### Guiding Question

How do we detect **which component** regressed without running only end-to-end chat scores?

### Engineering Insight

Decompose evaluation along the same boundaries as the architecture (RAGAS-style dimensions + stage traces).

### Design Decision

**Adopt** component-level metrics and trace spans; **prototype** RAGAS-class automated scores on fixed sets; **adopt** LoCoMo-class long-horizon cases where licensing permits, supplemented by handbook adversarial cases.

### Validation Hypothesis

Injected faults (stale preference, wrong tenant filter) change the expected component metric before end-to-end F1 moves.

### Deferred Questions

- Verification test plan and CI gates (Deliverable 6)
- Productive failure baseline CSV schema (Deliverable 3)
- Security eval report format (Deliverable 6)
- Cost monitoring dashboards (implementation)

### One-minute Summary

| Question | Decision |
|----------|----------|
| What problem does this solve? | Untraceable failures; end-to-end score hides stage bugs |
| Should the architecture adopt it? | **Adopt** |
| Why? | Handbook requires reproducible evidence and baseline comparison |
| Deferred Questions | CI integration, baseline format, security eval artifacts |

---

# Component Scan: Privacy, Safety & Isolation

## Component Overview

Memory systems **persist** user data by design. Privacy and isolation define what must never be stored, who can retrieve it, how erasure propagates, and how adversarial or poisoned content is contained—**overriding** retrieval and ranking when in conflict.

## Current Problem (after Component 9)

Component 5 motivates filtered ANN and SoT deletes, but research on **agentic unlearning** shows memory-only or weight-only deletion fails: retrieval can re-introduce “forgotten” facts into context and re-persist them (backflow). Admission (C3) reduces contamination at write time; privacy closes the loop on **erasure, consent, and tenant boundaries**.

## Current Architecture State

| Capability | Status |
|------------|--------|
| Tenant filter on retrieval (C5) | Adopt decision |
| PII admission rules | Open |
| User erasure / GDPR-style delete | Handbook gate, not designed |
| Audit log for memory decisions | Trace motif in C9 |
| Anti-poisoning | Open |

## Missing Capabilities

- PII detection/redaction at extraction
- Consent and retention policy per memory type / tenant
- Erasure workflow: SoT + index + derived artifacts (summaries, links)
- Blocklist / dependency graph for derived memories (agentic unlearning insight)
- Tamper-evident audit for compliance review
- Adversarial retrieval tests (cross-tenant, injection via memory text)

## Failure Modes

| Failure | Mechanism |
|---------|-----------|
| Cross-tenant leak | Missing filter on hybrid search |
| Zombie memory | Index lag after SoT delete |
| Recontamination | Summaries re-encode deleted fact |
| Memory poisoning | Untrusted content admitted as user preference |
| Provenance laundering | Low-trust source rewritten as user history |

## Research Questions

1. Is blocklist + dependency pruning sufficient without parametric unlearning for API LLMs?
2. Which memory types require explicit user consent flags?
3. What retention defaults satisfy enterprise vs consumer tenants?

## Papers Reviewed (synthesized)

**Dual-substrate erasure (Agentic Unlearning / SBU, 2026):** Deleting only weights or only external memory fails due to retrieval→generation→rewrite loops; memory pathway requires purging records **and** derived artifacts, with retrieval filters before return.

**Write-time contamination (ConsistencyGate — cross-ref C3):** Complements privacy by blocking unsupported writes; not a substitute for erasure.

*Parametric unlearning methods (e.g., embedding-space unlearning) target model weights—**out of scope** for default API-LLM deployment; memory-path controls are the transferable slice.*

## Engineering Findings

Privacy is a **cross-cutting invariant**: admission filters, storage keys scoped by tenant, retrieval filters, and lifecycle deletion of derivatives. Isolation failures are catastrophic; correctness failures are not equivalent in severity.

## Architecture Changes Motivated

- **Privacy guard** at extraction (PII classes, block storage)
- **Mandatory tenant_id + user_id** on all records and queries (already C5—elevated to invariant)
- **Erasure workflow** with dependency traversal for derived/reflected memories
- **Audit events** for admit, retrieve, inject, delete (align with C9 traces)

## Remaining Unknowns

- Legal retention minima vs user “delete everything” requests
- Whether provenance-preserving firewalls (PPMF-class ideas) are required for v1 agents with tools

## Priority

**High** (handbook non-negotiable gates: isolation and deletion tested)

### Evolution snapshot (Week 2 complete — Components 2–10)

```mermaid
flowchart TB
  subgraph privacy["Privacy envelope"]
    PII[PII / consent guard]
    ISO[Tenant isolation filter]
  end
  subgraph online
    WM --> EXT --> ADM
    ADM --> SOT[(SoT + indexes)]
    Q --> GATE --> RET --> RANK --> CAS --> LLM
    SOT --> RET
  end
  subgraph background
    SOT --> LIFE[Lifecycle / reflection]
    LIFE --> ADM
  end
  subgraph observe
    online --> TR[Traces + metrics]
    TR --> REG[Regression eval]
  end
  PII --> ADM
  ISO --> RET
  ISO --> SOT
  DEL[Erasure workflow] --> SOT
  DEL --> IDX[Index adapter]
```

## Research Decision Summary

### Guiding Question

How does the system guarantee **no cross-tenant access** and **durable erasure** when memory is derived, summarized, and re-retrieved?

### Engineering Insight

Erasure is a **graph problem on stored artifacts**, not a single-row delete; isolation is a **mandatory filter** on every retrieval path.

### Design Decision

**Adopt** tenant-scoped storage and filtered retrieval; **adopt** erasure workflow with derived-artifact dependency handling (memory pathway from agentic unlearning); **prototype** PII admission rules; **defer** parametric machine unlearning for hosted models; **reject** optional isolation (“best effort” filters).

### Validation Hypothesis

Adversarial cross-tenant queries and post-delete probes return zero hits within the documented consistency window on a fixed eval set.

### Deferred Questions

- Threat model and data-flow diagrams (Deliverable 4)
- Security verification report (Deliverable 6)
- Consent UX and legal retention matrix (product / design)
- Index rebuild policy after large blocklist growth

### One-minute Summary

| Question | Decision |
|----------|----------|
| What problem does this solve? | Leakage, zombie memories, recontamination after delete |
| Should the architecture adopt it? | **Adopt** (isolation + erasure workflow) |
| Why? | Handbook gates; agentic unlearning shows memory-path backflow |
| Deferred Questions | Threat model, security tests, consent/retention policy |

---

## References (Components 8–10)

22. Park, J. S., et al. (2023). *Generative Agents* (reflection). https://arxiv.org/abs/2304.03442  
23. Packer, C., et al. (2023). *MemGPT* (async paging/summary). https://arxiv.org/abs/2310.08560  
24. Zhong, W., et al. (2023). *MemoryBank* (decay). https://arxiv.org/abs/2305.10250  
25. De Lange, M., et al. (2022). *Continual learning survey.* IEEE TPAMI. https://arxiv.org/abs/2403.05175  
26. Es, S., et al. (2023). *RAGAS.* https://arxiv.org/abs/2309.15217  
27. Maharana, A., et al. (2024). *LoCoMo.* ACL. https://arxiv.org/abs/2402.17753  
28. Agentic Unlearning / SBU (2026). https://arxiv.org/abs/2602.17692  
