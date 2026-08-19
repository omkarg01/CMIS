# ADR-008: JWT Authentication at HTTP Boundary

**Status:** Accepted (implementation pending)  
**Date:** 2026-08-12  
**Type:** Feature M6 (post-D6)  
**Traces to:** `threat_model.md` §2.2; D5-007; `security_report.md` residual risks

---

## Context

CMIS enforces tenant/user isolation in SQL (INV-01) but the HTTP API accepts scope from clients without authentication. Threat model assumes JWT validation at the gateway.

---

## Decision

- FastAPI dependency validates Bearer JWT on `/api/*`
- Claims supply authoritative `tenant_id` and `user_id`
- Optional `CMIS_AUTH_DISABLED=1` for local dev/tests only
- Align with `api_contracts.md` auth section (to be updated in M6)

---

## Consequences

- Closes gap between threat model and implementation
- Frontend must integrate auth provider or dev tokens
- M6 acceptance tests at HTTP layer

---

## Validation

See `.genesis/checkpoints/M6.md` and `loops/loop-07-m6-jwt/goal.md`
