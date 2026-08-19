# ADR-014 — Episodic Memory Links (revision M8.1)

**Status:** Accepted (revised 2026-08-15)  
**Milestone:** M8 Episodic

## Context

M8 v1 linked memories on any sequential phrase and expanded all temporal edges at read time. That incorrectly connected unrelated episodic events (e.g. "tried coffee") to preference states ("prefer tea").

## Decision

1. **Canonical state table** (`memory_canonical_state`) — current-state queries read canonical pointers directly; no chain walking.
2. **Validated transitions only** — episode links created at admission only when `valid_state_transition()` passes (same state domain; prior is not a one-off event).
3. **Query intent routing** — `CURRENT_STATE` vs `HISTORICAL` vs `NEUTRAL`.
4. **Historical reads** — follow only stored edges that re-validate semantically; filter episodic events from preference-history queries.
5. **Supersession first** — `instead of` / explicit replacement supersedes before link logic.

## Consequences

- "What do I prefer?" → canonical state only.
- "What before tea?" → validated predecessors only; unrelated events excluded.
- `instead of` still supersedes (M4 behavior preserved).

## Limitations

- Rule-based semantics (`tried`, `visited` markers).
- Single-hop historical expansion (no multi-hop graph walk by design).
- `state_key` is topic-bucketed (`drink`, `food`, `preference`).
