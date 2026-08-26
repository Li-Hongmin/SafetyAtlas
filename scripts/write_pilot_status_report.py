#!/usr/bin/env python3
"""Write a Markdown pilot status report from generated SafetyAtlas artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.analysis.status_report import write_status_report  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--output-report", type=Path, required=True)
    parser.add_argument("--srlc-window-summary", type=Path)
    args = parser.parse_args()

    content = write_status_report(
        output_dir=args.output_dir,
        output_report_path=args.output_report,
        srlc_window_summary_path=args.srlc_window_summary,
    )
    print(
        json.dumps(
            {
                "output_report": str(args.output_report),
                "report_bytes": len(content.encode("utf-8")),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
