# Loop 07 — M6 changes

**Date:** 2026-08-14  
**Status:** **closed** — L4 APPROVE 2026-08-14

## Code

| File | Change |
|------|--------|
| `api/auth.py` | JWT decode/mint, `RequestScope`, `resolve_scope` |
| `api/server.py` | Bearer auth on `/api/*`; scope from token; `/health` public |
| `config.py` | `is_auth_disabled`, JWT secret/issuer/audience helpers |
| `scripts/mint_dev_token.py` | Dev JWT minting CLI |
| `tests/test_m6_auth.py` | M6-T1–T3 + auth-disabled backward compat |
| `tests/conftest.py` | Pin deterministic embedder in pytest |
| `frontend/src/api.ts` | Bearer header + scope fallback when no token |
| `frontend/src/App.tsx` | Token input + localStorage persistence |
| `pyproject.toml` | `PyJWT` in `[api]` extra |
| `.env.example` | M6 JWT vars documented |

## Behaviour

| Mode | Scope source |
|------|----------------|
| Auth **on** (default) | JWT claims `tenant_id`, `user_id`, `scopes` |
| Auth **off** (`CMIS_AUTH_DISABLED=1`) | Query/body `tenant_id`, `user_id` (pytest/legacy) |

Mismatch between token and body/query scope → `403 TENANT_ISOLATION_VIOLATION`.

## Demo

```powershell
cd implementation
pip install -e ".[dev,api]"
$env:CMIS_JWT_SECRET="dev-secret-change-me"
python scripts/mint_dev_token.py demo-tenant alice
python -m pytest tests/test_m6_auth.py -q
```

**Result:** 6/6 M6 tests; 52/52 full suite (2026-08-14)
