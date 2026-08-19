# D5-005 — Temporal workflow orchestration

- **Date:** 2026-08-12
- **Status:** accepted (implementation pending)
- **Type:** **Feature M8** (new milestone)
- **Phase:** Post-D6 production hardening
- **Traces to:** ADR-011; `design/sprint_plan.md` background paths; retrospective §12

## Context

Lifecycle jobs (decay, consolidation, reflection) and async conflict LLM fallback currently run in-process or as stubs in `lifecycle/jobs.py` and `conflict/llm.py`. Production target architecture specifies Temporal for durable background work.

## Decision

Introduce **Temporal** workers for:

| Workflow | Replaces / augments |
|----------|---------------------|
| Memory decay + consolidation | `lifecycle/jobs.py` schedules |
| Reflection pipeline | admission-gated reflection path |
| Bulk re-embed | model/dimension changes (I1 ops) |
| Conflict LLM fallback | `conflict/llm.py` queue processing |

API remains synchronous for admit/retrieve; workflows triggered via Temporal client from API or cron schedules.

## Alternatives rejected

- **Celery + Redis broker** — acceptable but Temporal gives stronger durability/visibility for stated stack
- **Keep in-process asyncio** — insufficient for M8 production goal

## Consequences

- Positive: durable retries; observable workflow history
- Negative: Temporal server in compose/K8s; operational complexity
- **Invariant:** INV-02 — workflow side-effects MUST still dual-write Memory + MemoryEvent

## Validation (loop-10 M8 L4)

- [ ] Decay workflow runs without blocking API
- [ ] Workflow failure retries; no duplicate supersession
- [ ] 27/27 regression + M4 lifecycle tests pass
- [ ] Demo: trigger consolidation via Temporal UI or CLI
