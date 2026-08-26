#!/usr/bin/env python3
"""Run FDA SrLC ingestion across a date range using bounded date windows."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.regulatory.srlc_range import run_srlc_range_ingestion  # noqa: E402
from safetyatlas.regulatory.srlc_window import DEFAULT_SECTION_CODES  # noqa: E402


def parse_section_codes(value: str) -> list[str]:
    """Parse comma-separated FDA SrLC section codes."""
    return [section.strip() for section in value.split(",") if section.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", required=True, type=date.fromisoformat)
    parser.add_argument("--end-date", required=True, type=date.fromisoformat)
    parser.add_argument("--snapshot-date", required=True, type=date.fromisoformat)
    parser.add_argument(
        "--sections",
        default=",".join(DEFAULT_SECTION_CODES),
        type=parse_section_codes,
    )
    parser.add_argument("--window-days", type=int, default=31)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()

    summary = run_srlc_range_ingestion(
        start_date=args.start_date,
        end_date=args.end_date,
        snapshot_date=args.snapshot_date,
        output_dir=args.output_dir,
        section_codes=args.sections,
        window_days=args.window_days,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
