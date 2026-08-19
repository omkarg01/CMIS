import json
from pathlib import Path

from eval_runner import build_baseline_report, write_baseline_report
from eval_runner.scenario_exec import DEFAULT_SCENARIOS_DIR


def test_baseline_report_covers_all_failure_scenarios() -> None:
    report = build_baseline_report(DEFAULT_SCENARIOS_DIR)
    assert report["scenario_count"] == 6
    assert len(report["scenarios"]) == 6
    for row in report["scenarios"]:
        assert row["failure_mode"]
        assert row["expected_failure_signal"]
        assert "signals" in row
        assert row["signals"]["retrieval_hit_count"] >= 0


def test_write_report_idempotent(tmp_path: Path) -> None:
    out = tmp_path / "baseline_metrics.json"
    first = write_baseline_report(out)
    second = write_baseline_report(out)
    assert first["scenario_count"] == second["scenario_count"] == 6
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["scenario_count"] == 6


def test_cli_module_entrypoint(tmp_path: Path, monkeypatch) -> None:
    import sys

    out = tmp_path / "metrics.json"
    monkeypatch.setattr(
        sys,
        "argv",
        ["eval_runner", "--out", str(out), "--scenarios-dir", str(DEFAULT_SCENARIOS_DIR)],
    )
    from eval_runner.__main__ import main

    assert main() == 0
    assert json.loads(out.read_text())["scenario_count"] == 6
