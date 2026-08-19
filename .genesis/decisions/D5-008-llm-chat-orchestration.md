# D5-008 — LLM chat orchestration

- **Date:** 2026-08-12
- **Status:** accepted (implemented — loop-08 L4 APPROVE)
- **Type:** **Feature M7** (new milestone)
- **Phase:** Post-D6 production hardening
- **Traces to:** ADR-009; `design/system_design.md` out-of-scope note (LLM inference)

## Context

CMIS builds ranked memory context blocks but does not call an LLM. Target architecture includes GPT-class model for answers. D4 explicitly scoped LLM inference out of D6; M7 adds it as a bounded orchestration layer.

## Decision

- **M7 outcome:** `POST /api/chat` — query → `build_context()` → prompt template → LLM → response
- **LLM provider:** Groq (or OpenAI-compatible) via env `LLM_API_KEY`, `LLM_MODEL` — separate from embeddings (I1 BGE)
- **Response includes:** answer text, injected `memory_id`s, `trace_id`, abstention flag
- **Prompt safety:** memories wrapped as untrusted context (T-03); no tool execution in v1

## Alternatives rejected

- **Client-side LLM only** — breaks audit trail for injection (INV-02 / T-03)
- **Embed LLM inside ranker** — ADR-002 rejected full LLM rerank for latency

## Consequences

- Positive: end-to-end demo: chat with memory
- Negative: API key management; latency + cost per turn
- **Invariant:** INV-03/INV-04 — chat path MUST use same context pipeline as `/api/context`

## Validation (loop-08 M7 L4)

- [x] Chat uses retrieved context (citation memory_ids match)
- [x] Abstention returns explicit empty-context behavior
- [x] PII/confidential memories not leaked in unrelated chat (F-01 regression)
- [x] Integration test with mock LLM provider
