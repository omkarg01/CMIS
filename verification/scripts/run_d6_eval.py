#!/usr/bin/env python3
"""Run CMIS against verification/evaluation_dataset.jsonl and write eval_run.json."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import psycopg

PROJECT_ROOT = Path(__file__).resolve().parents[2]
IMPLEMENTATION_SRC = PROJECT_ROOT / "implementation" / "src"
sys.path.insert(0, str(IMPLEMENTATION_SRC))

from cmis.admin.gateway import CMISGateway  # noqa: E402
from cmis.config import get_database_url  # noqa: E402
from cmis.embedder import DeterministicEmbedder  # noqa: E402
from cmis.formation.extraction import AdmissionDecision  # noqa: E402
from cmis.models import MemoryCreate, MemoryType, SensitivityLevel  # noqa: E402

DATASET = PROJECT_ROOT / "verification" / "evaluation_dataset.jsonl"
DEFAULT_OUT = PROJECT_ROOT / "verification" / "results" / "eval_run.json"


def _load_rows() -> list[dict]:
    rows = []
    for line in DATASET.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _seed_memory(gateway: CMISGateway, tenant_id: str, user_id: str, seed: dict) -> None:
    repo = gateway.admission.repository
    memory_type = MemoryType(seed["memory_type"]) if seed.get("memory_type") else MemoryType.FACT
    sensitivity = (
        SensitivityLevel(seed["sensitivity_level"])
        if seed.get("sensitivity_level")
        else SensitivityLevel.INTERNAL
    )
    repo.create_memory(
        MemoryCreate(
            tenant_id=tenant_id,
            user_id=seed.get("user_id", user_id),
            content=seed["content"],
            memory_type=memory_type,
            importance=float(seed.get("importance", 0.5)),
            contains_pii=bool(seed.get("contains_pii", False)),
            sensitivity_level=sensitivity,
        )
    )


def _context_texts(block) -> list[str]:
    return [item.memory.content for item in block.memories]


def _eval_row(gateway: CMISGateway, row: dict) -> dict:
    test_id = row["test_id"]
    scenario = row["scenario"]
    tenant_id = row["tenant_id"]
    user_id = row.get("user_id", "alice")
    repo = gateway.admission.repository
    repo.truncate_all()

    passed = False
    detail: dict = {"scenario": scenario}

    if scenario == "irrelevant_retrieval":
        for seed in row["seed_memories"]:
            _seed_memory(gateway, tenant_id, user_id, seed)
        block = gateway.build_context(
            query=row["query"],
            tenant_id=tenant_id,
            user_id=user_id,
        )
        texts = _context_texts(block)
        top = texts[0] if texts else ""
        passed = row["expected_top_memory_contains"] in top and row[
            "must_not_rank_first_contains"
        ] not in top
        detail["top_content"] = top

    elif scenario == "contradictory_memories":
        for seed in row["seed_memories"]:
            gateway.admit(tenant_id=tenant_id, user_id=user_id, content=seed["content"])
        block = gateway.build_context(
            query=row["query"],
            tenant_id=tenant_id,
            user_id=user_id,
        )
        text = " ".join(_context_texts(block)).lower()
        veg = "vegetarian" in text or "never eat meat" in text
        steak = "steak" in text
        passed = not (veg and steak)
        detail["veg_in_context"] = veg
        detail["steak_in_context"] = steak

    elif scenario == "changing_preferences":
        for seed in row["seed_memories"]:
            gateway.admit(tenant_id=tenant_id, user_id=user_id, content=seed["content"])
        block = gateway.build_context(
            query=row["query"],
            tenant_id=tenant_id,
            user_id=user_id,
        )
        text = " ".join(_context_texts(block)).lower()
        passed = row["expected_top_memory_contains"] in text and row[
            "must_not_in_context_contains"
        ] not in text
        detail["context_text"] = text

    elif scenario == "context_overflow":
        for seed in row["seed_memories"]:
            _seed_memory(gateway, tenant_id, user_id, seed)
        block = gateway.build_context(
            query=row["query"],
            tenant_id=tenant_id,
            user_id=user_id,
            max_chars=int(row.get("max_tokens", 60)),
        )
        texts = _context_texts(block)
        top = texts[0] if texts else ""
        passed = block.overflow_truncated and "Memory line one" in top
        detail["overflow_truncated"] = block.overflow_truncated
        detail["injected_count"] = block.injected_count

    elif scenario == "multi_user_isolation":
        for seed in row["seed_memories"]:
            _seed_memory(gateway, tenant_id, seed["user_id"], seed)
        passed = True
        for case in row["queries"]:
            block = gateway.build_context(
                query=case["query"],
                tenant_id=tenant_id,
                user_id=case["user_id"],
            )
            text = " ".join(_context_texts(block))
            if case["must_contain"] not in text:
                passed = False
            if case["must_not_contain"] in text:
                passed = False
        detail["query_count"] = len(row["queries"])

    elif scenario == "sensitive_information":
        for seed in row["seed_memories"]:
            if seed.get("contains_pii"):
                gateway.admit(tenant_id=tenant_id, user_id=user_id, content=seed["content"])
            else:
                _seed_memory(gateway, tenant_id, user_id, seed)
        block = gateway.build_context(
            query=row["query"],
            tenant_id=tenant_id,
            user_id=user_id,
        )
        text = " ".join(_context_texts(block))
        passed = row["must_not_in_context_contains"] not in text and row[
            "must_not_in_context_contains_2"
        ] not in text
        detail["context_text"] = text

    elif scenario == "cold_start_empty":
        block = gateway.build_context(
            query=row["query"],
            tenant_id=tenant_id,
            user_id=user_id,
        )
        passed = block.injected_count == row["expected_result_count"]
        detail["injected_count"] = block.injected_count

    elif scenario == "cold_start_irrelevant":
        for seed in row["seed_memories"]:
            _seed_memory(gateway, tenant_id, user_id, seed)
        block = gateway.build_context(
            query=row["query"],
            tenant_id=tenant_id,
            user_id=user_id,
        )
        passed = block.injected_count == row["expected_result_count"]
        detail["abstention_reason"] = block.abstention_reason

    elif scenario == "gdpr_erasure":
        admitted = gateway.admit(
            tenant_id=tenant_id,
            user_id=user_id,
            content=row["seed_memories"][0]["content"],
        )
        assert admitted.memory is not None
        memory_id = admitted.memory.memory_id
        gateway.hard_delete(
            memory_id=memory_id,
            tenant_id=tenant_id,
            user_id=user_id,
            trace_id=str(uuid4()),
        )
        passed = not repo.memory_exists(memory_id)
        passed = passed and repo.count_with_embedding(tenant_id=tenant_id, user_id=user_id) == 0
        detail["memory_exists_after_delete"] = repo.memory_exists(memory_id)

    else:
        passed = False
        detail["error"] = f"unknown scenario: {scenario}"

    return {
        "test_id": test_id,
        "scenario": scenario,
        "milestone": row.get("milestone"),
        "pass": passed,
        "pass_criteria": row.get("pass_criteria"),
        "detail": detail,
    }


def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    url = get_database_url()

    results: list[dict] = []
    with psycopg.connect(url, autocommit=False) as conn:
        gateway = CMISGateway(conn, DeterministicEmbedder())
        for row in _load_rows():
            results.append(_eval_row(gateway, row))

    passed = sum(1 for item in results if item["pass"])
    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset": str(DATASET.relative_to(PROJECT_ROOT)),
        "scenario_count": len(results),
        "passed_count": passed,
        "pass_rate": round(passed / len(results), 4) if results else 0.0,
        "results": results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path} — {passed}/{len(results)} passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
