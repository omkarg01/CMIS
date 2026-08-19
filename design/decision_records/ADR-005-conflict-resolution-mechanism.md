# ADR-005: Conflict Resolution Mechanism (Deterministic + LLM Fallback)

**Status:** Accepted  
**Date:** 2026-08-11  
**Traces to:** D3 B-01, C-01 (contradictions, changing preferences); Decision #7

---

## Context

The D3 naive baseline had **no conflict resolution**. When contradictory or evolving facts were submitted, both remained `ACTIVE`, causing the system to inject conflicting information into context:

- **D3 B-01:** "I am vegetarian" (score 0.994) and "My favorite dinner is grilled steak" (score 0.985) both injected for query "What should I eat tonight?"
- **D3 C-01:** "I prefer tea" and "I switched to coffee" both injected; no temporal precedence

**Problem:** How should the system detect and resolve conflicts when facts evolve or contradict?

---

## Decision

Implement **hybrid conflict resolution**:

1. **Deterministic rules** (fast path, 90% of cases)
2. **LLM reasoning** (fallback for ambiguous cases)

### Conflict Detection

```
New memory candidate admitted
    ↓
Query existing memories:
    same user_id
    same memory_type (PREFERENCE, FACT, etc.)
    high semantic similarity (cosine > 0.8)
    OR same fact_key (if structured extraction)
    ↓
related_memories = [...] (0 to N matches)
    ↓
if related_memories.length > 0:
    run conflict resolver
```

### Resolution Logic

```python
def resolve_conflict(new: Memory, existing: list[Memory]) -> Decision:
    # Rule 1: Temporal supersession (explicit replacement)
    if new.content contains "I switched to", "Now I prefer", "Changed to":
        mark_all(existing, status=SUPERSEDED)
        return ADMIT(new, supersedes=existing)
    
    # Rule 2: Recency (same fact_key)
    if all same fact_key (e.g., "morning_beverage"):
        latest = max(existing, key=lambda m: m.updated_at)
        if new.created_at > latest.updated_at:
            mark(latest, status=SUPERSEDED)
            return ADMIT(new, supersedes=latest)
    
    # Rule 3: Explicit contradiction (mutually exclusive)
    if contradictory_patterns(new, existing):  # e.g., vegetarian vs steak
        if new.confidence > existing[0].confidence:
            mark_all(existing, status=SUPERSEDED)
            return ADMIT(new, supersedes=existing)
        else:
            return REJECT(new, reason="Lower confidence than existing")
    
    # Rule 4: Additive (no conflict)
    if complementary(new, existing):  # e.g., "I also like X"
        return ADMIT(new, related=existing)
    
    # Fallback: LLM reasoning (async)
    return DEFER_TO_LLM(new, existing)
```

### LLM Reasoning (Async Fallback)

```
Prompt:
You are a conflict resolver for a memory system. Given a new memory and existing related memories, determine if they conflict.

New memory: "{new.content}"
Existing memories:
1. "{existing[0].content}" (created {existing[0].created_at})
2. "{existing[1].content}" (created {existing[1].created_at})

Do they conflict? If yes, which should be marked SUPERSEDED?

Options:
A. No conflict; admit new memory alongside existing
B. Conflict; supersede existing memories with new one
C. Conflict; reject new memory (existing more authoritative)
D. Ambiguous; flag for human review

Answer: [A/B/C/D]
Reasoning: ...
```

Response parsed → admission decision applied.

---

## Alternatives Considered

### A1: Always prefer latest (recency-only)
- **Pros:** Simple; deterministic
- **Cons:** **Fails B-01 cases** where old fact is still valid; user may submit old preference by accident

### A2: Always LLM reasoning
- **Pros:** Highest accuracy
- **Cons:** High latency (50-200ms per conflict); cost; D3 target <100ms p95

### A3: Never resolve (store all, let LLM decide at retrieval)
- **Pros:** No write-side complexity
- **Cons:** **Fails B-01, C-01** (contradictions still injected); LLM paralyzed by conflicting context

### A4: User confirmation for every conflict
- **Pros:** Highest accuracy; user in control
- **Cons:** Terrible UX (constant interruptions); not scalable

---

## Decision Rationale

**Why deterministic first:**
- D3 C-01 (tea → coffee) is **simple temporal supersession**: latest wins
- D3 B-01 (vegetarian vs steak) is **explicit contradiction**: mutually exclusive facts
- 90% of conflicts fit simple patterns; don't need expensive LLM call

**Why LLM fallback:**
- Ambiguous cases exist: "I like coffee" + "I sometimes drink tea" (not contradictory)
- LLM can reason about nuance; deterministic rules brittle

**Why async LLM:**
- Fast path (deterministic) returns immediately (<10ms)
- LLM resolution queued as background job; user not blocked

---

## Consequences

### Positive
- **Resolves D3 B-01:** Vegetarian/steak contradiction detected; one superseded (higher confidence or recency)
- **Resolves D3 C-01:** Coffee supersedes tea via temporal rule
- **Scalable:** Deterministic rules handle common cases without LLM cost/latency
- **Flexible:** LLM fallback handles edge cases

### Negative
- **Deterministic brittleness:** Rules may misfire (false positives: mark non-conflicting as conflicting)
- **LLM unpredictability:** Reasoning quality varies; may give wrong answer
- **Async complexity:** LLM fallback deferred; canonical state eventually consistent

### Risks
- **False supersession:** System marks valid memory `SUPERSEDED` incorrectly
  - Mitigation: User can manually restore via API; audit log preserves history
- **Conflict detection miss:** Semantic similarity threshold too high; misses subtle conflicts
  - Mitigation: Tune threshold; add fact_key structured extraction

---

## Implementation Notes

### Deterministic Patterns

**Temporal keywords:**
```python
TEMPORAL_KEYWORDS = [
    "switched to", "changed to", "now I", "no longer",
    "used to", "previously", "now prefer", "instead of"
]

def is_explicit_replacement(content: str) -> bool:
    return any(kw in content.lower() for kw in TEMPORAL_KEYWORDS)
```

**Contradiction patterns (v1):**
```python
CONTRADICTIONS = [
    ("vegetarian", "meat"),
    ("never", "always"),
    ("hate", "love"),  # for same object
    # ... extend
]
```

### LLM Conflict Resolver

**API call:**
```python
def llm_resolve_conflict(
    new: Memory,
    existing: list[Memory]
) -> ConflictDecision:
    prompt = build_conflict_prompt(new, existing)
    response = llm.complete(
        prompt,
        temperature=0.0,  # deterministic
        max_tokens=100
    )
    return parse_conflict_decision(response)
```

**Retry policy:** If LLM fails (timeout, error), default to `ADMIT` (new memory alongside existing); flag for human review.

### Observability

Log every conflict resolution:
```json
{
  "event_type": "CONFLICT_RESOLVED",
  "method": "deterministic_temporal | deterministic_contradiction | llm_fallback",
  "decision": "ADMIT | SUPERSEDE | REJECT",
  "new_memory_id": "uuid",
  "superseded_memory_ids": ["uuid1", "uuid2"],
  "reason": "Temporal keyword: 'switched to'",
  "trace_id": "uuid"
}
```

---

## Validation

- [ ] D3 B-01 regression: submit vegetarian + steak; verify one superseded
- [ ] D3 C-01 regression: submit tea + coffee with temporal keyword; verify tea superseded
- [ ] Additive test: submit "I like coffee" + "I also like tea"; verify both active
- [ ] LLM fallback test: submit ambiguous pair; verify async resolution + audit log

---

## Open Questions (D6)

1. **Fact key extraction:** Structured extraction (NER for entities) or semantic similarity only?
2. **LLM model choice:** GPT-4 vs Claude vs fast local model? Balance accuracy vs cost/latency.
3. **Contradiction patterns:** Extend via user feedback or LLM-generated patterns?
4. **User override:** API to manually mark memories as non-conflicting?

---

## References

- **D3 Evidence:** productive_failure_report.pdf § 4 (B-01, C-01)
- **Research:** 
  - Generative Agents (reflection for consolidation)
  - Knowledge graph conflict resolution (deterministic + heuristics)
- **Related ADRs:** ADR-001 (status=SUPERSEDED), ADR-003 (admission gate runs conflict detection)
