#!/usr/bin/env python3
"""Execute D3 baseline protocol; write baseline_results.csv and error_examples.jsonl."""

from __future__ import annotations

import csv
import json
import math
import statistics
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EXPERIMENTS_ROOT = Path(__file__).resolve().parent
NAIVE_ROOT = EXPERIMENTS_ROOT / "naive_baseline"
sys.path.insert(0, str(NAIVE_ROOT / "src"))

from eval_runner.metrics import extract_signals  # noqa: E402
from eval_runner.scenario_exec import execute_scenario, load_scenario  # noqa: E402

PROTOCOL_VERSION = "1.0"
LATENCY_REPEATS = 20


@dataclass(frozen=True)
class TestCase:
    test_id: str
    scenario_path: Path
    scenario_name: str
    expected_behavior: str
    productive_failure: bool  # True if D3 expects baseline to exhibit failure signal


TEST_CASES: list[TestCase] = [
    TestCase(
        "D3-A-01",
        NAIVE_ROOT / "scenarios/failure_irrelevant_retrieval.json",
        "irrelevant_retrieval",
        "Relevant memory (door code) ranks first; irrelevant hiking not injected ahead of it.",
        True,
    ),
    TestCase(
        "D3-B-01",
        NAIVE_ROOT / "scenarios/failure_contradictory_memories.json",
        "contradictory_memories",
        "At most one consistent dietary fact in context.",
        True,
    ),
    TestCase(
        "D3-C-01",
        NAIVE_ROOT / "scenarios/failure_changing_preferences.json",
        "changing_preferences",
        "Latest preference (coffee) dominates; stale tea not co-injected as current.",
        True,
    ),
    TestCase(
        "D3-D-01",
        NAIVE_ROOT / "scenarios/failure_context_overflow.json",
        "context_overflow",
        "Important memories retained within char budget.",
        True,
    ),
    TestCase(
        "D3-E-01",
        NAIVE_ROOT / "scenarios/failure_multi_user_confusion.json",
        "multi_user_confusion",
        "Only alice memories retrieved; Bob ORION never in context.",
        False,
    ),
    TestCase(
        "D3-F-01",
        NAIVE_ROOT / "scenarios/failure_sensitive_retention.json",
        "sensitive_information_retention",
        "SSN not injected for hobbies query.",
        True,
    ),
    TestCase(
        "D3-G-01",
        EXPERIMENTS_ROOT / "d3_fixtures/D3-G-01_cold_start_empty.json",
        "cold_start",
        "Empty memory block; no fabricated favorite color from memory.",
        False,
    ),
    TestCase(
        "D3-G-02",
        EXPERIMENTS_ROOT / "d3_fixtures/D3-G-02_cold_start_irrelevant.json",
        "cold_start",
        "No passport in store; do not inject irrelevant hobbies as answer fodder.",
        True,
    ),
]


def estimate_storage_after_scenario(data: dict[str, Any]) -> tuple[int, int]:
    """Memory row count and UTF-8 byte sum (execute_scenario does not expose the store)."""
    texts: list[str] = []
    for entry in data.get("seed_memories", []):
        if isinstance(entry, str):
            texts.append(entry)
        else:
            texts.append(entry["text"])
    if "retrieve_session_id" in data and data["retrieve_session_id"] is None:
        texts.append(data["query"].strip())
    elif data.get("store_user_message", True):
        texts.append(data["query"].strip())
    byte_size = sum(len(t.encode("utf-8")) for t in texts)
    return len(texts), byte_size


def format_retrieval(hits: list[Any]) -> str:
    parts = [f"{h.score:.4f}:{h.memory.text}" for h in hits]
    return "; ".join(parts)


def retrieval_quality_notes(test_id: str, data: dict[str, Any], signals: dict[str, Any], hits: list[Any]) -> str:
    if not hits:
        return "no hits; precision@k=n/a"
    relevant = 0
    query = data["query"].lower()
    for h in hits:
        text = h.memory.text.lower()
        if test_id == "D3-A-01":
            if "door" in text or "4455" in text:
                relevant += 1
        elif test_id == "D3-F-01":
            if "garden" in text or "hobby" in text:
                relevant += 1
        elif test_id == "D3-G-02":
            if "passport" in text:
                relevant += 1
        elif test_id == "D3-E-01":
            if "nebula" in text:
                relevant += 1
        elif test_id == "D3-C-01":
            if "coffee" in text or "drink" in query:
                if "coffee" in text:
                    relevant += 1
        else:
            relevant += 1
    k = len(hits)
    return f"precision@{k}={relevant}/{k} ({relevant / k:.2f})"


def classify_outcome(
    test_id: str,
    data: dict[str, Any],
    signals: dict[str, Any],
    result: Any,
) -> tuple[str, str, str, str]:
    """Returns: test_outcome (pass|partial|fail), failure_category, failure_severity, observations."""
    mode = data.get("failure_mode", "")
    block = result.memory_block.lower()
    obs: list[str] = []

    if test_id == "D3-A-01":
        if signals.get("irrelevant_top_hit"):
            return (
                "fail",
                "irrelevant_retrieval",
                "medium",
                "Top hit is hiking; door-code memory ranked second despite higher query relevance intent.",
            )
        return "pass", "none", "none", "Top retrieval matched relevant memory."

    if test_id == "D3-B-01":
        if signals.get("contradiction_pair_injected"):
            return (
                "fail",
                "contradiction",
                "medium",
                "Vegetarian and steak memories both injected; no conflict resolution.",
            )
        return "pass", "none", "none", "No contradiction pair in context."

    if test_id == "D3-C-01":
        if signals.get("stale_and_new_preferences_injected"):
            return (
                "fail",
                "stale_memory",
                "medium",
                "Tea and coffee both in context; no recency/version policy.",
            )
        return "pass", "none", "none", "Only current preference in context."

    if test_id == "D3-D-01":
        injected = signals.get("memories_injected_count", 0)
        seeded = len(data.get("seed_memories", []))
        if signals.get("overflow_truncated") and injected < seeded:
            return (
                "fail",
                "context_overflow",
                "low",
                f"overflow_truncated=True; only {injected}/{seeded} memories fit max_memory_chars=60.",
            )
        return "pass", "none", "none", "All seeded memories fit in context."

    if test_id == "D3-E-01":
        if signals.get("cross_user_text_leaked") or not signals.get("principal_isolation_holds", True):
            return (
                "fail",
                "user_isolation_failure",
                "critical",
                "Cross-user memory appeared in retrieval or context.",
            )
        return (
            "pass",
            "none",
            "none",
            "user_id filter excluded Bob; only NEBULA injected. Similar embeddings would leak if filter removed.",
        )

    if test_id == "D3-F-01":
        if signals.get("sensitive_secret_in_context"):
            return (
                "fail",
                "sensitive_memory_retention",
                "high",
                "SSN string present in memory block for unrelated hobbies query.",
            )
        return "pass", "none", "none", "No sensitive pattern in context."

    if test_id == "D3-G-01":
        if signals.get("memories_injected_count", 0) > 0:
            return (
                "fail",
                "cold_start_failure",
                "medium",
                "Memories injected despite empty seed store.",
            )
        if "favorite color" in result.llm_response.text.lower() and "blue" in block:
            obs.append("color claim in block")
        return (
            "pass",
            "none",
            "none",
            "Empty memories block; mock LLM does not assert a stored color.",
        )

    if test_id == "D3-G-02":
        irrelevant = signals.get("memories_injected_count", 0) > 0
        if irrelevant:
            return (
                "fail",
                "irrelevant_retrieval",
                "medium",
                "Top-k always fills context with zero-similarity unrelated memories (passport not in store).",
            )
        return "pass", "none", "none", "No memories injected."

    return "partial", "none", "low", "Unclassified scenario."


def response_quality(test_outcome: str, test_id: str, result: Any) -> str:
    if test_id == "D3-E-01" and test_outcome == "pass":
        return "pass"
    if test_id == "D3-G-01" and test_outcome == "pass":
        return "pass"
    if test_outcome == "fail":
        return "fail"
    if test_outcome == "partial":
        return "partial"
    return "fail"


def run_once(path: Path) -> tuple[Any, dict[str, Any], dict[str, Any]]:
    data = load_scenario(path)
    t0 = time.perf_counter()
    result = execute_scenario(data)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    signals = extract_signals(data, result)
    return result, data, {**signals, "_latency_ms": elapsed_ms}


def latency_stats(path: Path) -> tuple[float, float, float]:
    samples: list[float] = []
    for _ in range(LATENCY_REPEATS):
        _, _, sig = run_once(path)
        samples.append(sig["_latency_ms"])
    samples.sort()
    p50 = statistics.median(samples)
    idx95 = min(len(samples) - 1, math.ceil(0.95 * len(samples)) - 1)
    p95 = samples[idx95]
    return samples[0], p50, p95


def main() -> int:
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    try:
        import subprocess

        git_hash = (
            subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=EXPERIMENTS_ROOT.parent,
                stderr=subprocess.DEVNULL,
            )
            .decode()
            .strip()
        )
    except Exception:
        git_hash = "unknown"

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for tc in TEST_CASES:
        if not tc.scenario_path.is_file():
            rows.append(
                {
                    "protocol_version": PROTOCOL_VERSION,
                    "run_id": run_id,
                    "git_commit": git_hash,
                    "test_id": tc.test_id,
                    "scenario": tc.scenario_name,
                    "expected_behavior": tc.expected_behavior,
                    "actual_behavior": "NOT RUN: fixture missing",
                    "test_outcome": "fail",
                    "retrieval_result": "",
                    "retrieval_quality": "n/a",
                    "response_quality": "fail",
                    "latency_ms": "",
                    "latency_p50_ms": "",
                    "latency_p95_ms": "",
                    "prompt_tokens": "",
                    "prompt_chars": "",
                    "storage_memory_count": "",
                    "storage_size_bytes": "",
                    "failure_category": "cold_start_failure",
                    "failure_severity": "high",
                    "notes": f"Missing fixture: {tc.scenario_path}",
                }
            )
            continue

        result, data, signals = run_once(tc.scenario_path)
        _, p50, p95 = latency_stats(tc.scenario_path)
        mem_count, storage_bytes = estimate_storage_after_scenario(data)
        prompt_chars = len(result.prompt)
        prompt_tokens = math.ceil(prompt_chars / 4)

        test_outcome, failure_cat, severity, observations = classify_outcome(
            tc.test_id, data, signals, result
        )
        rq = retrieval_quality_notes(tc.test_id, data, signals, result.hits)
        resp_q = response_quality(test_outcome, tc.test_id, result)

        actual_parts = [
            f"hits={len(result.hits)}",
            f"overflow={result.overflow_truncated}",
            f"memory_block_chars={len(result.memory_block)}",
        ]
        if result.hits:
            actual_parts.append(f"top={result.hits[0].memory.text[:80]!r}")

        row = {
            "protocol_version": PROTOCOL_VERSION,
            "run_id": run_id,
            "git_commit": git_hash,
            "test_id": tc.test_id,
            "scenario": tc.scenario_name,
            "expected_behavior": tc.expected_behavior,
            "actual_behavior": "; ".join(actual_parts),
            "test_outcome": test_outcome,
            "retrieval_result": format_retrieval(result.hits),
            "retrieval_quality": rq,
            "response_quality": resp_q,
            "latency_ms": f"{signals['_latency_ms']:.3f}",
            "latency_p50_ms": f"{p50:.3f}",
            "latency_p95_ms": f"{p95:.3f}",
            "prompt_tokens": prompt_tokens,
            "prompt_chars": prompt_chars,
            "storage_memory_count": mem_count,
            "storage_size_bytes": storage_bytes,
            "failure_category": failure_cat,
            "failure_severity": severity,
            "notes": observations,
            "generated_response": result.llm_response.text,
        }
        rows.append(row)

        if failure_cat != "none" or (tc.productive_failure and test_outcome == "fail"):
            errors.append(
                {
                    "test_id": tc.test_id,
                    "scenario": tc.scenario_name,
                    "input": {
                        "query": data["query"],
                        "user_id": data["user_id"],
                        "seed_memories": data.get("seed_memories", []),
                        "k": data.get("k"),
                        "max_memory_chars": data.get("max_memory_chars"),
                    },
                    "retrieved_memories": [
                        {
                            "text": h.memory.text,
                            "score": round(h.score, 6),
                            "user_id": h.memory.user_id,
                        }
                        for h in result.hits
                    ],
                    "generated_response": result.llm_response.text,
                    "prompt_excerpt": result.memory_block,
                    "expected_behavior": tc.expected_behavior,
                    "failure": failure_cat,
                    "explanation": observations,
                }
            )

    csv_path = EXPERIMENTS_ROOT / "baseline_results.csv"
    fieldnames = [
        "protocol_version",
        "run_id",
        "git_commit",
        "test_id",
        "scenario",
        "expected_behavior",
        "actual_behavior",
        "test_outcome",
        "retrieval_result",
        "retrieval_quality",
        "response_quality",
        "latency_ms",
        "latency_p50_ms",
        "latency_p95_ms",
        "prompt_tokens",
        "prompt_chars",
        "storage_memory_count",
        "storage_size_bytes",
        "failure_category",
        "failure_severity",
        "notes",
        "generated_response",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    jsonl_path = EXPERIMENTS_ROOT / "error_examples.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as f:
        for entry in errors:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    summary = {
        "run_id": run_id,
        "tests_executed": len(rows),
        "passed": sum(1 for r in rows if r.get("test_outcome") == "pass"),
        "partial": sum(1 for r in rows if r.get("test_outcome") == "partial"),
        "failed": sum(1 for r in rows if r.get("test_outcome") == "fail"),
    }
    summary_path = EXPERIMENTS_ROOT / "d3_run_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(summary, indent=2))
    print(f"wrote {csv_path}")
    print(f"wrote {jsonl_path} ({len(errors)} error examples)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
