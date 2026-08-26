#!/usr/bin/env python3
"""Build genetics.csv from raw human-genetics evidence rows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.mechanism.genetics import build_genetics_seed  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-genetics", type=Path, required=True)
    parser.add_argument("--output-genetics", type=Path, required=True)
    args = parser.parse_args()

    raw_genetics = pd.read_csv(args.raw_genetics)
    genetics = build_genetics_seed(raw_genetics)

    args.output_genetics.parent.mkdir(parents=True, exist_ok=True)
    genetics.to_csv(args.output_genetics, index=False)
    print(
        json.dumps(
            {
                "genetics_rows": len(genetics),
                "output_genetics": str(args.output_genetics),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
