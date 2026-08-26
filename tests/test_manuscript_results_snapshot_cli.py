import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_write_manuscript_results_snapshot_builds_claim_bounded_summary(
    tmp_path: Path,
) -> None:
    output_dir = tmp_path / "outputs"
    report_tables = output_dir / "report_tables"
    report_tables.mkdir(parents=True)
    output_report = tmp_path / "manuscript" / "pilot_results_snapshot.md"

    (output_dir / "artifact_summary.json").write_text(
        json.dumps(
            {
                "artifact_count": 8,
                "ready_count": 8,
                "missing_required_count": 0,
                "empty_count": 0,
                "schema_mismatch_count": 0,
                "unreadable_count": 0,
            }
        ),
        encoding="utf-8",
    )
    pd.DataFrame(
        [
            {
                "split": "train",
                "prediction_unit_count": 5000,
                "positive_count": 240,
                "positive_rate": 0.048,
                "active_ingredient_count": 120,
                "min_index_year": 2016,
                "max_index_year": 2021,
            },
            {
                "split": "validation",
                "prediction_unit_count": 1200,
                "positive_count": 80,
                "positive_rate": 0.067,
                "active_ingredient_count": 90,
                "min_index_year": 2022,
                "max_index_year": 2023,
            },
            {
                "split": "test",
                "prediction_unit_count": 1000,
                "positive_count": 90,
                "positive_rate": 0.09,
                "active_ingredient_count": 88,
                "min_index_year": 2024,
                "max_index_year": 2026,
            },
        ]
    ).to_csv(report_tables / "benchmark_split_balance.csv", index=False)
    pd.DataFrame(
        [
            {
                "evidence_layer": "regulatory_label_changes",
                "row_count": 300,
                "active_ingredient_count": 100,
                "target_gene_count": 0,
                "safety_domain_count": 3,
            },
            {
                "evidence_layer": "cell_type_exposure",
                "row_count": 500,
                "active_ingredient_count": 80,
                "target_gene_count": 70,
                "safety_domain_count": 3,
            },
        ]
    ).to_csv(report_tables / "evidence_layer_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "therapeutic_class",
                "split": "test",
                "time_dependent_auroc": 0.5,
                "average_precision": 0.1,
                "precision_at_k": 0.0,
                "number_needed_to_review": "",
                "median_lead_time_years": 1.0,
                "decision_curve_net_benefit": -0.2,
            },
            {
                "model_variant": "label_history",
                "split": "test",
                "time_dependent_auroc": 0.6,
                "average_precision": 0.2,
                "precision_at_k": 0.1,
                "number_needed_to_review": 10.0,
                "median_lead_time_years": 1.0,
                "decision_curve_net_benefit": -0.1,
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "time_dependent_auroc": 0.67,
                "average_precision": 0.31,
                "precision_at_k": 0.3,
                "number_needed_to_review": 3.3,
                "median_lead_time_years": 2.0,
                "decision_curve_net_benefit": 0.02,
            },
            {
                "model_variant": "label_history_adjusted",
                "split": "test",
                "time_dependent_auroc": 0.62,
                "average_precision": 0.26,
                "precision_at_k": 0.2,
                "number_needed_to_review": 5.0,
                "median_lead_time_years": 1.0,
                "decision_curve_net_benefit": -0.03,
            },
            {
                "model_variant": "full_evidence_adjusted",
                "split": "test",
                "time_dependent_auroc": 0.63,
                "average_precision": 0.24,
                "precision_at_k": 0.2,
                "number_needed_to_review": 5.0,
                "median_lead_time_years": 1.0,
                "decision_curve_net_benefit": -0.02,
            },
        ]
    ).to_csv(report_tables / "model_comparison.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "model_variant": "full_evidence_adjusted",
                "average_precision": 0.24,
                "time_dependent_auroc": 0.63,
                "ap_delta_vs_label_history_adjusted": -0.02,
                "auroc_delta_vs_label_history_adjusted": 0.01,
                "audit_caveat": "not proof of model superiority",
            }
        ]
    ).to_csv(report_tables / "baseline_comparison_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "confounder": "therapeutic_class",
                "available": True,
                "populated_count": 900,
                "distinct_value_count": 40,
                "readiness_status": "available",
            }
        ]
    ).to_csv(report_tables / "confounder_coverage_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "audit_check": "label_history_pre_index",
                "evidence_unit_count": 1000,
                "violating_unit_count": 0,
                "max_year_over_index": 0,
                "audit_caveat": "not proof of absence of all leakage",
            }
        ]
    ).to_csv(report_tables / "temporal_leakage_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "figure_id": "figure_1",
                "figure_title": "Data construction flow",
                "required_table_count": 2,
                "available_table_count": 2,
                "missing_table_count": 0,
                "readiness_status": "ready",
            }
        ]
    ).to_csv(report_tables / "figure_readiness_matrix.csv", index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/write_manuscript_results_snapshot.py",
            "--output-dir",
            str(output_dir),
            "--output-report",
            str(output_report),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    stdout = json.loads(result.stdout)
    assert stdout["output_report"] == str(output_report)
    assert stdout["report_bytes"] > 1000

    content = output_report.read_text(encoding="utf-8")
    assert "# SafetyAtlas Pilot Manuscript Results Snapshot" in content
    assert "Ready artifacts: 8 / 8" in content
    assert "test split: 1,000 prediction units with 90 future label changes" in content
    assert "full_evidence" in content
    assert "label_history_adjusted" in content
    assert "does not support a robust adjusted AP gain" in content
    assert "regulatory safety knowledge update" in content
    assert "not clinical guidance" in content
