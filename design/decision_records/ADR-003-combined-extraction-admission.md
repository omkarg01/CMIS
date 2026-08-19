# ADR-003: Combined Extraction and Admission

**Status:** Accepted  
**Date:** 2026-08-11  
**Traces to:** D3 C-01 (query stored as memory), F-01 (SSN admitted); Decision #1

---

## Context

The D3 naive baseline blindly stored **every** user message as a memory. This caused:
- **D3 C-01:** Query "What do I drink in the morning?" stored as memory, retrieved at similarity 1.0 (self-match)
- **D3 F-01:** SSN string stored without PII detection

**Problem:** Not all text is memory-worthy. System needs to:
1. Extract candidate memories from conversational turns
2. Decide whether to admit, merge, reject, or supersede

---

## Decision

**Combine extraction and admission into one logical component** with gated admission:

```
User turn (conversation text)
    ↓
┌──────────────────────────────────────┐
│  Memory Formation                    │
│                                      │
│  1. Extraction                       │
│     - Identify candidate facts       │
│     - Classify memory_type           │
│     - Assign importance, confidence  │
│                                      │
│  2. Admission Gate                   │
│     - PII check (reject/redact)      │
│     - Quality filter (reject queries)│
│     - Conflict detection             │
│     - Decision: ADMIT | MERGE |      │
│                SUPERSEDE | REJECT    │
└──────────────────────────────────────┘
    ↓
Persistent Store (if admitted)
```

### Extraction Criteria
A text span is **memory-worthy** if:
- It contains a fact, preference, constraint, or contextual anchor
- It is NOT a pure question ("What is X?")
- It is NOT conversational filler ("Thanks!", "OK", "I see")

### Admission Policies

| Condition | Action | Rationale |
|-----------|--------|-----------|
| PII detected (SSN, CC, etc.) | `REJECT` (default) or `REDACT` | D3 F-01 failure |
| Pure query ("What is X?") | `REJECT` | D3 C-01 failure |
| Duplicate (exact match) | `REJECT` | Reduce redundancy |
| Supersedes existing fact | `ADMIT` new + mark old `SUPERSEDED` | D3 B-01, C-01 |
| Complements existing (additive) | `MERGE` or `ADMIT` separate | Conflict resolver decides |
| Valid, unique fact | `ADMIT` | Default happy path |

---

## Alternatives Considered

### A1: Separate extraction and admission microservices
- **Pros:** Clean separation of concerns; extraction reusable for other features
- **Cons:** Latency (network hop); dual maintenance burden; D3 shows extraction+admission decisions are tightly coupled (e.g., PII at extraction → block admission)

### A2: Admission-only (store raw text, filter at retrieval)
- **Pros:** Simple write path
- **Cons:** **Fails F-01** (PII persisted); wastes storage on junk; retrieval must filter noise

### A3: LLM-driven extraction for all turns
- **Pros:** High accuracy
- **Cons:** High latency (50-150ms per turn); cost (LLM call per message); D3 baseline was <1ms

### A4: Rule-based extraction only
- **Pros:** Fast; deterministic
- **Cons:** Brittle; misses nuanced facts; D3 did not test edge cases

---

## Decision Rationale

**Why combined:**
- Extraction and admission are **co-dependent**: extracted `memory_type` informs admission policy (e.g., `CONSTRAINT` has longer TTL than `EPISODIC`)
- PII detection must happen **before** storage (D3 F-01)
- Conflict detection requires **comparing** extracted candidate to existing memories (D3 B-01, C-01)

**Why gated admission:**
- Not all conversational text is durable state (queries, filler)
- Privacy/compliance requires rejection before persistence

---

## Consequences

### Positive
- **Resolves D3 C-01:** Queries rejected at admission; never stored
- **Resolves D3 F-01:** PII detected and blocked before storage
- **Reduces storage growth:** Filters low-quality content early
- **Enables conflict resolution:** Admission gate compares new candidate to existing memories

### Negative
- **Extraction accuracy:** Depends on classifier quality (rule-based brittle, LLM slow/costly)
- **Admission false negatives:** May reject valid memories if extraction misclassifies

### Risks
- **PII false negatives:** Detection imperfect; sensitive data may slip through
  - Mitigation: Layered defense (admission block + retrieval filter)
- **Cold-start:** First-time users have no memories for conflict detection
  - Mitigation: Graceful degradation (admit without conflict check)

---

## Implementation Notes

### Extraction Methods (Hybrid Approach)

**Phase 1 (D6):** Rule-based + heuristics
- Regex patterns for facts: "My X is Y", "I prefer Z"
- PII patterns: SSN `\d{3}-\d{2}-\d{4}`, email, phone
- Query patterns: starts with "What", "How", "When" + `?` (reject)

**Phase 2 (post-D6):** LLM-assisted extraction (async)
- Run LLM extraction out-of-band (after immediate rule-based admission)
- Generate `ReflectionMemory` for complex inferences

### Admission Gate Checklist

```python
def admit_memory(candidate: CandidateMemory) -> AdmissionDecision:
    # 1. PII check
    if contains_pii(candidate.content):
        if POLICY == "block":
            return REJECT("PII detected")
        elif POLICY == "redact":
            candidate.content = redact_pii(candidate.content)
    
    # 2. Quality filter
    if is_query(candidate.content):
        return REJECT("Pure query; not memory-worthy")
    
    if is_filler(candidate.content):
        return REJECT("Conversational filler")
    
    # 3. Conflict detection
    existing = find_related_memories(candidate)
    if existing:
        if contradicts(candidate, existing):
            mark_superseded(existing)
            return ADMIT(candidate, reason="Supersedes existing")
        elif duplicates(candidate, existing):
            return REJECT("Duplicate")
    
    # 4. Default admit
    return ADMIT(candidate)
```

---

## Validation

- [ ] D3 C-01 regression: submit query "What do I drink?"; verify not stored
- [ ] D3 F-01 regression: submit "My SSN is 123-45-6789"; verify rejected or redacted
- [ ] Conflict test: submit "I prefer tea" then "I prefer coffee"; verify old superseded
- [ ] False negative test: submit valid fact; verify not rejected

---

## Open Questions (D6)

1. **PII policy:** Block vs redact vs store-and-filter? Default: block. Requires legal review.
2. **Extraction accuracy:** Rule-based sufficient for D6, or need LLM? Measure precision/recall.
3. **Conflict detection scope:** Compare to all user memories or only recent N? Performance vs accuracy tradeoff.

---

## References

- **D3 Evidence:** productive_failure_report.pdf § 4 (C-01, F-01)
- **Research:** 
  - Generative Agents (importance assignment at admission)
  - Self-RAG (admission as retrieval gate analog)
- **Related ADRs:** ADR-004 (PII filtering details), ADR-005 (conflict resolution logic)
