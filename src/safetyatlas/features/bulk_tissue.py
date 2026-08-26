"""Bulk-tissue target exposure features."""

from __future__ import annotations

import pandas as pd

from safetyatlas.features.common import empty_unit_frame, units_to_frame
from safetyatlas.schemas import PredictionUnit


def build_bulk_tissue_exposure_features(
    units: list[PredictionUnit],
    exposure_rows: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate target-weighted bulk-tissue exposure by drug and safety domain."""
    if exposure_rows.empty:
        return empty_unit_frame(
            units,
            {
                "bulk_tissue_exposure_score": 0.0,
                "implicated_tissue_count": 0,
            },
        )

    scored = exposure_rows.copy()
    scored["bulk_tissue_exposure_score"] = (
        scored["target_weight"] * scored["expression_value"] * scored["specificity_value"]
    )
    grouped = (
        scored.groupby(["active_ingredient", "safety_domain"])
        .agg(
            bulk_tissue_exposure_score=("bulk_tissue_exposure_score", "sum"),
            implicated_tissue_count=("tissue", "nunique"),
        )
        .reset_index()
    )

    features = units_to_frame(units).merge(
        grouped,
        on=["active_ingredient", "safety_domain"],
        how="left",
    )
    features[["bulk_tissue_exposure_score", "implicated_tissue_count"]] = features[
        ["bulk_tissue_exposure_score", "implicated_tissue_count"]
    ].fillna(0)
    return features
