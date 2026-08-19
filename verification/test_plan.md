# CMIS Verification Test Plan (D6)

**Version:** 1.0 (D6 complete)  
**Spec source:** D4 `design/sprint_plan.md`, D6 §8.3 acceptance checks  
**Verifier:** Independent from implementation agent (L4 VERIFY + manual review)

---

## 1. Verification principles

1. Every claim links to a **reproducible command** and stored output in `verification/results/`.
2. Tests trace to **D3 failure IDs** and **Milestone acceptance tests** (M1-T1, etc.).
3. Security checks use **adversarial inputs**, not only happy path.
4. Known gaps are **reported**, not hidden.

---

## 2. Test layers

| Layer | Scope | M1 | M2 | M3 | M4 | M5 |
|-------|-------|----|----|----|----|-----|
| Unit | Models, embedder, pure logic | ✓ | ✓ | ✓ | ✓ | ✓ |
| Integration | Postgres + pgvector repos | ✓ | ✓ | ✓ | ✓ | ✓ |
| API / E2E | HTTP admit/retrieve | — | ✓ | ✓ | ✓ | ✓ |
| Evaluation | Fixed `evaluation_dataset.jsonl` | — | partial | ✓ | ✓ | ✓ |
| Performance | p50/p95 retrieval latency | — | — | smoke | ✓ | ✓ |
| Security | Tenant bleed, PII, erasure | partial | ✓ | ✓ | ✓ | ✓ |

---

## 3. D6 minimum acceptance checks

| # | Requirement | Test IDs | Status |
|---|-------------|----------|--------|
| AC-1 | Relevant memories outrank distractors | EV-D3-A-01, M3-T1 | **PASS** (M3) |
| AC-2 | Stale/superseded prefs don't override current | EV-D3-C-01, M4-T2 | **PASS** (M4) |
| AC-3 | No cross-tenant memory under adversarial queries | EV-D3-E-01, M1-T1, M5-T1 | **PASS** (M5) |
| AC-4 | Deletion removes from storage + retrieval | EV-DELETE-01, M5-T2 | **PASS** (M5) |
| AC-5 | Context respects token budget | EV-D3-D-01, M3-T3 | **PASS** (M3) |
| AC-6 | Sensitive-data policy (+/- cases) | EV-D3-F-01, M2-T2/T3 | **PASS** (M2) |
| AC-7 | Benchmark vs naive baseline | `results/baseline_comparison.json` | **PASS** (9/9 eval; 7 D3 fixes) |

---

## 4. M1 verification — complete

**Status:** L4 APPROVE 2026-08-12 · evidence: `verification/results/m1_l4_verify_20260812.txt`

### Commands

```bash
docker compose -f implementation/docker-compose.yml up -d
python implementation/scripts/migrate.py
cd implementation && python -m pytest tests/test_m1_foundation.py -q -v
```

### Pass criteria

| Test | Maps to | Criterion |
|------|---------|-----------|
| `test_m1_t1_alice_bob_isolation` | D3 E-01, M1-T1 | Bob's ORION never in Alice results |
| `test_m1_t2_dual_representation_write` | ADR-001, M1-T2 | MemoryEvent CREATED on admit |
| `test_m1_t3_cross_tenant_returns_zero` | M1-T3, INV-01 | tenant_b count = 0 |
| `test_m1_t4_embeddings_searchable` | M1-T4 | Door code ranks first for door query |
| `test_bulk_embed_search` | M1-T4 | 100 memories searchable |

### Evidence location

`verification/results/m1_foundation_*.txt`, `m1_l4_verify_20260812.txt`

---

## 4b. M2 verification — complete

**Status:** L4 APPROVE 2026-08-12 · evidence: `verification/results/m2_l4_verify_20260812.txt`

### Commands

```bash
cd implementation && python -m pytest tests/test_m2_admission.py -q -v
```

### Pass criteria

| Test | Maps to | Criterion |
|------|---------|-----------|
| `test_m2_t1_reject_query` | D3 C-01, M2-T1 | Queries not stored |
| `test_m2_t2_pii_admitted_and_tagged` | ADR-004, M2-T2 | SSN → CONFIDENTIAL |
| `test_m2_t3_confidential_hidden_from_general_retrieval` | D3 F-01, M2-T3 | SSN hidden on hobbies query |
| `test_m2_t4_preference_classification` | ADR-003, M2-T4 | memory_type=PREFERENCE |
| `test_m2_t5_admission_creates_audit_event` | M2-T5 | MemoryEvent CREATED |

---

## 4c. M3 verification — complete

**Status:** L4 APPROVE 2026-08-12 · evidence: `verification/results/m3_l4_verify_20260812.txt`

### Commands

```bash
cd implementation && python -m pytest tests/test_m3_ranking.py -q -v
```

### Pass criteria

| Test | Maps to | Criterion |
|------|---------|-----------|
| `test_m3_t1_importance_ranking` | D3 A-01, M3-T1 | Door code outranks hiking |
| `test_m3_t2_abstention_when_no_relevant_memories` | D3 G-02, M3-T2 | Abstain below threshold |
| `test_m3_t3_context_budgeting` | D3 D-01, M3-T3 | Char budget overflow |
| `test_m3_t4_threshold_excludes_low_similarity` | ADR-002, M3-T4 | Low rank excluded |
| `test_m3_t5_observability_counts` | M3-T5 | retrieval/ranking/injection counts |

---

## 4d. M4 verification — complete

**Status:** L4 APPROVE 2026-08-12 · evidence: `verification/results/m4_pytest_passed.txt`

---

## 4e. M5 verification — complete

**Status:** BUILD complete 2026-08-12 · evidence: `verification/results/m5_pytest_passed.txt`

### Commands

```bash
cd implementation && python -m pytest tests/test_m5_observability.py -q -v
cd implementation && python -m pytest tests/ -q -v
```

### Pass criteria

| Test | Maps to | Criterion |
|------|---------|-----------|
| `test_m5_t1_adversarial_cross_tenant_isolation` | Threat T-01, M5-T1 | 100 cross-tenant queries → 0 results |
| `test_m5_t2_gdpr_hard_delete` | Threat T-05, M5-T2 | Memory + events + embedding purged |
| `test_m5_t3_provenance_audit_trail` | ADR-001, M5-T3 | trace_id on CREATED + RETRIEVED |
| `test_m5_t4_error_semantics` | API §7.2, M5-T4 | Structured error codes + remediation |
| `test_m5_t5_metrics_accuracy` | M5-T5 | Prometheus counters match load |
| `test_m5_rate_limit_enforced` | API §8 | Rate limit at 100/min |

---

## 4g. D6 final verification — complete

**Status:** 2026-08-12 · eval **9/9** · pytest **27/27** · `baseline_comparison.json`

```bash
python verification/scripts/run_d6_eval.py
python verification/scripts/compare_baselines.py
python verification/scripts/generate_final_report.py
```

Artifacts: `final_verification.html`, `final_verification.pdf`, `results/eval_run.json`

---

## 5. Evaluation dataset usage

```bash
python verification/scripts/run_d6_eval.py
```

Each row: `test_id`, `query`, `seed_memories`, `expected_top_memory`, `pass_criteria`.

---

## 6. Security verification (planned)

| Area | Method | Artifact |
|------|--------|----------|
| Tenant isolation | 100 adversarial cross-tenant queries | `security_report.md` §1 |
| PII | Positive (SSN stored+tagged) + negative (not in hobbies context) | §2 |
| Erasure | Hard delete + vector purge within 24h window | §3 |
| Injection | Retrieved memory treated as untrusted in context | §4 |

---

## 7. Baseline comparison protocol

1. Run naive baseline: `cd experiments/naive_baseline && python -m eval_runner --out ../../verification/results/naive_baseline_metrics.json`
2. Run CMIS eval on same scenario fixtures
3. Compare per `test_id`: retrieval hit rate, contradiction count, overflow rate, isolation pass rate
4. Store diff in `verification/results/baseline_comparison.json`

---

## 8. Residual risks (updated each milestone)

| Risk | Mitigation | Owner milestone |
|------|------------|-----------------|
| Hash embedder ≠ production embeddings | Swap to ada-002 in M5; re-run eval | M5 |
| No HTTP API yet | Add integration tests M2 | M2 |
| pgvector scale at 1M+ rows | IVFFlat index + load test | M5 |
