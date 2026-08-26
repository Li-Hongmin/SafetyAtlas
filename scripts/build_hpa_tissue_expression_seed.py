#!/usr/bin/env python3
"""Build tissue_expression.csv from HPA consensus tissue RNA data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.mechanism.hpa_tissue import (  # noqa: E402
    DEFAULT_HPA_TISSUE_ATLAS_NAME,
    build_hpa_tissue_expression_seed,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hpa-tissue-expression", type=Path, required=True)
    parser.add_argument("--target-edges", type=Path, required=True)
    parser.add_argument("--source-snapshot-date", required=True)
    parser.add_argument("--atlas-name", default=DEFAULT_HPA_TISSUE_ATLAS_NAME)
    parser.add_argument("--output-tissue-expression", type=Path, required=True)
    args = parser.parse_args()

    hpa_tissue_expression = pd.read_csv(
        args.hpa_tissue_expression,
        sep="\t",
        compression="infer",
    )
    target_edges = pd.read_csv(args.target_edges)
    if "target_gene" not in target_edges:
        raise ValueError("target edges missing required column: target_gene")

    tissue_expression = build_hpa_tissue_expression_seed(
        hpa_tissue_expression,
        target_genes=target_edges["target_gene"].dropna().unique(),
        source_snapshot_date=args.source_snapshot_date,
        atlas_name=args.atlas_name,
    )

    args.output_tissue_expression.parent.mkdir(parents=True, exist_ok=True)
    tissue_expression.to_csv(args.output_tissue_expression, index=False)
    print(
        json.dumps(
            {
                "tissue_expression_rows": len(tissue_expression),
                "unique_target_genes": int(tissue_expression["target_gene"].nunique())
                if not tissue_expression.empty
                else 0,
                "unique_tissues": int(tissue_expression["tissue"].nunique())
                if not tissue_expression.empty
                else 0,
                "safety_domains": sorted(tissue_expression["safety_domain"].unique().tolist())
                if not tissue_expression.empty
                else [],
                "output_tissue_expression": str(args.output_tissue_expression),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
