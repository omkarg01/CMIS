from __future__ import annotations

import argparse
from pathlib import Path

from eval_runner.report import write_baseline_report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run failure scenarios and write baseline metrics JSON",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("reports/baseline_metrics.json"),
        help="Output JSON path",
    )
    parser.add_argument(
        "--scenarios-dir",
        type=Path,
        default=None,
        help="Directory containing failure_*.json (default: repo scenarios/)",
    )
    args = parser.parse_args()
    report = write_baseline_report(args.out, args.scenarios_dir)
    print(f"wrote {args.out} ({report['scenario_count']} scenarios)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
