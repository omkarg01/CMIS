# Memory (canonical state)

**Status:** **live** (M1 L4 APPROVE) · `storage/repository.py`

## Summary
Primary table for active memory state. Fast retrieval path reads from here.

## Key fields
- `memory_id`, `tenant_id`, `user_id` (mandatory scope)
- `content`, `memory_type`, `status` (ACTIVE | SUPERSEDED | ARCHIVED | DELETED)
- `importance`, `confidence`, `valid_from`, `valid_until`
- `contains_pii`, `sensitivity_level`
- `supersedes`, `superseded_by`

## Source
`design/data_model.md` §2.1

## Implementation target
`implementation/src/cmis/storage/repository.py` — dual-write on create (M1)  
`implementation/migrations/001_initial.sql` — schema + pgvector

## Related
- [[MemoryEvent]] — audit trail for every change
- [[TenantScope]] — isolation on all queries
