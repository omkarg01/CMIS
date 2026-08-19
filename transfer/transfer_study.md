# Transfer Study — CMIS → Clinical Longitudinal Patient Context

**Source system:** Conversational Memory Intelligence System (CMIS)  
**Target domain:** Healthcare — ambulatory clinical decision support (long-running patient context for clinician-facing AI)  
**Date:** 2026-08-12  
**CMIS evidence:** `design/`, `.genesis/context_graph/invariants.md`, D3 `baseline_results.csv`, D6 `eval_run.json`

---

## Why this domain

CMIS optimized **single-user conversational memory** for a chat assistant. Healthcare presents the same *class* of problem — **persistent, selective recall under a finite context budget** — but with **multi-actor access**, **coded clinical data**, and **HIPAA-grade safety**. It was not used in the primary project.

---

## 1. What is the analogous memory problem?

**OBSERVATION (CMIS):** LLM assistants forget state across sessions; unconstrained replay is expensive; naive retrieval injects wrong or stale facts (`reconstruction/failure_anaylsis.md`).

**Analogous healthcare problem:** A clinician-facing AI must recall **durable patient state** across visits and encounters — allergies, active medications, problem list, care preferences, recent labs — without pasting the entire EHR into every prompt.

| CMIS framing | Healthcare analogue |
|--------------|---------------------|
| User preference drift (D3 C-01) | Medication change, resolved vs active problems |
| Contradictory memories (D3 B-01) | Chart note vs patient-reported diet; old allergy not cleared |
| Irrelevant retrieval (D3 A-01) | Hiking hobby retrieved instead of penicillin allergy |
| PII in context (D3 F-01) | SSN/MRN injected into low-risk summary query |
| Cold-start abstention (D3 G-02) | No relevant chart data → must not invent clinical facts |

**INFERENCE:** The core job is still **extract → admit → store → retrieve → rank → inject under budget → audit** — but the *subject* is the **patient**, the *actors* are **care-team members**, and the *sources* are **EHR artifacts**, not only chat turns.

---

## 2. Which system invariants remain valid?

From CMIS `.genesis/context_graph/invariants.md` and D4 ADRs — **enduring principles**:

| Invariant / principle | Transfers to healthcare? | Rationale |
|----------------------|--------------------------|-----------|
| **INV-02** Dual canonical + event log | **Yes — strengthened** | HIPAA audit (who saw/changed what); medico-legal trace |
| **INV-03** Confidential excluded from general context | **Yes — strengthened** | PHI tiers; minimum-necessary disclosure |
| **INV-04** Abstain below relevance threshold | **Yes — with protocol change** | Must abstain without fabricating; clinical "I don't know" is safety-critical |
| **INV-05** One ACTIVE canonical per fact key | **Yes** | One active warfarin dose, one active penicillin allergy status |
| Layered PII/PHI defense (ADR-004) | **Yes** | Admission, retrieval, context failsafe still apply |
| Gated admission (ADR-003) | **Yes** | Not every progress note sentence is durable memory |
| Multi-signal ranking + budget (ADR-002) | **Yes** | Safety-critical facts need importance beyond embedding similarity |
| Conflict supersession (ADR-005) | **Partial** | Temporal updates yes; **clinician authority** may override automated supersession |
| **INV-01** Hard tenant + **user** isolation | **Partial** | Tenant ≈ health system; **user-only scope breaks** (see §3) |
| **INV-06** Storage does not import ranking | **Yes** | Modular layering still valid |

**DECISION (transfer):** Treat **auditability, abstention, canonical state, layered PHI, and gated admission** as **domain-independent invariants**. Treat **identity and isolation model** as **domain-specific**.

---

## 3. Which assumptions break?

| CMIS assumption | Breaks in healthcare because | Evidence from CMIS project |
|-----------------|--------------------------------|----------------------------|
| **Single `user_id` owns memories** | Patient is the subject; multiple clinicians, nurses, specialists access overlapping context | D3 E-01 passed with `user_id` filter only — insufficient for care teams |
| **Conversational turn is primary input** | Facts arrive from HL7/FHIR feeds, scanned notes, lab interfaces | ADR-003 tuned for chat queries/filler |
| **Cosine similarity on text embeddings** | Clinical identity uses **RxNorm, SNOMED, LOINC** — paraphrase ≠ same drug | D3 A-01: embedding map made hiking beat door code |
| **ADMIT+TAG for sensitive data** | Some PHI categories may require **block-at-admission** per policy | ADR-004 open question; F-01 severity **high** |
| **Async LLM conflict resolution** | Wrong auto-supersession on medication list is patient harm | ADR-005 LLM fallback tested with MockLLM only |
| **Sub-100ms retrieval acceptable** | Some clinical workflows need deterministic fast path + offline batch | D3 p95 <0.15ms on naive baseline — not representative of EHR latency |
| **User can query own secrets explicitly** | Clinician may not re-query patient SSN; role-based need-to-know | ADR-004 explicit-secret intent detection |
| **GDPR erasure as primary delete model** | US HIPAA retention, legal hold, research consent conflict | M5 GDPR tests exist; HIPAA mapping in `threat_model.md` not fully validated |

**Where the analogy breaks (summary):** CMIS is **B2C conversational** with **single-principal isolation**. Healthcare is **multi-actor, coded, regulated, and safety-critical** — similarity ranking and user-scoped memory are the weakest transfers.

---

## 4. What changes by layer?

### Storage

| CMIS | Adapted (clinical) |
|------|---------------------|
| Postgres + pgvector; `tenant_id`, `user_id` | FHIR-aligned store; **`patient_id`**, **`encounter_id`**, **`facility_id`**, **`source_system`** |
| Plain-text `content` | **Coded fields** (RxNorm, SNOMED) + display text; provenance to document version |
| MemoryEvent audit | **Tamper-evident access log** (HIPAA §164.312); break-glass events |

### Retrieval

| CMIS | Adapted |
|------|---------|
| Vector over-fetch top-50 | **Hybrid:** structured query (active meds, allergies) **then** semantic over notes |
| Filter `tenant_id`, `user_id` | Filter **`patient_id` + role-based ACL** (care team membership) |
| Exclude SUPERSEDED | Exclude **entered-in-error**, **inactive** resources per FHIR status |

### Ranking

| CMIS | Adapted |
|------|---------|
| α_sim 0.6, α_imp 0.3, α_rec 0.1 | ↑ weight **clinical criticality** (allergy > hobby); **guideline precedence** for contradictions |
| Fixed threshold 0.3 | **Role-specific thresholds**; never inject low-confidence clinical facts |

### Context construction

| CMIS | Adapted |
|------|---------|
| Bullet `<memories>` block | **Structured sections:** Allergies, Meds, Problems — with **source citation** (note id, date) |
| Char/token budget | Hard cap + **mandatory safety block** (allergies) reserved floor |
| Edge-anchored placement (research only) | **Safety-first placement** — allergies in fixed header zone |

### Security

| CMIS | Adapted |
|------|---------|
| JWT tenant/user at gateway | **RBAC + patient consent scope**; break-glass with mandatory audit |
| Layered PII regex | **PHI classification** (HIPAA identifiers); block categories that must not reach LLM |
| 100 adversarial cross-tenant tests (M5) | Cross-**patient** + cross-**facility** adversarial suite |

### Evaluation

| CMIS | Adapted |
|------|---------|
| 9-scenario D3 regression JSONL | **Adverse-event injection tests** (wrong allergy, wrong dose) |
| Precision@k on fixed strings | **Clinician review** + automated coded-entity match |
| pytest 27/27 | Plus **latency SLO** under EHR load; **no silent abstention** on critical queries |

---

## 5. Which part of the original architecture should be removed?

| CMIS component | Remove or replace | Reason |
|----------------|-------------------|--------|
| **`user_id` as sole memory principal** | **Remove as primary scope** | Replace with patient-centric ACL + care-team roles |
| **Chat-turn-only extraction pipeline** | **Remove as sole ingress** | Replace with EHR event ingestion + optional conversational overlay |
| **Embedding-only retrieval** | **Remove as primary retrieval** | Structured clinical queries must lead for coded facts |
| **LLM async conflict resolver (default path)** | **Remove from hot path for med facts** | Require deterministic rules + **human confirmation queue** |
| **MockLLM / DeterministicEmbedder** | **Remove before any clinical pilot** | `security_report.md` §6 residual risks |
| **In-process CMISGateway** | **Remove for production** | HTTP + auth boundary required (`threat_model.md` §2) |
| **Optional conversational memory of queries** | Already rejected in CMIS (ADR-003) | Keep rejected — never store clinician questions as patient facts |

**Keep:** Dual-write audit, admission gate, supersession model, abstention, layered confidential filter, milestone regression discipline.

---

## 6. Enduring principles vs project-specific choices

| Enduring principle | Project-specific choice |
|--------------------|-------------------------|
| Measure failures before designing fixes | D3 baseline protocol |
| Trace design to evidence | ADR + D3 matrix |
| Abstention beats hallucination | Fixed 0.3 threshold |
| Layered sensitive-data defense | Regex SSN patterns |
| Genesis L4 verify per milestone | Postgres on port 5433 |
| Fixed 9-case eval JSONL | Alice/Bob tenant fixtures |

---

## References (internal)

- `design/decision_records/ADR-001` through `ADR-006`
- `design/threat_model.md` — HIPAA mapping §4
- `verification/evaluation_dataset.jsonl`
- `journal/project_retrospective.md` §12 Second iteration
