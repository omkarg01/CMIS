# ADR D5-002 — Genesis spine at project root

- **Date:** 2026-08-12
- **Status:** accepted
- **Phase / milestone:** D5 Genesis initialization

## Context
`experiments/naive_baseline/.genesis/` already exists with completed M1–M5 for the D3 productive-failure baseline. D5 requires Genesis workflow evidence for **CMIS implementation**, not baseline experiment workflow.

## Decision
Create a **new** `.genesis/` at `project/` root governing `implementation/`. Do not copy or overwrite naive_baseline genesis state. Reference baseline as read-only D3 evidence.

## Consequences
- Positive: clear separation D3 (failure measurement) vs D5/D6 (improved system)
- Positive: handover standard — unfamiliar engineer reads project `.genesis/`, not experiment subfolder
- Negative: two genesis spines in repo (documented here to avoid confusion)

## Alternatives rejected
- Extend naive_baseline genesis — wrong cognitive job (naive failures vs CMIS fixes)
- Single monorepo genesis — would conflate incompatible milestones
