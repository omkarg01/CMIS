# TenantScope (isolation invariant)

**Status:** invariant INV-01 · enforced from M1 · **L4 verified**

## Rule
Every database and vector index query MUST filter by both `tenant_id` AND `user_id` extracted from validated JWT.

## Failure mode (D3)
Cross-user bleed: Alice retrieves Bob's ORION project memory.

## Test
D3 E-01 / M1-T1: Alice query returns only Alice memories; Bob's data never appears.

## Source
`design/threat_model.md` T-01, `design/data_model.md` §8.1

## Related
- [[Memory]] — tenant_id indexed on every row
