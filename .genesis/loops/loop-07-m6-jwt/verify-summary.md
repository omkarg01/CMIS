# L4 VERIFY — Loop 07 · M6 JWT Authentication

**Date:** 2026-08-14  
**Verdict:** **APPROVE**  
**Gate:** G5 pass — milestone M6 closed

## Independent checks performed

1. Docker Postgres up on `localhost:5433/cmis`; migrations 001–003 already applied.
2. `pip install -e ".[dev,api,embeddings,retrieval]"` — `PyJWT` in `[api]` extra resolves.
3. M6 acceptance: `pytest tests/test_m6_auth.py -q -v` — **6 passed**, exit 0 (2.87s).
4. Full regression: `pytest tests/ -q` — **52 passed**, exit 0 (8.45s).
5. Dev token CLI: `python scripts/mint_dev_token.py demo-tenant alice` — emits valid HS256 JWT.
6. Code review:
   - `api/auth.py` — `mint_access_token`, `decode_access_token`, `resolve_scope`, mismatch → `TENANT_ISOLATION_VIOLATION`
   - `api/server.py` — `HTTPBearer` on `/api/*`; `/health` public
   - `frontend/src/api.ts` — `Authorization: Bearer` header; scope fallback when no token
7. Backward compat: `CMIS_AUTH_DISABLED=1` uses query/body scope (pytest path).

## Success criteria

| Criterion | Status |
|-----------|--------|
| M6-T1 Missing token → 401 | PASS |
| M6-T1 `/health` unauthenticated | PASS |
| M6-T2 Cross-tenant HTTP isolation | PASS |
| M6-T3 Body tenant mismatch → 403 | PASS |
| M6-T3 Query tenant mismatch → 403 | PASS |
| Auth-disabled backward compat | PASS |
| Full pytest regression (52) | PASS |
| L4 VERIFY APPROVE | PASS |

## Residual notes (non-blocking)

- `CMIS_AUTH_DISABLED=1` must not be set in production compose (documented in `.env.example`).
- Frontend token UX is minimal (localStorage + env var); production IdP integration deferred.

## Next

Start **loop-08-m7-llm-chat** (M7 LLM chat + pipeline stage 6).
