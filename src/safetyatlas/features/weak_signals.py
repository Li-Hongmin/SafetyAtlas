"""Weak pharmacovigilance signal features."""

from __future__ import annotations

import pandas as pd

from safetyatlas.features.common import UNIT_KEY_COLUMNS, empty_unit_frame, units_to_frame
from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name
from safetyatlas.schemas import PredictionUnit


WEAK_SIGNAL_FEATURE_DEFAULTS = {
    "weak_signal_score": 0.0,
    "weak_signal_event_count": 0,
    "weak_signal_report_count": 0,
    "max_weak_signal_year": pd.NA,
}


def build_weak_signal_features(
    units: list[PredictionUnit],
    weak_signal_rows: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate pre-index weak spontaneous-report signals by drug and safety domain."""
    if weak_signal_rows.empty:
        return empty_unit_frame(units, WEAK_SIGNAL_FEATURE_DEFAULTS)

    signals = weak_signal_rows.copy()
    signals["active_ingredient"] = signals["active_ingredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    signals["safety_domain"] = signals["safety_domain"].map(lambda value: str(value).lower())
    signals["signal_year"] = pd.to_numeric(signals["signal_year"], errors="coerce")
    signals["signal_score"] = pd.to_numeric(signals["signal_score"], errors="coerce").fillna(0.0)
    signals["report_count"] = pd.to_numeric(signals["report_count"], errors="coerce").fillna(0)

    unit_frame = units_to_frame(units)
    merged = unit_frame.merge(
        signals,
        on=["active_ingredient", "safety_domain"],
        how="left",
    )
    merged = merged[merged["signal_year"].notna() & (merged["signal_year"] < merged["index_year"])]
    if merged.empty:
        return empty_unit_frame(units, WEAK_SIGNAL_FEATURE_DEFAULTS)

    grouped = (
        merged.groupby(UNIT_KEY_COLUMNS, sort=False)
        .agg(
            weak_signal_score=("signal_score", "max"),
            weak_signal_event_count=("event_term", "nunique"),
            weak_signal_report_count=("report_count", "sum"),
            max_weak_signal_year=("signal_year", "max"),
        )
        .reset_index()
    )
    features = unit_frame.merge(grouped, on=UNIT_KEY_COLUMNS, how="left")
    for column, default in WEAK_SIGNAL_FEATURE_DEFAULTS.items():
        features[column] = features[column].fillna(default)
    return features
