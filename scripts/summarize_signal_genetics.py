#!/usr/bin/env python3
"""Summarize future label-change rates by weak-signal and genetics support strata."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.analysis.signal_genetics import write_signal_genetics_summary  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outcomes", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--output-summary", type=Path, required=True)
    args = parser.parse_args()

    summary = write_signal_genetics_summary(
        outcomes_path=args.outcomes,
        features_path=args.features,
        output_summary_path=args.output_summary,
    )
    print(
        json.dumps(
            {
                "output_summary": str(args.output_summary),
                "summary_rows": len(summary),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
