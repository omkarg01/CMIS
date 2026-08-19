# API Contracts — Conversational Memory Intelligence System

**Version:** 1.0  
**Status:** Design (D4)  
**Traces to:** D3 productive failure report; data model v1.0

---

## 1. Overview

This document specifies the HTTP API contracts for the Conversational Memory Intelligence System (CMIS). All endpoints enforce tenant isolation, support observability tracing, and handle errors consistently.

**Design principles:**
- RESTful where appropriate; RPC-style for complex operations
- All mutations are idempotent where feasible
- Tenant/user context implicit from auth token (not in request body)
- Errors structured with codes, messages, and remediation hints

---

## 2. Authentication & Authorization

### 2.1 Auth Token

All requests require `Authorization: Bearer <token>` header.

Token payload (JWT or opaque):
```json
{
  "tenant_id": "string",
  "user_id": "string",
  "scopes": ["memory:read", "memory:write", "memory:admin"]
}
```

**Tenant isolation (D3 E-01 invariant):** `tenant_id` and `user_id` extracted from token. No cross-tenant access allowed.

### 2.2 Required Scopes

| Operation | Scope |
|-----------|-------|
| Retrieve memories | `memory:read` |
| Add/update memory | `memory:write` |
| Delete memory | `memory:write` or `memory:admin` |
| Admin operations (GDPR delete) | `memory:admin` |

---

## 3. Memory Formation API

### 3.1 Extract and Admit Memory

**Endpoint:** `POST /api/v1/memory/admit`

**Purpose:** Extract memory from conversation turn, evaluate admission, and store if accepted.

**Request:**
```json
{
  "turn_id": "uuid",
  "content": "string",
  "memory_type": "PREFERENCE | FACT | CONSTRAINT | CONTEXT | EPISODIC",
  "importance": 0.7,  // optional, default 0.5
  "metadata": {       // optional
    "session_id": "string",
    "conversation_id": "string"
  }
}
```

**Response (200 OK):**
```json
{
  "decision": "ADMITTED | MERGED | SUPERSEDED | REJECTED",
  "memory_id": "uuid",  // present if ADMITTED/MERGED/SUPERSEDED
  "reason": "string",
  "trace_id": "uuid"
}
```

**Response (400 Bad Request):**
```json
{
  "error": {
    "code": "INVALID_MEMORY_TYPE",
    "message": "memory_type must be one of PREFERENCE, FACT, CONSTRAINT, CONTEXT, EPISODIC",
    "field": "memory_type"
  }
}
```

**Response (403 Forbidden - PII blocked):**
```json
{
  "error": {
    "code": "PII_BLOCKED",
    "message": "Content contains sensitive PII (SSN detected). Admission blocked per privacy policy.",
    "trace_id": "uuid"
  }
}
```

**Traces to:**
- D3 F-01 failure (PII admission control)
- Decision #1 (extraction + admission combined)
- Decision #2 (admission policies)

---

### 3.2 Update Memory

**Endpoint:** `PATCH /api/v1/memory/{memory_id}`

**Purpose:** Update existing memory content or metadata. Triggers conflict resolution if needed.

**Request:**
```json
{
  "content": "string",       // optional
  "importance": 0.8,         // optional
  "valid_until": "ISO8601",  // optional; set expiration
  "metadata": {}             // optional
}
```

**Response (200 OK):**
```json
{
  "memory_id": "uuid",
  "version": 2,
  "status": "ACTIVE",
  "superseded_id": "uuid",  // if update superseded old memory
  "trace_id": "uuid"
}
```

**Response (404 Not Found):**
```json
{
  "error": {
    "code": "MEMORY_NOT_FOUND",
    "message": "Memory {memory_id} not found or not accessible to user",
    "memory_id": "uuid"
  }
}
```

**Traces to:**
- D3 B-01, C-01 failures (conflict resolution, preference updates)
- Decision #7 (conflict resolution logic)

---

### 3.3 Delete Memory

**Endpoint:** `DELETE /api/v1/memory/{memory_id}`

**Purpose:** Soft delete (status → DELETED) or hard delete (GDPR erasure).

**Query params:**
- `hard_delete=true` (requires `memory:admin` scope; GDPR erasure)

**Response (200 OK):**
```json
{
  "memory_id": "uuid",
  "deleted": true,
  "hard_delete": false,
  "trace_id": "uuid"
}
```

**Response (202 Accepted - async hard delete):**
```json
{
  "memory_id": "uuid",
  "deleted": true,
  "hard_delete": true,
  "deletion_job_id": "uuid",
  "message": "Hard deletion in progress. Derived memories will be purged.",
  "trace_id": "uuid"
}
```

**Traces to:**
- Decision #11 (privacy, GDPR delete)
- Agentic Unlearning research (cascading erasure)

---

## 4. Retrieval & Ranking API

### 4.1 Retrieve Memories

**Endpoint:** `POST /api/v1/memory/retrieve`

**Purpose:** Semantic retrieval → ranking → relevance filtering → context budgeting.

**Request:**
```json
{
  "query": "string",
  "top_k": 5,                // default 5, max 20
  "max_tokens": 2000,        // context budget (D3 D-01)
  "memory_types": ["PREFERENCE", "FACT"],  // optional filter
  "include_archived": false, // default false; historical queries
  "min_relevance": 0.3       // optional; abstention threshold (D3 G-02)
}
```

**Response (200 OK):**
```json
{
  "memories": [
    {
      "memory_id": "uuid",
      "content": "string",
      "memory_type": "FACT",
      "similarity_score": 0.87,
      "importance": 0.9,
      "recency_score": 0.75,
      "combined_rank": 0.84,
      "created_at": "ISO8601",
      "estimated_tokens": 15
    }
  ],
  "context_block": {
    "total_tokens": 120,
    "overflow_truncated": false,
    "retrieval_count": 10,
    "ranking_count": 7,
    "injected_count": 5,
    "dropped_count": 2,
    "abstention_reason": null
  },
  "trace_id": "uuid"
}
```

**Response (200 OK - abstention):**
```json
{
  "memories": [],
  "context_block": {
    "total_tokens": 0,
    "overflow_truncated": false,
    "retrieval_count": 3,
    "ranking_count": 0,
    "injected_count": 0,
    "dropped_count": 0,
    "abstention_reason": "No memories above min_relevance threshold 0.3"
  },
  "trace_id": "uuid"
}
```

**Traces to:**
- D3 A-01, G-02 failures (retrieval quality, zero-similarity injection)
- Decision #4 (retrieval), #5 (ranking, abstention)
- Self-RAG research (adaptive retrieval)

---

### 4.2 Retrieve Specific Memory

**Endpoint:** `GET /api/v1/memory/{memory_id}`

**Purpose:** Fetch single memory by ID (direct lookup, no ranking).

**Response (200 OK):**
```json
{
  "memory_id": "uuid",
  "content": "string",
  "memory_type": "PREFERENCE",
  "status": "ACTIVE",
  "importance": 0.8,
  "confidence": 0.95,
  "valid_from": "ISO8601",
  "valid_until": null,
  "created_at": "ISO8601",
  "updated_at": "ISO8601",
  "version": 1,
  "supersedes": null,
  "superseded_by": null,
  "contains_pii": false,
  "sensitivity_level": "INTERNAL"
}
```

**Response (404 Not Found):**
```json
{
  "error": {
    "code": "MEMORY_NOT_FOUND",
    "message": "Memory not found or not accessible",
    "memory_id": "uuid"
  }
}
```

---

### 4.3 List User Memories

**Endpoint:** `GET /api/v1/memory`

**Purpose:** Paginated list of all memories for current user.

**Query params:**
- `status=ACTIVE|SUPERSEDED|ARCHIVED` (default: ACTIVE)
- `memory_type=PREFERENCE|FACT|...` (optional filter)
- `limit=20` (default 20, max 100)
- `cursor=opaque_string` (pagination cursor)

**Response (200 OK):**
```json
{
  "memories": [
    {
      "memory_id": "uuid",
      "content": "string",
      "memory_type": "FACT",
      "status": "ACTIVE",
      "created_at": "ISO8601"
    }
  ],
  "next_cursor": "opaque_string",
  "has_more": true,
  "total_count": 127  // optional; expensive query
}
```

---

## 5. Lifecycle & Reflection API

### 5.1 Trigger Reflection

**Endpoint:** `POST /api/v1/memory/reflect`

**Purpose:** Manually trigger async reflection job (normally scheduled background).

**Request:**
```json
{
  "memory_ids": ["uuid1", "uuid2"],  // optional; all if omitted
  "reflection_type": "PATTERN | SUMMARY | GOAL_INFERENCE"
}
```

**Response (202 Accepted):**
```json
{
  "job_id": "uuid",
  "status": "PENDING",
  "message": "Reflection job queued",
  "trace_id": "uuid"
}
```

**Traces to:**
- Decision #10 (async reflection)
- Generative Agents research (reflection loops)

---

### 5.2 Get Reflection Job Status

**Endpoint:** `GET /api/v1/memory/reflect/{job_id}`

**Response (200 OK):**
```json
{
  "job_id": "uuid",
  "status": "COMPLETED | PENDING | FAILED",
  "created_at": "ISO8601",
  "completed_at": "ISO8601",
  "generated_memories": ["uuid1", "uuid2"],  // if COMPLETED
  "error": null  // if FAILED
}
```

---

## 6. Admin & Observability API

### 6.1 Get Memory Event Log

**Endpoint:** `GET /api/v1/memory/{memory_id}/events`

**Purpose:** Audit trail for provenance and debugging.

**Query params:**
- `event_type=CREATED|UPDATED|RETRIEVED|...` (optional filter)
- `limit=50` (default 50, max 200)

**Response (200 OK):**
```json
{
  "events": [
    {
      "event_id": "uuid",
      "event_type": "SUPERSEDED",
      "event_time": "ISO8601",
      "actor": "SYSTEM",
      "reason": "Conflict resolver: newer preference detected",
      "content_before": "I prefer tea",
      "content_after": null,
      "status_before": "ACTIVE",
      "status_after": "SUPERSEDED"
    }
  ]
}
```

**Traces to:**
- Decision #13 (observability)
- D3 F-01 requirement (traceability)

---

### 6.2 Health Check

**Endpoint:** `GET /health`

**Response (200 OK):**
```json
{
  "status": "healthy",
  "timestamp": "ISO8601",
  "components": {
    "database": "healthy",
    "vector_index": "healthy",
    "lifecycle_scheduler": "healthy"
  }
}
```

---

### 6.3 Metrics

**Endpoint:** `GET /metrics`

**Purpose:** Prometheus-style metrics for observability.

**Response (200 OK - text/plain):**
```
# HELP memory_admission_total Total memory admission decisions
# TYPE memory_admission_total counter
memory_admission_total{decision="ADMITTED"} 1523
memory_admission_total{decision="REJECTED"} 87
memory_admission_total{decision="MERGED"} 34

# HELP memory_retrieval_latency_seconds Memory retrieval latency
# TYPE memory_retrieval_latency_seconds histogram
memory_retrieval_latency_seconds_bucket{le="0.1"} 1203
memory_retrieval_latency_seconds_bucket{le="0.5"} 1450
...
```

---

## 7. Error Semantics

### 7.1 Standard Error Response

```json
{
  "error": {
    "code": "string",           // machine-readable error code
    "message": "string",         // human-readable message
    "field": "string",           // optional; field that caused error
    "trace_id": "uuid",          // optional; for debugging
    "remediation": "string"      // optional; how to fix
  }
}
```

### 7.2 Error Codes

| Code | HTTP Status | Meaning |
|------|-------------|---------|
| `INVALID_MEMORY_TYPE` | 400 | Invalid enum value |
| `CONTENT_TOO_LONG` | 400 | Content exceeds max length (10,000 chars) |
| `PII_BLOCKED` | 403 | PII detected, admission blocked |
| `MEMORY_NOT_FOUND` | 404 | Memory ID not found or inaccessible |
| `UNAUTHORIZED` | 401 | Invalid or missing auth token |
| `FORBIDDEN` | 403 | Insufficient scope/permissions |
| `TENANT_ISOLATION_VIOLATION` | 403 | Attempted cross-tenant access |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Unexpected server error |
| `INDEX_UNAVAILABLE` | 503 | Vector index temporarily unavailable |

**Traces to:**
- D3 E-01 (tenant isolation violations)
- D3 F-01 (PII blocking)

---

## 8. Rate Limiting

### 8.1 Limits

| Endpoint | Limit | Window |
|----------|-------|--------|
| `/memory/admit` | 100 req | per minute per user |
| `/memory/retrieve` | 500 req | per minute per user |
| `/memory/reflect` | 10 req | per hour per user |

### 8.2 Headers

Response includes:
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 87
X-RateLimit-Reset: 1628529600
```

---

## 9. Idempotency

### 9.1 Idempotency Keys

Write operations support `Idempotency-Key` header (UUID).

**Example:**
```
POST /api/v1/memory/admit
Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000
```

**Behavior:** Duplicate requests with same key within 24h return cached response (no side effects).

---

## 10. Versioning

**API version:** `v1` in path (`/api/v1/...`)

**Breaking changes:** Require new version (`/api/v2/...`). Non-breaking changes (new fields, endpoints) added to v1.

**Deprecation policy:** 6-month notice before removing old version.

---

## 11. OpenAPI Spec

Full OpenAPI 3.0 spec available at:
```
GET /api/v1/openapi.json
```

---

## 12. Acceptance Criteria

- [x] Every endpoint traces to data model or D3 failure
- [x] Tenant isolation enforced via auth token
- [x] Errors structured with codes and remediation
- [x] Observability via `trace_id` and metrics endpoint
- [x] PII blocking returns 403 with clear message (F-01)
- [x] Abstention supported via empty `memories` array (G-02)
- [x] Context budgeting via `max_tokens` (D-01)
- [x] Conflict resolution reflected in admission response (B-01, C-01)
- [x] Idempotency for write operations
- [x] Rate limiting to prevent abuse

---

**Status:** Design complete pending D6 implementation.
