#!/usr/bin/env python3
"""Search FDA SrLC date results and write a detail-download manifest."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.regulatory.srlc_search import SrLCSearchClient  # noqa: E402
from safetyatlas.regulatory.srlc_search import parse_srlc_search_results_html  # noqa: E402
from safetyatlas.regulatory.srlc_search import write_srlc_search_manifest  # noqa: E402


def parse_sections(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-date", type=date.fromisoformat)
    parser.add_argument("--end-date", type=date.fromisoformat)
    parser.add_argument("--sections", default="BW,C,WP,AR,DI,USP")
    parser.add_argument("--saved-html", type=Path)
    parser.add_argument("--output-manifest", type=Path, required=True)
    args = parser.parse_args()

    if args.saved_html is not None:
        results = parse_srlc_search_results_html(args.saved_html.read_text(encoding="utf-8"))
    else:
        if args.start_date is None or args.end_date is None:
            raise SystemExit("--start-date and --end-date are required without --saved-html")
        results = SrLCSearchClient().search_by_date(
            start_date=args.start_date,
            end_date=args.end_date,
            section_codes=parse_sections(args.sections),
        )

    write_srlc_search_manifest(results, args.output_manifest)
    print(
        json.dumps(
            {
                "manifest_rows": len(results),
                "output_manifest": str(args.output_manifest),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
