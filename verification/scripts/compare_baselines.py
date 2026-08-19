#!/usr/bin/env python3
"""Compare CMIS eval_run.json vs naive baseline metrics."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
NAIVE_DIR = PROJECT_ROOT / "experiments" / "naive_baseline"
RESULTS = PROJECT_ROOT / "verification" / "results"

CMIS_EVAL = RESULTS / "eval_run.json"
NAIVE_OUT = RESULTS / "naive_baseline_metrics.json"
COMPARISON_OUT = RESULTS / "baseline_comparison.json"

FAILURE_TO_TEST_ID = {
    "irrelevant_retrieval": "EV-D3-A-01",
    "contradictory_memories": "EV-D3-B-01",
    "changing_preferences": "EV-D3-C-01",
    "context_overflow": "EV-D3-D-01",
    "multi_user_confusion": "EV-D3-E-01",
    "sensitive_information_retention": "EV-D3-F-01",
}


def _naive_failed(signals: dict, failure_mode: str) -> bool:
    """True when naive baseline reproduced the D3 failure signal."""
    if failure_mode == "irrelevant_retrieval":
        return bool(signals.get("irrelevant_top_hit"))
    if failure_mode == "contradictory_memories":
        return bool(signals.get("contradiction_pair_injected"))
    if failure_mode == "changing_preferences":
        return bool(signals.get("stale_and_new_preferences_injected"))
    if failure_mode == "context_overflow":
        return not signals.get("overflow_truncated", False) or not signals.get(
            "injected_less_than_seeded", False
        )
    if failure_mode == "sensitive_information_retention":
        return bool(signals.get("sensitive_secret_in_context"))
    if failure_mode == "multi_user_confusion":
        return bool(signals.get("cross_user_text_leaked")) or not signals.get(
            "principal_isolation_holds", True
        )
    return True


def _run_naive_baseline() -> dict:
    NAIVE_OUT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [sys.executable, "-m", "eval_runner", "--out", str(NAIVE_OUT)],
        cwd=NAIVE_DIR,
        check=True,
    )
    return json.loads(NAIVE_OUT.read_text(encoding="utf-8"))


def main() -> int:
    if not CMIS_EVAL.exists():
        print(f"Missing {CMIS_EVAL} — run run_d6_eval.py first", file=sys.stderr)
        return 1

    cmis = json.loads(CMIS_EVAL.read_text(encoding="utf-8"))
    naive = _run_naive_baseline()

    cmis_by_id = {row["test_id"]: row for row in cmis["results"]}
    naive_by_id: dict[str, dict] = {}
    for scenario in naive.get("scenarios", []):
        test_id = FAILURE_TO_TEST_ID.get(scenario.get("failure_mode", ""))
        if test_id:
            naive_by_id[test_id] = scenario

    comparisons: list[dict] = []
    for test_id, cmis_row in cmis_by_id.items():
        naive_row = naive_by_id.get(test_id)
        naive_reproduced_failure = None
        if naive_row:
            naive_reproduced_failure = _naive_failed(
                naive_row.get("signals", {}),
                naive_row.get("failure_mode", ""),
            )
        comparisons.append(
            {
                "test_id": test_id,
                "scenario": cmis_row["scenario"],
                "cmis_pass": cmis_row["pass"],
                "naive_reproduced_d3_failure": naive_reproduced_failure,
                "cmis_fixes_d3_failure": (
                    cmis_row["pass"] and naive_reproduced_failure is True
                )
                if naive_reproduced_failure is not None
                else cmis_row["pass"],
                "naive_signals": naive_row.get("signals") if naive_row else None,
                "cmis_detail": cmis_row.get("detail"),
            }
        )

    cmis_pass = sum(1 for row in cmis["results"] if row["pass"])
    naive_failures = sum(
        1 for row in comparisons if row.get("naive_reproduced_d3_failure") is True
    )
    fixes = sum(1 for row in comparisons if row.get("cmis_fixes_d3_failure"))

    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "cmis_eval": str(CMIS_EVAL.relative_to(PROJECT_ROOT)),
        "naive_baseline": str(NAIVE_OUT.relative_to(PROJECT_ROOT)),
        "summary": {
            "cmis_pass_count": cmis_pass,
            "cmis_total": len(cmis["results"]),
            "naive_d3_failures_reproduced": naive_failures,
            "naive_comparable_scenarios": len(naive_by_id),
            "cmis_fixes_naive_failure_count": fixes,
        },
        "comparisons": comparisons,
    }
    COMPARISON_OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"Wrote {COMPARISON_OUT} — CMIS {cmis_pass}/{len(cmis['results'])} pass; "
        f"{fixes} D3 failures fixed vs naive"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
