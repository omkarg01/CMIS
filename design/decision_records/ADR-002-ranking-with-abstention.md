# ADR-002: Ranking with Relevance Threshold and Abstention

**Status:** Accepted  
**Date:** 2026-08-11  
**Traces to:** D3 A-01, G-02 (irrelevant retrieval, zero-similarity injection); Decision #5

---

## Context

The D3 naive baseline used **cosine similarity only** to rank memories, then injected **top-K unconditionally**.

**Observed failures:**
- **D3 A-01:** Hiking memory (score 0.999) ranked above door code (score 0.251) for query "What is my office door code?"
- **D3 G-02:** Zero-similarity memories (score 0.0) injected because top-K always fills context, even when no relevant memories exist

**Problem:** How should the system rank memories and decide when **not** to inject anything?

---

## Decision

Implement **multi-signal ranking** with **relevance threshold**:

### Ranking Formula (v1)
```
combined_rank = α_sim * similarity + α_imp * importance + α_rec * recency

where:
  similarity   ∈ [0, 1]  // cosine from vector retrieval
  importance   ∈ [0, 1]  // assigned at admission (Generative Agents)
  recency      ∈ [0, 1]  // decay function (e.g., 1 / (1 + days_since_update))
  α_sim, α_imp, α_rec ∈ [0, 1]  // weights (Σα = 1)
```

### Abstention Policy
```
if combined_rank < threshold:
    drop from context
    
if all memories below threshold:
    return empty memories array
    set abstention_reason = "No memories above threshold {value}"
```

**Default weights (D6 validation TBD):**
- `α_sim = 0.6` (similarity primary signal)
- `α_imp = 0.3` (importance breaks ties; D3 D-01 context budget)
- `α_rec = 0.1` (mild recency bias)

**Default threshold:** `0.3` (D6 to validate via A/B test or offline metrics)

---

## Alternatives Considered

### A1: Similarity-only ranking (D3 baseline)
- **Pros:** Simple; no additional metadata
- **Cons:** **Fails D3 A-01, G-02.** No abstention; no importance weighting

### A2: LLM reranking for all queries
- **Pros:** Highest accuracy (cross-encoder or LLM-as-judge)
- **Cons:** High latency (50-200ms per query); cost (additional LLM call); D3 target was <100ms p95

### A3: Fixed top-K=3 (reduce injection)
- **Pros:** Limits context pollution
- **Cons:** **Still fails G-02** (injects 3 zero-similarity memories); no abstention logic

### A4: Adaptive threshold (learned per user)
- **Pros:** Personalizes relevance bar
- **Cons:** Cold-start problem; complex to tune; deferred to post-D6

---

## Consequences

### Positive
- **Resolves D3 G-02:** Zero-similarity memories filtered by threshold; empty response when no relevant memories
- **Improves D3 A-01:** Importance weighting can boost door-code memory if marked high-importance at admission
- **Supports D3 D-01:** Context budgeting prioritizes high `combined_rank` memories when overflow occurs
- **Research-backed:** Generative Agents (importance), Self-RAG (abstention), Lost in the Middle (ranking matters)

### Negative
- **Weight tuning:** Optimal α values require empirical validation (no D3 evidence)
- **Threshold brittleness:** Fixed threshold may be too high (false abstention) or too low (junk injection)
- **Latency:** Ranking computation adds ~1-5ms per query (acceptable; D3 p95 was <0.15ms, budget is <100ms)

### Risks
- **Cold-start:** New users have no importance metadata initially
  - Mitigation: Default `importance=0.5` for auto-extracted memories; user-submitted facts default `0.8`
- **Gaming:** User marks all memories `importance=1.0`
  - Mitigation: Admission normalizes importance within user's memory distribution

---

## Implementation Notes

### Ranking Pipeline
1. **Retrieval:** Vector index returns top-50 candidates (over-fetch)
2. **Filter:** Remove `status=SUPERSEDED`, `valid_until < now`, `sensitivity_level=CONFIDENTIAL` (unless authorized)
3. **Rank:** Compute `combined_rank` for each candidate
4. **Threshold:** Drop `combined_rank < 0.3`
5. **Top-K:** Take top-5 (configurable via API `top_k` param)
6. **Budget:** Pack into `max_tokens` budget, drop lowest-ranked if overflow

### Observability
Log for each query:
- `retrieval_count` (candidates pre-filter)
- `ranking_count` (candidates post-filter, pre-threshold)
- `injected_count` (final context)
- `dropped_by_threshold` (abstention count)
- `abstention_reason` (if empty result)

---

## Validation

- [ ] D3 A-01 test: door code memory marked `importance=0.9`; verify ranks above hiking (`importance=0.3`)
- [ ] D3 G-02 test: query with no relevant memories; verify empty response + abstention reason
- [ ] Threshold sweep: offline eval with thresholds [0.1, 0.3, 0.5, 0.7]; measure precision@k
- [ ] Latency: p95 ranking latency < 10ms (target: keep total retrieval+rank < 50ms)

---

## Open Questions (D6)

1. **Optimal weights:** Run A/B test or offline RAGAS-style metrics to tune α values
2. **Adaptive threshold:** Should threshold vary by query type (episodic vs semantic)?
3. **Reranking:** Prototype BGE cross-encoder for top-10; measure latency vs accuracy tradeoff

---

## Revisit conditions

- Offline eval shows fixed threshold 0.3 causes false abstention or junk injection above SLO (`design/README.md` § Unresolved Questions #2)
- p95 ranking latency exceeds 10ms target under production candidate volume
- A/B or RAGAS-style metrics identify better α weights than 0.6/0.3/0.1 defaults

---

## References

- **D3 Evidence:** productive_failure_report.pdf § 4 (A-01, G-02)
- **Research:** 
  - Generative Agents (Park et al., 2023) — importance scoring
  - Self-RAG (Asai et al., 2023) — adaptive retrieval, abstention
  - Lost in the Middle (Liu et al., 2023) — ranking placement
- **Related ADRs:** ADR-001 (filters `SUPERSEDED`), ADR-003 (importance assigned at admission)
