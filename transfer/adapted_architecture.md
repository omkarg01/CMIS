# Adapted Architecture — Clinical Patient Context Memory (CPCM)

**Derived from:** CMIS D4 architecture (`design/architecture.md`, `design/data_flow.md`)  
**Target domain:** Healthcare ambulatory / care-team AI  
**Date:** 2026-08-12

---

## Architecture delta summary

```
CMIS                          CPCM (adapted)
────────────────────────────────────────────────────────────
user_id scope          →      patient_id + care_team ACL + role
chat turn ingress      →      FHIR/EHR events + optional chat overlay
vector-only retrieval  →      structured clinical query + vector notes
ADMIT+TAG PHI          →      tiered BLOCK / TAG / REDACT by HIPAA class
LLM conflict async     →      deterministic + clinician confirmation queue
<memories> bullets      →      coded sections + mandatory allergy header
pytest eval only       →      eval + clinician review + adverse-event sim
```

---

## Diagram: High-level adapted system

```mermaid
graph TB
    subgraph Sources["UNTRUSTED / SEMI-TRUSTED SOURCES"]
        EHR[EHR / FHIR Feed<br/>Meds, Labs, Problems]
        Chat[Clinician Chat<br/>optional overlay]
        Patient[Patient Portal<br/>validated inputs]
    end

    EHR --> Gateway
    Chat --> Gateway
    Patient --> Gateway

    Gateway[API GATEWAY + RBAC<br/>━━━━━━━━━━━━━━━━<br/>• OAuth2 / SMART on FHIR<br/>• patient_id + role + facility<br/>• Break-glass audit<br/>• Rate limits]

    Gateway --> CPCM

    subgraph CPCM["CPCM APPLICATION (Trusted Zone)"]
        subgraph Online["ONLINE PATH"]
            ING[Clinical Ingestion<br/>normalize to MemoryFact]
            ADM[Admission + PHI Class<br/>BLOCK | TAG | REDACT]
            CR[Conflict + Clinician Queue<br/>deterministic first]
            RP[Hybrid Retrieval<br/>structured + semantic]
            RK[Ranking<br/>criticality > similarity]
            CC[Context Assembly<br/>allergy floor + citations]
            ING --> ADM --> CR --> RP --> RK --> CC
        end
        subgraph Background["BACKGROUND"]
            LS[Lifecycle<br/>expire entered-in-error]
            AUD[Access Audit Export]
        end
    end

    CPCM --> Store

    subgraph Store["PERSISTENCE"]
        CLIN[(Clinical DB<br/>FHIR-aligned Memory<br/>coded + display)]
        VEC[(Vector Index<br/>notes only)]
        LOG[(MemoryEvent + AccessLog<br/>append-only)]
    end

    CC --> LLM[Clinician AI Prompt<br/>untrusted injection wrapped]
```

---

## Component mapping from CMIS

| CMIS module | CPCM adaptation | Change type |
|-------------|-----------------|-------------|
| Memory Formation / extraction | **Clinical Ingestion** — map Observation, MedicationStatement, AllergyIntolerance to MemoryFact | **Replace** ingress |
| Admission (ADR-003) | Same gate; add **note type filter** (progress vs nursing) | **Extend** |
| PII filter (ADR-004) | **PHI classifier** — HIPAA 18 identifiers; default BLOCK for direct identifiers in general context | **Strengthen** |
| Conflict (ADR-005) | Deterministic temporal + **clinician queue** for med/allergy conflicts | **Replace** LLM hot path |
| Retrieval | **Structured:** active meds query; **Semantic:** note chunks | **Add** layer |
| Ranking (ADR-002) | Add **criticality** signal; reduce α_sim for coded facts | **Retune** |
| Context builder | Section templates; **reserved allergy tokens** | **Replace** format |
| Tenant isolation (INV-01) | **Patient isolation** + facility boundary | **Generalize** |
| GDPR erasure (M5) | Retention policy engine + legal hold | **Extend** |

---

## Removed components (from CMIS)

1. **`user_id`-only storage scope** — replaced by patient + ACL model  
2. **Single-path embedding retrieval** — replaced by hybrid structured-first  
3. **LLM conflict resolver on default path** — moved to confirmation queue  
4. **Unstructured `<memories>`-only prompt** — replaced by clinical sections  
5. **DeterministicEmbedder** — not carried over (production clinical embedder + code-aware retrieval required)

---

## Retained invariants

| ID | CPCM enforcement |
|----|------------------|
| INV-02 | Memory + MemoryEvent dual write; add AccessLog |
| INV-03 | CONFIDENTIAL/PHI tiers excluded from general context |
| INV-04 | Abstain with explicit "insufficient chart data" — never silent fabrication |
| INV-05 | One ACTIVE canonical per clinical fact key (e.g., `med:rxnorm:12345`) |
| INV-06 | Storage layer independent of ranking/context modules |

---

## Trust boundaries (adapted)

```
Clinician (untrusted input text)
    → Gateway (RBAC, patient scope established)
        → CPCM (admission, retrieval, ranking — trusted code)
            → Storage (patient-scoped queries only)
                → LLM (injected context treated as untrusted — CMIS T-03)
```

**Critical boundary:** Patient context MUST be established at gateway before any storage query — same lesson as D3 E-01, generalized from `user_id` to **`patient_id` + authorized role**.

---

## Data model sketch (delta from `design/data_model.md`)

| Field | CMIS | CPCM |
|-------|------|------|
| Scope keys | `tenant_id`, `user_id` | `tenant_id`, `patient_id`, `encounter_id?`, `facility_id` |
| `fact_key` | optional string | **required** RxNorm / SNOMED / LOINC code |
| `memory_type` | preference, fact, … | allergy, medication, problem, lab, preference |
| `sensitivity_level` | CONFIDENTIAL | PHI_TIER_1 … TIER_4 |
| `source` | `source_turn_id` | `source_resource_id`, `source_version`, `ingest_channel` |

---

## Evaluation hooks (maps to CMIS D3 scenarios)

| D3 ID | CPCM adverse-event analogue |
|-------|----------------------------|
| A-01 | Wrong fact ranks above penicillin allergy |
| B-01 | Active + discontinued med both in context |
| C-01 | Stale dose after medication change event |
| F-01 | MRN/SSN in non-clinical summary query |
| G-02 | Irrelevant social history injected when no lab data |
| E-01 | **Cross-patient** leakage (not just cross-user) |
| DELETE | Retention vs erasure under legal hold |

See `transfer/falsification_experiment.md` for the falsification protocol.
