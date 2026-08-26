"""Cell-type-resolved target exposure features."""

from __future__ import annotations

import pandas as pd

from safetyatlas.features.common import empty_unit_frame, units_to_frame
from safetyatlas.schemas import PredictionUnit


def build_cell_type_exposure_features(
    units: list[PredictionUnit], exposure_rows: pd.DataFrame
) -> pd.DataFrame:
    """Aggregate target-weighted cell-type exposure by drug and safety domain."""
    if exposure_rows.empty:
        return empty_unit_frame(
            units,
            {
                "cell_type_exposure_score": 0.0,
                "implicated_cell_type_count": 0,
                "cell_type_exposed_target_count": 0,
                "cell_type_exposure_mean_per_target": 0.0,
                "cell_type_exposure_mean_per_cell_type": 0.0,
                "cell_type_exposure_max_score": 0.0,
            },
        )

    scored = exposure_rows.copy()
    scored["cell_type_exposure_score"] = (
        scored["target_weight"] * scored["expression_value"] * scored["specificity_value"]
    )
    grouped = (
        scored.groupby(["active_ingredient", "safety_domain"])
        .agg(
            cell_type_exposure_score=("cell_type_exposure_score", "sum"),
            cell_type_exposure_max_score=("cell_type_exposure_score", "max"),
            implicated_cell_type_count=("cell_type", "nunique"),
            cell_type_exposed_target_count=("target_gene", "nunique"),
        )
        .reset_index()
    )
    grouped["cell_type_exposure_mean_per_target"] = _safe_ratio(
        grouped["cell_type_exposure_score"],
        grouped["cell_type_exposed_target_count"],
    )
    grouped["cell_type_exposure_mean_per_cell_type"] = _safe_ratio(
        grouped["cell_type_exposure_score"],
        grouped["implicated_cell_type_count"],
    )

    features = units_to_frame(units).merge(
        grouped,
        on=["active_ingredient", "safety_domain"],
        how="left",
    )
    feature_columns = [
        "cell_type_exposure_score",
        "implicated_cell_type_count",
        "cell_type_exposed_target_count",
        "cell_type_exposure_mean_per_target",
        "cell_type_exposure_mean_per_cell_type",
        "cell_type_exposure_max_score",
    ]
    features[feature_columns] = features[feature_columns].fillna(0)
    return features


def _safe_ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return (numerator / denominator).where(denominator > 0, 0.0)
