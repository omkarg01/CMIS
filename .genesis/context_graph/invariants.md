# Context Graph — CMIS

Machine-readable graph: `context-graph.json`

## Invariants (human-readable)

| ID | Rule | D3 / ADR |
|----|------|----------|
| INV-01 | Hard tenant + user isolation on every query | D3 E-01, T-01 |
| INV-02 | Memory + MemoryEvent dual write | ADR-001 |
| INV-03 | CONFIDENTIAL excluded from general context | ADR-004, D3 F-01 |
| INV-04 | Abstain when below relevance threshold | ADR-002, D3 G-02 |
| INV-05 | One ACTIVE canonical per superseded topic | ADR-005 |
| INV-06 | Storage layer does not import from context/ranking | modular-architecture |

## How to use

1. Before any loop: confirm planned changes do not violate invariants.
2. After adding a module: update `nodes` and `edges` in `context-graph.json`.
3. L4 VERIFY must explicitly check invariant list for the milestone.

## Regeneration

When `implementation/` grows, re-scan imports and update edges. Invariants are **hand-maintained** — do not auto-delete.
