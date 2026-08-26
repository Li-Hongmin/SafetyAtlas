import pandas as pd

from safetyatlas.analysis.report_tables import (
    build_baseline_comparison_audit,
    build_confounder_coverage_audit,
)


def test_confounder_coverage_audit_treats_zero_numeric_proxy_as_unpopulated() -> None:
    features = pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2025,
                "horizon_years": 1,
                "drug_age_years": 7,
                "label_length_chars": 12000,
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2025,
                "horizon_years": 1,
                "drug_age_years": 0,
                "label_length_chars": 0,
            },
        ]
    )

    audit = build_confounder_coverage_audit(features).set_index("confounder")

    assert audit.loc["drug_age", "populated_count"] == 1
    assert audit.loc["drug_age", "readiness_status"] == "available_partial"
    assert audit.loc["label_length", "populated_count"] == 1
    assert audit.loc["label_length", "readiness_status"] == "available_partial"


def test_baseline_comparison_audit_reports_delta_vs_adjusted_label_history() -> None:
    metrics = pd.DataFrame(
        [
            {
                "model_variant": "therapeutic_class",
                "split": "test",
                "sample_count": 100,
                "positive_count": 10,
                "average_precision": 0.10,
                "time_dependent_auroc": 0.50,
            },
            {
                "model_variant": "label_history",
                "split": "test",
                "sample_count": 100,
                "positive_count": 10,
                "average_precision": 0.20,
                "time_dependent_auroc": 0.60,
            },
            {
                "model_variant": "label_history_adjusted",
                "split": "test",
                "sample_count": 100,
                "positive_count": 10,
                "average_precision": 0.25,
                "time_dependent_auroc": 0.62,
            },
            {
                "model_variant": "full_evidence_adjusted",
                "split": "test",
                "sample_count": 100,
                "positive_count": 10,
                "average_precision": 0.31,
                "time_dependent_auroc": 0.67,
            },
        ]
    )

    audit = build_baseline_comparison_audit(metrics)
    by_variant = audit.set_index("model_variant")

    assert "ap_delta_vs_label_history_adjusted" in audit.columns
    assert by_variant.loc["full_evidence_adjusted", "ap_delta_vs_label_history_adjusted"] == 0.06
    assert by_variant.loc["full_evidence_adjusted", "auroc_delta_vs_label_history_adjusted"] == 0.05
