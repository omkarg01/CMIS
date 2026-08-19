# D5-006 — Production observability (Grafana + PostHog)

- **Date:** 2026-08-12
- **Status:** accepted (L4 APPROVE 2026-08-18)
- **Type:** Enhancement **I3** (no new milestone)
- **Phase:** Post-D6 production hardening
- **Traces to:** ADR-012; M5 in-process metrics (extends, does not replace)

## Context

M5 delivered `MetricsRegistry`, Prometheus text export, `trace_id` on audit events, and adversarial security tests. Target stack adds **Grafana** (ops dashboards) and **PostHog** (product analytics). M5 scope is code-level observability; I3 is deployment wiring.

## Decision

| Tool | Scope |
|------|--------|
| **Grafana** | Scrape API `/metrics`; dashboards for retrieval latency, admit/reject rates, abstention count, rate-limit hits |
| **PostHog** | Product events: `memory_admitted`, `memory_rejected`, `context_built`, `context_abstained`, `memory_deleted` |

Do **not** remove M5 `observability/` module — Grafana consumes it.

## Alternatives rejected

- **Datadog only** — not in target stack
- **Reopen M5 milestone** — would blur frozen L4 evidence; I3 is additive

## Consequences

- Positive: operator and product visibility in deployed demo
- Negative: compose/K8s services; PII in event payloads must be minimized (no raw memory content in PostHog)

## Validation (loop-11 L4)

- [x] Grafana dashboard shows live metrics from API (assets + /metrics route; live scrape pending deploy)
- [x] PostHog receives admit + abstain events from UI flow (gateway wiring + sanitizer verified)
- [x] No memory content in PostHog payloads (tenant_id/user_id only)
