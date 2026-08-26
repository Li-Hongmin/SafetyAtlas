"""Human Protein Atlas consensus tissue RNA seed-table utilities."""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd


HPA_TISSUE_EXPRESSION_COLUMNS = [
    "target_gene",
    "safety_domain",
    "tissue",
    "expression_value",
    "specificity_value",
    "atlas_name",
    "source_snapshot_date",
]

DEFAULT_HPA_TISSUE_ATLAS_NAME = "human_protein_atlas_consensus_tissue_rna_v25_1"

_REQUIRED_TISSUE_EXPRESSION_COLUMNS = ["Gene name", "Tissue", "nTPM"]
_PILOT_DOMAIN_ORDER = {"cardiac": 0, "hepatic": 1, "renal": 2}
_HPA_TISSUE_TO_DOMAIN_AND_CANONICAL = {
    "heart muscle": ("cardiac", "heart_muscle"),
    "liver": ("hepatic", "liver"),
    "kidney": ("renal", "kidney"),
}


def build_hpa_tissue_expression_seed(
    hpa_tissue_expression: pd.DataFrame,
    *,
    target_genes: Iterable[str] | None = None,
    source_snapshot_date: str,
    atlas_name: str = DEFAULT_HPA_TISSUE_ATLAS_NAME,
) -> pd.DataFrame:
    """Normalize HPA consensus tissue RNA nTPM rows into SafetyAtlas seed rows.

    Specificity is computed as each gene-tissue nTPM divided by that gene's
    maximum nTPM across all HPA consensus tissues available in the input table.
    """
    if hpa_tissue_expression.empty:
        return pd.DataFrame(columns=HPA_TISSUE_EXPRESSION_COLUMNS)
    _require_columns(
        hpa_tissue_expression,
        _REQUIRED_TISSUE_EXPRESSION_COLUMNS,
        "HPA tissue expression",
    )

    expression = hpa_tissue_expression.copy()
    expression["target_gene"] = expression["Gene name"].map(_normalize_gene_symbol)
    expression["_hpa_tissue"] = expression["Tissue"].map(_normalize_tissue_label)
    expression["expression_value"] = pd.to_numeric(
        expression["nTPM"],
        errors="coerce",
    ).fillna(0.0)
    expression = expression[(expression["target_gene"] != "") & (expression["_hpa_tissue"] != "")]
    if expression.empty:
        return pd.DataFrame(columns=HPA_TISSUE_EXPRESSION_COLUMNS)

    expression = (
        expression.groupby(["target_gene", "_hpa_tissue"], sort=False, as_index=False)
        .agg(expression_value=("expression_value", "max"))
        .reset_index(drop=True)
    )
    expression["_gene_max_expression"] = expression.groupby("target_gene")[
        "expression_value"
    ].transform("max")
    expression["specificity_value"] = (
        expression["expression_value"] / expression["_gene_max_expression"]
    ).where(expression["_gene_max_expression"] > 0, 0.0)

    if target_genes is not None:
        target_gene_set = {
            gene for gene in (_normalize_gene_symbol(value) for value in target_genes) if gene
        }
        expression = expression[expression["target_gene"].isin(target_gene_set)].copy()
    if expression.empty:
        return pd.DataFrame(columns=HPA_TISSUE_EXPRESSION_COLUMNS)

    expression[["safety_domain", "tissue"]] = expression["_hpa_tissue"].apply(
        lambda value: pd.Series(_HPA_TISSUE_TO_DOMAIN_AND_CANONICAL.get(value, (None, None)))
    )
    expression = expression[expression["safety_domain"].notna()].copy()
    if expression.empty:
        return pd.DataFrame(columns=HPA_TISSUE_EXPRESSION_COLUMNS)

    expression["atlas_name"] = atlas_name
    expression["source_snapshot_date"] = source_snapshot_date
    expression["_domain_order"] = expression["safety_domain"].map(_PILOT_DOMAIN_ORDER)
    expression["_tissue_order"] = expression["_hpa_tissue"].map(
        {tissue: index for index, tissue in enumerate(_HPA_TISSUE_TO_DOMAIN_AND_CANONICAL)}
    )

    return (
        expression.sort_values(
            ["_domain_order", "target_gene", "_tissue_order"],
            kind="mergesort",
        )[HPA_TISSUE_EXPRESSION_COLUMNS]
        .reset_index(drop=True)
    )


def _require_columns(frame: pd.DataFrame, columns: Iterable[str], label: str) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"missing required {label} columns: {', '.join(missing)}")


def _normalize_gene_symbol(value: object) -> str:
    return str(value).strip().upper()


def _normalize_tissue_label(value: object) -> str:
    return str(value).strip().lower()
