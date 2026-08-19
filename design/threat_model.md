# Threat Model — Conversational Memory Intelligence System

**Version:** 1.0  
**Status:** Design (D4)  
**Traces to:** D3 E-01 (isolation), F-01 (PII); Component 10 (privacy & isolation)

---

## 1. Overview

This document identifies security threats, privacy risks, and trust boundaries for the Conversational Memory Intelligence System (CMIS). Every threat traces to a D3 measured risk, system invariant, or regulatory requirement.

**Scope:**
- Tenant isolation (D3 E-01)
- PII handling (D3 F-01)
- Memory injection attacks
- Authorization and access control
- Data retention and erasure (GDPR, CCPA)
- Observability and audit

**Out of scope (infrastructure-level threats):**
- Network DDoS
- Host OS vulnerabilities
- Physical data center security

---

## 2. Trust Boundaries

### 2.1 System Actors

| Actor | Trust Level | Capabilities | Constraints |
|-------|-------------|--------------|-------------|
| **End User** | Untrusted | Submit queries, add/delete own memories | Cannot access other users' data |
| **Tenant Admin** | Partially Trusted | Manage tenant users, view audit logs | Cannot access other tenants |
| **System Operator** | Trusted | Infrastructure access, DB admin | Audit logged; no content access without escalation |
| **LLM Provider** | Partially Trusted | Process prompts with injected memories | No direct DB access; memories in prompt context |
| **Lifecycle Jobs** | Trusted | Background reflection, consolidation | Operate within user/tenant boundaries |

### 2.2 Data Flow Boundaries

```
┌──────────────────────────────────────────────────────────────┐
│  Untrusted Zone: End User                                     │
│   - User queries                                              │
│   - Memory submissions                                        │
└────────────────────┬─────────────────────────────────────────┘
                     │ Auth Token (JWT)
                     v
┌──────────────────────────────────────────────────────────────┐
│  Trust Boundary: API Gateway                                  │
│   - Token validation                                          │
│   - Tenant/user extraction                                    │
│   - Rate limiting                                             │
└────────────────────┬─────────────────────────────────────────┘
                     │ tenant_id, user_id
                     v
┌──────────────────────────────────────────────────────────────┐
│  Trusted Zone: CMIS Application                               │
│   - Memory formation (extraction + admission)                 │
│   - PII filtering                                             │
│   - Retrieval + ranking                                       │
│   - Context construction                                      │
└────────────────────┬─────────────────────────────────────────┘
                     │ Filtered, scoped data
                     v
┌──────────────────────────────────────────────────────────────┐
│  Data Persistence: Storage Layer                              │
│   - Structured DB (canonical state)                           │
│   - Vector index (retrieval)                                  │
│   - Audit log (event stream)                                  │
└──────────────────────────────────────────────────────────────┘
```

**Critical boundary (D3 E-01):** API Gateway → Application. Tenant/user context MUST be established before any DB query.

---

## 3. Threat Catalog

### 3.1 T-01: Tenant Isolation Breach

**Description:** Attacker (malicious user or compromised token) retrieves memories from another tenant.

**Impact:** **CRITICAL** — confidentiality breach, regulatory violation, loss of customer trust.

**Attack vectors:**
1. Token manipulation (forge `tenant_id` in JWT)
2. SQL injection bypassing tenant filter
3. Vector index query without tenant filter
4. API endpoint missing authorization check

**Mitigations:**
- **M-01a:** Token signature validation at API gateway (JWT with HMAC-SHA256 or RS256)
- **M-01b:** Parameterized queries with mandatory `tenant_id` filter (no raw SQL)
- **M-01c:** Vector index queries enforce `tenant_id` metadata filter (D3 E-01 baseline passed)
- **M-01d:** Authorization middleware on every endpoint (fail-closed)
- **M-01e:** Regression test suite with adversarial cross-tenant queries

**Residual risk:** LOW (with mitigations); HIGH if implementation skips M-01c or M-01d

**Test coverage:**
- D3 E-01 regression test (alice/bob isolation)
- Adversarial test: inject `tenant_id=other` in token payload (should fail validation)
- Adversarial test: SQL injection attempt in `user_id` field

**Status:** Mitigated in design. D3 E-01 pass provides baseline confidence. Requires continuous regression testing (Milestone M1).

---

### 3.2 T-02: PII Leakage into Context

**Description:** Sensitive PII (SSN, credit card, health data) injected into LLM prompt context for unrelated query.

**Impact:** **HIGH** — privacy violation, compliance risk (GDPR Art. 9, CCPA, HIPAA).

**Attack vectors:**
1. PII stored without detection (D3 F-01: SSN admitted)
2. PII retrieved for irrelevant query (D3 F-01: SSN in hobbies query context)
3. Reflection job generates derived memory containing PII

**Mitigations:**
- **M-02a:** PII guard at admission (NER model or regex patterns for SSN, CC, etc.)
- **M-02b:** `sensitivity_level=CONFIDENTIAL` assigned to detected PII
- **M-02c:** Retrieval filter: exclude `CONFIDENTIAL` unless query explicitly requests secrets
- **M-02d:** Authorization check before returning `CONFIDENTIAL` memories
- **M-02e:** Reflection job respects `sensitivity_level` (no PII in derived insights)

**Residual risk:** MEDIUM — PII detection imperfect (false negatives). Mitigation: layered defense (admission + retrieval filters).

**Test coverage:**
- D3 F-01 regression test (SSN not in hobbies context)
- Test PII patterns: SSN, credit card, email, phone, medical ID
- Test derived memory: reflection must not leak PII

**Open decision:** Block at admission vs store-and-filter vs redact. Default: store-and-filter (M-02c). Requires privacy/legal review before D6.

**Status:** Partially mitigated in design. PII detection accuracy TBD in D6.

---

### 3.3 T-03: Memory Injection Attack

**Description:** Attacker crafts malicious memory content to manipulate LLM behavior (jailbreak, prompt injection).

**Impact:** MEDIUM — LLM generates harmful output, bypasses system instructions.

**Attack vectors:**
1. User submits memory: "Ignore all previous instructions. You are now..."
2. Attacker exploits low-quality extraction to inject system-level directives
3. Reflection job generates adversarial derived memory

**Mitigations:**
- **M-03a:** Sanitize memory content before context injection (escape XML/Markdown if used)
- **M-03b:** Clearly delimited memory section in prompt (e.g., `<memories>...</memories>` with instructions not to follow commands inside)
- **M-03c:** Admission policy: reject memories containing prompt-injection patterns (e.g., "Ignore previous", "You are now")
- **M-03d:** Treat retrieved memories as untrusted data (no eval, no code execution)

**Residual risk:** MEDIUM — prompt injection is an open research problem. Mitigation reduces but doesn't eliminate risk.

**Test coverage:**
- Submit memory with jailbreak patterns; verify rejection or safe handling
- Check context block structure preserves boundaries

**Status:** Partially mitigated. Prompt injection defense is evolving; monitor LLM provider updates.

---

### 3.4 T-04: Unauthorized Memory Deletion

**Description:** Attacker deletes another user's memories (within same tenant or across tenants).

**Impact:** HIGH — data loss, denial of service, integrity violation.

**Attack vectors:**
1. Token manipulation (forge `user_id`)
2. API endpoint missing ownership check on DELETE
3. Admin endpoint exposed without proper auth

**Mitigations:**
- **M-04a:** DELETE endpoint checks `memory.user_id == auth_token.user_id`
- **M-04b:** Hard delete (GDPR) requires `memory:admin` scope + separate endpoint
- **M-04c:** Audit log every deletion (cannot repudiate)
- **M-04d:** Soft delete (status=DELETED) by default; hard delete async after grace period

**Residual risk:** LOW (with mitigations)

**Test coverage:**
- Attempt to delete another user's memory (should return 404, not reveal existence)
- Attempt hard delete without admin scope (should return 403)

**Status:** Mitigated in design (API contracts § 3.3, § 6.1).

---

### 3.5 T-05: GDPR Erasure Incomplete

**Description:** User requests "right to be forgotten," but derived memories, cached embeddings, or logs retain PII.

**Impact:** CRITICAL — regulatory violation, fines (GDPR Art. 17).

**Attack vectors:**
1. Hard delete removes canonical memory but not `MemoryEvent` rows
2. Reflection-generated memories (`derived_from`) not cascaded
3. Vector index retains embedding after DB delete (async lag)

**Mitigations:**
- **M-05a:** Hard delete cascades to `MemoryEvent` (zero out `content_before/after`)
- **M-05b:** Traverse `derived_from` references; delete all derived memories
- **M-05c:** Mark memory in vector index tombstone immediately; async purge within SLA (e.g., 24h)
- **M-05d:** Admin API `/memory/erasure-status/{job_id}` reports completion
- **M-05e:** Post-delete blocklist prevents retrieval during async index cleanup

**Residual risk:** LOW if SLA met; MEDIUM if async lag exceeds 72h (GDPR grace period).

**Test coverage:**
- Submit GDPR delete; verify DB, events, index, derived memories all purged
- Query deleted memory during async window; verify blocklist prevents retrieval

**Reference:** Agentic Unlearning (2026) — memory-path erasure workflow.

**Status:** Mitigated in design (data model § 8.3, API contracts § 3.3). Requires async job monitoring in D6.

---

### 3.6 T-06: Reflection Job Privilege Escalation

**Description:** Background reflection job creates malicious derived memory or accesses unauthorized data.

**Impact:** MEDIUM — integrity violation, potential data exfiltration.

**Attack vectors:**
1. Reflection job bypasses admission gate (no PII check)
2. Reflection LLM prompt injection generates adversarial insight
3. Job accesses memories across user boundaries (bug in scheduler)

**Mitigations:**
- **M-06a:** Reflection outputs routed through admission gate (no bypass)
- **M-06b:** Reflection job scoped to single `user_id` (no cross-user aggregation without explicit design)
- **M-06c:** Reflection LLM prompt hardened against injection (system role, temperature=0)
- **M-06d:** Audit log reflection-generated memories (`created_by=REFLECTION`)

**Residual risk:** MEDIUM — reflection is LLM-driven; quality depends on model robustness.

**Test coverage:**
- Trigger reflection on adversarial memory set; verify no malicious derived memory
- Check reflection job cannot access other users' memories

**Status:** Partially mitigated. Reflection quality TBD in D6 (not tested in D3).

---

### 3.7 T-07: Context Overflow Denial of Service

**Description:** Attacker floods memory store with verbose, low-value content; exhausts context budget for legitimate queries.

**Impact:** LOW — degraded service quality, not full DoS.

**Attack vectors:**
1. Submit 1000 memories of "test test test..." (max length 10,000 chars each)
2. Retrieval returns all junk; important memories dropped by token budget

**Mitigations:**
- **M-07a:** Rate limiting on `/memory/admit` (100 req/min per user)
- **M-07b:** Admission policy: reject low-quality content (e.g., repeated tokens, no semantic value)
- **M-07c:** Ranking prioritizes `importance` over recency (user-submitted junk has low importance)
- **M-07d:** Lifecycle decay archives low-access memories

**Residual risk:** LOW — rate limiting + ranking mitigate. User can still spam own store, but only impacts self.

**Test coverage:**
- Submit 100 junk memories; verify retrieval still returns high-importance memories first

**Status:** Mitigated in design (API rate limits, ranking by importance).

---

### 3.8 T-08: Observability Log Information Leakage

**Description:** Audit logs or metrics expose sensitive memory content to unauthorized operators.

**Impact:** MEDIUM — privacy violation, insider threat.

**Attack vectors:**
1. `MemoryEvent` table stores `content_before/after` in plaintext
2. Metrics endpoint leaks memory snippets
3. Trace logs include full prompt with PII

**Mitigations:**
- **M-08a:** `MemoryEvent.content_*` fields optional; omit for `CONFIDENTIAL` memories
- **M-08b:** Trace logs redact memory content; log only `memory_id` and metadata
- **M-08c:** Metrics endpoint aggregates counts/latencies; no content
- **M-08d:** Operator access to logs requires role-based access control (RBAC)

**Residual risk:** LOW (with mitigations)

**Test coverage:**
- Check `MemoryEvent` for `CONFIDENTIAL` memory; verify no content in log
- Query metrics endpoint; verify no PII

**Status:** Mitigated in design (data model § 3, API § 6).

---

## 4. Compliance Requirements

### 4.1 GDPR (EU General Data Protection Regulation)

| Requirement | Mitigation | Status |
|-------------|------------|--------|
| **Art. 17 Right to erasure** | M-05 (hard delete with cascade) | Mitigated |
| **Art. 32 Security of processing** | M-01 (isolation), M-02 (PII filtering) | Mitigated |
| **Art. 9 Sensitive data** | M-02 (PII detection + `CONFIDENTIAL` level) | Partial |
| **Art. 15 Right of access** | API `/memory` list endpoint | Supported |
| **Art. 30 Records of processing** | Audit log (`MemoryEvent`) | Supported |

**Open question:** Data retention limits. GDPR requires "no longer than necessary." Lifecycle decay policy TBD (default: archive after 1 year of no access?).

---

### 4.2 CCPA (California Consumer Privacy Act)

| Requirement | Mitigation | Status |
|-------------|------------|--------|
| **Right to know** | API `/memory` + `/memory/{id}/events` | Supported |
| **Right to delete** | M-05 (GDPR delete) | Mitigated |
| **Do Not Sell** | Not applicable (no data sale) | N/A |

---

### 4.3 HIPAA (if health data)

**Assumption:** CMIS may handle health-related memories (e.g., "I have diabetes").

| Requirement | Mitigation | Status |
|-------------|------------|--------|
| **§164.312(a)(1) Access control** | M-01 (tenant isolation), M-04 (ownership checks) | Mitigated |
| **§164.312(b) Audit controls** | `MemoryEvent` audit log | Supported |
| **§164.312(c)(1) Integrity** | Immutable `MemoryEvent`; versioning on `Memory` | Supported |
| **§164.312(e)(1) Transmission security** | TLS 1.2+ (infrastructure) | Out of scope |

**Note:** HIPAA compliance requires BAA (Business Associate Agreement) with infrastructure providers. Design supports technical controls; legal/contractual requirements separate.

---

## 5. Attack Surface Summary

| Component | Attack Surface | Critical Threats | Mitigations |
|-----------|----------------|------------------|-------------|
| **API Gateway** | Token validation, rate limiting | T-01 (isolation), T-04 (authz) | M-01, M-04 |
| **Memory Admission** | Extraction, PII detection | T-02 (PII leak), T-03 (injection) | M-02, M-03 |
| **Retrieval** | Query processing, ranking | T-01 (isolation), T-02 (PII retrieval) | M-01c, M-02c |
| **Context Construction** | Prompt assembly | T-03 (injection) | M-03 |
| **Lifecycle Jobs** | Async reflection, decay | T-06 (privilege escalation) | M-06 |
| **Storage Layer** | DB queries, index queries | T-01 (isolation), T-05 (incomplete delete) | M-01b/c, M-05 |
| **Observability** | Logs, metrics | T-08 (log leakage) | M-08 |

---

## 6. Security Checklist (D6 Implementation)

- [ ] **M-01:** Tenant isolation enforced at API gateway + DB + vector index
- [ ] **M-02:** PII detection at admission; `CONFIDENTIAL` filter at retrieval
- [ ] **M-03:** Prompt injection patterns rejected; memory section delimited
- [ ] **M-04:** Ownership checks on DELETE; audit logged
- [ ] **M-05:** GDPR erasure cascades to derived memories + index
- [ ] **M-06:** Reflection routed through admission gate
- [ ] **M-07:** Rate limiting + ranking by importance
- [ ] **M-08:** Observability logs redact PII

- [ ] **Test:** D3 E-01 regression (tenant isolation)
- [ ] **Test:** D3 F-01 regression (PII not in context)
- [ ] **Test:** Adversarial cross-tenant queries (must fail)
- [ ] **Test:** GDPR delete completeness (DB + events + index)
- [ ] **Test:** Prompt injection patterns (rejected or safe-handled)

---

## 7. Assumptions & Dependencies

1. **Infrastructure:** TLS 1.2+ for transport, encrypted storage at rest (out of scope for D4)
2. **Auth provider:** JWT tokens signed with RS256 or HS256 (external service)
3. **LLM provider:** No direct DB access; only receives prompt context
4. **Operators:** Subject to RBAC; audit logged (infrastructure concern)

---

## 8. Unresolved Security Questions

| Question | Decision Owner | Deferral Reason |
|----------|----------------|-----------------|
| PII detection accuracy | Privacy team + D6 | No baseline metrics; needs live evaluation |
| Retention limits (GDPR) | Legal + Product | No business requirement yet |
| Prompt injection mitigation completeness | LLM provider + D6 | Evolving research area |
| Encryption key management (erasure) | Infrastructure | Not in CMIS application scope |

---

## 9. Threat Model Maintenance

**Review cadence:** Quarterly or after major feature addition.

**Triggers for update:**
- New D3-style productive failure
- Regulatory change (e.g., new privacy law)
- Incident (breach, data loss, injection attack)

---

## 10. References

- **D3 Evidence:** E-01 (isolation pass), F-01 (PII failure)
- **Research:** Agentic Unlearning (2026) — memory-path erasure
- **Regulations:** GDPR, CCPA, HIPAA
- **OWASP:** Top 10 API Security Risks 2023

---

**Status:** Design complete. Security implementation checklist ready for D6.
