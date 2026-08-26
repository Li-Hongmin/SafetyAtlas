#!/usr/bin/env python3
"""Run FDA SrLC date-window search and normalized detail ingestion."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.regulatory.srlc_window import run_srlc_window_ingestion  # noqa: E402


def parse_section_codes(value: str) -> list[str]:
    """Parse comma-separated FDA SrLC section codes."""
    return [section.strip() for section in value.split(",") if section.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", required=True, type=date.fromisoformat)
    parser.add_argument("--end-date", required=True, type=date.fromisoformat)
    parser.add_argument("--snapshot-date", required=True, type=date.fromisoformat)
    parser.add_argument("--sections", default="BW,C,WP,AR,DI,USP", type=parse_section_codes)
    parser.add_argument("--saved-html", type=Path)
    parser.add_argument("--detail-csv-dir", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--manifest-name", default="srlc_search_manifest.csv")
    parser.add_argument("--label-changes-name", default="srlc_label_changes.csv")
    parser.add_argument("--summary-name", default="srlc_window_summary.json")
    args = parser.parse_args()

    summary = run_srlc_window_ingestion(
        start_date=args.start_date,
        end_date=args.end_date,
        snapshot_date=args.snapshot_date,
        output_dir=args.output_dir,
        section_codes=args.sections,
        saved_html=args.saved_html,
        detail_csv_dir=args.detail_csv_dir,
        manifest_name=args.manifest_name,
        label_changes_name=args.label_changes_name,
        summary_name=args.summary_name,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
