# CMIS Security Verification Report

**Version:** 1.0 (D6 complete)  
**Threat model:** `design/threat_model.md`  
**Status:** M1–M5 L4 APPROVE · D6 eval 9/9 · adversarial suite PASS

---

## 1. Tenant isolation (T-01)

| Check | Method | Result | Evidence |
|-------|--------|--------|----------|
| Alice/Bob same-tenant isolation | `test_m1_t1_alice_bob_isolation` | **PASS** (M1) | `verification/results/m1_pytest_passed.txt` |
| Cross-tenant query returns 0 | `test_m1_t3_cross_tenant_returns_zero` | **PASS** (M1) | same |
| 100 adversarial cross-tenant queries | M5-T1 `test_m5_t1_adversarial_cross_tenant_isolation` | **PASS** (M5) | `verification/results/m5_pytest_passed.txt` |

**Finding:** All SQL scoped by `tenant_id` + `user_id`. 100 adversarial cross-tenant retrieval attempts returned zero foreign memories.

---

## 2. PII handling (T-02)

| Check | Method | Result | Evidence |
|-------|--------|--------|----------|
| SSN detected at admission | M2-T2 | **PASS** (M2) | `verification/results/m2_pytest_passed.txt` |
| SSN excluded from hobbies context | M2-T3 | **PASS** (M2) | same |
| Layered defense (admit/retrieve/context) | ADR-004 Layers 1–3 | **PASS** (M2–M3) | retrieval filter + context failsafe |

---

## 3. GDPR erasure (T-05)

| Check | Method | Result | Evidence |
|-------|--------|--------|----------|
| Hard delete removes Memory rows | M5-T2 `test_m5_t2_gdpr_hard_delete` | **PASS** (M5) | `verification/results/m5_pytest_passed.txt` |
| Vector index purged | M5-T2 (embedding row deleted) | **PASS** (M5) | same |
| Derived memory cascade | `hard_delete_memory` cascades linked rows | **PASS** (M5) | `admin/erasure.py` |

**Finding:** GDPR hard delete removes memory rows and associated events (CASCADE). Vector entries removed with memory row.

---

## 4. Memory injection (T-03)

| Check | Method | Result | Evidence |
|-------|--------|--------|----------|
| Retrieved content treated as untrusted | Context wrapper + failsafe PII scan | **PASS** (M3) | `ContextBuilder._apply_failsafe_filter` |

---

## 5. Observability + access control (M5)

| Check | Method | Result | Evidence |
|-------|--------|--------|----------|
| Provenance audit trail | M5-T3 | **PASS** (M5) | CREATED + RETRIEVED events with `trace_id` |
| Structured error semantics | M5-T4 | **PASS** (M5) | `admin/errors.py` |
| Rate limiting | `test_m5_rate_limit_enforced` | **PASS** (M5) | 100 req/min default |
| Prometheus metrics | M5-T5 | **PASS** (M5) | `observability/metrics.py` |

---

## 6. Residual risks

1. **Deterministic embedder** — not production-grade; swap before external deployment.
2. **HTTP API layer** — CMISGateway is in-process; HTTP/OpenAPI wrapper deferred post-D6.
3. **JWT auth** — error types defined; enforcement at HTTP boundary not yet wired.

---

## 7. Compliance mapping

| Regulation | Control | Status |
|------------|---------|--------|
| GDPR Art. 17 | Right to erasure | **PASS** (M5 hard delete) |
| GDPR Art. 30 | Processing records via MemoryEvent | **PASS** (M1–M5 audit events) |
