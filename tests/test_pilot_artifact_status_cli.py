import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_check_pilot_artifacts_writes_manifest_and_summary(tmp_path: Path) -> None:
    interim_dir = tmp_path / "interim"
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    srlc_window_dir = interim_dir / "srlc_window"
    report_tables_dir = output_dir / "report_tables"
    evidence_cards_dir = output_dir / "evidence_cards"
    srlc_window_dir.mkdir(parents=True)
    processed_dir.mkdir()
    output_dir.mkdir()
    report_tables_dir.mkdir()
    evidence_cards_dir.mkdir()

    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "target_weight": 1.0,
                "evidence_source": "demo_target_seed",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "target_edges.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "tissue": "heart_left_ventricle",
                "target_weight": 1.0,
                "expression_value": 8.0,
                "specificity_value": 0.25,
                "atlas_name": "demo_bulk_tissue_atlas",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "bulk_tissue_exposure.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "target_weight": 1.0,
                "expression_value": 5.0,
                "specificity_value": 0.5,
                "atlas_name": "demo_cell_atlas",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "cell_type_exposure.csv", index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "association_score": 0.8,
                "evidence_count": 1,
                "evidence_type": "gwas",
                "source_name": "demo_gwas_catalog",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "genetics.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2022,
                "report_count": 12,
                "signal_score": 1.7,
                "evidence_source": "demo_faers",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "weak_signals.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "therapeutic_class": "C01",
                "indication": "arrhythmia",
                "drug_age_years": 10,
                "label_length_chars": 12000,
                "active_ingredient_family": "family_alpha",
            }
        ]
    ).to_csv(interim_dir / "confounders.csv", index=False)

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
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(processed_dir / "srlc_label_changes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "max_prior_label_change_year": 2022,
                "max_weak_signal_year": 2022,
                "max_genetics_evidence_year": 2021,
            }
        ]
    ).to_csv(processed_dir / "features.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "n": 1,
                "sample_count": 1,
                "positive_count": 1,
                "time_dependent_auroc": 1.0,
                "average_precision": 1.0,
                "precision_at_k": 1.0,
                "number_needed_to_review": 1.0,
                "decision_curve_net_benefit": 0.5,
            }
        ]
    ).to_csv(output_dir / "metrics.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)
    pd.DataFrame(
        [
            {
                "evidence_group": "weak_signal_with_genetics",
                "prediction_unit_count": 1,
                "future_label_change_count": 1,
                "future_label_change_rate": 1.0,
            }
        ]
    ).to_csv(output_dir / "signal_genetics_summary.csv", index=False)
    pd.DataFrame(
        [
            {
                "case_type": "true_positive",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 0.9,
                "observed_source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(output_dir / "case_studies.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 0.9,
                "observed_source_snapshot_date": "2026-06-12",
                "research_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(output_dir / "watchlist.csv", index=False)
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
                "drug_name": "DEMODRUGA",
                "active_ingredient": "drug_a",
                "application_number": "100101",
                "application_type": "NDA",
                "supplement_date": "2024-05-20",
                "detail_url": "https://example.test/detail",
                "detail_csv_url": "https://example.test/detail.csv",
                "drug_name_id": "101",
            }
        ]
    ).to_csv(srlc_window_dir / "srlc_search_manifest.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(srlc_window_dir / "srlc_label_changes.csv", index=False)
    pd.DataFrame(
        [
            {
                "change_year": 2024,
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "label_change_count": 1,
            }
        ]
    ).to_csv(report_tables_dir / "label_change_timeline.csv", index=False)
    pd.DataFrame(
        [
            {
                "evidence_layer": "regulatory_label_changes",
                "row_count": 1,
                "active_ingredient_count": 1,
                "target_gene_count": 0,
                "safety_domain_count": 1,
            }
        ]
    ).to_csv(report_tables_dir / "evidence_layer_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "node_id": "drug:drug_a",
                "node_type": "drug",
                "node_label": "drug_a",
                "evidence_layer_count": 2,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "evidence_graph_nodes.csv", index=False)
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
            }
        ]
    ).to_csv(report_tables_dir / "evidence_graph_edges.csv", index=False)
    pd.DataFrame(
        [
            {
                "graph_element": "node_type",
                "element_type": "drug",
                "element_count": 1,
                "report_table_caveat": "not clinical guidance",
            },
            {
                "graph_element": "edge_type",
                "element_type": "targets",
                "element_count": 1,
                "report_table_caveat": "not clinical guidance",
            },
        ]
    ).to_csv(report_tables_dir / "evidence_graph_type_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "safety_domain": "cardiac",
                "edge_count": 1,
                "active_ingredient_count": 1,
                "target_count": 1,
                "cell_type_count": 0,
                "genetic_phenotype_count": 0,
                "weak_signal_count": 0,
                "label_section_count": 0,
                "time_bin_count": 0,
                "evidence_layer_count": 1,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "evidence_graph_domain_coverage.csv", index=False)
    pd.DataFrame(
        [
            {
                "table_name": "model_comparison.csv",
                "relative_path": "report_tables/model_comparison.csv",
                "figure_hint": "figures_4_5",
                "table_role": "model benchmark comparison",
                "row_count": 1,
                "column_count": 4,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "report_table_manifest.csv", index=False)
    pd.DataFrame(
        [
            {
                "figure_id": "figure_1",
                "figure_title": "Data construction flow",
                "required_tables": "evidence_layer_counts.csv",
                "required_table_count": 1,
                "available_table_count": 1,
                "missing_table_count": 0,
                "readiness_status": "ready",
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "figure_readiness_matrix.csv", index=False)
    pd.DataFrame(
        [
            {
                "audit_check": "label_history_pre_index",
                "evidence_year_column": "max_prior_label_change_year",
                "audited_unit_count": 1,
                "evidence_unit_count": 1,
                "violating_unit_count": 0,
                "max_year_over_index": 0,
                "audit_caveat": "not proof of absence of all leakage",
            }
        ]
    ).to_csv(report_tables_dir / "temporal_leakage_audit.csv", index=False)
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
    ).to_csv(report_tables_dir / "label_history_autocorrelation_audit.csv", index=False)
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
    ).to_csv(report_tables_dir / "mechanism_evidence_gain_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "model_variant": "full_evidence",
                "sample_count": 1,
                "positive_count": 1,
                "average_precision": 0.6,
                "time_dependent_auroc": 0.7,
                "ap_delta_vs_therapeutic_class": 0.2,
                "ap_delta_vs_label_history": 0.1,
                "ap_delta_vs_label_history_adjusted": 0.05,
                "auroc_delta_vs_therapeutic_class": 0.2,
                "auroc_delta_vs_label_history": 0.1,
                "auroc_delta_vs_label_history_adjusted": 0.05,
                "audit_caveat": "not proof of model superiority",
            }
        ]
    ).to_csv(report_tables_dir / "baseline_comparison_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "expected_role": "all evidence model",
                "present": True,
                "metric_row_count": 1,
                "split_count": 1,
                "audit_status": "present",
                "audit_caveat": "not proof of benchmark completeness",
            }
        ]
    ).to_csv(report_tables_dir / "model_variant_coverage_audit.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "prediction_unit_count": 1,
                "positive_count": 1,
                "positive_rate": 1.0,
                "active_ingredient_count": 1,
                "safety_domain_count": 1,
                "label_section_count": 1,
                "min_index_year": 2023,
                "max_index_year": 2023,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "benchmark_split_balance.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "safety_domain": "cardiac",
                "review_budget_k": 10,
                "domain_unit_count": 1,
                "domain_positive_count": 1,
                "reviewed_count": 1,
                "true_positive_at_k": 1,
                "precision_at_k": 1.0,
                "recall_at_k": 1.0,
                "number_needed_to_review": 1.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "domain_review_budget.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "label_section": "warnings_and_precautions",
                "review_budget_k": 10,
                "section_unit_count": 1,
                "section_positive_count": 1,
                "reviewed_count": 1,
                "true_positive_at_k": 1,
                "precision_at_k": 1.0,
                "recall_at_k": 1.0,
                "number_needed_to_review": 1.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "section_review_budget.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "average_precision": 1.0,
                "prediction_row_count": 1,
            }
        ]
    ).to_csv(report_tables_dir / "model_comparison.csv", index=False)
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
    ).to_csv(report_tables_dir / "calibration_curve.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "decision_threshold": 0.5,
                "sample_count": 1,
                "positive_count": 1,
                "selected_count": 1,
                "true_positive_count": 1,
                "false_positive_count": 0,
                "net_benefit": 1.0,
                "treat_all_net_benefit": 1.0,
                "treat_none_net_benefit": 0.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "decision_curve.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": 1,
                "positive_count": 1,
                "observed_positive_count": 1,
                "median_lead_time_years": 1.0,
                "min_lead_time_years": 1.0,
                "max_lead_time_years": 1.0,
                "review_budget_k": 10,
                "reviewed_count": 1,
                "captured_observed_positive_at_k": 1,
                "median_captured_lead_time_years": 1.0,
                "report_table_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(report_tables_dir / "lead_time_summary.csv", index=False)
    pd.DataFrame(
        [
            {
                "confounder": "therapeutic_class",
                "expected_column": "therapeutic_class",
                "available": True,
                "prediction_unit_count": 1,
                "populated_count": 1,
                "distinct_value_count": 1,
                "readiness_status": "available",
                "audit_caveat": "not proof of adequate bias control",
            }
        ]
    ).to_csv(report_tables_dir / "confounder_coverage_audit.csv", index=False)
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
    ).to_csv(report_tables_dir / "confounder_stratified_performance.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "target_gene_count": 1,
                "exposure_score": 2.5,
            }
        ]
    ).to_csv(report_tables_dir / "cell_type_exposure_heatmap.csv", index=False)
    pd.DataFrame(
        [
            {
                "case_type": "true_positive",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "case_study_count": 1,
            }
        ]
    ).to_csv(report_tables_dir / "case_study_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "watchlist_entry_count": 1,
                "max_risk_score": 0.9,
            }
        ]
    ).to_csv(report_tables_dir / "watchlist_by_domain.csv", index=False)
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
    ).to_csv(report_tables_dir / "watchlist_evidence_support.csv", index=False)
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
    ).to_csv(report_tables_dir / "watchlist_review_package.csv", index=False)
    (srlc_window_dir / "srlc_window_summary.json").write_text(
        json.dumps({"manifest_rows": 1, "label_change_records": 1}),
        encoding="utf-8",
    )
    (evidence_cards_dir / "drug_a__cardiac.json").write_text(
        json.dumps({"prediction": {"active_ingredient": "drug_a"}}),
        encoding="utf-8",
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    group_summary_path = tmp_path / "artifact_group_summary.csv"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
            "--output-group-summary",
            str(group_summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    manifest = pd.read_csv(manifest_path)
    assert {
        "artifact_id",
        "relative_path",
        "required",
        "exists",
        "status",
        "row_count",
        "file_count",
        "expected_columns",
        "missing_columns",
        "byte_count",
        "sha256",
        "claim_boundary",
    }.issubset(manifest.columns)

    by_artifact = manifest.set_index("artifact_id")
    assert by_artifact.loc["srlc_window_manifest", "status"] == "ready"
    assert by_artifact.loc["srlc_window_summary", "status"] == "ready"
    assert by_artifact.loc["srlc_window_summary", "row_count"] == 1
    assert by_artifact.loc["srlc_window_summary", "byte_count"] > 0
    assert len(by_artifact.loc["srlc_window_summary", "sha256"]) == 64
    assert by_artifact.loc["srlc_window_label_changes", "status"] == "ready"
    assert "source_snapshot_date" in by_artifact.loc[
        "srlc_window_label_changes", "expected_columns"
    ]
    for artifact_id in (
        "interim_target_edges",
        "interim_bulk_tissue_exposure",
        "interim_cell_type_exposure",
        "interim_genetics",
        "interim_weak_signals",
        "interim_confounders",
    ):
        assert by_artifact.loc[artifact_id, "status"] == "ready"
    assert by_artifact.loc["label_changes", "status"] == "ready"
    assert "source_snapshot_date" in by_artifact.loc["label_changes", "expected_columns"]
    assert by_artifact.loc["source_snapshots", "status"] == "ready"
    assert by_artifact.loc["outcomes", "status"] == "ready"
    assert "observed_change_date" in by_artifact.loc["outcomes", "expected_columns"]
    assert "observed_source_snapshot_date" in by_artifact.loc["outcomes", "expected_columns"]
    assert by_artifact.loc["metrics", "status"] == "ready"
    assert by_artifact.loc["metrics", "row_count"] == 1
    assert by_artifact.loc["metrics", "byte_count"] > 0
    assert len(by_artifact.loc["metrics", "sha256"]) == 64
    assert by_artifact.loc["predictions", "status"] == "ready"
    assert "observed_change_date" in by_artifact.loc[
        "predictions", "expected_columns"
    ]
    assert "observed_source_snapshot_date" in by_artifact.loc[
        "predictions", "expected_columns"
    ]
    assert by_artifact.loc["case_studies", "status"] == "ready"
    assert "observed_source_snapshot_date" in by_artifact.loc[
        "case_studies", "expected_columns"
    ]
    assert by_artifact.loc["watchlist", "status"] == "ready"
    assert "observed_source_snapshot_date" in by_artifact.loc[
        "watchlist", "expected_columns"
    ]
    assert by_artifact.loc["evidence_card_manifest", "status"] == "ready"
    assert by_artifact.loc["report_evidence_layer_counts", "status"] == "ready"
    assert by_artifact.loc["report_evidence_graph_nodes", "status"] == "ready"
    assert by_artifact.loc["report_evidence_graph_edges", "status"] == "ready"
    assert (
        "source_snapshot_date"
        in by_artifact.loc["report_evidence_graph_edges", "expected_columns"]
    )
    assert by_artifact.loc["report_evidence_graph_domain_coverage", "status"] == "ready"
    assert by_artifact.loc["report_evidence_graph_type_counts", "status"] == "ready"
    assert by_artifact.loc["report_figure_readiness_matrix", "status"] == "ready"
    assert by_artifact.loc["report_table_manifest", "status"] == "ready"
    assert by_artifact.loc["report_label_history_autocorrelation_audit", "status"] == "ready"
    assert by_artifact.loc["report_mechanism_evidence_gain_audit", "status"] == "ready"
    assert by_artifact.loc["report_baseline_comparison_audit", "status"] == "ready"
    assert by_artifact.loc["report_model_variant_coverage_audit", "status"] == "ready"
    assert by_artifact.loc["report_temporal_leakage_audit", "status"] == "ready"
    assert by_artifact.loc["report_benchmark_split_balance", "status"] == "ready"
    assert by_artifact.loc["report_domain_review_budget", "status"] == "ready"
    assert by_artifact.loc["report_section_review_budget", "status"] == "ready"
    assert by_artifact.loc["report_calibration_curve", "status"] == "ready"
    assert by_artifact.loc["report_decision_curve", "status"] == "ready"
    assert by_artifact.loc["report_lead_time_summary", "status"] == "ready"
    assert by_artifact.loc["report_confounder_coverage_audit", "status"] == "ready"
    assert by_artifact.loc["report_confounder_stratified_performance", "status"] == "ready"
    assert by_artifact.loc["report_cell_type_exposure_heatmap", "status"] == "ready"
    assert by_artifact.loc["report_watchlist_evidence_support", "status"] == "ready"
    assert by_artifact.loc["report_watchlist_review_package", "status"] == "ready"
    assert (
        "source_timestamp_count"
        in by_artifact.loc["report_watchlist_evidence_support", "expected_columns"]
    )
    assert (
        "source_timestamp_count"
        in by_artifact.loc["report_watchlist_review_package", "expected_columns"]
    )
    assert by_artifact.loc["evidence_cards", "file_count"] == 1
    assert by_artifact.loc["evidence_cards", "byte_count"] > 0
    assert len(by_artifact.loc["evidence_cards", "sha256"]) == 64
    assert by_artifact.loc["report_signal_genetics_conversion", "status"] == "missing"
    assert pd.isna(by_artifact.loc["report_signal_genetics_conversion", "byte_count"])
    assert pd.isna(by_artifact.loc["report_signal_genetics_conversion", "sha256"])
    assert by_artifact["claim_boundary"].str.contains("not proof").all()

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["artifact_count"] == len(manifest)
    assert summary["missing_required_count"] == 1
    assert summary["schema_mismatch_count"] == 0
    assert summary["ready_count"] == len(manifest) - 1

    assert group_summary_path.exists()
    group_summary = pd.read_csv(group_summary_path)
    assert {
        "artifact_group",
        "artifact_count",
        "ready_count",
        "missing_count",
        "empty_count",
        "schema_mismatch_count",
        "unreadable_count",
        "not_ready_required_count",
        "claim_boundary",
    }.issubset(group_summary.columns)
    by_group = group_summary.set_index("artifact_group")
    assert by_group.loc["srlc_window", "ready_count"] == 3
    assert by_group.loc["interim_evidence", "ready_count"] == 6
    assert by_group.loc["report_tables", "missing_count"] == 1
    assert by_group.loc["report_tables", "not_ready_required_count"] == 1
    assert by_group.loc["evidence_cards", "ready_count"] == 2
    assert group_summary["claim_boundary"].str.contains("not proof").all()


def test_check_pilot_artifacts_flags_csv_schema_mismatch(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame([{"value": 1}]).to_csv(output_dir / "metrics.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["metrics", "status"] == "schema_mismatch"
    assert "model_variant" in by_artifact.loc["metrics", "missing_columns"]
    assert "average_precision" in by_artifact.loc["metrics", "missing_columns"]

    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["schema_mismatch_count"] == 1


def test_check_pilot_artifacts_requires_observed_source_snapshot_dates(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "2024-05-20",
                "observed_evidence_url": "https://example.test/label.pdf",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2024-05-20",
                "observed_evidence_url": "https://example.test/label.pdf",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "schema_mismatch"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "observed_source_snapshot_date" in by_artifact.loc["outcomes", "missing_columns"]
    assert "observed_source_snapshot_date" in by_artifact.loc["predictions", "missing_columns"]


def test_check_pilot_artifacts_rejects_blank_positive_observed_source_snapshots(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "2024-05-20",
                "observed_evidence_url": "https://example.test/label.pdf",
                "observed_source_snapshot_date": "",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_evidence_url": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2024-05-20",
                "observed_evidence_url": "https://example.test/label.pdf",
                "observed_source_snapshot_date": "",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_evidence_url": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "schema_mismatch"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "observed_source_snapshot_date[label=1]" in by_artifact.loc[
        "outcomes", "missing_value_columns"
    ]
    assert "observed_source_snapshot_date[label=1]" in by_artifact.loc[
        "predictions", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_blank_positive_observed_change_dates(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "",
                "observed_evidence_url": "https://example.test/label.pdf",
                "observed_source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_evidence_url": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "",
                "observed_evidence_url": "https://example.test/label.pdf",
                "observed_source_snapshot_date": "2026-06-12",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_evidence_url": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "schema_mismatch"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "observed_change_date[label=1]" in by_artifact.loc[
        "outcomes", "missing_value_columns"
    ]
    assert "observed_change_date[label=1]" in by_artifact.loc[
        "predictions", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_positive_observed_change_dates_outside_horizon(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "2025-01-01",
                "observed_source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2025-01-01",
                "observed_source_snapshot_date": "2026-06-12",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "schema_mismatch"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "observed_change_date[horizon,label=1]" in by_artifact.loc[
        "outcomes", "missing_value_columns"
    ]
    assert "observed_change_date[horizon,label=1]" in by_artifact.loc[
        "predictions", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_invalid_positive_observed_endpoint_dates(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "not-a-date",
                "observed_source_snapshot_date": "also-not-a-date",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "not-a-date",
                "observed_source_snapshot_date": "also-not-a-date",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    for artifact_id in ("outcomes", "predictions"):
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        missing_values = by_artifact.loc[artifact_id, "missing_value_columns"]
        assert "observed_change_date[invalid,label=1]" in missing_values
        assert "observed_source_snapshot_date[invalid,label=1]" in missing_values


def test_check_pilot_artifacts_rejects_non_binary_labels(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 2,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": "not_binary",
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 2,
                "risk_score": 0.2,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": "not_binary",
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    for artifact_id in ("outcomes", "predictions"):
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        assert "label[binary]" in by_artifact.loc[artifact_id, "missing_value_columns"]


def test_check_pilot_artifacts_rejects_invalid_risk_scores(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": "not-a-score",
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)
    pd.DataFrame(
        [
            {
                "case_type": "false_positive",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 1.2,
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "case_studies.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": -0.1,
                "observed_source_snapshot_date": "",
                "research_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(output_dir / "watchlist.csv", index=False)
    pd.DataFrame(
        [
            {
                "card_path": "evidence_cards/full_evidence__drug_a__cardiac.json",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": "",
                "source_timestamp_count": 1,
                "evidence_layer_count": 4,
                "card_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(output_dir / "evidence_card_manifest.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    for artifact_id in (
        "predictions",
        "case_studies",
        "watchlist",
        "evidence_card_manifest",
    ):
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        assert "risk_score[probability]" in by_artifact.loc[
            artifact_id,
            "missing_value_columns",
        ]


def test_check_pilot_artifacts_rejects_invalid_prediction_windows(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2015,
                "horizon_years": 0,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2027,
                "horizon_years": 6,
                "max_prior_label_change_year": 2022,
                "max_weak_signal_year": 2022,
                "max_genetics_evidence_year": 2022,
            }
        ]
    ).to_csv(processed_dir / "features.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": "not-a-year",
                "horizon_years": 1.5,
                "label": 0,
                "risk_score": 0.2,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    for artifact_id in ("outcomes", "features", "predictions"):
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        missing_values = by_artifact.loc[artifact_id, "missing_value_columns"]
        assert "index_year[prediction_window]" in missing_values
        assert "horizon_years[prediction_window]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_feature_provenance_years(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2022,
                "horizon_years": 3,
                "max_prior_label_change_year": 2022,
                "max_weak_signal_year": 2022,
                "max_genetics_evidence_year": 2022,
            }
        ]
    ).to_csv(processed_dir / "features.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["features", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["features", "missing_value_columns"]
    assert "max_prior_label_change_year[pre_index]" in missing_values
    assert "max_weak_signal_year[pre_index]" in missing_values
    assert "max_genetics_evidence_year[pre_index]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_feature_numeric_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2022,
                "horizon_years": 3,
                "max_prior_label_change_year": 2021,
                "max_weak_signal_year": 2021,
                "max_genetics_evidence_year": 2021,
                "target_count": -1,
                "target_evidence_count": 1.5,
                "prior_domain_label_change_count": "not-a-count",
                "has_prior_domain_label_change": 2,
                "cell_type_exposure_score": -0.1,
                "implicated_cell_type_count": 1.5,
                "bulk_tissue_exposure_score": "missing",
                "genetics_support_score": -0.2,
                "weak_signal_report_count": "12.5",
                "therapeutic_class_code": -1,
                "drug_age_years": -3,
            }
        ]
    ).to_csv(processed_dir / "features.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["features", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["features", "missing_value_columns"]
    for marker in (
        "target_count[count]",
        "target_evidence_count[count]",
        "prior_domain_label_change_count[count]",
        "has_prior_domain_label_change[binary]",
        "cell_type_exposure_score[nonnegative]",
        "implicated_cell_type_count[count]",
        "bulk_tissue_exposure_score[nonnegative]",
        "genetics_support_score[nonnegative]",
        "weak_signal_report_count[count]",
        "therapeutic_class_code[count]",
        "drug_age_years[nonnegative]",
    ):
        assert marker in missing_values


def test_check_pilot_artifacts_requires_positive_observed_changes_to_match_label_changes(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-06-01",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(processed_dir / "srlc_label_changes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["label_changes", "status"] == "ready"
    assert by_artifact.loc["outcomes", "status"] == "schema_mismatch"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "observed_label_change_match[label=1]" in by_artifact.loc[
        "outcomes", "missing_value_columns"
    ]
    assert "observed_label_change_match[label=1]" in by_artifact.loc[
        "predictions", "missing_value_columns"
    ]


def test_check_pilot_artifacts_requires_positive_observed_snapshots_to_match_label_changes(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(processed_dir / "srlc_label_changes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 1,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-11",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-11",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["label_changes", "status"] == "ready"
    assert by_artifact.loc["outcomes", "status"] == "schema_mismatch"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "observed_source_snapshot_date[match,label=1]" in by_artifact.loc[
        "outcomes", "missing_value_columns"
    ]
    assert "observed_source_snapshot_date[match,label=1]" in by_artifact.loc[
        "predictions", "missing_value_columns"
    ]


def test_check_pilot_artifacts_requires_predictions_to_match_outcomes(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(processed_dir / "srlc_label_changes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "ready"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "outcome_match[label]" in by_artifact.loc["predictions", "missing_value_columns"]


def test_check_pilot_artifacts_rejects_duplicate_outcome_units(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    outcome_row = {
        "active_ingredient": "drug_a",
        "safety_domain": "cardiac",
        "label_section": "warnings_and_precautions",
        "index_year": 2023,
        "horizon_years": 1,
        "split": "test",
        "label": 0,
        "observed_change_date": "",
        "observed_source_snapshot_date": "",
    }
    pd.DataFrame([outcome_row, outcome_row]).to_csv(
        processed_dir / "outcomes.csv",
        index=False,
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "schema_mismatch"
    assert "prediction_unit[duplicate]" in by_artifact.loc[
        "outcomes", "missing_value_columns"
    ]


def test_check_pilot_artifacts_requires_each_prediction_variant_to_cover_outcome_units(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "ready"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "outcome_coverage[unit]" in by_artifact.loc[
        "predictions", "missing_value_columns"
    ]


def test_check_pilot_artifacts_allows_prediction_variants_to_omit_train_outcome_units(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2020,
                "horizon_years": 1,
                "split": "train",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "ready"
    assert by_artifact.loc["predictions", "status"] == "ready"


def test_check_pilot_artifacts_rejects_duplicate_prediction_units_per_variant(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    prediction_row = {
        "model_variant": "full_evidence",
        "split": "test",
        "active_ingredient": "drug_a",
        "safety_domain": "cardiac",
        "label_section": "warnings_and_precautions",
        "index_year": 2023,
        "horizon_years": 1,
        "label": 0,
        "risk_score": 0.1,
        "observed_change_date": "",
        "observed_source_snapshot_date": "",
    }
    pd.DataFrame([prediction_row, prediction_row]).to_csv(
        output_dir / "predictions.csv",
        index=False,
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "ready"
    assert by_artifact.loc["predictions", "status"] == "schema_mismatch"
    assert "outcome_coverage[unit]" in by_artifact.loc[
        "predictions", "missing_value_columns"
    ]


def test_check_pilot_artifacts_requires_features_to_cover_outcome_units(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2020,
                "horizon_years": 1,
                "split": "train",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2020,
                "horizon_years": 1,
                "max_prior_label_change_year": "",
                "max_weak_signal_year": "",
                "max_genetics_evidence_year": "",
            }
        ]
    ).to_csv(processed_dir / "features.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "ready"
    assert by_artifact.loc["features", "status"] == "schema_mismatch"
    assert "outcome_coverage[unit]" in by_artifact.loc["features", "missing_value_columns"]


def test_check_pilot_artifacts_rejects_duplicate_feature_units(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    feature_row = {
        "active_ingredient": "drug_a",
        "safety_domain": "cardiac",
        "label_section": "warnings_and_precautions",
        "index_year": 2023,
        "horizon_years": 1,
        "max_prior_label_change_year": "",
        "max_weak_signal_year": "",
        "max_genetics_evidence_year": "",
    }
    pd.DataFrame([feature_row, feature_row]).to_csv(
        processed_dir / "features.csv",
        index=False,
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["outcomes", "status"] == "ready"
    assert by_artifact.loc["features", "status"] == "schema_mismatch"
    assert "outcome_coverage[unit]" in by_artifact.loc["features", "missing_value_columns"]


def test_check_pilot_artifacts_requires_metrics_counts_to_match_predictions(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": 1,
                "positive_count": 0,
                "time_dependent_auroc": "",
                "average_precision": 0.0,
                "precision_at_k": 0.0,
                "number_needed_to_review": "",
                "decision_curve_net_benefit": 0.0,
            }
        ]
    ).to_csv(output_dir / "metrics.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.2,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["predictions", "status"] == "ready"
    assert by_artifact.loc["metrics", "status"] == "schema_mismatch"
    assert "prediction_match[sample_count]" in by_artifact.loc[
        "metrics", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_invalid_metrics_counts(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": "not-a-count",
                "positive_count": -1,
                "time_dependent_auroc": "",
                "average_precision": 0.0,
                "precision_at_k": 0.0,
                "number_needed_to_review": "",
                "decision_curve_net_benefit": 0.0,
            },
            {
                "model_variant": "target_only",
                "split": "validation",
                "sample_count": 1,
                "positive_count": 2,
                "time_dependent_auroc": "",
                "average_precision": 0.0,
                "precision_at_k": 0.0,
                "number_needed_to_review": "",
                "decision_curve_net_benefit": 0.0,
            },
        ]
    ).to_csv(output_dir / "metrics.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["metrics", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["metrics", "missing_value_columns"]
    assert "sample_count[count]" in missing_values
    assert "positive_count[count]" in missing_values
    assert "positive_count[<=sample_count]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_signal_genetics_summary_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "evidence_group": "weak_signal_with_genetics",
                "prediction_unit_count": "not-a-count",
                "future_label_change_count": -1,
                "future_label_change_rate": 1.2,
            },
            {
                "evidence_group": "weak_signal_without_genetics",
                "prediction_unit_count": 1,
                "future_label_change_count": 2,
                "future_label_change_rate": 0.5,
            },
        ]
    ).to_csv(output_dir / "signal_genetics_summary.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["signal_genetics_summary", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc[
        "signal_genetics_summary", "missing_value_columns"
    ]
    assert "prediction_unit_count[count]" in missing_values
    assert "future_label_change_count[count]" in missing_values
    assert "future_label_change_count[<=prediction_unit_count]" in missing_values
    assert "future_label_change_rate[probability]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_signal_genetics_summary_groups(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "evidence_group": "weak_signal_with_genetics",
                "prediction_unit_count": 1,
                "future_label_change_count": 1,
                "future_label_change_rate": 1.0,
            },
            {
                "evidence_group": "unknown_group",
                "prediction_unit_count": 1,
                "future_label_change_count": 0,
                "future_label_change_rate": 0.0,
            },
            {
                "evidence_group": " ",
                "prediction_unit_count": 1,
                "future_label_change_count": 0,
                "future_label_change_rate": 0.0,
            },
        ]
    ).to_csv(output_dir / "signal_genetics_summary.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["signal_genetics_summary", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc[
        "signal_genetics_summary", "missing_value_columns"
    ]
    assert "evidence_group[value]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_report_signal_genetics_conversion_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    report_tables_dir = output_dir / "report_tables"
    processed_dir.mkdir()
    report_tables_dir.mkdir(parents=True)
    pd.DataFrame(
        [
            {
                "evidence_group": "unknown_group",
                "prediction_unit_count": "not-a-count",
                "future_label_change_count": -1,
                "future_label_change_rate": 1.2,
            },
            {
                "evidence_group": "weak_signal_without_genetics",
                "prediction_unit_count": 1,
                "future_label_change_count": 2,
                "future_label_change_rate": 0.5,
            },
        ]
    ).to_csv(report_tables_dir / "signal_genetics_conversion.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["report_signal_genetics_conversion", "status"] == (
        "schema_mismatch"
    )
    missing_values = by_artifact.loc[
        "report_signal_genetics_conversion", "missing_value_columns"
    ]
    assert "evidence_group[value]" in missing_values
    assert "prediction_unit_count[count]" in missing_values
    assert "future_label_change_count[count]" in missing_values
    assert "future_label_change_count[<=prediction_unit_count]" in missing_values
    assert "future_label_change_rate[probability]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_report_calibration_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    report_tables_dir = output_dir / "report_tables"
    processed_dir.mkdir()
    report_tables_dir.mkdir(parents=True)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "risk_bin": "[-0.1,0.2]",
                "risk_bin_lower": -0.1,
                "risk_bin_upper": 0.2,
                "sample_count": "not-a-count",
                "positive_count": -1,
                "mean_predicted_risk": 1.2,
                "observed_event_rate": "not-a-rate",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "risk_bin": "[0.8,0.6]",
                "risk_bin_lower": 0.8,
                "risk_bin_upper": 0.6,
                "sample_count": 1,
                "positive_count": 2,
                "mean_predicted_risk": 0.5,
                "observed_event_rate": 0.5,
            },
        ]
    ).to_csv(report_tables_dir / "calibration_curve.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["report_calibration_curve", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc[
        "report_calibration_curve", "missing_value_columns"
    ]
    assert "sample_count[count]" in missing_values
    assert "positive_count[count]" in missing_values
    assert "positive_count[<=sample_count]" in missing_values
    assert "risk_bin_lower[probability]" in missing_values
    assert "risk_bin[lower<upper]" in missing_values
    assert "mean_predicted_risk[probability]" in missing_values
    assert "observed_event_rate[probability]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_metrics_scores(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": 2,
                "positive_count": 1,
                "time_dependent_auroc": "not-an-auroc",
                "average_precision": 1.2,
                "precision_at_k": -0.1,
                "number_needed_to_review": -1,
                "decision_curve_net_benefit": "not-a-number",
            }
        ]
    ).to_csv(output_dir / "metrics.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["metrics", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["metrics", "missing_value_columns"]
    assert "time_dependent_auroc[probability]" in missing_values
    assert "average_precision[probability]" in missing_values
    assert "precision_at_k[probability]" in missing_values
    assert "number_needed_to_review[positive]" in missing_values
    assert "decision_curve_net_benefit[numeric]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_core_splits(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "holdout",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "future",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.2,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "external",
                "sample_count": 1,
                "positive_count": 0,
                "time_dependent_auroc": "",
                "average_precision": 0.0,
                "precision_at_k": 0.0,
                "number_needed_to_review": "",
                "decision_curve_net_benefit": 0.0,
            }
        ]
    ).to_csv(output_dir / "metrics.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    for artifact_id in ("outcomes", "predictions", "metrics"):
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        assert "split[value]" in by_artifact.loc[artifact_id, "missing_value_columns"]


def test_check_pilot_artifacts_rejects_invalid_taxonomy_values(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "ocular",
                "label_section": "unsupported_section",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(processed_dir / "srlc_label_changes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "ocular",
                "label_section": "unsupported_section",
                "index_year": 2023,
                "horizon_years": 1,
                "split": "test",
                "label": 0,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(processed_dir / "outcomes.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "ocular",
                "label_section": "unsupported_section",
                "index_year": 2023,
                    "horizon_years": 1,
                    "max_prior_label_change_year": 2022,
                    "max_weak_signal_year": 2022,
                    "max_genetics_evidence_year": 2022,
                }
        ]
    ).to_csv(processed_dir / "features.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "ocular",
                "label_section": "unsupported_section",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.2,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)
    pd.DataFrame(
        [
            {
                "case_type": "false_positive",
                "active_ingredient": "drug_a",
                "safety_domain": "ocular",
                "label_section": "unsupported_section",
                "risk_score": 0.2,
                "observed_source_snapshot_date": "",
            }
        ]
    ).to_csv(output_dir / "case_studies.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "ocular",
                "label_section": "unsupported_section",
                "risk_score": 0.2,
                "observed_source_snapshot_date": "",
                "research_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(output_dir / "watchlist.csv", index=False)
    pd.DataFrame(
        [
            {
                "card_path": "evidence_cards/full_evidence__drug_a__ocular.json",
                "active_ingredient": "drug_a",
                "safety_domain": "ocular",
                "label_section": "unsupported_section",
                "risk_score": 0.2,
                "source_timestamp_count": 1,
                "evidence_layer_count": 4,
                "card_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(output_dir / "evidence_card_manifest.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    for artifact_id in (
        "label_changes",
        "outcomes",
        "features",
        "predictions",
        "case_studies",
        "watchlist",
        "evidence_card_manifest",
    ):
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        missing_values = by_artifact.loc[artifact_id, "missing_value_columns"]
        assert "safety_domain[taxonomy]" in missing_values
        assert "label_section[taxonomy]" in missing_values


def test_check_pilot_artifacts_rejects_duplicate_metrics_model_splits(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": 1,
                "positive_count": 0,
                "time_dependent_auroc": "",
                "average_precision": 0.0,
                "precision_at_k": 0.0,
                "number_needed_to_review": "",
                "decision_curve_net_benefit": 0.0,
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": 1,
                "positive_count": 0,
                "time_dependent_auroc": "",
                "average_precision": 0.0,
                "precision_at_k": 0.0,
                "number_needed_to_review": "",
                "decision_curve_net_benefit": 0.0,
            },
        ]
    ).to_csv(output_dir / "metrics.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.1,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
        ]
    ).to_csv(output_dir / "predictions.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["predictions", "status"] == "ready"
    assert by_artifact.loc["metrics", "status"] == "schema_mismatch"
    assert "prediction_match[model_split]" in by_artifact.loc[
        "metrics", "missing_value_columns"
    ]


def test_check_pilot_artifacts_requires_label_change_source_snapshot_date(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
            }
        ]
    ).to_csv(processed_dir / "srlc_label_changes.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["label_changes", "status"] == "schema_mismatch"
    assert "source_snapshot_date" in by_artifact.loc["label_changes", "missing_columns"]


def test_check_pilot_artifacts_rejects_duplicate_label_change_keys(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    label_change_row = {
        "active_ingredient": "drug_a",
        "safety_domain": "cardiac",
        "label_section": "warnings_and_precautions",
        "change_date": "2024-05-20",
        "source": "fda_srlc",
        "source_snapshot_date": "2026-06-12",
    }
    pd.DataFrame([label_change_row, label_change_row]).to_csv(
        processed_dir / "srlc_label_changes.csv",
        index=False,
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["label_changes", "status"] == "schema_mismatch"
    assert "label_change[duplicate]" in by_artifact.loc[
        "label_changes", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_duplicate_srlc_window_label_change_keys(
    tmp_path: Path,
) -> None:
    interim_dir = tmp_path / "interim"
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    srlc_window_dir = interim_dir / "srlc_window"
    srlc_window_dir.mkdir(parents=True)
    processed_dir.mkdir()
    output_dir.mkdir()
    label_change_row = {
        "active_ingredient": "drug_a",
        "safety_domain": "cardiac",
        "label_section": "warnings_and_precautions",
        "change_date": "2024-05-20",
        "source": "fda_srlc",
        "source_snapshot_date": "2026-06-12",
    }
    pd.DataFrame([label_change_row, label_change_row]).to_csv(
        srlc_window_dir / "srlc_label_changes.csv",
        index=False,
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["srlc_window_label_changes", "status"] == "schema_mismatch"
    assert "label_change[duplicate]" in by_artifact.loc[
        "srlc_window_label_changes", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_invalid_label_change_dates(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "not-a-date",
                "source": "fda_srlc",
                "source_snapshot_date": "also-not-a-date",
            }
        ]
    ).to_csv(processed_dir / "srlc_label_changes.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["label_changes", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["label_changes", "missing_value_columns"]
    assert "change_date[invalid]" in missing_values
    assert "source_snapshot_date[invalid]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_srlc_window_label_change_dates(
    tmp_path: Path,
) -> None:
    interim_dir = tmp_path / "interim"
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    srlc_window_dir = interim_dir / "srlc_window"
    srlc_window_dir.mkdir(parents=True)
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "not-a-date",
                "source": "fda_srlc",
                "source_snapshot_date": "not-a-date",
            }
        ]
    ).to_csv(srlc_window_dir / "srlc_label_changes.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["srlc_window_label_changes", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc[
        "srlc_window_label_changes", "missing_value_columns"
    ]
    assert "change_date[invalid]" in missing_values
    assert "source_snapshot_date[invalid]" in missing_values


def test_check_pilot_artifacts_rejects_duplicate_source_snapshots(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    source_snapshot_row = {
        "source_name": "fda_srlc",
        "source_url": "https://www.fda.gov/",
        "local_path": "",
        "snapshot_date": "2026-06-12",
        "license_note": "public FDA page",
        "allowed_use": "public_research",
        "time_invariant_biology": False,
        "provenance_caveat": "not a license grant",
    }
    pd.DataFrame([source_snapshot_row, source_snapshot_row]).to_csv(
        output_dir / "source_snapshots.csv",
        index=False,
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["source_snapshots", "status"] == "schema_mismatch"
    assert "source_snapshot[duplicate]" in by_artifact.loc[
        "source_snapshots", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_blank_source_snapshot_provenance_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "source_name": "",
                "source_url": "https://www.fda.gov/",
                "local_path": "",
                "snapshot_date": "2026-06-12",
                "license_note": "",
                "allowed_use": "",
                "time_invariant_biology": False,
                "provenance_caveat": "",
            }
        ]
    ).to_csv(output_dir / "source_snapshots.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["source_snapshots", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["source_snapshots", "missing_value_columns"]
    assert "source_name" in missing_values
    assert "license_note" in missing_values
    assert "allowed_use" in missing_values
    assert "provenance_caveat" in missing_values


def test_check_pilot_artifacts_requires_source_snapshot_registry_columns(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "source_name": "fda_srlc",
                "source_url": "https://www.fda.gov/",
                "snapshot_date": "2026-06-12",
                "license_note": "public FDA page",
                "allowed_use": "public_research",
                "provenance_caveat": "not a license grant",
            }
        ]
    ).to_csv(output_dir / "source_snapshots.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["source_snapshots", "status"] == "schema_mismatch"
    missing_columns = by_artifact.loc["source_snapshots", "missing_columns"]
    assert "local_path" in missing_columns
    assert "time_invariant_biology" in missing_columns


def test_check_pilot_artifacts_enforces_source_snapshot_time_policy(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "source_name": "fda_srlc",
                "source_url": "",
                "local_path": "",
                "snapshot_date": "",
                "license_note": "public FDA page",
                "allowed_use": "public_research",
                "time_invariant_biology": False,
                "provenance_caveat": "not a license grant",
            },
            {
                "source_name": "tabula_sapiens",
                "source_url": "",
                "local_path": "/data/tabula_sapiens.h5ad",
                "snapshot_date": "",
                "license_note": "fixture license note",
                "allowed_use": "public_research",
                "time_invariant_biology": True,
                "provenance_caveat": "not a license grant",
            },
        ]
    ).to_csv(output_dir / "source_snapshots.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["source_snapshots", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["source_snapshots", "missing_value_columns"]
    assert "source_location[url_or_local_path]" in missing_values
    assert "snapshot_date[time_varying]" in missing_values


def test_check_pilot_artifacts_rejects_invalid_source_snapshot_dates(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "source_name": "fda_srlc",
                "source_url": "https://www.fda.gov/",
                "local_path": "",
                "snapshot_date": "not-a-date",
                "license_note": "public FDA page",
                "allowed_use": "public_research",
                "time_invariant_biology": False,
                "provenance_caveat": "not a license grant",
            },
            {
                "source_name": "tabula_sapiens",
                "source_url": "",
                "local_path": "/data/tabula_sapiens.h5ad",
                "snapshot_date": "",
                "license_note": "fixture license note",
                "allowed_use": "public_research",
                "time_invariant_biology": True,
                "provenance_caveat": "not a license grant",
            },
        ]
    ).to_csv(output_dir / "source_snapshots.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["source_snapshots", "status"] == "schema_mismatch"
    assert "snapshot_date[invalid]" in by_artifact.loc[
        "source_snapshots", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_invalid_source_snapshot_boolean_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "source_name": "fda_srlc",
                "source_url": "https://www.fda.gov/",
                "local_path": "",
                "snapshot_date": "2026-06-12",
                "license_note": "public FDA page",
                "allowed_use": "public_research",
                "time_invariant_biology": "sometimes",
                "provenance_caveat": "not a license grant",
            }
        ]
    ).to_csv(output_dir / "source_snapshots.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["source_snapshots", "status"] == "schema_mismatch"
    assert "time_invariant_biology[boolean]" in by_artifact.loc[
        "source_snapshots", "missing_value_columns"
    ]


def test_check_pilot_artifacts_requires_derived_snapshot_columns(
    tmp_path: Path,
) -> None:
    interim_dir = tmp_path / "interim"
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    srlc_window_dir = interim_dir / "srlc_window"
    srlc_window_dir.mkdir(parents=True)
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
            }
        ]
    ).to_csv(srlc_window_dir / "srlc_label_changes.csv", index=False)
    pd.DataFrame(
        [
            {
                "case_type": "true_positive",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 0.9,
                "case_study_caveat": "case-study candidate",
            }
        ]
    ).to_csv(output_dir / "case_studies.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 0.9,
                "research_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(output_dir / "watchlist.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["srlc_window_label_changes", "status"] == "schema_mismatch"
    assert by_artifact.loc["case_studies", "status"] == "schema_mismatch"
    assert by_artifact.loc["watchlist", "status"] == "schema_mismatch"
    assert "source_snapshot_date" in by_artifact.loc[
        "srlc_window_label_changes", "missing_columns"
    ]
    assert "observed_source_snapshot_date" in by_artifact.loc[
        "case_studies", "missing_columns"
    ]
    assert "observed_source_snapshot_date" in by_artifact.loc["watchlist", "missing_columns"]


def test_check_pilot_artifacts_tracks_interim_evidence_seed_tables(
    tmp_path: Path,
) -> None:
    interim_dir = tmp_path / "interim"
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    interim_dir.mkdir()
    processed_dir.mkdir()
    output_dir.mkdir()

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    expected_missing = {
        "interim_target_edges",
        "interim_bulk_tissue_exposure",
        "interim_cell_type_exposure",
        "interim_genetics",
        "interim_weak_signals",
        "interim_confounders",
    }
    assert expected_missing.issubset(set(by_artifact.index))
    assert set(by_artifact.loc[list(expected_missing), "status"]) == {"missing"}


def test_check_pilot_artifacts_rejects_blank_required_source_snapshots(
    tmp_path: Path,
) -> None:
    interim_dir = tmp_path / "interim"
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    interim_dir.mkdir()
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "target_weight": 1.0,
                "evidence_source": "demo_target_seed",
                "source_snapshot_date": "",
            }
        ]
    ).to_csv(interim_dir / "target_edges.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["interim_target_edges", "status"] == "schema_mismatch"
    assert "source_snapshot_date" in by_artifact.loc[
        "interim_target_edges", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_invalid_interim_source_snapshot_dates(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    interim_dir = tmp_path / "interim"
    processed_dir.mkdir()
    output_dir.mkdir()
    interim_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "target_weight": 1.0,
                "evidence_source": "demo_target_seed",
                "source_snapshot_date": "not-a-date",
            }
        ]
    ).to_csv(interim_dir / "target_edges.csv", index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "association_score": 0.8,
                "evidence_count": 1,
                "evidence_type": "gwas",
                "source_name": "demo_gwas_catalog",
                "source_snapshot_date": "also-not-a-date",
            }
        ]
    ).to_csv(interim_dir / "genetics.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    for artifact_id in ("interim_target_edges", "interim_genetics"):
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        assert "source_snapshot_date[invalid]" in by_artifact.loc[
            artifact_id,
            "missing_value_columns",
        ]


def test_check_pilot_artifacts_rejects_invalid_interim_numeric_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    interim_dir = tmp_path / "interim"
    processed_dir.mkdir()
    output_dir.mkdir()
    interim_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "target_weight": "not-a-number",
                "evidence_source": "demo_target_seed",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "target_edges.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "tissue": "heart_left_ventricle",
                "target_weight": -0.1,
                "expression_value": "missing",
                "specificity_value": 1.2,
                "atlas_name": "demo_bulk_tissue_atlas",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "bulk_tissue_exposure.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "target_weight": -1,
                "expression_value": -0.5,
                "specificity_value": "not-a-probability",
                "atlas_name": "demo_cell_atlas",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "cell_type_exposure.csv", index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "association_score": 1.5,
                "evidence_count": 1.5,
                "evidence_type": "gwas",
                "source_name": "demo_gwas_catalog",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "genetics.csv", index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2022,
                "report_count": -1,
                "signal_score": "not-a-score",
                "evidence_source": "demo_faers",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(interim_dir / "weak_signals.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    expected_markers = {
        "interim_target_edges": {"target_weight[nonnegative]"},
        "interim_bulk_tissue_exposure": {
            "target_weight[nonnegative]",
            "expression_value[nonnegative]",
            "specificity_value[probability]",
        },
        "interim_cell_type_exposure": {
            "target_weight[nonnegative]",
            "expression_value[nonnegative]",
            "specificity_value[probability]",
        },
        "interim_genetics": {
            "association_score[probability]",
            "evidence_count[count]",
        },
        "interim_weak_signals": {
            "report_count[count]",
            "signal_score[nonnegative]",
        },
    }
    for artifact_id, markers in expected_markers.items():
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        missing_values = by_artifact.loc[artifact_id, "missing_value_columns"]
        for marker in markers:
            assert marker in missing_values


def test_check_pilot_artifacts_rejects_invalid_weak_signal_years(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    interim_dir = tmp_path / "interim"
    processed_dir.mkdir()
    output_dir.mkdir()
    interim_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": "2022.5",
                "report_count": 12,
                "signal_score": 1.7,
                "evidence_source": "demo_faers",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_b",
                "event_term": "heart failure",
                "safety_domain": "cardiac",
                "signal_year": 2027,
                "report_count": 8,
                "signal_score": 1.5,
                "evidence_source": "demo_faers",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(interim_dir / "weak_signals.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["interim_weak_signals", "status"] == "schema_mismatch"
    assert "signal_year[year]" in by_artifact.loc[
        "interim_weak_signals", "missing_value_columns"
    ]


def test_check_pilot_artifacts_rejects_invalid_interim_confounder_values(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    interim_dir = tmp_path / "interim"
    processed_dir.mkdir()
    output_dir.mkdir()
    interim_dir.mkdir()
    pd.DataFrame(
        [
            {
                "active_ingredient": "",
                "therapeutic_class": " ",
                "indication": "",
                "drug_age_years": -1,
                "label_length_chars": "not-a-count",
                "active_ingredient_family": "",
            }
        ]
    ).to_csv(interim_dir / "confounders.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    assert by_artifact.loc["interim_confounders", "status"] == "schema_mismatch"
    missing_values = by_artifact.loc["interim_confounders", "missing_value_columns"]
    for marker in (
        "active_ingredient",
        "therapeutic_class",
        "indication",
        "active_ingredient_family",
        "drug_age_years[nonnegative]",
        "label_length_chars[nonnegative]",
    ):
        assert marker in missing_values


def test_check_pilot_artifacts_rejects_duplicate_interim_seed_keys(
    tmp_path: Path,
) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    interim_dir = tmp_path / "interim"
    processed_dir.mkdir()
    output_dir.mkdir()
    interim_dir.mkdir()

    target_edge = {
        "active_ingredient": "drug_a",
        "target_gene": "GENE1",
        "target_weight": 1.0,
        "evidence_source": "demo_target_seed",
        "source_snapshot_date": "2026-06-12",
    }
    bulk_exposure = {
        "active_ingredient": "drug_a",
        "target_gene": "GENE1",
        "safety_domain": "cardiac",
        "tissue": "heart_left_ventricle",
        "target_weight": 1.0,
        "expression_value": 8.0,
        "specificity_value": 0.25,
        "atlas_name": "demo_bulk_tissue_atlas",
        "source_snapshot_date": "2026-06-12",
    }
    cell_exposure = {
        "active_ingredient": "drug_a",
        "target_gene": "GENE1",
        "safety_domain": "cardiac",
        "cell_type": "cardiomyocyte",
        "target_weight": 1.0,
        "expression_value": 5.0,
        "specificity_value": 0.5,
        "atlas_name": "demo_cell_atlas",
        "source_snapshot_date": "2026-06-12",
    }
    genetics = {
        "target_gene": "GENE1",
        "safety_domain": "cardiac",
        "association_score": 0.8,
        "evidence_count": 1,
        "evidence_type": "gwas",
        "source_name": "demo_gwas_catalog",
        "source_snapshot_date": "2026-06-12",
    }
    weak_signal = {
        "active_ingredient": "drug_a",
        "event_term": "arrhythmia",
        "safety_domain": "cardiac",
        "signal_year": 2022,
        "report_count": 12,
        "signal_score": 1.7,
        "evidence_source": "demo_faers",
        "source_snapshot_date": "2026-06-12",
    }
    confounder = {
        "active_ingredient": "drug_a",
        "therapeutic_class": "C01",
        "indication": "arrhythmia",
        "drug_age_years": 10,
        "label_length_chars": 12000,
        "active_ingredient_family": "family_alpha",
    }
    pd.DataFrame([target_edge, target_edge]).to_csv(
        interim_dir / "target_edges.csv",
        index=False,
    )
    pd.DataFrame([bulk_exposure, bulk_exposure]).to_csv(
        interim_dir / "bulk_tissue_exposure.csv",
        index=False,
    )
    pd.DataFrame([cell_exposure, cell_exposure]).to_csv(
        interim_dir / "cell_type_exposure.csv",
        index=False,
    )
    pd.DataFrame([genetics, genetics]).to_csv(interim_dir / "genetics.csv", index=False)
    pd.DataFrame([weak_signal, weak_signal]).to_csv(
        interim_dir / "weak_signals.csv",
        index=False,
    )
    pd.DataFrame([confounder, confounder]).to_csv(
        interim_dir / "confounders.csv",
        index=False,
    )

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    by_artifact = pd.read_csv(manifest_path).set_index("artifact_id")
    expected_markers = {
        "interim_target_edges": "target_edge[duplicate]",
        "interim_bulk_tissue_exposure": "bulk_tissue_exposure[duplicate]",
        "interim_cell_type_exposure": "cell_type_exposure[duplicate]",
        "interim_genetics": "genetics[duplicate]",
        "interim_weak_signals": "weak_signal[duplicate]",
        "interim_confounders": "confounder[duplicate]",
    }
    for artifact_id, marker in expected_markers.items():
        assert by_artifact.loc[artifact_id, "status"] == "schema_mismatch"
        assert marker in by_artifact.loc[artifact_id, "missing_value_columns"]


def test_check_pilot_artifacts_can_fail_on_required_not_ready(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    output_dir = tmp_path / "outputs"
    processed_dir.mkdir()
    output_dir.mkdir()
    pd.DataFrame([{"value": 1}]).to_csv(output_dir / "metrics.csv", index=False)

    manifest_path = tmp_path / "artifact_manifest.csv"
    summary_path = tmp_path / "artifact_summary.json"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
            "--output-json",
            str(summary_path),
            "--fail-on-not-ready",
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert manifest_path.exists()
    assert summary_path.exists()
    payload = json.loads(result.stdout)
    assert payload["not_ready_required_count"] > 0
    assert payload["schema_mismatch_count"] == 1
