# Design Documentation — CMIS D4 Deliverable

**Version:** 1.0  
**Status:** Design Complete  
**Date:** 2026-08-11

---

## Overview

This directory contains the complete D4 (First-Principles System Design) for the **Conversational Memory Intelligence System (CMIS)**. Every design decision traces to D3 measured failures, research evidence, or explicit system requirements.

**Completion Standard:** Another engineer can implement the system without relying on unstated verbal context. Each component has a justified purpose; interfaces, failure handling, security boundaries, metrics, and trade-offs are explicit.

---

## Document Index

### Core Design Documents

| Document | Purpose | Key Contents |
|----------|---------|--------------|
| **[system_design.md](system_design.md)** | Comprehensive system specification | Executive summary, problem statement, architecture, components, capacity, acceptance criteria |
| **[architecture.md](architecture.md)** | Visual architecture diagrams | High-level system, component detail, conflict resolution, privacy layers, lifecycle, data model |
| **[data_flow.md](data_flow.md)** | Detailed data flow diagrams | Online paths (admission, retrieval), background paths (consolidation, reflection, GDPR delete) |
| **[data_model.md](data_model.md)** | Complete schema specification | Memory, MemoryEvent, MemoryIndex, enums, invariants, unresolved decisions |
| **[api_contracts.md](api_contracts.md)** | HTTP API reference | Endpoints, request/response schemas, error semantics, authentication, rate limiting |
| **[threat_model.md](threat_model.md)** | Security & privacy analysis | 8 threats (T-01 to T-08), mitigations, compliance (GDPR, CCPA, HIPAA), security checklist |
| **[sprint_plan.md](sprint_plan.md)** | Implementation roadmap | 5 milestones (M1-M5), acceptance tests, D3 regression matrix, timeline, risks |
| **[production_roadmap.md](production_roadmap.md)** | Post-D6 production plan | BGE, M6–M8, I2–I3, execution order, governance |

### Architecture Decision Records (ADRs)

| ADR | Decision | Traces To |
|-----|----------|-----------|
| **[ADR-001](decision_records/ADR-001-dual-memory-representation.md)** | Dual representation (canonical + historical) | D3 B-01, C-01 (conflicts, stale preferences) |
| **[ADR-002](decision_records/ADR-002-ranking-with-abstention.md)** | Multi-signal ranking with relevance threshold | D3 A-01, G-02 (irrelevant retrieval, zero-similarity) |
| **[ADR-003](decision_records/ADR-003-combined-extraction-admission.md)** | Combined extraction + admission | D3 C-01 (query stored), F-01 (SSN admitted) |
| **[ADR-004](decision_records/ADR-004-pii-filtering-strategy.md)** | Layered PII defense (admission + retrieval + context) | D3 F-01 (SSN in hobbies context) |
| **[ADR-005](decision_records/ADR-005-conflict-resolution-mechanism.md)** | Deterministic + LLM fallback conflict resolution | D3 B-01, C-01 (contradictions, changing preferences) |
| **[ADR-006](decision_records/ADR-006-postgres-pgvector-implementation-stack.md)** | Postgres + pgvector implementation stack (D5/D6) | D4 data model; D5-001 revision |

### Post-D6 ADRs (planned — implementation pending)

| ADR | Decision | Type |
|-----|----------|------|
| **[ADR-007](decision_records/ADR-007-bge-production-embedder.md)** | BGE-small-en-v1.5 production embedder | Enhancement I1 |
| **[ADR-008](decision_records/ADR-008-jwt-http-authentication.md)** | JWT at HTTP boundary | Feature M6 |
| **[ADR-009](decision_records/ADR-009-llm-chat-orchestration.md)** | LLM chat orchestration | Feature M7 |
| **[ADR-010](decision_records/ADR-010-redis-cache-layer.md)** | Redis cache + rate limits | Enhancement I2 |
| **[ADR-011](decision_records/ADR-011-temporal-workflows.md)** | Temporal background workflows | Feature M8 |
| **[ADR-012](decision_records/ADR-012-production-observability.md)** | Grafana + PostHog wiring | Enhancement I3 |
| **[ADR-013](decision_records/ADR-013-hybrid-retrieval-rerank.md)** | Fuzzy + BM25/RRF + cross-encoder rerank | Enhancement I4 |

**Roadmap:** [production_roadmap.md](production_roadmap.md)

---

## D3 Failure → D4 Design Traceability

| D3 Test | Failure | D4 Resolution | Document Reference |
|---------|---------|---------------|-------------------|
| **D3-A-01** | Irrelevant top hit (hiking > door code) | Multi-signal ranking (similarity + importance + recency) | ADR-002, system_design.md §4.4 |
| **D3-B-01** | Contradictory memories (vegetarian + steak) | Conflict resolution → supersession | ADR-005, system_design.md §4.6 |
| **D3-C-01** | Stale preferences (tea + coffee both active) | Temporal validity + status=SUPERSEDED | ADR-001, data_model.md §2.3 |
| **D3-D-01** | Context overflow (all memories dropped) | Importance-aware context budgeting | system_design.md §4.5 |
| **D3-E-01** | Multi-user isolation (PASS) | Preserved as hard invariant | threat_model.md T-01, data_model.md §8.1 |
| **D3-F-01** | PII in context (SSN for hobbies query) | Layered PII filtering (admission + retrieval + context) | ADR-004, threat_model.md T-02 |
| **D3-G-01** | Cold start empty (PASS) | Abstention with empty response | ADR-002 |
| **D3-G-02** | Zero-similarity injection | Relevance threshold + abstention | ADR-002, system_design.md §4.4 |

**Result:** 8/8 D3 scenarios addressed by design.

---

## Research → Design Traceability

| Research Paper | Key Insight | D4 Application |
|----------------|-------------|----------------|
| **Vaswani et al. (2017)** — Attention Is All You Need | Context window constraints | Context budgeting (§4.5), token budget design |
| **Liu et al. (2023)** — Lost in the Middle | U-shaped performance, placement matters | Ranking importance (ADR-002), edge-anchored placement (Phase 2) |
| **Packer et al. (2023)** — MemGPT | Tiered memory, async lifecycle | Dual representation (ADR-001), background jobs (§4.7) |
| **Lewis et al. (2020)** — RAG | Retrieval-augmented generation | Retrieval pipeline (§4.3), semantic search baseline |
| **Park et al. (2023)** — Generative Agents | Importance scoring, reflection | Importance at admission (ADR-003), reflection jobs (§4.7) |
| **Asai et al. (2023)** — Self-RAG | Adaptive retrieval, abstention | Relevance threshold (ADR-002), retrieval gate |
| **Agentic Unlearning (2026)** | Memory-path erasure, cascading delete | GDPR hard delete (data_flow.md Flow 5), threat T-05 |

Full bibliography: `../research/research_landscape.md`

---

## Design Principles

1. **Evidence-Driven:** Every decision traces to D3 failure, requirement, or research
2. **Explicit Over Implicit:** No unstated assumptions; all trade-offs documented
3. **Layered Defense:** Privacy/isolation enforced at multiple stages (gateway, app, storage)
4. **Dual Representation:** Canonical (fast retrieval) + historical (audit/provenance)
5. **Fast Path + Fallback:** Deterministic rules handle 90%, LLM reasoning for edge cases
6. **Async Background:** Lifecycle jobs don't block user requests
7. **Observability First:** Every decision traceable via trace_id → logs → audit
8. **Open Questions Marked:** Unresolved decisions documented, not silently decided

---

## Implementation Path (M1 → M5)

| Milestone | Duration | Critical Path | Acceptance |
|-----------|----------|---------------|------------|
| **M1: Foundation** | 2 weeks | Storage + retrieval + isolation | D3 E-01 regression passes |
| **M2: Admission** | 2 weeks | Extraction + PII filtering | D3 C-01, F-01 regression passes |
| **M3: Ranking** | 2 weeks | Multi-signal ranking + budgeting | D3 A-01, G-02, D-01 regression passes |
| **M4: Conflict + Lifecycle** | 2-3 weeks | Conflict resolution + async jobs | D3 B-01, C-01 regression passes |
| **M5: Observability + Security** | 2-3 weeks | Audit logs + GDPR + adversarial tests | All D3 scenarios pass |

**Timeline:** 8-12 weeks (D4 → D6)

See [sprint_plan.md](sprint_plan.md) for detailed breakdown.

---

## Key Invariants

1. **Tenant Isolation (Hard):** `∀ query Q with tenant T, user U: retrieved ⊆ {m | m.tenant_id=T ∧ m.user_id=U}`
2. **Single Canonical:** At most one `ACTIVE` memory per `(user_id, fact_key)` equivalence class
3. **Privacy Layers:** PII filtered at admission, retrieval, and context construction
4. **Provenance:** Every memory traces to `source_turn_id`; every transition logged to `MemoryEvent`
5. **Abstention:** Empty response when no memories above relevance threshold (no hallucination)
6. **Observability:** Every admission/retrieval/conflict decision traceable via `trace_id`

---

## Unresolved Questions (Deferred to D6)

1. **Ranking weights:** Optimal α_sim, α_imp, α_rec require A/B test or offline metrics
2. **Relevance threshold:** Fixed 0.3 vs adaptive (per-user learning)
3. **PII policy:** Block at admission vs ADMIT+TAG vs redact (recommend ADMIT+TAG; needs legal review)
4. **Conflict LLM model:** GPT-4 vs Claude vs local model (accuracy vs cost tradeoff)
5. **Decay function:** Linear vs exponential vs access-based (MemoryBank research suggests access-based)

See system_design.md §11.2 for complete list.

---

## Validation Checklist

- [x] Every D3 failure has a corresponding design response
- [x] D3 passes (E-01, G-01) preserved as invariants
- [x] Every component has clear responsibility
- [x] Online and background paths explicit
- [x] Current-state and historical-memory behavior explicit
- [x] Conflict resolution explicit
- [x] Retrieval/ranking/abstention explicit
- [x] Context budgeting explicit
- [x] Privacy and tenant isolation explicit
- [x] Lifecycle explicit
- [x] Observability explicit
- [x] API boundaries explicit
- [x] Data model and provenance explicit
- [x] Threat model exists
- [x] Acceptance tests trace back to requirements/failures
- [x] Alternatives and trade-offs documented
- [x] Unresolved questions clearly marked
- [x] No implementation mixed into D4 design

---

## How to Use This Documentation

### For Reviewers (D4 Validation)
1. Start with [system_design.md](system_design.md) (executive summary + overview)
2. Check [sprint_plan.md](sprint_plan.md) D3 regression matrix (§7): verify 8/8 addressed
3. Review [threat_model.md](threat_model.md): security/privacy coverage
4. Spot-check ADRs: trace decisions back to D3 evidence

### For Implementers (D6 Development)
1. Read [sprint_plan.md](sprint_plan.md): pick current milestone (M1-M5)
2. Reference [data_model.md](data_model.md): implement schemas
3. Reference [api_contracts.md](api_contracts.md): implement endpoints
4. Reference [architecture.md](architecture.md) + [data_flow.md](data_flow.md): understand component interactions
5. Use ADRs to understand rationale for non-obvious decisions

### For Stakeholders (Design Review)
1. Read system_design.md §1-2 (problem statement, objectives)
2. Review architecture.md Diagram 1 (high-level system)
3. Check sprint_plan.md §7 (D3 → D4 traceability)
4. Review threat_model.md §4 (compliance: GDPR, CCPA, HIPAA)

---

## Document Maintenance

**Review cadence:** Quarterly or after D6 milestone completion

**Update triggers:**
- D6 implementation uncovers design gap
- New D3-style productive failure discovered
- Research breakthrough (new ranking approach, PII detection)
- Regulatory change (GDPR update, new privacy law)

**Version control:** Git; tag after each milestone (M1-v1.0, M2-v1.1, etc.)

---

## References

### Internal Documents (D1-D3)
- `../reconstruction/first_principles.md` — 15 derived capabilities
- `../reconstruction/failure_anaylsis.md` — 10-stage evolution
- `../research/research_landscape.md` — Component 1-10 research scan
- `../experiments/productive_failure_report.pdf` — D3 measured failures
- `../experiments/baseline_protocol.md` — D3 experimental setup

### External Research
- Vaswani et al. (2017): https://arxiv.org/abs/1706.03762
- Liu et al. (2023): https://arxiv.org/abs/2307.03172
- Packer et al. (2023): https://arxiv.org/abs/2310.08560
- Lewis et al. (2020): https://arxiv.org/abs/2005.11401
- Park et al. (2023): https://arxiv.org/abs/2304.03442
- Asai et al. (2023): https://arxiv.org/abs/2310.11511
- Agentic Unlearning (2026): https://arxiv.org/abs/2602.17692

---

## Contact & Feedback

**Project:** ANTERN Week 5 — Genesis / Learning Through Reconstruction  
**Deliverable:** D4 (First-Principles System Design)  
**Status:** Design Complete, Ready for D6 Implementation

**Next steps:**
1. Stakeholder design review (validate completeness)
2. M1 kickoff (foundation sprint)
3. Iterative implementation (M1 → M5)
4. D6 delivery (improved system operational)

---

**Certification:** This design documentation meets the Genesis handbook D4 completion standard. All components are justified, traced to evidence, and ready for implementation without additional verbal context.

**Signed:** ANTERN D4 Design Team  
**Date:** 2026-08-11
