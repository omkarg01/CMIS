#!/usr/bin/env python3
"""
Minimal baseline comparison pattern for PFR-Gate adoption.

Reference implementation: verification/scripts/compare_baselines.py
"""
from __future__ import annotations

import json
from pathlib import Path


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def summarize(cmis_eval: dict, naive_metrics: dict) -> dict:
    """Build comparison summary — extend for your domain."""
    cmis_pass = cmis_eval.get("passed_count", 0)
    cmis_total = cmis_eval.get("scenario_count", 0)
    return {
        "summary": {
            "cmis_pass_count": cmis_pass,
            "cmis_total": cmis_total,
            "eval_pass_rate": cmis_pass / cmis_total if cmis_total else 0.0,
            "naive_failures_reproduced": naive_metrics.get("failures_reproduced", 0),
        },
        "note": "Replace naive_metrics loader with your D3 baseline runner output.",
    }


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    cmis_path = root / "verification" / "results" / "eval_run.json"
    out_path = root / "verification" / "results" / "baseline_comparison.json"

    if not cmis_path.exists():
        raise SystemExit(f"Missing {cmis_path} — run eval harness first")

    cmis_eval = load_json(cmis_path)
    naive_metrics = {"failures_reproduced": 4}  # placeholder; load from naive runner

    report = summarize(cmis_eval, naive_metrics)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
