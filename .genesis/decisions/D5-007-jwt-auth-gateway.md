# D5-007 — JWT authentication at HTTP boundary

- **Date:** 2026-08-12
- **Status:** accepted (implemented — loop-07 L4 APPROVE)
- **Type:** **Feature M6** (new milestone)
- **Phase:** Post-D6 production hardening
- **Traces to:** ADR-008; `design/threat_model.md` §2.2; `security_report.md` residual #3

## Context

FastAPI accepts `tenant_id` and `user_id` from request body/query without authentication. Threat model assumes JWT validation at API gateway with tenant/user extraction. M5 defined `UnauthorizedError` / `ForbiddenError` but HTTP enforcement was deferred.

## Decision

- **M6 outcome:** JWT middleware on all `/api/*` routes (except `/health`)
- Extract `tenant_id`, `user_id` (and optional roles) from validated token claims
- **Reject** client-supplied tenant/user that mismatch token (or ignore body scope fields)
- Support dev bypass via `CMIS_AUTH_DISABLED=1` for local pytest/integration only
- Document claim schema in `design/api_contracts.md` (appendix)

## Alternatives rejected

- **API key per tenant only** — insufficient for user-scoped isolation (INV-01)
- **Trust frontend scope fields** — current behavior; fails threat model

## Consequences

- Positive: closes T-01/T-06 class at HTTP boundary; rubric security gate
- Negative: frontend must obtain and send Bearer token
- **Invariant:** INV-01 strengthened at gateway — SQL filters + JWT scope alignment

## Validation (loop-07 M6 L4)

- [x] Request without token → 401
- [x] Token tenant A cannot read tenant B memories
- [x] M1/M5 isolation tests extended or mirrored at HTTP layer
- [x] Dev bypass documented; not default in production compose
