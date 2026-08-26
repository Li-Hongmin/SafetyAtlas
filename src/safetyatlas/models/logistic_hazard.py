"""Interpretable logistic baseline for discrete-time label-change hazards."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from safetyatlas.features.common import UNIT_KEY_COLUMNS
from safetyatlas.schemas import EndpointOutcome


@dataclass(frozen=True)
class FeatureMatrix:
    """Feature matrix with labels and auditable unit metadata."""

    x: pd.DataFrame
    y: np.ndarray
    metadata: pd.DataFrame


def assemble_feature_matrix(
    outcomes: list[EndpointOutcome],
    feature_tables: list[pd.DataFrame],
    feature_columns: list[str],
) -> FeatureMatrix:
    """Merge feature tables onto endpoint outcomes without dropping samples."""
    base = pd.DataFrame(
        [
            {
                "active_ingredient": outcome.unit.active_ingredient,
                "safety_domain": outcome.unit.safety_domain.value,
                "label_section": outcome.unit.label_section.value,
                "index_year": outcome.unit.index_year,
                "horizon_years": outcome.unit.horizon_years,
                "label": int(outcome.label),
            }
            for outcome in outcomes
        ]
    )

    merged = base
    for table in feature_tables:
        merged = merged.merge(table, on=UNIT_KEY_COLUMNS, how="left")

    x = merged[feature_columns].fillna(0)
    y = merged["label"].to_numpy(dtype=int)
    metadata = merged[UNIT_KEY_COLUMNS].copy()
    return FeatureMatrix(x=x, y=y, metadata=metadata)


def fit_logistic_baseline(x: pd.DataFrame, y: np.ndarray) -> LogisticRegression:
    """Fit a class-weighted logistic regression baseline."""
    if len(np.unique(y)) < 2:
        raise ValueError("logistic baseline requires at least two outcome classes")
    model = LogisticRegression(
        class_weight="balanced",
        solver="liblinear",
        random_state=0,
        max_iter=5000,
    )
    model.fit(x, y)
    return model


def predict_risk_scores(model: LogisticRegression, x: pd.DataFrame) -> np.ndarray:
    """Predict future-label-change probabilities."""
    return model.predict_proba(x)[:, 1]
