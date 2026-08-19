# Research Landscape

## Component 1 — Memory Model & Representation

Status: **Reviewed (Week 1)**

See `research/week-1/component_scan.md` for decisions: external memory, explicit read/write interfaces, scoring-based retrieval (prototype), reject differentiable memory matrix.

---

## Component 2 — Attention & Context

Status: **Reviewed (Week 2)**

---

### Paper 1 — Attention Is All You Need (Vaswani et al., 2017)

**Status:** Reviewed

**Problem:** Sequence modeling with recurrent networks was hard to parallelize and struggled with long-range dependencies.

**Motivation:** Replace recurrence with attention so all positions interact directly.

**Mechanism:** Multi-head self-attention with positional encoding; encoder-decoder cross-attention.

**Key Contribution:** Attention as the primary compositional operator; $O(n^2)$ pairwise interactions within the window.

**Strengths:** Parallelizable training; strong baseline for all modern LLMs Genesis integrates with.

**Weaknesses:** Quadratic cost in sequence length; fixed window at inference unless extended.

**Limitations:** No persistent memory across sessions; context is ephemeral per forward pass.

**Production Implications:** Every token in the prompt competes for attention; Genesis must treat context as a finite resource.

**Genesis Design Opportunity:** Define explicit **attention budget** (token caps) as a first-class configuration object.

**Decision:** **Adopt** (as constraint framework, not as implementation to rebuild).

---

### Paper 2 — Lost in the Middle (Liu et al., 2023)

**Status:** Reviewed

**Problem:** Unknown whether LLMs actually use long input contexts effectively.

**Motivation:** Providers advertise long windows; systems designers assume uniform utilization.

**Mechanism:** Controlled multi-document QA and key-value retrieval with shuffled evidence positions.

**Key Contribution:** U-shaped performance vs. position; degradation as length increases even for long-context models.

**Strengths:** Clear experimental protocol reusable for Genesis context QA eval.

**Weaknesses:** Tasks differ from conversational memory; provider-specific variance.

**Limitations:** Does not prescribe optimal prompt templates for all model families.

**Production Implications:** Ranking without **placement policy** under-delivers; middle sections are high-risk.

**Genesis Design Opportunity:** Edge-anchored injection for top-ranked memories; section ordering spec in CAS.

**Decision:** **Adopt**

---

### Paper 3 — MemGPT (Packer et al., 2023)

**Status:** Reviewed

**Problem:** Fixed context windows block long document analysis and multi-session agents.

**Motivation:** OS virtual memory analogy — page between fast and slow tiers.

**Mechanism:** Main context (in-window) vs external context; functions to move data between tiers; interrupt-driven control flow.

**Key Contribution:** Demonstrates long-horizon agents with explicit paging rather than bigger windows alone.

**Strengths:** Aligns with Genesis WM/LTM split; includes reflection hooks for lifecycle.

**Weaknesses:** LLM-controlled paging reduces determinism; evaluation domains differ from enterprise multi-tenant chat.

**Limitations:** Not a complete privacy or tenant isolation story.

**Production Implications:** Requires orchestrator-enforced paging API and audit logs.

**Genesis Design Opportunity:** `page_in` / `page_out` operations on memory ids with budget checks.

**Decision:** **Adapt**

---

### Paper 4 — RAG (Lewis et al., 2020)

**Status:** Reviewed (context role)

**Problem:** Parametric LMs alone underperform on knowledge-intensive tasks.

**Motivation:** Non-parametric memory via retrieved documents at inference.

**Mechanism:** Retrieve passages → concatenate into prompt → generate.

**Key Contribution:** Decouples knowledge store from model weights for updatable facts.

**Strengths:** Matches Genesis LTM injection path; extensive production tooling.

**Weaknesses:** Naive RAG always retrieves; sensitive to distractors and ordering.

**Limitations:** Does not specify conversational memory lifecycle or user-specific stores.

**Production Implications:** Retrieved memories occupy the same budget as dialogue; must coexist with CAS.

**Genesis Design Opportunity:** Dedicated `<retrieved_memories>` section with citation metadata.

**Decision:** **Adopt**

---

### Paper 5 — RETRO (Borgeaud et al., 2022)

**Status:** Reviewed

**Problem:** Scaling LM quality requires ever-larger parametric models and training data.

**Motivation:** Condition generation on retrieved chunks via cross-attention at scale (trillions of tokens).

**Mechanism:** Frozen BERT retriever + chunked cross-attention in transformer stack.

**Key Contribution:** Strong performance with fewer parameters when retrieval database is massive.

**Strengths:** Theoretical upper bound on retrieval-augmented generation quality.

**Weaknesses:** Requires training/inference stack Genesis does not control in MVP.

**Limitations:** Not an application-layer pattern for tenant-specific conversational memory.

**Production Implications:** Informs retrieval index investment; not MVP implementation path.

**Genesis Design Opportunity:** Separate **retrieval index SLA** from **prompt injection** concerns.

**Decision:** **Reject** (for application architecture); **Defer** cross-attention ideas to self-hosted model track.

---

### Paper 6 — Memorizing Transformers (Wu et al., 2022)

**Status:** Reviewed

**Problem:** LMs cannot use new information at inference without weight updates.

**Motivation:** External non-differentiable memory of past (key, value) pairs with kNN lookup in one layer.

**Mechanism:** kNN-augmented attention layer combining local self-attention and memory lookup.

**Key Contribution:** Scales to 262K token memory cache with perplexity gains on long documents.

**Strengths:** Validates that **cached past representations** help long-range tasks.

**Weaknesses:** Custom architecture; memory eviction is FIFO-style at layer level.

**Limitations:** Not portable to API-hosted GPT-class models.

**Production Implications:** Conceptual parallel to caching recent turn embeddings in orchestration.

**Genesis Design Opportunity:** Optional semantic cache for WM (deferred).

**Decision:** **Reject** internal layer; **Defer** orchestration cache.

---

### Paper 7 — Self-RAG (Asai et al., 2023)

**Status:** Reviewed

**Problem:** Fixed-count RAG retrieval hurts versatility and adds noise.

**Motivation:** Model should decide when to retrieve and critique passage utility.

**Mechanism:** Reflection tokens (Retrieve, IsRel, IsSup, IsUse) trained into the LM.

**Key Contribution:** Adaptive retrieval improves factuality vs always-on RAG.

**Strengths:** Directly addresses unnecessary retrieval latency.

**Weaknesses:** Requires fine-tuned model; token vocabulary changes.

**Limitations:** Genesis MVP uses third-party APIs.

**Production Implications:** Implement **gate + relevance scorer** outside the model.

**Genesis Design Opportunity:** Retrieve gate on hot path; log skip reasons.

**Decision:** **Adapt**

---

### Paper 8 — LongRoPE (Ding et al., 2024)

**Status:** Reviewed

**Problem:** Extending context beyond ~128k is expensive and unstable with uniform positional interpolation.

**Motivation:** Non-uniform RoPE rescaling preserves short-context quality while extending length.

**Mechanism:** Evolutionary search for rescale factors; progressive extension to 2048k tokens.

**Key Contribution:** Shows million-token windows are technically feasible with embedding changes.

**Strengths:** Reduces pressure on WM ring size for providers that adopt it.

**Weaknesses:** Does not fix utilization bias (Lost in the Middle); inference cost still scales.

**Limitations:** Vendor-specific; Genesis cannot assume all tenants use LongRoPE-extended models.

**Production Implications:** Increase default WM ring **only** when tenant model profile supports it.

**Genesis Design Opportunity:** Model profile registry: `{context_limit, placement_sensitivity, cost_per_1k}`.

**Decision:** **Defer** (environment-dependent)

---

## Remaining Components (Landscape Glimpse — Week 2)

| Component | Status |
|-----------|--------|
| Components 2–7 | Reviewed in `research/week-2/component_scan.md` |
| Components 8–10 | Reviewed below |

---

## Component 8 — Reflection & Lifecycle

Status: **Reviewed (Week 2)**

**Synthesized insight:** Generative Agents (reflection), MemGPT (async tier movement), and MemoryBank (decay) address the same engineering gap—**maintaining a useful store over time**—via different mechanisms. Continual-learning weight-update literature is a **different problem** (parametric forgetting); external memory needs explicit lifecycle jobs.

**Decision:** **Adopt** async reflection/consolidation with derived-memory lineage; **adapt** decay as retrieval/archive policy.

*Park et al. and Packer et al. are documented under Components 2/6; not duplicated here.*

---

## Component 9 — Evaluation & Observability

Status: **Reviewed (Week 2)**

### RAGAS (Es et al., 2023)

**Problem:** RAG systems fail in multiple independent dimensions.

**Engineering insight:** Decompose into faithfulness, answer relevance, and context relevance—maps to rank/assemble vs generate.

**Decision:** **Prototype** automated reference-free metrics on fixed eval slices; **adopt** stage-boundary evaluation concept.

### LoCoMo (Maharana et al., 2024)

**Problem:** Prior dialogue evals too short to stress long-term memory.

**Engineering insight:** Multi-session QA with temporal categories exposes gaps RAG alone does not close.

**Decision:** **Adapt** as long-horizon regression reference; extend with handbook adversarial/isolation cases.

---

## Component 10 — Privacy, Safety & Isolation

Status: **Reviewed (Week 2)**

### Agentic Unlearning / memory-path erasure (2026)

**Problem:** Delete-from-weights or delete-from-index alone fails; retrieval reintroduces forgotten facts (backflow).

**Engineering insight:** Erasure must purge **derived artifacts** and filter retrieval; parametric unlearning is secondary for API-LLM deployments.

**Decision:** **Adopt** memory-path erasure workflow; **defer** weight unlearning for default architecture.

**Cross-reference:** Tenant filters (Component 5), PII admission (Component 3), ConsistencyGate (write-time support).

---

## Architecture Decision Summary (Week 2 — full component map)

```mermaid
flowchart TB
  subgraph privacy["C10 Privacy envelope"]
    PII[PII / consent]
    ISO[Tenant isolation]
  end
  subgraph online["C2–C7 Online path"]
    WM --> EXT --> ADM --> SOT[(C5 SoT + index)]
    Q --> GATE --> RET --> RANK --> CAS --> LLM
    SOT --> RET
  end
  subgraph background["C8 Lifecycle"]
    SOT --> LIFE[Scheduler]
    LIFE --> ADM
  end
  subgraph observe["C9 Eval / observability"]
    online --> TR[Traces + metrics]
  end
  PII --> ADM
  ISO --> RET
  ISO --> SOT
```

---

## References

1. Vaswani, A., et al. (2017). https://arxiv.org/abs/1706.03762  
2. Liu, N. F., et al. (2023). https://arxiv.org/abs/2307.03172  
3. Packer, C., et al. (2023). https://arxiv.org/abs/2310.08560  
4. Lewis, P., et al. (2020). https://arxiv.org/abs/2005.11401  
5. Borgeaud, S., et al. (2022). https://arxiv.org/abs/2112.04426  
6. Wu, Y., et al. (2022). https://arxiv.org/abs/2203.08913  
7. Asai, A., et al. (2023). https://arxiv.org/abs/2310.11511  
8. Ding, Y., et al. (2024). https://arxiv.org/abs/2402.13753  
9. Es, S., et al. (2023). https://arxiv.org/abs/2309.15217  
10. Maharana, A., et al. (2024). https://arxiv.org/abs/2402.17753  
11. Agentic Unlearning (2026). https://arxiv.org/abs/2602.17692  
