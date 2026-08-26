#!/usr/bin/env python3
"""Build bulk_tissue_exposure.csv from target edges and tissue expression seed rows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.mechanism.bulk_tissue import build_bulk_tissue_exposure_seed  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-edges", type=Path, required=True)
    parser.add_argument("--tissue-expression", type=Path, required=True)
    parser.add_argument("--output-bulk-tissue-exposure", type=Path, required=True)
    args = parser.parse_args()

    target_edges = pd.read_csv(args.target_edges)
    tissue_expression = pd.read_csv(args.tissue_expression)
    exposure = build_bulk_tissue_exposure_seed(target_edges, tissue_expression)

    args.output_bulk_tissue_exposure.parent.mkdir(parents=True, exist_ok=True)
    exposure.to_csv(args.output_bulk_tissue_exposure, index=False)
    print(
        json.dumps(
            {
                "bulk_tissue_exposure_rows": len(exposure),
                "output_bulk_tissue_exposure": str(args.output_bulk_tissue_exposure),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
