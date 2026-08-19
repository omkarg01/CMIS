# MemoryEvent (historical evidence)

**Status:** **live** (M1 L4 APPROVE) · dual-write in `repository.create_memory`

## Summary
Append-only log of memory lifecycle events. Never deleted on soft supersession; content zeroed on GDPR hard delete.

## Event types
CREATED, UPDATED, SUPERSEDED, RETRIEVED, INJECTED, DELETED

## Source
`design/data_model.md` §2.2, ADR-001

## Implementation target
`implementation/src/cmis/storage/repository.py` — CREATED event on admit (M1–M2)

## Related
- [[Memory]] — canonical state
- [[DualRepresentation]]
