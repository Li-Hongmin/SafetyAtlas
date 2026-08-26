"""Human Protein Atlas single-cell type RNA seed-table utilities."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd


HPA_CELL_EXPRESSION_COLUMNS = [
    "target_gene",
    "safety_domain",
    "cell_type",
    "expression_value",
    "specificity_value",
    "atlas_name",
    "source_snapshot_date",
]

DEFAULT_HPA_CELL_ATLAS_NAME = "human_protein_atlas_single_cell_type_rna_v25_1"

_REQUIRED_EXPRESSION_COLUMNS = ["Gene name", "Cell type", "nCPM"]
_REQUIRED_CELL_TYPE_COLUMNS = ["Cell type"]
_PILOT_DOMAIN_ORDER = {"cardiac": 0, "hepatic": 1, "renal": 2}
_HPA_CELL_TYPE_TO_DOMAIN_AND_CANONICAL = {
    "cardiomyocytes": ("cardiac", "cardiomyocyte"),
    "vascular endothelial cells": ("cardiac", "vascular_endothelial_cell"),
    "vascular smooth muscle cells": ("cardiac", "vascular_smooth_muscle_cell"),
    "cholangiocytes": ("hepatic", "cholangiocyte"),
    "hepatic stellate cells": ("hepatic", "hepatic_stellate_cell"),
    "hepatocytes": ("hepatic", "hepatocyte"),
    "kupffer cells": ("hepatic", "kupffer_cell"),
    "distal convoluted tubule cells": ("renal", "distal_convoluted_tubule_cell"),
    "loop of henle epithelial cells": ("renal", "loop_of_henle_epithelial_cell"),
    "papillary tip epithelial cells": ("renal", "papillary_tip_epithelial_cell"),
    "podocytes": ("renal", "podocyte"),
    "proximal tubule cells": ("renal", "proximal_tubule_cell"),
    "renal collecting duct intercalated cells": (
        "renal",
        "renal_collecting_duct_intercalated_cell",
    ),
    "renal collecting duct principal cells": ("renal", "renal_collecting_duct_principal_cell"),
    "renal connecting tubule cells": ("renal", "renal_connecting_tubule_cell"),
}


def build_hpa_cell_expression_seed(
    hpa_expression: pd.DataFrame,
    hpa_cell_types: pd.DataFrame,
    *,
    target_genes: Iterable[str] | None = None,
    source_snapshot_date: str,
    atlas_name: str = DEFAULT_HPA_CELL_ATLAS_NAME,
) -> pd.DataFrame:
    """Normalize HPA single-cell type RNA nCPM rows into SafetyAtlas seed rows.

    Specificity is computed as each gene-cell nCPM divided by that gene's maximum
    nCPM across all HPA cell types available in the input table.
    """
    if hpa_expression.empty or hpa_cell_types.empty:
        return pd.DataFrame(columns=HPA_CELL_EXPRESSION_COLUMNS)
    _require_columns(hpa_expression, _REQUIRED_EXPRESSION_COLUMNS, "HPA expression")
    _require_columns(hpa_cell_types, _REQUIRED_CELL_TYPE_COLUMNS, "HPA cell type metadata")

    expression = hpa_expression.copy()
    expression["target_gene"] = expression["Gene name"].map(_normalize_gene_symbol)
    expression["_hpa_cell_type"] = expression["Cell type"].map(_normalize_cell_type_label)
    expression["expression_value"] = pd.to_numeric(expression["nCPM"], errors="coerce").fillna(0.0)
    expression = expression[(expression["target_gene"] != "") & (expression["_hpa_cell_type"] != "")]
    if expression.empty:
        return pd.DataFrame(columns=HPA_CELL_EXPRESSION_COLUMNS)

    expression = (
        expression.groupby(["target_gene", "_hpa_cell_type"], sort=False, as_index=False)
        .agg(expression_value=("expression_value", "max"))
        .reset_index(drop=True)
    )
    expression["_gene_max_expression"] = expression.groupby("target_gene")[
        "expression_value"
    ].transform("max")
    expression["specificity_value"] = (
        expression["expression_value"] / expression["_gene_max_expression"]
    ).where(expression["_gene_max_expression"] > 0, 0.0)

    official_cell_types = {
        _normalize_cell_type_label(value)
        for value in hpa_cell_types["Cell type"]
        if pd.notna(value) and str(value).strip()
    }
    if official_cell_types:
        expression = expression[expression["_hpa_cell_type"].isin(official_cell_types)].copy()
    if expression.empty:
        return pd.DataFrame(columns=HPA_CELL_EXPRESSION_COLUMNS)

    if target_genes is not None:
        target_gene_set = {
            gene for gene in (_normalize_gene_symbol(value) for value in target_genes) if gene
        }
        expression = expression[expression["target_gene"].isin(target_gene_set)].copy()
    if expression.empty:
        return pd.DataFrame(columns=HPA_CELL_EXPRESSION_COLUMNS)

    expression[["safety_domain", "cell_type"]] = expression["_hpa_cell_type"].apply(
        lambda value: pd.Series(_HPA_CELL_TYPE_TO_DOMAIN_AND_CANONICAL.get(value, (None, None)))
    )
    expression = expression[expression["safety_domain"].notna()].copy()
    if expression.empty:
        return pd.DataFrame(columns=HPA_CELL_EXPRESSION_COLUMNS)

    expression["atlas_name"] = atlas_name
    expression["source_snapshot_date"] = source_snapshot_date
    expression["_domain_order"] = expression["safety_domain"].map(_PILOT_DOMAIN_ORDER)
    expression["_cell_type_order"] = expression["_hpa_cell_type"].map(
        {cell_type: index for index, cell_type in enumerate(_HPA_CELL_TYPE_TO_DOMAIN_AND_CANONICAL)}
    )

    return (
        expression.sort_values(
            ["_domain_order", "target_gene", "_cell_type_order"],
            kind="mergesort",
        )[HPA_CELL_EXPRESSION_COLUMNS]
        .reset_index(drop=True)
    )


def _require_columns(frame: pd.DataFrame, columns: Iterable[str], label: str) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"missing required {label} columns: {', '.join(missing)}")


def _normalize_gene_symbol(value: object) -> str:
    return str(value).strip().upper()


def _normalize_cell_type_label(value: object) -> str:
    return str(value).strip().lower()
