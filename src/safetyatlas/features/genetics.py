"""Human genetics mechanism-support features."""

from __future__ import annotations

import pandas as pd

from safetyatlas.features.common import empty_unit_frame, units_to_frame
from safetyatlas.schemas import PredictionUnit


def build_genetics_support_features(
    units: list[PredictionUnit],
    target_edges: pd.DataFrame,
    genetics_rows: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate target genetic evidence into drug-domain features."""
    if target_edges.empty or genetics_rows.empty:
        return empty_unit_frame(
            units,
            {
                "genetics_support_score": 0.0,
                "genetics_supported_target_count": 0,
                "max_genetics_evidence_year": pd.NA,
            },
        )

    target_weights = target_edges[["active_ingredient", "target_gene", "target_weight"]].copy()
    merged = target_weights.merge(genetics_rows, on="target_gene", how="inner")
    if "last_evidence_available_year" not in merged:
        merged["last_evidence_available_year"] = pd.NA
    merged["last_evidence_available_year"] = pd.to_numeric(
        merged["last_evidence_available_year"], errors="coerce"
    )
    merged["weighted_association_score"] = (
        merged["target_weight"] * merged["association_score"]
    )
    unit_frame = units_to_frame(units)
    merged = unit_frame[["active_ingredient", "safety_domain", "index_year"]].merge(
        merged,
        on=["active_ingredient", "safety_domain"],
        how="inner",
    )
    merged = merged[
        merged["last_evidence_available_year"].isna()
        | (merged["last_evidence_available_year"] < merged["index_year"])
    ].copy()
    if merged.empty:
        return empty_unit_frame(
            units,
            {
                "genetics_support_score": 0.0,
                "genetics_supported_target_count": 0,
                "max_genetics_evidence_year": pd.NA,
            },
        )

    grouped = (
        merged.groupby(["active_ingredient", "safety_domain", "index_year"])
        .agg(
            genetics_support_score=("weighted_association_score", "sum"),
            genetics_supported_target_count=("target_gene", "nunique"),
            max_genetics_evidence_year=("last_evidence_available_year", "max"),
        )
        .reset_index()
    )

    features = unit_frame.merge(
        grouped,
        on=["active_ingredient", "safety_domain", "index_year"],
        how="left",
    )
    features[["genetics_support_score", "genetics_supported_target_count"]] = features[
        ["genetics_support_score", "genetics_supported_target_count"]
    ].fillna(0)
    return features
