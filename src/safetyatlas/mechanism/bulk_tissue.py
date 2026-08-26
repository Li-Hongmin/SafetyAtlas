"""Bulk-tissue expression seed-table utilities."""

from __future__ import annotations

import pandas as pd

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name


BULK_TISSUE_EXPOSURE_COLUMNS = [
    "active_ingredient",
    "target_gene",
    "safety_domain",
    "tissue",
    "target_weight",
    "expression_value",
    "specificity_value",
    "atlas_name",
    "source_snapshot_date",
]


def build_bulk_tissue_exposure_seed(
    target_edges: pd.DataFrame,
    tissue_expression: pd.DataFrame,
) -> pd.DataFrame:
    """Join drug-target edges to target-by-tissue expression seed rows."""
    if target_edges.empty or tissue_expression.empty:
        return pd.DataFrame(columns=BULK_TISSUE_EXPOSURE_COLUMNS)

    targets = target_edges.copy()
    targets["active_ingredient"] = targets["active_ingredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    targets["target_gene"] = targets["target_gene"].map(_normalize_gene_symbol)
    if "target_weight" not in targets:
        targets["target_weight"] = 1.0
    targets["target_weight"] = pd.to_numeric(targets["target_weight"], errors="coerce").fillna(1.0)
    targets = (
        targets.groupby(["active_ingredient", "target_gene"], as_index=False)
        .agg(target_weight=("target_weight", "max"))
        .reset_index(drop=True)
    )

    tissue = tissue_expression.copy()
    tissue["target_gene"] = tissue["target_gene"].map(_normalize_gene_symbol)
    tissue["safety_domain"] = tissue["safety_domain"].map(lambda value: str(value).strip().lower())
    if "specificity_value" not in tissue:
        tissue["specificity_value"] = 1.0
    if "atlas_name" not in tissue:
        tissue["atlas_name"] = "unspecified_bulk_tissue_atlas"
    if "source_snapshot_date" not in tissue:
        tissue["source_snapshot_date"] = tissue["snapshot_date"] if "snapshot_date" in tissue else ""

    merged = targets[["active_ingredient", "target_gene", "target_weight"]].merge(
        tissue[
            [
                "target_gene",
                "safety_domain",
                "tissue",
                "expression_value",
                "specificity_value",
                "atlas_name",
                "source_snapshot_date",
            ]
        ],
        on="target_gene",
        how="inner",
    )
    return merged[BULK_TISSUE_EXPOSURE_COLUMNS].sort_values(
        ["active_ingredient", "safety_domain", "tissue", "target_gene"]
    ).reset_index(drop=True)


def _normalize_gene_symbol(value: object) -> str:
    return str(value).strip().upper()
