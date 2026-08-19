# ADR-011: Temporal Workflow Orchestration

**Status:** Accepted (implementation pending)  
**Date:** 2026-08-12  
**Type:** Feature M8 (post-D6)  
**Traces to:** D5-005; `data_flow.md` background paths

---

## Context

Lifecycle and async conflict resolution run in-process. Production target uses Temporal for durable background work.

---

## Decision

- Temporal workers for decay, consolidation, reflection, bulk re-embed, conflict LLM queue
- API triggers workflows; does not block on completion
- Preserve INV-02 dual-write in all workflow activities

---

## Validation

See `.genesis/checkpoints/M8.md` and `loops/loop-10-m8-temporal/goal.md`
