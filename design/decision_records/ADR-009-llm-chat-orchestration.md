# ADR-009: LLM Chat Orchestration Layer

**Status:** Accepted (implementation pending)  
**Date:** 2026-08-12  
**Type:** Feature M7 (post-D6)  
**Traces to:** D5-008; target production architecture

---

## Context

D4/D6 scoped LLM inference out of CMIS core. The system produces context blocks; users need an end-to-end conversational answer path for production demo.

---

## Decision

- New `POST /api/chat` orchestrates: retrieve → rank → context → LLM completion
- LLM via OpenAI-compatible API (Groq GPT-class default)
- Embeddings remain separate (ADR-007 BGE) — not used for generation
- Response includes provenance (`memory_ids`, `trace_id`)

---

## Consequences

- Completes user-facing loop
- Adds latency, cost, and API key management
- Must preserve INV-03, INV-04 on chat path

---

## Validation

See `.genesis/checkpoints/M7.md` and `loops/loop-08-m7-llm-chat/goal.md`
