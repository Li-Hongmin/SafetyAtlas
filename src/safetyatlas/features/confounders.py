"""Optional confounder features for benchmark baselines and audits."""

from __future__ import annotations

import pandas as pd

from safetyatlas.features.common import units_to_frame
from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name
from safetyatlas.schemas import PredictionUnit


CATEGORICAL_CONFOUNDER_COLUMNS = [
    "therapeutic_class",
    "indication",
    "active_ingredient_family",
]
NUMERIC_CONFOUNDER_COLUMNS = [
    "drug_age_years",
    "label_length_chars",
]


def build_confounder_features(
    units: list[PredictionUnit],
    confounders: pd.DataFrame,
) -> pd.DataFrame:
    """Attach optional confounder fields to each prediction unit."""
    unit_frame = units_to_frame(units)
    lookup = _prepare_confounders(confounders)
    features = unit_frame.merge(lookup, on="active_ingredient", how="left")

    for column in CATEGORICAL_CONFOUNDER_COLUMNS:
        features[column] = _clean_text_series(features[column])
        features[f"{column}_code"] = _categorical_codes(features[column])
    for column in NUMERIC_CONFOUNDER_COLUMNS:
        features[column] = pd.to_numeric(features[column], errors="coerce").fillna(0)
    return features


def _prepare_confounders(confounders: pd.DataFrame) -> pd.DataFrame:
    if "active_ingredient" not in confounders:
        raise ValueError("confounders.csv missing required column: active_ingredient")

    frame = confounders.copy()
    frame["active_ingredient"] = frame["active_ingredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    for column in CATEGORICAL_CONFOUNDER_COLUMNS:
        if column not in frame:
            frame[column] = ""
        frame[column] = _clean_text_series(frame[column])
    for column in NUMERIC_CONFOUNDER_COLUMNS:
        if column not in frame:
            frame[column] = 0
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0)

    return frame[
        [
            "active_ingredient",
            *CATEGORICAL_CONFOUNDER_COLUMNS,
            *NUMERIC_CONFOUNDER_COLUMNS,
        ]
    ].drop_duplicates("active_ingredient")


def _clean_text_series(series: pd.Series) -> pd.Series:
    return series.fillna("").astype(str).str.strip()


def _categorical_codes(series: pd.Series) -> pd.Series:
    categories = sorted(value for value in series.unique() if value)
    mapping = {value: index + 1 for index, value in enumerate(categories)}
    return series.map(lambda value: mapping.get(value, 0)).astype(int)
