# ADR-004: PII Filtering Strategy (Layered Defense)

**Status:** Accepted  
**Date:** 2026-08-11  
**Traces to:** D3 F-01 (SSN in hobbies context); Decision #11 (privacy)

---

## Context

**D3 F-01 failure:** User submitted "My SSN is 123-45-6789" and "I like gardening." Query "Tell me about my hobbies" retrieved SSN memory (score 0.9998) ahead of gardening (score 0.214), injecting sensitive PII into prompt context.

**Problem:** How should the system prevent PII from reaching the LLM prompt?

---

## Decision

Implement **layered PII defense** with filters at multiple stages:

```
User input
    ↓
┌────────────────────────────────────────┐
│ Layer 1: Admission Filter              │
│  - Detect PII patterns                 │
│  - Decision: BLOCK | REDACT | ADMIT+TAG│
└────────────────────────────────────────┘
    ↓ (if admitted)
Persistent Store
    ↓ (retrieval query)
┌────────────────────────────────────────┐
│ Layer 2: Retrieval Filter              │
│  - Exclude CONFIDENTIAL memories       │
│  - Unless query explicitly authorized  │
└────────────────────────────────────────┘
    ↓
┌────────────────────────────────────────┐
│ Layer 3: Context Construction Filter   │
│  - Final safety check before injection │
│  - Redact if slipped through           │
└────────────────────────────────────────┘
    ↓
LLM Prompt
```

### Layer 1: Admission (Write-Time)

**Default policy (D6):** `ADMIT+TAG`
- Detect PII → set `contains_pii=true`, `sensitivity_level=CONFIDENTIAL`
- **Store** the memory (user may need it for legitimate queries)
- Tag prevents accidental retrieval

**Alternative policies (configurable):**
- `BLOCK`: Reject admission entirely (strictest; may frustrate users)
- `REDACT`: Replace PII with `[REDACTED]` before storage (lossy)

**PII Patterns (v1):**
- SSN: `\d{3}-\d{2}-\d{4}`
- Credit card: `\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}`
- Email: `[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}`
- Phone: `\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}`
- Medical ID, passport (NER model or extended regex)

### Layer 2: Retrieval (Read-Time)

**Filter rule:**
```
if memory.sensitivity_level == CONFIDENTIAL:
    if query.intent != "explicit_secret_request":
        exclude from candidates
```

**Intent detection (v1):** Keyword match
- Explicit: query contains "SSN", "social security", "password", "credit card"
- Implicit: query is general ("hobbies", "preferences") → exclude

**Intent detection (v2):** LLM classifier (async, post-D6)

### Layer 3: Context Construction (Failsafe)

**Final scan before injection:**
- Regex scan all `RetrievedMemory.content` in context block
- If PII pattern detected despite filters: `REDACT` or `DROP`
- Log incident for audit

---

## Alternatives Considered

### A1: Block-only at admission
- **Pros:** Prevents PII persistence; simplest
- **Cons:** **Fails legitimate use cases** ("What is my SSN?" query); user frustration

### A2: Store-and-filter (retrieval-only defense)
- **Pros:** User can query secrets when needed
- **Cons:** **Risk of filter bypass**; PII persists in DB (compliance risk if breach)

### A3: Encryption at rest (encrypt PII fields)
- **Pros:** Protects against DB breach
- **Cons:** Doesn't prevent PII in prompt; adds key management complexity; semantic search on encrypted data infeasible

### A4: LLM-based PII detection
- **Pros:** Highest accuracy (catches nuanced PII)
- **Cons:** High latency (50-150ms); cost; D3 latency <1ms

---

## Decision Rationale

**Why layered:**
- Single-point defense is brittle (D3 F-01 shows admission alone insufficient)
- Defense-in-depth: if admission misses PII, retrieval filter catches it

**Why default ADMIT+TAG (not BLOCK):**
- User may legitimately need SSN ("Fill out tax form")
- Blocking frustrates users; tagging enables controlled retrieval

**Why retrieval filter primary defense:**
- D3 F-01 root cause: retrieval lacked sensitivity awareness
- Admission may have false negatives (new PII patterns)

---

## Consequences

### Positive
- **Resolves D3 F-01:** SSN marked `CONFIDENTIAL`; excluded from hobbies query
- **Supports compliance:** GDPR Art. 9 (sensitive data), HIPAA §164.312
- **Flexible:** User can still query secrets explicitly when authorized

### Negative
- **False positives:** May mark non-PII as sensitive (e.g., "My project ID is 123-45-6789")
  - Mitigation: User can override `sensitivity_level` via API
- **False negatives:** Novel PII formats may slip through regex
  - Mitigation: Layered defense catches at retrieval or context construction

### Risks
- **Regex brittleness:** Patterns vary by locale (e.g., EU vs US phone numbers)
  - Mitigation: Extensible pattern library; NER model (Phase 2)
- **Authorization logic complexity:** "Explicit secret request" intent detection hard
  - Mitigation: Start conservative (whitelist keywords); improve with usage data

---

## Implementation Notes

### Admission PII Detector (Phase 1)

```python
PII_PATTERNS = {
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "credit_card": r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b",
    "email": r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b",
    # ... extend
}

def detect_pii(content: str) -> tuple[bool, list[str]]:
    detected_types = []
    for pii_type, pattern in PII_PATTERNS.items():
        if re.search(pattern, content):
            detected_types.append(pii_type)
    return (len(detected_types) > 0, detected_types)
```

### Retrieval Filter

```python
def filter_retrieval_candidates(
    candidates: list[Memory],
    query_intent: QueryIntent
) -> list[Memory]:
    if query_intent == "explicit_secret_request":
        return candidates  # user authorized
    
    return [
        m for m in candidates
        if m.sensitivity_level != SensitivityLevel.CONFIDENTIAL
    ]
```

### Observability

Log every PII detection event:
```json
{
  "event_type": "PII_DETECTED",
  "stage": "admission | retrieval | context",
  "action": "block | redact | tag | exclude",
  "pii_types": ["ssn"],
  "memory_id": "uuid",
  "trace_id": "uuid"
}
```

---

## Validation

- [ ] D3 F-01 regression: submit SSN + gardening; query hobbies; verify SSN not in context
- [ ] Explicit query test: query "What is my SSN?"; verify SSN returned (authorized)
- [ ] False positive test: "Project ID 123-45-6789" (not SSN); verify not blocked
- [ ] Redaction test: if Layer 3 failsafe triggers, verify `[REDACTED]` in logs

---

## Open Questions (D6)

1. **Policy choice:** BLOCK vs ADMIT+TAG? Recommend ADMIT+TAG for D6; evaluate user feedback.
2. **NER model:** Prototype spaCy or Presidio for Phase 2? Measure accuracy vs regex.
3. **Authorization:** How to detect "explicit secret request"? LLM intent classifier vs keyword whitelist?
4. **Redaction format:** `[REDACTED]`, `[SSN]`, `***`? Choose `[REDACTED:SSN]` for clarity.

---

## References

- **D3 Evidence:** productive_failure_report.pdf § 4 (F-01)
- **Regulations:** GDPR Art. 9, CCPA §1798.100, HIPAA §164.312
- **Tools:** Presidio (Microsoft PII detection), spaCy NER
- **Related ADRs:** ADR-003 (admission gate), threat model T-02
