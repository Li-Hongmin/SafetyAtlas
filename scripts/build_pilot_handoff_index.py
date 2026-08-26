#!/usr/bin/env python3
"""Write a final handoff index for pilot review entrypoint artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.analysis.handoff_index import CORE_REPORT_TABLE_HANDOFF_IDS  # noqa: E402
from safetyatlas.analysis.handoff_index import summarize_handoff_index  # noqa: E402
from safetyatlas.analysis.handoff_index import write_pilot_handoff_index  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--output-index", type=Path, required=True)
    parser.add_argument(
        "--fail-on-missing",
        action="store_true",
        help="Exit non-zero after writing the index if any handoff entry is missing.",
    )
    args = parser.parse_args()

    index = write_pilot_handoff_index(
        output_dir=args.output_dir,
        output_index=args.output_index,
    )
    summary = summarize_handoff_index(index)
    print(
        json.dumps(
            {
                "handoff_core_report_table_count": int(
                    index["handoff_id"].isin(CORE_REPORT_TABLE_HANDOFF_IDS).sum()
                ),
                "handoff_rows": len(index),
                **summary,
                "output_index": str(args.output_index),
            },
            indent=2,
            sort_keys=True,
        )
    )
    if args.fail_on_missing and summary["handoff_missing_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
