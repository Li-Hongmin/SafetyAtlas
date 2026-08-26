#!/usr/bin/env python3
"""Build cell_expression.csv from Human Protein Atlas single-cell type RNA data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.mechanism.hpa_cell_type import (  # noqa: E402
    DEFAULT_HPA_CELL_ATLAS_NAME,
    build_hpa_cell_expression_seed,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hpa-expression", type=Path, required=True)
    parser.add_argument("--hpa-cell-types", type=Path, required=True)
    parser.add_argument("--target-edges", type=Path, required=True)
    parser.add_argument("--source-snapshot-date", required=True)
    parser.add_argument("--atlas-name", default=DEFAULT_HPA_CELL_ATLAS_NAME)
    parser.add_argument("--output-cell-expression", type=Path, required=True)
    args = parser.parse_args()

    hpa_expression = pd.read_csv(args.hpa_expression, sep="\t", compression="infer")
    hpa_cell_types = pd.read_csv(args.hpa_cell_types, sep="\t", compression="infer")
    target_edges = pd.read_csv(args.target_edges)
    if "target_gene" not in target_edges:
        raise ValueError("target edges missing required column: target_gene")

    cell_expression = build_hpa_cell_expression_seed(
        hpa_expression,
        hpa_cell_types,
        target_genes=target_edges["target_gene"].dropna().unique(),
        source_snapshot_date=args.source_snapshot_date,
        atlas_name=args.atlas_name,
    )

    args.output_cell_expression.parent.mkdir(parents=True, exist_ok=True)
    cell_expression.to_csv(args.output_cell_expression, index=False)
    print(
        json.dumps(
            {
                "cell_expression_rows": len(cell_expression),
                "unique_target_genes": int(cell_expression["target_gene"].nunique())
                if not cell_expression.empty
                else 0,
                "unique_cell_types": int(cell_expression["cell_type"].nunique())
                if not cell_expression.empty
                else 0,
                "safety_domains": sorted(cell_expression["safety_domain"].unique().tolist())
                if not cell_expression.empty
                else [],
                "output_cell_expression": str(args.output_cell_expression),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
