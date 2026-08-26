import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from safetyatlas.analysis.report_tables import (
    build_model_variant_coverage_audit,
    build_temporal_leakage_audit,
)


def test_model_variant_coverage_audit_flags_present_but_zero_evidence_features() -> None:
    metrics = pd.DataFrame(
        [
            {"model_variant": "target", "split": "test"},
            {"model_variant": "cell_type", "split": "test"},
            {"model_variant": "cell_type_normalized", "split": "test"},
            {"model_variant": "full_evidence", "split": "test"},
            {"model_variant": "full_evidence_normalized", "split": "test"},
        ]
    )
    features = pd.DataFrame(
        [
            {
                "target_count": 2,
                "target_evidence_count": 2,
                "prior_domain_label_change_count": 0,
                "prior_section_label_change_count": 0,
                "prior_any_label_change_count": 0,
                "has_prior_domain_label_change": 0,
                "cell_type_exposure_score": 0.0,
                "implicated_cell_type_count": 0,
                "cell_type_exposed_target_count": 0,
                "cell_type_exposure_mean_per_target": 0.0,
                "cell_type_exposure_mean_per_cell_type": 0.0,
                "cell_type_exposure_max_score": 0.0,
                "genetics_support_score": 0.0,
                "genetics_supported_target_count": 0,
                "weak_signal_score": 0.0,
                "weak_signal_event_count": 0,
                "weak_signal_report_count": 0,
                "bulk_tissue_exposure_score": 0.0,
                "implicated_tissue_count": 0,
            },
            {
                "target_count": 0,
                "target_evidence_count": 0,
                "prior_domain_label_change_count": 0,
                "prior_section_label_change_count": 0,
                "prior_any_label_change_count": 0,
                "has_prior_domain_label_change": 0,
                "cell_type_exposure_score": 0.0,
                "implicated_cell_type_count": 0,
                "cell_type_exposed_target_count": 0,
                "cell_type_exposure_mean_per_target": 0.0,
                "cell_type_exposure_mean_per_cell_type": 0.0,
                "cell_type_exposure_max_score": 0.0,
                "genetics_support_score": 0.0,
                "genetics_supported_target_count": 0,
                "weak_signal_score": 0.0,
                "weak_signal_event_count": 0,
                "weak_signal_report_count": 0,
                "bulk_tissue_exposure_score": 0.0,
                "implicated_tissue_count": 0,
            },
        ]
    )

    audit = build_model_variant_coverage_audit(metrics, features)
    by_variant = audit.set_index("model_variant")

    assert by_variant.loc["target", "audit_status"] == "present_with_evidence"
    assert by_variant.loc["target", "nonzero_feature_row_count"] == 1
    assert by_variant.loc["cell_type", "audit_status"] == "present_without_evidence"
    assert by_variant.loc["cell_type", "expected_feature_column_count"] == 2
    assert by_variant.loc["cell_type", "nonzero_feature_row_count"] == 0
    assert by_variant.loc["cell_type_normalized", "audit_status"] == "present_without_evidence"
    assert by_variant.loc["cell_type_normalized", "expected_feature_column_count"] == 4
    assert by_variant.loc["full_evidence", "audit_status"] == "present_with_partial_evidence"
    assert by_variant.loc["full_evidence", "nonzero_feature_row_count"] == 1
    assert by_variant.loc["full_evidence_normalized", "audit_status"] == (
        "present_with_partial_evidence"
    )


def test_temporal_leakage_audit_flags_same_year_provenance() -> None:
    features = pd.DataFrame(
        [
            {
                "index_year": 2023,
                "max_prior_label_change_year": 2023,
                "max_weak_signal_year": 2022,
            },
            {
                "index_year": 2023,
                "max_prior_label_change_year": 2021,
                "max_weak_signal_year": 2023,
            },
        ]
    )

    audit = build_temporal_leakage_audit(features).set_index("audit_check")

    assert audit.loc["label_history_pre_index", "violating_unit_count"] == 1
    assert audit.loc["label_history_pre_index", "max_year_over_index"] == 0
    assert audit.loc["weak_signal_pre_index", "violating_unit_count"] == 1
    assert audit.loc["weak_signal_pre_index", "max_year_over_index"] == 0


def test_build_pilot_report_tables_writes_figure_ready_tables(tmp_path: Path) -> None:
    label_changes_path = tmp_path / "label_changes.csv"
    metrics_path = tmp_path / "metrics.csv"
    predictions_path = tmp_path / "predictions.csv"
    features_path = tmp_path / "features.csv"
    case_studies_path = tmp_path / "case_studies.csv"
    watchlist_path = tmp_path / "watchlist.csv"
    signal_genetics_path = tmp_path / "signal_genetics_summary.csv"
    target_edges_path = tmp_path / "target_edges.csv"
    bulk_tissue_exposure_path = tmp_path / "bulk_tissue_exposure.csv"
    cell_type_exposure_path = tmp_path / "cell_type_exposure.csv"
    genetics_path = tmp_path / "genetics.csv"
    weak_signals_path = tmp_path / "weak_signals.csv"
    output_dir = tmp_path / "report_tables"

    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2021-05-20",
                "source": "fda_srlc",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "change_date": "2024-08-10",
                "source": "fda_srlc",
            },
        ]
    ).to_csv(label_changes_path, index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "label_history",
                "split": "test",
                "sample_count": 10,
                "positive_count": 2,
                "auroc": 0.5,
                "time_dependent_auroc": 0.5,
                "average_precision": 0.45,
                "precision_at_k": 0.2,
                "number_needed_to_review": 5.0,
                "calibration_slope": 0.1,
                "decision_curve_threshold": 0.5,
                "decision_curve_net_benefit": 0.0,
                "median_lead_time_years": 1.5,
            },
            {
                "model_variant": "therapeutic_class",
                "split": "test",
                "sample_count": 10,
                "positive_count": 2,
                "auroc": 0.45,
                "time_dependent_auroc": 0.45,
                "average_precision": 0.35,
                "precision_at_k": 0.1,
                "number_needed_to_review": 10.0,
                "calibration_slope": 0.0,
                "decision_curve_threshold": 0.5,
                "decision_curve_net_benefit": -0.1,
                "median_lead_time_years": 1.0,
            },
            {
                "model_variant": "target",
                "split": "test",
                "sample_count": 10,
                "positive_count": 2,
                "auroc": 0.6,
                "time_dependent_auroc": 0.6,
                "average_precision": 0.4,
                "precision_at_k": 0.2,
                "number_needed_to_review": 5.0,
                "calibration_slope": 0.8,
                "decision_curve_threshold": 0.5,
                "decision_curve_net_benefit": 0.1,
                "median_lead_time_years": 1.5,
            },
            {
                "model_variant": "mechanism_evidence",
                "split": "test",
                "sample_count": 10,
                "positive_count": 2,
                "auroc": 0.7,
                "time_dependent_auroc": 0.7,
                "average_precision": 0.50,
                "precision_at_k": 0.3,
                "number_needed_to_review": 3.3,
                "calibration_slope": 0.9,
                "decision_curve_threshold": 0.5,
                "decision_curve_net_benefit": 0.15,
                "median_lead_time_years": 1.8,
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "sample_count": 10,
                "positive_count": 3,
                "auroc": 0.75,
                "time_dependent_auroc": 0.75,
                "average_precision": 0.55,
                "precision_at_k": 0.4,
                "number_needed_to_review": 2.5,
                "calibration_slope": 1.1,
                "decision_curve_threshold": 0.5,
                "decision_curve_net_benefit": 0.2,
                "median_lead_time_years": 2.0,
            },
        ]
    ).to_csv(metrics_path, index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.9,
                "observed_change_date": "2024-05-20",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_c",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 0,
                "risk_score": 0.8,
                "observed_change_date": "",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_d",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.1,
                "observed_change_date": "2025-03-01",
            },
            {
                "model_variant": "target",
                "split": "test",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.6,
                "observed_change_date": "2024-05-20",
            },
            {
                "model_variant": "full_evidence",
                "split": "validation",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2022,
                "horizon_years": 2,
                "label": 0,
                "risk_score": 0.2,
                "observed_change_date": "",
            }
        ]
    ).to_csv(predictions_path, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "max_prior_label_change_year": 2024,
                "max_weak_signal_year": 2022,
                "therapeutic_class": "C01",
                "prior_domain_label_change_count": 1,
                "prior_section_label_change_count": 1,
                "prior_any_label_change_count": 2,
                "has_prior_domain_label_change": 1,
                "target_count": 1,
                "target_evidence_count": 1,
                "bulk_tissue_exposure_score": 2.0,
                "implicated_tissue_count": 1,
                "cell_type_exposure_score": 2.5,
                "implicated_cell_type_count": 1,
                "cell_type_exposed_target_count": 1,
                "cell_type_exposure_mean_per_target": 2.5,
                "cell_type_exposure_mean_per_cell_type": 2.5,
                "cell_type_exposure_max_score": 2.5,
                "genetics_support_score": 0.8,
                "genetics_supported_target_count": 1,
                "weak_signal_score": 1.7,
                "weak_signal_event_count": 1,
                "weak_signal_report_count": 4,
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2023,
                "horizon_years": 2,
                "max_prior_label_change_year": 2021,
                "max_weak_signal_year": 2025,
                "therapeutic_class": "",
                "prior_domain_label_change_count": 0,
                "prior_section_label_change_count": 0,
                "prior_any_label_change_count": 1,
                "has_prior_domain_label_change": 0,
                "target_count": 1,
                "target_evidence_count": 1,
                "bulk_tissue_exposure_score": 1.0,
                "implicated_tissue_count": 1,
                "cell_type_exposure_score": 0.5,
                "implicated_cell_type_count": 1,
                "cell_type_exposed_target_count": 1,
                "cell_type_exposure_mean_per_target": 0.5,
                "cell_type_exposure_mean_per_cell_type": 0.5,
                "cell_type_exposure_max_score": 0.5,
                "genetics_support_score": 0.7,
                "genetics_supported_target_count": 1,
                "weak_signal_score": 1.4,
                "weak_signal_event_count": 1,
                "weak_signal_report_count": 3,
            },
        ]
    ).to_csv(features_path, index=False)
    pd.DataFrame(
        [
            {
                "case_type": "true_positive",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "risk_score": 0.9,
                "case_study_caveat": "case-study candidate",
            },
            {
                "case_type": "plausible_false_positive",
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "risk_score": 0.8,
                "case_study_caveat": "case-study candidate",
            },
        ]
    ).to_csv(case_studies_path, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "risk_score": 0.9,
                "research_caveat": "not clinical guidance",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2023,
                "risk_score": 0.7,
                "research_caveat": "not clinical guidance",
            },
        ]
    ).to_csv(watchlist_path, index=False)
    pd.DataFrame(
        [
            {
                "evidence_group": "weak_signal_with_genetics",
                "weak_signal_present": True,
                "genetics_supported": True,
                "prediction_unit_count": 5,
                "future_label_change_count": 2,
                "future_label_change_rate": 0.4,
                "interpretation_caveat": "not causality",
            }
        ]
    ).to_csv(signal_genetics_path, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "target_weight": 1.0,
                "evidence_source": "demo_target_seed",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_b",
                "target_gene": "GENE2",
                "target_weight": 0.5,
                "evidence_source": "demo_target_seed",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(target_edges_path, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "tissue": "heart_left_ventricle",
                "exposure_score": 2.0,
            },
            {
                "active_ingredient": "drug_b",
                "target_gene": "GENE2",
                "safety_domain": "renal",
                "tissue": "kidney_cortex",
                "exposure_score": 1.0,
            },
        ]
    ).to_csv(bulk_tissue_exposure_path, index=False)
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
            },
            {
                "active_ingredient": "drug_b",
                "target_gene": "GENE2",
                "safety_domain": "renal",
                "cell_type": "proximal_tubule_cell",
                "target_weight": 0.5,
                "expression_value": 4.0,
                "specificity_value": 0.25,
                "atlas_name": "demo_cell_atlas",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(cell_type_exposure_path, index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "association_score": 0.8,
                "source_name": "demo_gwas_catalog",
                "source_snapshot_date": "2026-06-12",
                "supporting_phenotypes": "Cardiac arrhythmia;heart failure",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "renal",
                "association_score": 0.7,
                "source_name": "demo_open_targets",
                "source_snapshot_date": "2026-06-12",
                "supporting_phenotypes": "serum creatinine",
            },
        ]
    ).to_csv(genetics_path, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2022,
                "calendar_quarter": "2022Q4",
                "shrinkage_score": 1.7,
                "evidence_source": "demo_faers",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_a",
                "event_term": "same-year arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2023,
                "calendar_quarter": "2023Q1",
                "shrinkage_score": 2.1,
                "evidence_source": "demo_faers",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_b",
                "event_term": "acute kidney injury",
                "safety_domain": "renal",
                "signal_year": 2022,
                "calendar_quarter": "2023Q1",
                "shrinkage_score": 1.4,
                "evidence_source": "demo_faers",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(weak_signals_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_report_tables.py",
            "--label-changes",
            str(label_changes_path),
            "--metrics",
            str(metrics_path),
            "--predictions",
            str(predictions_path),
            "--features",
            str(features_path),
            "--case-studies",
            str(case_studies_path),
            "--watchlist",
            str(watchlist_path),
            "--signal-genetics-summary",
            str(signal_genetics_path),
            "--target-edges",
            str(target_edges_path),
            "--bulk-tissue-exposure",
            str(bulk_tissue_exposure_path),
            "--cell-type-exposure",
            str(cell_type_exposure_path),
            "--genetics",
            str(genetics_path),
            "--weak-signals",
            str(weak_signals_path),
            "--output-dir",
            str(output_dir),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert set(payload["written_tables"]) == {
        "case_study_counts.csv",
        "calibration_curve.csv",
        "baseline_comparison_audit.csv",
        "cell_type_exposure_heatmap.csv",
        "benchmark_split_balance.csv",
        "confounder_coverage_audit.csv",
        "confounder_stratified_performance.csv",
        "decision_curve.csv",
        "domain_review_budget.csv",
        "evidence_layer_counts.csv",
        "evidence_graph_edges.csv",
        "evidence_graph_nodes.csv",
        "evidence_graph_domain_coverage.csv",
        "evidence_graph_type_counts.csv",
        "figure_readiness_matrix.csv",
        "label_history_autocorrelation_audit.csv",
        "label_change_timeline.csv",
        "lead_time_summary.csv",
        "mechanism_evidence_gain_audit.csv",
        "model_comparison.csv",
        "model_variant_coverage_audit.csv",
        "report_table_manifest.csv",
        "section_review_budget.csv",
        "signal_genetics_conversion.csv",
        "temporal_leakage_audit.csv",
        "watchlist_by_domain.csv",
        "watchlist_evidence_support.csv",
        "watchlist_review_package.csv",
    }

    evidence_counts = pd.read_csv(output_dir / "evidence_layer_counts.csv")
    assert list(evidence_counts["evidence_layer"]) == [
        "regulatory_label_changes",
        "drug_target_edges",
        "bulk_tissue_exposure",
        "cell_type_exposure",
        "human_genetics",
        "weak_pharmacovigilance",
    ]
    by_layer = evidence_counts.set_index("evidence_layer")
    assert by_layer.loc["regulatory_label_changes", "row_count"] == 2
    assert by_layer.loc["drug_target_edges", "target_gene_count"] == 2
    assert by_layer.loc["human_genetics", "active_ingredient_count"] == 0
    assert by_layer.loc["weak_pharmacovigilance", "active_ingredient_count"] == 2
    assert evidence_counts["report_table_caveat"].str.contains("not clinical").all()

    figure_readiness = pd.read_csv(output_dir / "figure_readiness_matrix.csv")
    assert {
        "figure_id",
        "figure_title",
        "required_tables",
        "required_table_count",
        "available_table_count",
        "missing_table_count",
        "readiness_status",
        "report_table_caveat",
    }.issubset(figure_readiness.columns)
    figure_index = figure_readiness.set_index("figure_id")
    assert figure_index.loc["figure_1", "readiness_status"] == "ready"
    assert figure_index.loc["figure_5", "readiness_status"] == "ready"
    assert "model_comparison.csv" in figure_index.loc["figure_5", "required_tables"]
    assert "baseline_comparison_audit.csv" in figure_index.loc["figure_5", "required_tables"]
    assert "model_variant_coverage_audit.csv" in figure_index.loc["figure_4", "required_tables"]
    assert figure_index.loc["figure_5", "missing_table_count"] == 0
    assert figure_readiness["report_table_caveat"].str.contains("not clinical").all()

    report_table_manifest = pd.read_csv(output_dir / "report_table_manifest.csv")
    assert {
        "table_name",
        "relative_path",
        "figure_hint",
        "table_role",
        "row_count",
        "column_count",
        "report_table_caveat",
    }.issubset(report_table_manifest.columns)
    manifest_index = report_table_manifest.set_index("table_name")
    assert manifest_index.loc["model_comparison.csv", "figure_hint"] == "figures_4_5"
    assert manifest_index.loc["baseline_comparison_audit.csv", "figure_hint"] == "figure_5"
    assert manifest_index.loc["model_variant_coverage_audit.csv", "figure_hint"] == "figure_4"
    assert manifest_index.loc["figure_readiness_matrix.csv", "figure_hint"] == "all_figures"
    assert manifest_index.loc["report_table_manifest.csv", "figure_hint"] == "all_figures"
    assert manifest_index.loc["evidence_graph_domain_coverage.csv", "figure_hint"] == "figure_1"
    assert manifest_index.loc["model_comparison.csv", "row_count"] == 5
    assert manifest_index.loc["report_table_manifest.csv", "row_count"] == len(
        report_table_manifest
    )
    assert manifest_index.loc["evidence_graph_edges.csv", "column_count"] >= 10
    assert report_table_manifest["report_table_caveat"].str.contains("not clinical").all()

    graph_type_counts = pd.read_csv(output_dir / "evidence_graph_type_counts.csv")
    assert {
        "graph_element",
        "element_type",
        "element_count",
        "report_table_caveat",
    }.issubset(graph_type_counts.columns)
    graph_type_index = graph_type_counts.set_index(["graph_element", "element_type"])
    assert graph_type_index.loc[("node_type", "time_bin"), "element_count"] == 4
    assert graph_type_index.loc[("node_type", "genetic_phenotype"), "element_count"] == 3
    assert graph_type_index.loc[("edge_type", "observed_in_time_bin"), "element_count"] == 5
    assert graph_type_index.loc[("edge_type", "targets"), "element_count"] == 2
    assert graph_type_counts["report_table_caveat"].str.contains("not clinical").all()

    graph_domain_coverage = pd.read_csv(output_dir / "evidence_graph_domain_coverage.csv")
    assert {
        "safety_domain",
        "edge_count",
        "active_ingredient_count",
        "target_count",
        "cell_type_count",
        "genetic_phenotype_count",
        "weak_signal_count",
        "label_section_count",
        "time_bin_count",
        "evidence_layer_count",
        "report_table_caveat",
    }.issubset(graph_domain_coverage.columns)
    graph_domain_index = graph_domain_coverage.set_index("safety_domain")
    assert graph_domain_index.loc["cardiac", "active_ingredient_count"] == 1
    assert graph_domain_index.loc["cardiac", "target_count"] == 1
    assert graph_domain_index.loc["cardiac", "cell_type_count"] == 1
    assert graph_domain_index.loc["cardiac", "genetic_phenotype_count"] == 2
    assert graph_domain_index.loc["cardiac", "weak_signal_count"] == 2
    assert graph_domain_index.loc["cardiac", "label_section_count"] == 1
    assert graph_domain_index.loc["cardiac", "time_bin_count"] == 3
    assert graph_domain_coverage["report_table_caveat"].str.contains("not clinical").all()

    graph_nodes = pd.read_csv(output_dir / "evidence_graph_nodes.csv")
    assert {
        "node_id",
        "node_type",
        "node_label",
        "evidence_layer_count",
        "report_table_caveat",
    }.issubset(graph_nodes.columns)
    assert "drug:drug_a" in set(graph_nodes["node_id"])
    assert "target:GENE1" in set(graph_nodes["node_id"])
    assert "cell_type:cardiomyocyte" in set(graph_nodes["node_id"])
    assert "genetic_phenotype:Cardiac arrhythmia" in set(graph_nodes["node_id"])
    assert "genetic_phenotype:heart failure" in set(graph_nodes["node_id"])
    assert "safety_domain:cardiac" in set(graph_nodes["node_id"])
    assert "label_section:warnings_and_precautions" in set(graph_nodes["node_id"])
    assert "time_bin:2021" in set(graph_nodes["node_id"])
    assert "time_bin:2022" in set(graph_nodes["node_id"])
    assert graph_nodes["report_table_caveat"].str.contains("not clinical").all()

    graph_edges = pd.read_csv(output_dir / "evidence_graph_edges.csv")
    assert {
        "source_node_id",
        "source_node_type",
        "target_node_id",
        "target_node_type",
        "edge_type",
        "evidence_layer",
        "active_ingredient",
        "safety_domain",
        "label_section",
        "source_name",
        "source_snapshot_date",
        "report_table_caveat",
    }.issubset(graph_edges.columns)
    edge_pairs = set(
        zip(
            graph_edges["source_node_id"],
            graph_edges["target_node_id"],
            graph_edges["edge_type"],
            graph_edges["evidence_layer"],
        )
    )
    assert ("drug:drug_a", "target:GENE1", "targets", "drug_target_edges") in edge_pairs
    drug_target_edge = graph_edges[
        (graph_edges["source_node_id"] == "drug:drug_a")
        & (graph_edges["target_node_id"] == "target:GENE1")
        & (graph_edges["edge_type"] == "targets")
        & (graph_edges["evidence_layer"] == "drug_target_edges")
    ].iloc[0]
    assert drug_target_edge["source_name"] == "demo_target_seed"
    assert drug_target_edge["source_snapshot_date"] == "2026-06-12"
    assert (
        "target:GENE1",
        "cell_type:cardiomyocyte",
        "expressed_in",
        "cell_type_exposure",
    ) in edge_pairs
    cell_type_edge = graph_edges[
        (graph_edges["source_node_id"] == "target:GENE1")
        & (graph_edges["target_node_id"] == "cell_type:cardiomyocyte")
        & (graph_edges["edge_type"] == "expressed_in")
        & (graph_edges["evidence_layer"] == "cell_type_exposure")
    ].iloc[0]
    assert cell_type_edge["source_name"] == "demo_cell_atlas"
    assert cell_type_edge["source_snapshot_date"] == "2026-06-12"
    assert (
        "target:GENE1",
        "safety_domain:cardiac",
        "genetically_associated_with",
        "human_genetics",
    ) in edge_pairs
    genetics_edge = graph_edges[
        (graph_edges["source_node_id"] == "target:GENE1")
        & (graph_edges["target_node_id"] == "safety_domain:cardiac")
        & (graph_edges["edge_type"] == "genetically_associated_with")
        & (graph_edges["evidence_layer"] == "human_genetics")
    ].iloc[0]
    assert genetics_edge["source_name"] == "demo_gwas_catalog"
    assert genetics_edge["source_snapshot_date"] == "2026-06-12"
    assert (
        "target:GENE1",
        "genetic_phenotype:Cardiac arrhythmia",
        "genetically_associated_with",
        "human_genetics",
    ) in edge_pairs
    assert (
        "genetic_phenotype:Cardiac arrhythmia",
        "safety_domain:cardiac",
        "maps_to_safety_domain",
        "human_genetics",
    ) in edge_pairs
    assert (
        "drug:drug_a",
        "weak_signal:arrhythmia",
        "reported_with",
        "weak_pharmacovigilance",
    ) in edge_pairs
    weak_signal_edge = graph_edges[
        (graph_edges["source_node_id"] == "drug:drug_a")
        & (graph_edges["target_node_id"] == "weak_signal:arrhythmia")
        & (graph_edges["edge_type"] == "reported_with")
        & (graph_edges["evidence_layer"] == "weak_pharmacovigilance")
    ].iloc[0]
    assert weak_signal_edge["source_name"] == "demo_faers"
    assert weak_signal_edge["source_snapshot_date"] == "2026-06-12"
    assert (
        "weak_signal:arrhythmia",
        "time_bin:2022",
        "observed_in_time_bin",
        "weak_pharmacovigilance",
    ) in edge_pairs
    assert (
        "drug:drug_a",
        "label_section:warnings_and_precautions",
        "label_changed_in",
        "regulatory_label_changes",
    ) in edge_pairs
    assert (
        "label_section:warnings_and_precautions",
        "time_bin:2021",
        "observed_in_time_bin",
        "regulatory_label_changes",
    ) in edge_pairs
    assert graph_edges["report_table_caveat"].str.contains("not clinical").all()

    autocorrelation = pd.read_csv(output_dir / "label_history_autocorrelation_audit.csv")
    by_split = autocorrelation.set_index("split")
    assert by_split.loc["test", "label_history_average_precision"] == 0.45
    assert by_split.loc["test", "full_evidence_average_precision"] == 0.55
    assert by_split.loc["test", "average_precision_delta"] == 0.10
    assert by_split.loc["test", "label_history_time_dependent_auroc"] == 0.5
    assert by_split.loc["test", "time_dependent_auroc_delta"] == 0.25
    assert autocorrelation["audit_caveat"].str.contains("not proof").all()

    mechanism_gain = pd.read_csv(output_dir / "mechanism_evidence_gain_audit.csv")
    by_split = mechanism_gain.set_index("split")
    assert by_split.loc["test", "label_history_average_precision"] == 0.45
    assert by_split.loc["test", "mechanism_evidence_average_precision"] == 0.50
    assert by_split.loc["test", "full_evidence_average_precision"] == 0.55
    assert by_split.loc["test", "mechanism_vs_label_history_ap_delta"] == 0.05
    assert by_split.loc["test", "full_vs_mechanism_ap_delta"] == 0.05
    assert by_split.loc["test", "mechanism_vs_label_history_auroc_delta"] == 0.20
    assert mechanism_gain["audit_caveat"].str.contains("not proof").all()

    baseline_audit = pd.read_csv(output_dir / "baseline_comparison_audit.csv")
    assert {
        "split",
        "model_variant",
        "sample_count",
        "positive_count",
        "average_precision",
        "time_dependent_auroc",
        "ap_delta_vs_therapeutic_class",
        "ap_delta_vs_label_history",
        "auroc_delta_vs_therapeutic_class",
        "auroc_delta_vs_label_history",
        "audit_caveat",
    }.issubset(baseline_audit.columns)
    baseline_index = baseline_audit.set_index(["split", "model_variant"])
    assert baseline_index.loc[("test", "therapeutic_class"), "average_precision"] == 0.35
    assert baseline_index.loc[("test", "label_history"), "ap_delta_vs_therapeutic_class"] == 0.10
    assert baseline_index.loc[("test", "mechanism_evidence"), "ap_delta_vs_label_history"] == 0.05
    assert baseline_index.loc[("test", "full_evidence"), "ap_delta_vs_therapeutic_class"] == 0.20
    assert (
        baseline_index.loc[("test", "full_evidence"), "auroc_delta_vs_therapeutic_class"]
        == 0.30
    )
    assert baseline_audit["audit_caveat"].str.contains("not proof").all()

    coverage_audit = pd.read_csv(output_dir / "model_variant_coverage_audit.csv")
    assert {
        "model_variant",
        "expected_role",
        "present",
        "metric_row_count",
        "split_count",
        "audit_status",
        "audit_caveat",
    }.issubset(coverage_audit.columns)
    coverage_index = coverage_audit.set_index("model_variant")
    assert bool(coverage_index.loc["label_history", "present"]) is True
    assert coverage_index.loc["label_history", "audit_status"] == "present_with_evidence"
    assert coverage_index.loc["label_history", "metric_row_count"] == 1
    assert coverage_index.loc["therapeutic_class", "audit_status"] == "present_with_evidence"
    assert bool(coverage_index.loc["bulk_tissue", "present"]) is False
    assert coverage_index.loc["bulk_tissue", "audit_status"] == "missing_model_variant"
    assert bool(coverage_index.loc["full_evidence", "present"]) is True
    assert coverage_index.loc["full_evidence", "audit_status"] == "present_with_evidence"
    assert coverage_audit["audit_caveat"].str.contains("not proof").all()

    split_balance = pd.read_csv(output_dir / "benchmark_split_balance.csv")
    by_split = split_balance.set_index("split")
    assert list(split_balance["split"]) == ["validation", "test"]
    assert by_split.loc["test", "prediction_unit_count"] == 3
    assert by_split.loc["test", "positive_count"] == 2
    assert by_split.loc["test", "positive_rate"] == 2 / 3
    assert by_split.loc["validation", "positive_rate"] == 0.0
    assert by_split.loc["validation", "min_index_year"] == 2022
    assert by_split.loc["test", "active_ingredient_count"] == 3
    assert split_balance["report_table_caveat"].str.contains("not clinical").all()

    domain_budget = pd.read_csv(output_dir / "domain_review_budget.csv")
    budget_row = domain_budget[
        (domain_budget["model_variant"] == "full_evidence")
        & (domain_budget["split"] == "test")
        & (domain_budget["safety_domain"] == "cardiac")
    ].iloc[0]
    assert budget_row["domain_unit_count"] == 3
    assert budget_row["domain_positive_count"] == 2
    assert budget_row["reviewed_count"] == 3
    assert budget_row["true_positive_at_k"] == 2
    assert budget_row["precision_at_k"] == 2 / 3
    assert budget_row["recall_at_k"] == 1.0
    assert budget_row["number_needed_to_review"] == 1.5
    assert domain_budget["report_table_caveat"].str.contains("not clinical").all()

    section_budget = pd.read_csv(output_dir / "section_review_budget.csv")
    section_row = section_budget[
        (section_budget["model_variant"] == "full_evidence")
        & (section_budget["split"] == "test")
        & (section_budget["label_section"] == "warnings_and_precautions")
    ].iloc[0]
    assert section_row["section_unit_count"] == 3
    assert section_row["section_positive_count"] == 2
    assert section_row["reviewed_count"] == 3
    assert section_row["true_positive_at_k"] == 2
    assert section_row["precision_at_k"] == 2 / 3
    assert section_row["recall_at_k"] == 1.0
    assert section_row["number_needed_to_review"] == 1.5
    assert section_budget["report_table_caveat"].str.contains("not clinical").all()

    leakage_audit = pd.read_csv(output_dir / "temporal_leakage_audit.csv")
    by_check = leakage_audit.set_index("audit_check")
    assert by_check.loc["label_history_pre_index", "violating_unit_count"] == 1
    assert by_check.loc["weak_signal_pre_index", "violating_unit_count"] == 1
    assert by_check.loc["weak_signal_pre_index", "max_year_over_index"] == 2
    assert leakage_audit["audit_caveat"].str.contains("not proof").all()

    confounder_audit = pd.read_csv(output_dir / "confounder_coverage_audit.csv")
    by_confounder = confounder_audit.set_index("confounder")
    assert by_confounder.loc["therapeutic_class", "expected_column"] == "therapeutic_class"
    assert bool(by_confounder.loc["therapeutic_class", "available"]) is True
    assert by_confounder.loc["therapeutic_class", "prediction_unit_count"] == 2
    assert by_confounder.loc["therapeutic_class", "populated_count"] == 1
    assert by_confounder.loc["therapeutic_class", "distinct_value_count"] == 1
    assert by_confounder.loc["therapeutic_class", "readiness_status"] == "available_partial"
    assert bool(by_confounder.loc["indication", "available"]) is False
    assert by_confounder.loc["indication", "readiness_status"] == "missing"
    assert confounder_audit["audit_caveat"].str.contains("not proof").all()

    confounder_performance = pd.read_csv(output_dir / "confounder_stratified_performance.csv")
    therapeutic_rows = confounder_performance[
        confounder_performance["confounder"] == "therapeutic_class"
    ]
    assert set(therapeutic_rows["confounder_value"]) == {"C01"}
    full_c01 = therapeutic_rows[
        (therapeutic_rows["model_variant"] == "full_evidence")
        & (therapeutic_rows["split"] == "test")
        & (therapeutic_rows["confounder_value"] == "C01")
    ].iloc[0]
    assert full_c01["prediction_unit_count"] == 1
    assert full_c01["positive_count"] == 1
    assert full_c01["positive_rate"] == 1.0
    assert full_c01["mean_risk_score"] == 0.9
    assert full_c01["average_precision"] == 1.0
    assert full_c01["audit_status"] == "within_confounder_summary"
    target_c01 = therapeutic_rows[
        (therapeutic_rows["model_variant"] == "target")
        & (therapeutic_rows["split"] == "test")
        & (therapeutic_rows["confounder_value"] == "C01")
    ].iloc[0]
    assert target_c01["mean_risk_score"] == 0.6
    assert confounder_performance["audit_caveat"].str.contains("not proof").all()

    timeline = pd.read_csv(output_dir / "label_change_timeline.csv")
    assert list(timeline["change_year"]) == [2021, 2024]
    assert set(timeline["label_change_count"]) == {1}

    model_comparison = pd.read_csv(output_dir / "model_comparison.csv")
    assert list(model_comparison["model_variant"]) == [
        "label_history",
        "therapeutic_class",
        "target",
        "mechanism_evidence",
        "full_evidence",
    ]
    assert "time_dependent_auroc" in model_comparison.columns
    assert model_comparison.loc[4, "time_dependent_auroc"] == 0.75
    assert "decision_curve_net_benefit" in model_comparison.columns
    assert model_comparison.loc[4, "decision_curve_net_benefit"] == 0.2
    assert model_comparison["report_table_caveat"].str.contains("not clinical").all()

    calibration_curve = pd.read_csv(output_dir / "calibration_curve.csv")
    full_test_bins = calibration_curve[
        (calibration_curve["model_variant"] == "full_evidence")
        & (calibration_curve["split"] == "test")
    ].sort_values("risk_bin_lower")
    assert list(full_test_bins["risk_bin_lower"]) == [0.0, 0.8]
    assert list(full_test_bins["risk_bin_upper"]) == [0.2, 1.0]
    low_bin = full_test_bins.iloc[0]
    high_bin = full_test_bins.iloc[1]
    assert low_bin["sample_count"] == 1
    assert low_bin["positive_count"] == 1
    assert low_bin["mean_predicted_risk"] == 0.1
    assert low_bin["observed_event_rate"] == 1.0
    assert high_bin["sample_count"] == 2
    assert high_bin["positive_count"] == 1
    assert high_bin["mean_predicted_risk"] == 0.85
    assert high_bin["observed_event_rate"] == 0.5
    assert calibration_curve["report_table_caveat"].str.contains("not clinical").all()

    decision_curve = pd.read_csv(output_dir / "decision_curve.csv")
    decision_row = decision_curve[
        (decision_curve["model_variant"] == "full_evidence")
        & (decision_curve["split"] == "test")
        & (decision_curve["decision_threshold"] == 0.5)
    ].iloc[0]
    assert decision_row["sample_count"] == 3
    assert decision_row["positive_count"] == 2
    assert decision_row["selected_count"] == 2
    assert decision_row["true_positive_count"] == 1
    assert decision_row["false_positive_count"] == 1
    assert decision_row["net_benefit"] == 0.0
    assert abs(decision_row["treat_all_net_benefit"] - (1 / 3)) < 1e-10
    assert decision_row["treat_none_net_benefit"] == 0.0
    assert decision_curve["report_table_caveat"].str.contains("not clinical").all()

    lead_time = pd.read_csv(output_dir / "lead_time_summary.csv")
    lead_row = lead_time[
        (lead_time["model_variant"] == "full_evidence")
        & (lead_time["split"] == "test")
    ].iloc[0]
    assert lead_row["sample_count"] == 3
    assert lead_row["positive_count"] == 2
    assert lead_row["observed_positive_count"] == 2
    assert lead_row["median_lead_time_years"] == 1.5
    assert lead_row["min_lead_time_years"] == 1.0
    assert lead_row["max_lead_time_years"] == 2.0
    assert lead_row["review_budget_k"] == 10
    assert lead_row["reviewed_count"] == 3
    assert lead_row["captured_observed_positive_at_k"] == 2
    assert lead_row["median_captured_lead_time_years"] == 1.5
    assert lead_time["report_table_caveat"].str.contains("not clinical").all()

    case_counts = pd.read_csv(output_dir / "case_study_counts.csv")
    assert set(case_counts["case_type"]) == {"true_positive", "plausible_false_positive"}

    watchlist_by_domain = pd.read_csv(output_dir / "watchlist_by_domain.csv")
    assert watchlist_by_domain.loc[0, "watchlist_entry_count"] == 1
    assert "max_risk_score" in watchlist_by_domain.columns

    watchlist_support = pd.read_csv(output_dir / "watchlist_evidence_support.csv")
    drug_a_support = watchlist_support[
        (watchlist_support["active_ingredient"] == "drug_a")
        & (watchlist_support["safety_domain"] == "cardiac")
    ].iloc[0]
    assert drug_a_support["target_gene_count"] == 1
    assert drug_a_support["cell_type_count"] == 1
    assert drug_a_support["genetics_supported_target_count"] == 1
    assert drug_a_support["weak_signal_event_count"] == 1
    assert drug_a_support["weak_signal_events"] == "arrhythmia"
    assert drug_a_support["source_timestamp_count"] == 2
    assert (
        drug_a_support["source_timestamps"]
        == "genetics:demo_gwas_catalog (snapshot=2026-06-12);"
        "weak_signal:demo_faers (snapshot=2026-06-12)"
    )
    assert drug_a_support["evidence_layer_count"] == 4
    assert drug_a_support["evidence_support_status"] == "complete_mechanistic_support"
    drug_b_support = watchlist_support[
        (watchlist_support["active_ingredient"] == "drug_b")
        & (watchlist_support["safety_domain"] == "renal")
    ].iloc[0]
    assert drug_b_support["evidence_layer_count"] == 4
    assert watchlist_support["report_table_caveat"].str.contains("not clinical").all()

    watchlist_review = pd.read_csv(output_dir / "watchlist_review_package.csv")
    drug_a_review = watchlist_review[
        (watchlist_review["active_ingredient"] == "drug_a")
        & (watchlist_review["safety_domain"] == "cardiac")
    ].iloc[0]
    assert drug_a_review["review_rank"] == 1
    assert drug_a_review["review_priority"] == "high_priority_review"
    assert drug_a_review["evidence_support_status"] == "complete_mechanistic_support"
    assert drug_a_review["evidence_layer_count"] == 4
    assert drug_a_review["source_timestamp_count"] == 2
    assert "genetics:demo_gwas_catalog (snapshot=2026-06-12)" in drug_a_review[
        "source_timestamps"
    ]
    assert "weak_signal:demo_faers (snapshot=2026-06-12)" in drug_a_review[
        "source_timestamps"
    ]
    assert "GENE1" in drug_a_review["mechanism_summary"]
    assert "cardiomyocyte" in drug_a_review["mechanism_summary"]
    assert "arrhythmia" in drug_a_review["mechanism_summary"]
    assert drug_a_review["recommended_review_action"] == "manual_pharmacovigilance_review"
    assert "drug_a" in drug_a_review["research_question"]
    drug_b_review = watchlist_review[
        (watchlist_review["active_ingredient"] == "drug_b")
        & (watchlist_review["safety_domain"] == "renal")
    ].iloc[0]
    assert drug_b_review["review_priority"] == "standard_priority_review"
    assert watchlist_review["review_caveat"].str.contains("not clinical").all()

    signal_conversion = pd.read_csv(output_dir / "signal_genetics_conversion.csv")
    assert signal_conversion.loc[0, "evidence_group"] == "weak_signal_with_genetics"
    assert signal_conversion["report_table_caveat"].str.contains("not causality").all()

    heatmap = pd.read_csv(output_dir / "cell_type_exposure_heatmap.csv")
    assert list(heatmap["active_ingredient"]) == ["drug_a", "drug_b"]
    assert "exposure_score" in heatmap.columns
    assert heatmap.loc[0, "exposure_score"] == 2.5
    assert heatmap["report_table_caveat"].str.contains("not clinical").all()
