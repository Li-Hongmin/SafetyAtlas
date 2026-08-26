#!/usr/bin/env python3
"""Build raw genetics evidence from GWAS Catalog associations."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.mechanism.gwas_catalog import (  # noqa: E402
    build_raw_genetics_from_gwas_associations,
    read_gwas_associations,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--associations", type=Path, required=True)
    parser.add_argument("--target-edges", type=Path, required=True)
    parser.add_argument("--source-snapshot-date", required=True)
    parser.add_argument("--output-raw-genetics", type=Path, required=True)
    parser.add_argument("--source-name", default="gwas_catalog")
    parser.add_argument("--max-p-value", type=float, default=5e-8)
    args = parser.parse_args()

    associations = read_gwas_associations(args.associations)
    target_edges = pd.read_csv(args.target_edges)
    if "target_gene" not in target_edges:
        raise ValueError("target edges missing required column: target_gene")
    target_genes = sorted(
        {
            str(value).strip().upper()
            for value in target_edges["target_gene"]
            if pd.notna(value) and str(value).strip()
        }
    )
    raw_genetics = build_raw_genetics_from_gwas_associations(
        associations,
        target_genes,
        source_snapshot_date=args.source_snapshot_date,
        source_name=args.source_name,
        max_p_value=args.max_p_value,
    )

    args.output_raw_genetics.parent.mkdir(parents=True, exist_ok=True)
    raw_genetics.to_csv(args.output_raw_genetics, index=False)
    print(
        json.dumps(
            {
                "association_rows": len(associations),
                "max_p_value": args.max_p_value,
                "output_raw_genetics": str(args.output_raw_genetics),
                "raw_genetics_rows": len(raw_genetics),
                "source_name": args.source_name,
                "source_snapshot_date": args.source_snapshot_date,
                "target_gene_count": len(target_genes),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
