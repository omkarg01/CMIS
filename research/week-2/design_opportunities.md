# Design Opportunity Review — Week 2

**Duration:** 20 minutes  
**Focus component:** Attention & Context  
**Audience:** Architecture review (design review, not paper summary)

---

## 1. Observed System Problem

Genesis can retrieve the correct long-term memory and still fail the user because:

- The prompt exceeds the configured token budget.
- Critical memories land in the middle of a long history block (Lost in the Middle).
- Every turn pays full transcript cost instead of selective retrieval (Self-RAG insight).
- Operators cannot audit which sections consumed the budget.

**Failure mode link:** measured productive-failure scenario — long conversations with constrained context budget (Handbook Deliverable 3 workload).

---

## 2. Proposed Architecture Amendment

Introduce a **Context Assembly Service (CAS)** between ranking and the LLM provider.

```mermaid
flowchart LR
  subgraph inputs
    SYS[System policy]
    WM[Working memory ring]
    RANK[Ranked memory candidates]
    USER[Current user turn]
  end
  CAS[Context Assembly Service]
  LLM[LLM Provider]
  SYS --> CAS
  WM --> CAS
  RANK --> CAS
  USER --> CAS
  CAS --> LLM
```

### CAS responsibilities

| Stage | Behavior |
|-------|----------|
| Gate | Skip LTM retrieval when WM coverage score exceeds threshold |
| Budget | Enforce floors for system/safety; allocate discretionary tokens |
| Place | Anchor top-K memories at prompt edges; fill middle with lower priority |
| Format | XML/Markdown sections with memory id + provenance |
| Emit | Trace: per-section tokens, hashes, eviction reasons |

---

## 3. Evidence That Transfers

| Source | Claim | Transfers to Genesis? |
|--------|-------|------------------------|
| Liu et al. 2023 | U-shaped context utilization | Yes — placement policy |
| Packer et al. 2023 | Main vs external context tiers | Yes — WM/LTM paging |
| Asai et al. 2023 | On-demand retrieval beats always-on RAG | Yes — orchestration gate |
| Lewis et al. 2020 | Retrieved passages in prompt | Yes — already planned |
| Ding et al. 2024 | Longer windows possible | Partial — shifts budget, not design |

Does **not** transfer without new scope:

- RETRO train-time cross-attention (model training).
- Memorizing Transformers internal kNN layers (custom weights).

---

## 4. Assumptions That Must Hold

1. Downstream model shows position sensitivity similar to published long-context benchmarks (validate on chosen provider).
2. Ranker produces stable ordering turn-to-turn (otherwise edge placement thrashes).
3. Tenant token budgets are configured per deployment (defaults insufficient for enterprise).
4. Memory objects include provenance fields from Week 1 schema work.

---

## 5. Simpler Alternative Considered

**Alternative:** Increase top-K and let the model “figure it out.”

**Rejected because:** Liu et al. show more context ≠ reliable use; cost scales linearly; observability does not improve.

**Cheaper alternative adopted first:** Static section caps + edge placement before any summarization ML.

---

## 6. Complexity, Latency, Cost, Privacy Risks

| Risk | Mitigation |
|------|------------|
| Extra LLM call for retrieve gate | Heuristic gate first; LLM gate only on ambiguous class |
| Summarization drift | Async WM compression with user-visible “memory updated” events |
| Prompt injection via memory | Sanitize + treat memory blocks as untrusted data, not system |
| p95 latency | Budget assembly target < 15 ms excluding retrieval |
| Cross-tenant leakage | Tenant filter before CAS receives candidates (invariant) |

---

## 7. Validation Plan

### Smallest useful prototype

1. Implement CAS with fixed budgets (no ML).
2. Build 30-case eval set: key-value memory snippets at controlled positions.
3. Compare answer accuracy: random order vs edge-anchored vs chronological.

### Success criteria

- Edge-anchored beats chronological by ≥ 15% absolute on key-value recall task.
- 100% of runs respect token ceiling.
- Traces show section token counts.

### Rejection criteria

- No measurable gain on provider in use → placement policy tuned per provider or abandoned.
- Gate increases wrong-skip rate > 5% on memory-required queries → gate disabled by default.

---

## 8. Final Dispositions (Week 2)

| Idea | Disposition |
|------|-------------|
| Section token budgets | **Adopt** |
| Edge placement for top memories | **Adopt** |
| WM/LTM paging API | **Adopt** |
| Orchestration retrieve gate | **Adapt** (prototype) |
| LLM-only MemGPT paging | **Reject** for v1 |
| RETRO / Memorizing Transformer internals | **Reject** |

---

## 9. Design Record Updates Required

- Add `design/data_model.md` section: `ContextPlan` entity (budgets, ordering, trace id).
- Add ADR: *Context Assembly and Token Budget Policy*.
- Link CAS to observability spans in future `design/system_design.pdf`.

---

## References

1. Liu, N. F., et al. (2023). https://arxiv.org/abs/2307.03172  
2. Packer, C., et al. (2023). https://arxiv.org/abs/2310.08560  
3. Asai, A., et al. (2023). https://arxiv.org/abs/2310.11511  
4. Lewis, P., et al. (2020). https://arxiv.org/abs/2005.11401  

---

# Week 2 — Design Opportunities (Components 3–7)

---

## Component 3 — Memory Extraction & Admission

### Observed Problem

Context budgeting (Component 2) limits prompt size but not **store quality**. Evidence from ConsistencyGate: false facts written once propagate as premises. Mem0-style systems show selective extract/update reduces cost vs full transcript.

### Design Opportunity

Introduce an **admission boundary** between extraction and SoT: candidates carry provenance, type, and optional support score; resolver emits ADD | MERGE | SUPERSEDE | DELETE | NOOP.

### Supporting Evidence

- Mem0: extract + update with similarity to top-s memories (LOCOMO gains, latency vs full context)
- ConsistencyGate: support threshold reduces contamination
- Generative Agents: importance at creation feeds later retrieval

### Trade-offs

| Choice | Benefit | Cost |
|--------|---------|------|
| LLM-only admission | Flexible | Latency, audit difficulty |
| Rule + score hybrid | Testable | Tuning burden |
| Strict ConsistencyGate | Safety | May reject implicit facts |

### Decision

**Adopt** typed extraction + update resolver; **prototype** ConsistencyGate on high-risk types; **defer** full A-MEM graph evolution automation.

### Validation Plan

- LoCoMo-style mini-set with contradictory preference updates
- Measure contamination rate write-everything vs gated
- Success: superseded preference not retrievable as active

---

## Component 4 — Retrieval Augmentation

### Observed Problem

Admitted memories are useless if recall misses exact entities or paraphrases. DPR replication: hybrid dense–sparse often beats dense alone.

### Design Opportunity

**Hybrid retriever** with tenant-filtered dense ANN + BM25 (or equivalent sparse) fusion; optional query rewrite only when gate confidence low.

### Supporting Evidence

- Lewis et al., RAG: retrieve-then-generate
- Karpukhin DPR + Lin replication: hybrid value
- Self-RAG: skip retrieval when unnecessary (aligns with gate)

### Trade-offs

- Hybrid: +recall, +index complexity, fusion tuning
- GraphRAG: strong for global corpus questions, heavy offline index build—not default for per-user facts

### Decision

**Adopt** hybrid first-stage retrieval; **adapt** Self-RAG gate; **defer** GraphRAG to tenant analytics; **reject** RETRO internal cross-attention for MVP.

### Validation Plan

- Fixed distractor set: exact name, paraphrase, irrelevant
- Metric: recall@10 hybrid vs dense-only on memory eval set

---

## Component 5 — Index & Storage Layer

### Observed Problem

Handbook gates require **deletion from SoT and retrieval paths**. Single vector collection without SoT cannot satisfy audit or tenant isolation proofs.

### Design Opportunity

Split **canonical memory record** (relational) from **derived embedding index** (HNSW/Faiss-class ANN) with explicit delete propagation SLA.

### Supporting Evidence

- Faiss/HNSW: ANN at scale with tunable recall
- Mem0 architecture descriptions: vector store + structured update path
- Multi-tenant practice: metadata filters mandatory on ANN

### Trade-offs

- Managed vector DB vs pgvector: ops vs control
- Graph store for A-MEM links: +multi-hop, +operational cost

### Decision

**Adopt** SoT + index adapter; **adapt** optional graph edges in SoT; **prototype** engine choice behind interface.

### Validation Plan

- Delete memory id → absent from search within documented window
- Adversarial cross-tenant query → zero foreign hits

---

## Component 6 — Ranking & Conflict Resolution

### Observed Problem

ANN returns plausible but **stale** neighbors. Handbook requires current preferences to beat stale ones.

### Design Opportunity

Multi-signal ranker (recency, importance, relevance) + optional cross-encoder rerank on top-50; **supersession filter** before scoring.

### Supporting Evidence

- Generative Agents scoring formula
- BGE cross-encoder: strong pairwise relevance, bounded N
- RankGPT: high quality but costly for online default

### Trade-offs

- Cross-encoder: +precision, +p95 latency
- LLM ranker: +flexibility, −determinism

### Decision

**Adopt** weighted three-signal ranker; **prototype** BGE rerank; **defer** RankGPT online default.

### Validation Plan

- Preference flip test: new record outranks old on same query
- p95 rank stage budget on top-50 rerank

---

## Component 7 — Context Construction

### Observed Problem

Component 2 defined budgets and placement without ranked input. End of Week 2: ordered memories must map to **zones** (anchor / middle / drop) under a fixed token ceiling.

### Design Opportunity

Bind **ContextPlan** to ranked list: ranks 1–2 → edge slots; 3..k fill middle until budget; emit compression/drop events for observability.

### Supporting Evidence

- Lost in the Middle: placement matters
- MemGPT: deliberate paging into main context, not bulk dump
- Component 2 decisions retained

### Trade-offs

- Strict template: +compliance, −flexibility
- Summarize tail: saves tokens, risks provenance drift

### Decision

**Adopt** zone mapping + hard budget; **prototype** tail summarization with provenance links only.

### Validation Plan

- Reuse Component 2 position-sensitivity eval with ranked inputs
- 100% budget compliance; anchor slots contain rank-1 and rank-2

---

## Week 2 Integrated Disposition Summary

| Component | Primary decision |
|-----------|------------------|
| 2 (prior) | Budgets, gate, edge placement |
| 3 | Admission + update resolver |
| 4 | Hybrid retrieval |
| 5 | SoT + vector index adapter |
| 6 | Multi-signal rank + supersession |
| 7 | Rank-to-prompt assembly policy |

---

## References (extended)

5. Chhikara, P., et al. (2025). https://arxiv.org/abs/2504.19413  
6. ConsistencyGate (2026). https://arxiv.org/abs/2607.22962  
7. Karpukhin, V., et al. (2020). https://arxiv.org/abs/2004.04906  
8. Lin, J., et al. (2021). https://arxiv.org/abs/2104.05740  
9. Park, J. S., et al. (2023). https://arxiv.org/abs/2304.03442  
10. Xiao, S., et al. (2023). https://arxiv.org/abs/2309.07597  
11. Sun, W., et al. (2023). https://arxiv.org/abs/2304.09542  
