"""Shared helpers for feature table construction."""

from __future__ import annotations

import pandas as pd

from safetyatlas.schemas import PredictionUnit


UNIT_KEY_COLUMNS = [
    "active_ingredient",
    "safety_domain",
    "label_section",
    "index_year",
    "horizon_years",
]


def units_to_frame(units: list[PredictionUnit]) -> pd.DataFrame:
    """Convert prediction units to a stable key table."""
    return pd.DataFrame(
        [
            {
                "active_ingredient": unit.active_ingredient,
                "safety_domain": unit.safety_domain.value,
                "label_section": unit.label_section.value,
                "index_year": unit.index_year,
                "horizon_years": unit.horizon_years,
            }
            for unit in units
        ],
        columns=UNIT_KEY_COLUMNS,
    )


def empty_unit_frame(units: list[PredictionUnit], feature_defaults: dict[str, float]) -> pd.DataFrame:
    """Return unit keys with default feature columns."""
    frame = units_to_frame(units)
    for column, value in feature_defaults.items():
        frame[column] = value
    return frame

