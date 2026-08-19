# ADR-001: Dual Memory Representation (Canonical + Historical)

**Status:** Accepted  
**Date:** 2026-08-11  
**Traces to:** D3 B-01, C-01 (conflicts, stale preferences); Decision #6

---

## Context

The D3 naive baseline stored all memories as equal peers in an undifferentiated list. When preferences changed (D3 C-01: tea → coffee), both memories remained active with equal status, causing the system to inject contradictory information into context.

**Problem:** How should the system represent memory state when facts evolve over time?

---

## Decision

Implement a **dual representation** model:

1. **Canonical State:** Current, authoritative memories (`status=ACTIVE`)
   - Fast-path for retrieval
   - At most one active memory per `(user_id, fact_key)` equivalence class
   - Optimized for "What is my current preference?" queries

2. **Historical Evidence:** Append-only event log (`MemoryEvent`)
   - Records all state transitions: created, updated, superseded, deleted
   - Preserves `content_before` and `content_after`
   - Enables "What did I prefer last year?" queries
   - Supports provenance, audit, and debugging

**Status transitions:**
- New memory admitted → `ACTIVE`
- Conflict detected → old memory → `SUPERSEDED`, new memory → `ACTIVE`
- Low-value memory aged → `ARCHIVED`
- User/admin delete → `DELETED`

---

## Alternatives Considered

### A1: Single unified log (event sourcing)
- **Pros:** Complete history; no dual-write complexity
- **Cons:** Slow retrieval (must replay events to compute current state); D3 latency was <1ms, event sourcing would add 10-50ms per query

### A2: Canonical-only (delete old memories)
- **Pros:** Simple; fast retrieval
- **Cons:** No historical queries; cannot debug "Why did the system return X last month?"; violates audit requirement

### A3: Vector index as single source of truth
- **Pros:** Semantic search built-in
- **Cons:** No transactional updates; no structured queries (e.g., "all memories created this week"); no strong consistency for status updates

---

## Consequences

### Positive
- **Resolves D3 B-01:** Conflict resolver can mark old memory `SUPERSEDED`, preventing dual injection
- **Resolves D3 C-01:** Latest preference `ACTIVE`, old preference `SUPERSEDED` but queryable historically
- **Enables provenance:** Every memory traces to source turn and update history
- **Supports GDPR:** Historical log can retain deletion events without retaining content

### Negative
- **Dual-write complexity:** Must update both canonical table and event log transactionally
- **Storage overhead:** Event log grows unbounded (mitigated by archival policy after N years)
- **Query complexity:** "What did I prefer last year?" requires joining canonical + events, or time-travel query

### Risks
- **Async consistency:** If vector index lags canonical state during update, retrieval may return stale `SUPERSEDED` memory for brief window
  - Mitigation: Use read-after-write consistency guarantee from structured DB; vector index eventually consistent within 1s

---

## Implementation Notes

**Canonical state:** Relational DB (Postgres) or document DB (MongoDB) with indexes on `(tenant_id, user_id, status)`.

**Historical evidence:** Append-only table or event stream (Kafka, EventBridge). Immutable; no updates or deletes except hard GDPR erasure.

**Temporal queries:** API supports `include_archived=true` to retrieve `SUPERSEDED` memories; timestamp filters for "memories active on 2025-01-01."

---

## Validation

- [ ] D3 C-01 regression test: submit "tea" then "coffee"; verify only coffee `ACTIVE`
- [ ] D3 B-01 regression test: submit contradictory facts; verify conflict resolver supersedes one
- [ ] Query `MemoryEvent` log; verify all transitions recorded
- [ ] GDPR delete test: hard delete removes canonical + zeros event content

---

## References

- **D3 Evidence:** productive_failure_report.pdf § 4 (C-01, B-01)
- **Research:** MemGPT (tiered memory); event sourcing patterns (Fowler)
- **Related ADRs:** ADR-005 (conflict resolution), ADR-002 (ranking filters `SUPERSEDED`)
