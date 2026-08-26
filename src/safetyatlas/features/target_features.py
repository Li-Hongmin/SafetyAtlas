"""Drug-target baseline features."""

from __future__ import annotations

import pandas as pd

from safetyatlas.features.common import empty_unit_frame, units_to_frame
from safetyatlas.schemas import PredictionUnit


def build_target_features(units: list[PredictionUnit], target_edges: pd.DataFrame) -> pd.DataFrame:
    """Build target-count features while preserving every prediction unit."""
    if target_edges.empty:
        return empty_unit_frame(
            units,
            {
                "target_count": 0,
                "target_evidence_count": 0,
            },
        )

    grouped = (
        target_edges.groupby("active_ingredient")
        .agg(
            target_count=("target_gene", "nunique"),
            target_evidence_count=("target_gene", "size"),
        )
        .reset_index()
    )
    features = units_to_frame(units).merge(grouped, on="active_ingredient", how="left")
    features[["target_count", "target_evidence_count"]] = features[
        ["target_count", "target_evidence_count"]
    ].fillna(0)
    return features

