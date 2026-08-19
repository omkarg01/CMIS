from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from eval_runner.metrics import extract_signals
from eval_runner.scenario_exec import list_failure_scenarios, load_scenario, run_scenario_file


def build_baseline_report(scenarios_dir: Path | None = None) -> dict[str, Any]:
    paths = list_failure_scenarios(scenarios_dir)
    rows: list[dict[str, Any]] = []
    for path in paths:
        data = load_scenario(path)
        result = run_scenario_file(path)
        rows.append(
            {
                "scenario_file": path.name,
                "failure_mode": data.get("failure_mode"),
                "expected_failure_signal": data.get("expected_failure_signal"),
                "signals": extract_signals(data, result),
            }
        )
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "scenario_count": len(rows),
        "scenarios": rows,
    }


def write_baseline_report(out_path: Path, scenarios_dir: Path | None = None) -> dict[str, Any]:
    report = build_baseline_report(scenarios_dir)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report
