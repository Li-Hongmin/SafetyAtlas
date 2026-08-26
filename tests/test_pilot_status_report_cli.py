import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_write_pilot_status_report_summarizes_artifacts_and_report_tables(
    tmp_path: Path,
) -> None:
    output_dir = tmp_path / "outputs"
    report_tables = output_dir / "report_tables"
    srlc_window_summary = tmp_path / "interim" / "srlc_window" / "srlc_window_summary.json"
    output_dir.mkdir()
    report_tables.mkdir()
    srlc_window_summary.parent.mkdir(parents=True)
    (output_dir / "artifact_summary.json").write_text(
        """
{
  "artifact_count": 15,
  "ready_count": 12,
  "missing_required_count": 1,
  "empty_count": 0,
  "schema_mismatch_count": 2,
  "unreadable_count": 0
}
""".strip(),
        encoding="utf-8",
    )
    pd.DataFrame(
        [
            {
                "artifact_id": "metrics",
                "relative_path": "metrics.csv",
                "required": True,
                "exists": True,
                "status": "ready",
                "row_count": 2,
                "file_count": "",
                "claim_boundary": "not proof",
            },
            {
                "artifact_id": "watchlist",
                "relative_path": "watchlist.csv",
                "required": True,
                "exists": False,
                "status": "missing",
                "row_count": "",
                "file_count": "",
                "expected_columns": "active_ingredient;safety_domain",
                "missing_columns": "",
                "claim_boundary": "not proof",
            },
            {
                "artifact_id": "srlc_window_manifest",
                "relative_path": "srlc_window/srlc_search_manifest.csv",
                "required": True,
                "exists": True,
                "status": "ready",
                "row_count": 2,
                "file_count": "",
                "expected_columns": "drug_name;active_ingredient;supplement_date",
                "missing_columns": "",
                "claim_boundary": "not proof",
            },
            {
                "artifact_id": "srlc_window_label_changes",
                "relative_path": "srlc_window/srlc_label_changes.csv",
                "required": True,
                "exists": True,
                "status": "schema_mismatch",
                "row_count": 2,
                "file_count": "",
                "expected_columns": "active_ingredient;safety_domain;change_date",
                "missing_columns": "",
                "missing_value_columns": "source_snapshot_date",
                "claim_boundary": "not proof",
            },
            {
                "artifact_id": "srlc_window_summary",
                "relative_path": "srlc_window/srlc_window_summary.json",
                "required": True,
                "exists": True,
                "status": "ready",
                "row_count": 1,
                "file_count": "",
                "expected_columns": "",
                "missing_columns": "",
                "claim_boundary": "not proof",
            },
            {
                "artifact_id": "metrics",
                "relative_path": "metrics.csv",
                "required": True,
                "exists": True,
                "status": "schema_mismatch",
                "row_count": 1,
                "file_count": "",
                "expected_columns": "model_variant;split;average_precision",
                "missing_columns": "model_variant;average_precision",
                "missing_value_columns": "",
                "claim_boundary": "not proof",
            },
        ]
    ).to_csv(output_dir / "artifact_manifest.csv", index=False)
    pd.DataFrame(
        [
            {
                "artifact_group": "report_tables",
                "artifact_count": 2,
                "ready_count": 2,
                "missing_count": 0,
                "empty_count": 0,
                "schema_mismatch_count": 0,
                "unreadable_count": 0,
                "not_ready_required_count": 0,
                "claim_boundary": "artifact readiness status only; not proof",
            }
        ]
    ).to_csv(output_dir / "artifact_group_summary.csv", index=False)
    pd.DataFrame(
        [
            {
                "source_name": "fda_srlc",
                "source_url": "https://www.fda.gov/",
                "local_path": "",
                "snapshot_date": "2026-06-12",
                "license_note": "public FDA page",
                "allowed_use": "public_research",
                "time_invariant_biology": False,
                "provenance_caveat": "not a license grant",
            }
        ]
    ).to_csv(output_dir / "source_snapshots.csv", index=False)
    pd.DataFrame(
        [
            {
                "card_path": "evidence_cards/full_evidence__drug_a__cardiac.json",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "risk_score": 0.9,
                "supporting_target_count": 1,
                "implicated_cell_type_count": 1,
                "genetics_support_count": 1,
                "weak_signal_count": 1,
                "uncertainty_count": 1,
                "source_timestamp_count": 1,
                "evidence_layer_count": 4,
                "card_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(output_dir / "evidence_card_manifest.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "target",
                "split": "test",
                "auroc": 0.6,
                "time_dependent_auroc": 0.6,
                "average_precision": 0.4,
                "precision_at_k": 0.2,
                "decision_curve_net_benefit": 0.1,
                "median_lead_time_years": 1.5,
                "report_table_caveat": "not clinical guidance",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "auroc": 0.75,
                "time_dependent_auroc": 0.75,
                "average_precision": 0.55,
                "precision_at_k": 0.4,
                "decision_curve_net_benefit": 0.2,
                "median_lead_time_years": 2.0,
                "report_table_caveat": "not clinical guidance",
            },
        ]
    ).to_csv(report_tables / "model_comparison.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "label_history",
                "expected_role": "label-history-only baseline",
                "present": True,
                "metric_row_count": 1,
                "split_count": 1,
                "audit_status": "present",
                "audit_caveat": "not proof of benchmark completeness",
            },
            {
                "model_variant": "bulk_tissue",
                "expected_role": "bulk tissue expression baseline",
                "present": False,
                "metric_row_count": 0,
                "split_count": 0,
                "audit_status": "missing_model_variant",
                "audit_caveat": "not proof of benchmark completeness",
            },
        ]
    ).to_csv(report_tables / "model_variant_coverage_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "evidence_group": "weak_signal_with_genetics",
                "prediction_unit_count": 5,
                "future_label_change_count": 2,
                "future_label_change_rate": 0.4,
                "report_table_caveat": "not causality",
            }
        ]
    ).to_csv(report_tables / "signal_genetics_conversion.csv", index=False)
    pd.DataFrame(
        [
            {
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "watchlist_entry_count": 3,
                "max_risk_score": 0.9,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "watchlist_by_domain.csv", index=False)
    pd.DataFrame(
        [
            {
                "change_year": 2024,
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "label_change_count": 2,
                "active_ingredient_count": 2,
                "report_table_caveat": "not causality",
            }
        ]
    ).to_csv(report_tables / "label_change_timeline.csv", index=False)
    pd.DataFrame(
        [
            {
                "evidence_layer": "regulatory_label_changes",
                "row_count": 2,
                "active_ingredient_count": 2,
                "target_gene_count": 0,
                "safety_domain_count": 1,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "evidence_layer_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "node_id": "drug:drug_a",
                "node_type": "drug",
                "node_label": "drug_a",
                "evidence_layer_count": 2,
                "report_table_caveat": "not clinical guidance",
            },
            {
                "node_id": "genetic_phenotype:Cardiac arrhythmia",
                "node_type": "genetic_phenotype",
                "node_label": "Cardiac arrhythmia",
                "evidence_layer_count": 1,
                "report_table_caveat": "not clinical guidance",
            },
            {
                "node_id": "time_bin:2024",
                "node_type": "time_bin",
                "node_label": "2024",
                "evidence_layer_count": 1,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "evidence_graph_nodes.csv", index=False)
    pd.DataFrame(
        [
            {
                "source_node_id": "drug:drug_a",
                "source_node_type": "drug",
                "target_node_id": "target:GENE1",
                "target_node_type": "target",
                "edge_type": "targets",
                "evidence_layer": "drug_target_edges",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "source_name": "demo_target_source",
                "source_snapshot_date": "2026-06-12",
                "report_table_caveat": "not clinical guidance",
            },
            {
                "source_node_id": "target:GENE1",
                "source_node_type": "target",
                "target_node_id": "genetic_phenotype:Cardiac arrhythmia",
                "target_node_type": "genetic_phenotype",
                "edge_type": "genetically_associated_with",
                "evidence_layer": "human_genetics",
                "active_ingredient": "",
                "safety_domain": "cardiac",
                "label_section": "",
                "source_name": "demo_gwas_catalog",
                "source_snapshot_date": "2026-06-12",
                "report_table_caveat": "not clinical guidance",
            },
            {
                "source_node_id": "label_section:warnings_and_precautions",
                "source_node_type": "label_section",
                "target_node_id": "time_bin:2024",
                "target_node_type": "time_bin",
                "edge_type": "observed_in_time_bin",
                "evidence_layer": "regulatory_label_changes",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "source_name": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "evidence_graph_edges.csv", index=False)
    pd.DataFrame(
        [
            {
                "graph_element": "node_type",
                "element_type": "time_bin",
                "element_count": 1,
                "report_table_caveat": "not clinical guidance",
            },
            {
                "graph_element": "edge_type",
                "element_type": "observed_in_time_bin",
                "element_count": 1,
                "report_table_caveat": "not clinical guidance",
            },
        ]
    ).to_csv(report_tables / "evidence_graph_type_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "safety_domain": "cardiac",
                "edge_count": 3,
                "active_ingredient_count": 1,
                "target_count": 1,
                "cell_type_count": 0,
                "genetic_phenotype_count": 1,
                "weak_signal_count": 0,
                "label_section_count": 1,
                "time_bin_count": 1,
                "evidence_layer_count": 3,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "evidence_graph_domain_coverage.csv", index=False)
    pd.DataFrame(
        [
            {
                "table_name": "model_comparison.csv",
                "relative_path": "report_tables/model_comparison.csv",
                "figure_hint": "figures_4_5",
                "table_role": "model benchmark comparison",
                "row_count": 2,
                "column_count": 9,
                "report_table_caveat": "not clinical guidance",
            },
            {
                "table_name": "evidence_graph_domain_coverage.csv",
                "relative_path": "report_tables/evidence_graph_domain_coverage.csv",
                "figure_hint": "figure_1",
                "table_role": "domain-level graph coverage QA",
                "row_count": 1,
                "column_count": 11,
                "report_table_caveat": "not clinical guidance",
            },
        ]
    ).to_csv(report_tables / "report_table_manifest.csv", index=False)
    pd.DataFrame(
        [
            {
                "figure_id": "figure_5",
                "figure_title": "Temporal validation and mechanism-supported signal conversion",
                "required_tables": "model_comparison.csv;calibration_curve.csv",
                "required_table_count": 2,
                "available_table_count": 2,
                "missing_table_count": 0,
                "readiness_status": "ready",
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "figure_readiness_matrix.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "label_history_average_precision": 0.4,
                "full_evidence_average_precision": 0.6,
                "average_precision_delta": 0.2,
                "label_history_time_dependent_auroc": 0.5,
                "full_evidence_time_dependent_auroc": 0.7,
                "time_dependent_auroc_delta": 0.2,
                "audit_caveat": "not proof of leakage",
            }
        ]
    ).to_csv(report_tables / "label_history_autocorrelation_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "label_history_average_precision": 0.4,
                "mechanism_evidence_average_precision": 0.5,
                "full_evidence_average_precision": 0.6,
                "mechanism_vs_label_history_ap_delta": 0.1,
                "full_vs_mechanism_ap_delta": 0.1,
                "mechanism_vs_label_history_auroc_delta": 0.1,
                "audit_caveat": "not proof of mechanism causality",
            }
        ]
    ).to_csv(report_tables / "mechanism_evidence_gain_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "model_variant": "full_evidence",
                "sample_count": 4,
                "positive_count": 1,
                "average_precision": 0.6,
                "time_dependent_auroc": 0.7,
                "ap_delta_vs_therapeutic_class": 0.25,
                "ap_delta_vs_label_history": 0.2,
                "auroc_delta_vs_therapeutic_class": 0.2,
                "auroc_delta_vs_label_history": 0.1,
                "audit_caveat": "not proof of model superiority",
            }
        ]
    ).to_csv(report_tables / "baseline_comparison_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "audit_check": "label_history_pre_index",
                "evidence_year_column": "max_prior_label_change_year",
                "audited_unit_count": 2,
                "evidence_unit_count": 2,
                "violating_unit_count": 0,
                "max_year_over_index": 0,
                "audit_caveat": "not proof of absence of all leakage",
            }
        ]
    ).to_csv(report_tables / "temporal_leakage_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "prediction_unit_count": 4,
                "positive_count": 1,
                "positive_rate": 0.25,
                "active_ingredient_count": 2,
                "safety_domain_count": 2,
                "label_section_count": 2,
                "min_index_year": 2023,
                "max_index_year": 2024,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "benchmark_split_balance.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "safety_domain": "cardiac",
                "review_budget_k": 10,
                "domain_unit_count": 4,
                "domain_positive_count": 1,
                "reviewed_count": 4,
                "true_positive_at_k": 1,
                "precision_at_k": 0.25,
                "recall_at_k": 1.0,
                "number_needed_to_review": 4.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "domain_review_budget.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "label_section": "warnings_and_precautions",
                "review_budget_k": 10,
                "section_unit_count": 4,
                "section_positive_count": 1,
                "reviewed_count": 4,
                "true_positive_at_k": 1,
                "precision_at_k": 0.25,
                "recall_at_k": 1.0,
                "number_needed_to_review": 4.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "section_review_budget.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "risk_bin": "[0.8,1.0]",
                "risk_bin_lower": 0.8,
                "risk_bin_upper": 1.0,
                "sample_count": 2,
                "positive_count": 1,
                "mean_predicted_risk": 0.85,
                "observed_event_rate": 0.5,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "calibration_curve.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "decision_threshold": 0.5,
                "sample_count": 4,
                "positive_count": 1,
                "selected_count": 2,
                "true_positive_count": 1,
                "false_positive_count": 1,
                "net_benefit": 0.0,
                "treat_all_net_benefit": -0.5,
                "treat_none_net_benefit": 0.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "decision_curve.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": 4,
                "positive_count": 1,
                "observed_positive_count": 1,
                "median_lead_time_years": 1.0,
                "min_lead_time_years": 1.0,
                "max_lead_time_years": 1.0,
                "review_budget_k": 10,
                "reviewed_count": 4,
                "captured_observed_positive_at_k": 1,
                "median_captured_lead_time_years": 1.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "lead_time_summary.csv", index=False)
    pd.DataFrame(
        [
            {
                "confounder": "therapeutic_class",
                "expected_column": "therapeutic_class",
                "available": False,
                "prediction_unit_count": 4,
                "populated_count": 0,
                "distinct_value_count": 0,
                "readiness_status": "missing",
                "audit_caveat": "not proof of adequate bias control",
            }
        ]
    ).to_csv(report_tables / "confounder_coverage_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "confounder": "therapeutic_class",
                "confounder_value": "C01",
                "model_variant": "full_evidence",
                "split": "test",
                "prediction_unit_count": 1,
                "positive_count": 1,
                "positive_rate": 1.0,
                "mean_risk_score": 0.9,
                "average_precision": 1.0,
                "audit_status": "within_confounder_summary",
                "audit_caveat": "not proof of proxy bias control",
            }
        ]
    ).to_csv(report_tables / "confounder_stratified_performance.csv", index=False)
    pd.DataFrame(
        [
            {
                "case_type": "true_positive",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "case_study_count": 1,
                "report_table_caveat": "not causal proof",
            }
        ]
    ).to_csv(report_tables / "case_study_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 0.9,
                "target_gene_count": 1,
                "cell_type_count": 1,
                "genetics_supported_target_count": 1,
                "weak_signal_event_count": 1,
                "source_timestamp_count": 2,
                "source_timestamps": (
                    "genetics:demo_gwas_catalog (snapshot=2026-06-12);"
                    "weak_signal:demo_faers (snapshot=2026-06-12)"
                ),
                "evidence_layer_count": 4,
                "evidence_support_status": "complete_mechanistic_support",
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "watchlist_evidence_support.csv", index=False)
    pd.DataFrame(
        [
            {
                "review_rank": 1,
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 0.9,
                "review_priority": "high_priority_review",
                "evidence_layer_count": 4,
                "evidence_support_status": "complete_mechanistic_support",
                "source_timestamp_count": 2,
                "source_timestamps": (
                    "genetics:demo_gwas_catalog (snapshot=2026-06-12);"
                    "weak_signal:demo_faers (snapshot=2026-06-12)"
                ),
                "mechanism_summary": "targets=GENE1; cell_types=cardiomyocyte",
                "recommended_review_action": "manual_pharmacovigilance_review",
                "research_question": "Does drug_a warrant pharmacovigilance review?",
                "review_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "watchlist_review_package.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "target_gene_count": 1,
                "exposure_score": 2.5,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables / "cell_type_exposure_heatmap.csv", index=False)
    srlc_window_summary.write_text(
        """
{
  "source_mode": "saved_html",
  "manifest_rows": 2,
  "local_detail_rows": 2,
  "detail_rows": 2,
  "label_change_records": 2,
  "claim_boundary": "not causality"
}
""".strip(),
        encoding="utf-8",
    )
    report_path = output_dir / "pilot_status_report.md"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/write_pilot_status_report.py",
            "--output-dir",
            str(output_dir),
            "--output-report",
            str(report_path),
            "--srlc-window-summary",
            str(srlc_window_summary),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    report = report_path.read_text(encoding="utf-8")
    assert "# SafetyAtlas Pilot Status Report" in report
    assert "Ready artifacts: 12 / 15" in report
    assert "Missing required artifacts: 1" in report
    assert "Schema mismatch artifacts: 2" in report
    assert "model_variant;average_precision" in report
    assert "missing_value_columns" in report
    assert "source_snapshot_date" in report
    assert "## Artifact Group Summary" in report
    assert "report_tables" in report
    assert "not_ready_required_count" in report
    assert "## SrLC Ingestion Readiness" in report
    assert "srlc_window_manifest" in report
    assert "srlc_window_label_changes" in report
    assert "srlc_window_summary" in report
    srlc_readiness_section = report.split("## SrLC Ingestion Readiness", 1)[1].split(
        "## SrLC Window Summary",
        1,
    )[0]
    assert "missing_value_columns" in srlc_readiness_section
    assert "source_snapshot_date" in srlc_readiness_section
    assert "## SrLC Window Summary" in report
    assert "manifest_rows" in report
    assert "local_detail_rows" in report
    assert "label_change_records" in report
    assert "saved_html" in report
    assert "## Source Snapshots" in report
    assert "fda_srlc" in report
    assert "snapshot_date" in report
    assert "not causality" in report
    assert "## Evidence Card Manifest" in report
    assert "evidence_layer_count" in report
    assert "supporting_target_count" in report
    assert "source_timestamp_count" in report
    assert "## Evidence Layer Counts" in report
    assert "regulatory_label_changes" in report
    assert "row_count" in report
    assert "## Report Table Manifest" in report
    assert "figures_4_5" in report
    assert "table_role" in report
    assert "## Figure Readiness Matrix" in report
    assert "figure_5" in report
    assert "readiness_status" in report
    assert "## Evidence Graph Nodes" in report
    assert "drug:drug_a" in report
    assert "genetic_phenotype:Cardiac arrhythmia" in report
    assert "time_bin:2024" in report
    assert "## Evidence Graph Edges" in report
    assert "drug_target_edges" in report
    assert "targets" in report
    assert "genetically_associated_with" in report
    assert "observed_in_time_bin" in report
    graph_edges_section = report.split("## Evidence Graph Edges", 1)[1].split(
        "## Evidence Graph Type Counts",
        1,
    )[0]
    assert "source_name" in graph_edges_section
    assert "source_snapshot_date" in graph_edges_section
    assert "## Evidence Graph Type Counts" in report
    assert "node_type" in report
    assert "edge_type" in report
    assert "element_count" in report
    assert "## Evidence Graph Domain Coverage" in report
    assert "target_count" in report
    assert "time_bin_count" in report
    assert "## Label-History Autocorrelation Audit" in report
    assert "average_precision_delta" in report
    assert "## Mechanism Evidence Gain Audit" in report
    assert "mechanism_vs_label_history_ap_delta" in report
    assert "## Baseline Comparison Audit" in report
    assert "ap_delta_vs_therapeutic_class" in report
    assert "auroc_delta_vs_label_history" in report
    assert "## Temporal Leakage Audit" in report
    assert "label_history_pre_index" in report
    assert "violating_unit_count" in report
    assert "## Benchmark Split Balance" in report
    assert "positive_rate" in report
    assert "prediction_unit_count" in report
    assert "## Domain Review Budget" in report
    assert "recall_at_k" in report
    assert "number_needed_to_review" in report
    assert "## Section Review Budget" in report
    assert "warnings_and_precautions" in report
    assert "## Calibration Curve" in report
    assert "mean_predicted_risk" in report
    assert "observed_event_rate" in report
    assert "## Decision Curve" in report
    assert "decision_threshold" in report
    assert "net_benefit" in report
    assert "## Lead-Time Summary" in report
    assert "median_lead_time_years" in report
    assert "captured_observed_positive_at_k" in report
    assert "## Label-Derived Proxy Coverage Audit" in report
    assert "therapeutic_class" in report
    assert "readiness_status" in report
    assert "## Label-Derived Proxy-Stratified Performance" in report
    assert "confounder_value" in report
    assert "within_confounder_summary" in report
    assert "full_evidence" in report
    assert "time_dependent_auroc" in report
    assert "decision_curve_net_benefit" in report
    assert "## Model Variant Coverage Audit" in report
    assert "expected_role" in report
    assert "missing_model_variant" in report
    assert "bulk_tissue" in report
    assert "weak_signal_with_genetics" in report
    assert "## Label-Change Timeline" in report
    assert "change_year" in report
    assert "label_change_count" in report
    assert "## Cell-Type Exposure Heatmap" in report
    assert "cardiomyocyte" in report
    assert "exposure_score" in report
    assert "## Case Study Counts" in report
    assert "true_positive" in report
    assert "case_study_count" in report
    assert "## Watchlist Evidence Support" in report
    assert "evidence_layer_count" in report
    assert "complete_mechanistic_support" in report
    watchlist_support_section = report.split("## Watchlist Evidence Support", 1)[1].split(
        "## Watchlist Review Package",
        1,
    )[0]
    assert "source_timestamp_count" in watchlist_support_section
    assert "## Watchlist Review Package" in report
    assert "review_priority" in report
    assert "manual_pharmacovigilance_review" in report
    assert "research_question" in report
    watchlist_review_section = report.split("## Watchlist Review Package", 1)[1].split(
        "## Claim Boundaries",
        1,
    )[0]
    assert "source_timestamp_count" in watchlist_review_section
    assert "cardiac" in report
    assert "not proof of scientific validity" in report
