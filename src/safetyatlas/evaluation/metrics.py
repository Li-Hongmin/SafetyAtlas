"""Ranking metrics for regulatory review prioritization."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.linear_model import LogisticRegression


def precision_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    """Compute precision among the top-k ranked samples."""
    if k <= 0:
        raise ValueError("k must be positive")
    cutoff = min(k, len(y_true))
    if cutoff == 0:
        return math.nan
    top_indices = np.argsort(y_score)[::-1][:cutoff]
    return float(np.mean(y_true[top_indices]))


def number_needed_to_review(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    """Return reviewed samples per true positive among the top-k ranked samples."""
    if k <= 0:
        raise ValueError("k must be positive")
    cutoff = min(k, len(y_true))
    top_indices = np.argsort(y_score)[::-1][:cutoff]
    true_positives = int(np.sum(y_true[top_indices]))
    if true_positives == 0:
        return float("inf")
    return cutoff / true_positives


def decision_curve_net_benefit(
    y_true: np.ndarray,
    y_score: np.ndarray,
    threshold: float = 0.5,
) -> float:
    """Compute decision-curve net benefit at a fixed risk threshold."""
    if not 0 < threshold < 1:
        raise ValueError("threshold must be between 0 and 1")
    if len(y_true) == 0:
        return math.nan

    predicted_positive = y_score >= threshold
    true_positives = np.sum((y_true == 1) & predicted_positive)
    false_positives = np.sum((y_true == 0) & predicted_positive)
    threshold_weight = threshold / (1 - threshold)
    return float((true_positives / len(y_true)) - (false_positives / len(y_true)) * threshold_weight)


def calibration_slope(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Estimate calibration slope by regressing outcomes on predicted log-odds."""
    unique_labels = np.unique(y_true)
    if len(unique_labels) < 2 or len(y_true) < 2:
        return math.nan

    clipped = np.clip(y_score, 1e-6, 1 - 1e-6)
    logit_score = np.log(clipped / (1 - clipped)).reshape(-1, 1)
    model = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000)
    model.fit(logit_score, y_true)
    return float(model.coef_[0][0])


def median_lead_time_years(
    y_true: np.ndarray,
    observed_change_dates: pd.Series,
    index_years: pd.Series,
) -> float:
    """Median year-level lead time for positive rows with observed label-change dates."""
    frame = pd.DataFrame(
        {
            "label": y_true,
            "observed_change_date": pd.to_datetime(observed_change_dates, errors="coerce"),
            "index_year": pd.to_numeric(index_years, errors="coerce"),
        }
    )
    positive = frame[(frame["label"] == 1) & frame["observed_change_date"].notna()]
    if positive.empty:
        return math.nan
    lead_times = positive["observed_change_date"].dt.year - positive["index_year"]
    return float(lead_times.median())


def evaluate_binary_ranking(
    y_true: np.ndarray,
    y_score: np.ndarray,
    top_k: int,
    decision_curve_threshold: float = 0.5,
) -> dict[str, float]:
    """Compute pilot ranking metrics for binary future-label-change prediction."""
    unique_labels = np.unique(y_true)
    auroc = float(roc_auc_score(y_true, y_score)) if len(unique_labels) == 2 else math.nan
    average_precision = (
        float(average_precision_score(y_true, y_score)) if len(y_true) > 0 else math.nan
    )

    return {
        "auroc": auroc,
        "time_dependent_auroc": auroc,
        "average_precision": average_precision,
        "precision_at_k": precision_at_k(y_true, y_score, top_k),
        "number_needed_to_review": number_needed_to_review(y_true, y_score, top_k),
        "calibration_slope": calibration_slope(y_true, y_score),
        "decision_curve_threshold": decision_curve_threshold,
        "decision_curve_net_benefit": decision_curve_net_benefit(
            y_true,
            y_score,
            threshold=decision_curve_threshold,
        ),
    }
