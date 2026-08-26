from datetime import date

import numpy as np
import pandas as pd
import pytest

from safetyatlas.evaluation.metrics import (
    calibration_slope,
    decision_curve_net_benefit,
    evaluate_binary_ranking,
    median_lead_time_years,
    number_needed_to_review,
)
from safetyatlas.models.logistic_hazard import (
    assemble_feature_matrix,
    fit_logistic_baseline,
    predict_risk_scores,
)
from safetyatlas.schemas import (
    EndpointOutcome,
    LabelChangeRecord,
    LabelSection,
    PredictionUnit,
    SafetyDomain,
)


def _outcomes() -> list[EndpointOutcome]:
    positive_unit = PredictionUnit(
        active_ingredient="drug_a",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        index_year=2023,
        horizon_years=2,
    )
    negative_unit = PredictionUnit(
        active_ingredient="drug_b",
        safety_domain=SafetyDomain.RENAL,
        label_section=LabelSection.ADVERSE_REACTIONS,
        index_year=2023,
        horizon_years=2,
    )
    change = LabelChangeRecord(
        active_ingredient="drug_a",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        change_date=date(2024, 5, 20),
        source="fda_srlc",
        source_snapshot_date=date(2026, 6, 12),
    )
    return [
        EndpointOutcome(unit=positive_unit, label=True, observed_label_change=change),
        EndpointOutcome(unit=negative_unit, label=False),
    ]


def test_assemble_feature_matrix_preserves_units_and_labels() -> None:
    feature_table = pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "target_count": 2,
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2023,
                "horizon_years": 2,
                "target_count": 0,
            },
        ]
    )

    matrix = assemble_feature_matrix(_outcomes(), [feature_table], ["target_count"])

    assert list(matrix.y) == [1, 0]
    assert list(matrix.x["target_count"]) == [2, 0]
    assert list(matrix.metadata["active_ingredient"]) == ["drug_a", "drug_b"]


def test_fit_logistic_baseline_predicts_probabilities() -> None:
    x = pd.DataFrame({"signal": [0.0, 0.1, 0.2, 1.0, 1.1, 1.2]})
    y = np.array([0, 0, 0, 1, 1, 1])

    model = fit_logistic_baseline(x, y)
    scores = predict_risk_scores(model, x)

    assert len(scores) == 6
    assert scores[-1] > scores[0]
    assert np.all((scores >= 0.0) & (scores <= 1.0))
    assert model.max_iter >= 5000


def test_evaluate_binary_ranking_reports_regulatory_review_metrics() -> None:
    y_true = np.array([1, 0, 1, 0])
    y_score = np.array([0.9, 0.8, 0.7, 0.1])

    metrics = evaluate_binary_ranking(y_true, y_score, top_k=2)

    assert metrics["auroc"] == pytest.approx(0.75)
    assert metrics["time_dependent_auroc"] == pytest.approx(0.75)
    assert metrics["average_precision"] == pytest.approx(5 / 6)
    assert metrics["precision_at_k"] == pytest.approx(0.5)
    assert metrics["number_needed_to_review"] == pytest.approx(2.0)
    assert metrics["calibration_slope"] > 0
    assert metrics["decision_curve_threshold"] == pytest.approx(0.5)
    assert metrics["decision_curve_net_benefit"] == pytest.approx(0.25)


def test_decision_curve_net_benefit_uses_threshold_weighted_false_positives() -> None:
    y_true = np.array([1, 0, 1, 0])
    y_score = np.array([0.9, 0.8, 0.4, 0.1])

    net_benefit = decision_curve_net_benefit(y_true, y_score, threshold=0.5)

    assert net_benefit == pytest.approx(0.0)


def test_number_needed_to_review_is_infinite_without_true_positives() -> None:
    assert number_needed_to_review(np.array([0, 0, 1]), np.array([0.9, 0.8, 0.1]), k=2) == float(
        "inf"
    )


def test_calibration_slope_is_nan_when_only_one_class_is_present() -> None:
    assert np.isnan(calibration_slope(np.array([0, 0, 0]), np.array([0.1, 0.2, 0.3])))


def test_median_lead_time_years_uses_positive_observed_label_changes() -> None:
    lead_time = median_lead_time_years(
        y_true=np.array([1, 0, 1]),
        observed_change_dates=pd.Series(["2024-05-20", "", "2025-01-10"]),
        index_years=pd.Series([2023, 2023, 2023]),
    )

    assert lead_time == pytest.approx(1.5)
