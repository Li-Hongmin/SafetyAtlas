#!/usr/bin/env python3
"""Build weak_signals.csv from raw spontaneous-report signal rows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.pharmacovigilance.weak_signals import build_weak_signal_seed  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-weak-signals", type=Path, required=True)
    parser.add_argument("--output-weak-signals", type=Path, required=True)
    parser.add_argument("--minimum-report-count", type=int, default=3)
    args = parser.parse_args()

    raw_weak_signals = pd.read_csv(args.raw_weak_signals)
    weak_signals = build_weak_signal_seed(
        raw_weak_signals,
        minimum_report_count=args.minimum_report_count,
    )

    args.output_weak_signals.parent.mkdir(parents=True, exist_ok=True)
    weak_signals.to_csv(args.output_weak_signals, index=False)
    print(
        json.dumps(
            {
                "weak_signal_rows": len(weak_signals),
                "output_weak_signals": str(args.output_weak_signals),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
