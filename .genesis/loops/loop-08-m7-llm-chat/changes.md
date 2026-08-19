# Loop 08 — M7 changes

**Date:** 2026-08-14  
**Status:** **closed** — L4 APPROVE 2026-08-14

## Code

| File | Change |
|------|--------|
| `chat/models.py` | `ChatResponse`, `ChatCompletion` |
| `chat/prompt.py` | T-03 untrusted memory prompt template |
| `chat/llm.py` | `MockChatLLM`, `OpenAICompatibleChatLLM`, factory |
| `chat/service.py` | Stage 6 orchestration via `build_context()` |
| `admin/gateway.py` | `chat()` facade |
| `api/server.py` | `POST /api/chat` |
| `api/serializers.py` | `chat_response_to_dict` |
| `config.py` | LLM provider env helpers |
| `tests/test_m7_chat.py` | M7-T1–T3 + auth gate |
| `frontend/src/api.ts` | `chat()` client |
| `frontend/src/App.tsx` | Chat (M7) button + answer panel |

## Pipeline (stage 6)

```
POST /api/chat → JWT scope → build_context (I4 stages 1–5) → prompt (T-03) → LLM → answer + memory_ids
```

Abstention skips LLM call; returns explicit no-memory answer.

## Demo

```powershell
cd implementation
$env:CMIS_LLM_PROVIDER="mock"
python -m pytest tests/test_m7_chat.py -q
```

**Result:** 4/4 M7 tests; 56/56 full suite (2026-08-14)

## Production LLM

Set `CMIS_LLM_PROVIDER=openai`, `LLM_API_KEY`, optional `LLM_BASE_URL` / `LLM_MODEL` (Groq-compatible default).
