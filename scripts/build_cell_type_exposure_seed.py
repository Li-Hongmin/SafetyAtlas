#!/usr/bin/env python3
"""Build cell_type_exposure.csv from target edges and cell expression seed rows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.mechanism.cell_atlas import build_cell_type_exposure_seed  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-edges", type=Path, required=True)
    parser.add_argument("--cell-expression", type=Path, required=True)
    parser.add_argument("--output-cell-type-exposure", type=Path, required=True)
    args = parser.parse_args()

    target_edges = pd.read_csv(args.target_edges)
    expression = pd.read_csv(args.cell_expression)
    exposure = build_cell_type_exposure_seed(target_edges, expression)

    args.output_cell_type_exposure.parent.mkdir(parents=True, exist_ok=True)
    exposure.to_csv(args.output_cell_type_exposure, index=False)
    print(
        json.dumps(
            {
                "cell_type_exposure_rows": len(exposure),
                "output_cell_type_exposure": str(args.output_cell_type_exposure),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
