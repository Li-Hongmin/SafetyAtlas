"""Cell atlas seed-table utilities for cell-type target exposure."""

from __future__ import annotations

import pandas as pd

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name


CELL_TYPE_EXPOSURE_COLUMNS = [
    "active_ingredient",
    "target_gene",
    "safety_domain",
    "cell_type",
    "target_weight",
    "expression_value",
    "specificity_value",
    "atlas_name",
    "source_snapshot_date",
]


def build_cell_type_exposure_seed(
    target_edges: pd.DataFrame,
    expression: pd.DataFrame,
) -> pd.DataFrame:
    """Join drug-target edges to target-by-cell expression/specificity seed rows."""
    if target_edges.empty or expression.empty:
        return pd.DataFrame(columns=CELL_TYPE_EXPOSURE_COLUMNS)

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

    atlas = expression.copy()
    atlas["target_gene"] = atlas["target_gene"].map(_normalize_gene_symbol)
    atlas["safety_domain"] = atlas["safety_domain"].map(lambda value: str(value).strip().lower())
    if "atlas_name" not in atlas:
        atlas["atlas_name"] = "unspecified_atlas"
    if "source_snapshot_date" not in atlas:
        atlas["source_snapshot_date"] = atlas["snapshot_date"] if "snapshot_date" in atlas else ""

    merged = targets[["active_ingredient", "target_gene", "target_weight"]].merge(
        atlas[
            [
                "target_gene",
                "safety_domain",
                "cell_type",
                "expression_value",
                "specificity_value",
                "atlas_name",
                "source_snapshot_date",
            ]
        ],
        on="target_gene",
        how="inner",
    )
    return merged[CELL_TYPE_EXPOSURE_COLUMNS].sort_values(
        ["active_ingredient", "safety_domain", "target_gene", "cell_type"]
    ).reset_index(drop=True)


def _normalize_gene_symbol(value: object) -> str:
    return str(value).strip().upper()
