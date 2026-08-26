import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_prepared_pipeline_smoke_builds_metrics_from_seed_tables(tmp_path: Path) -> None:
    label_changes = tmp_path / "label_changes.csv"
    outcomes = tmp_path / "prepared" / "outcomes.csv"
    features = tmp_path / "prepared" / "features.csv"
    output_dir = tmp_path / "outputs"
    target_edges = tmp_path / "target_edges.csv"
    tissue_expression = tmp_path / "tissue_expression.csv"
    bulk_tissue_exposure = tmp_path / "bulk_tissue_exposure.csv"
    cell_expression = tmp_path / "cell_expression.csv"
    cell_type_exposure = tmp_path / "cell_type_exposure.csv"
    raw_genetics = tmp_path / "raw_genetics.csv"
    genetics = tmp_path / "genetics.csv"
    raw_weak_signals = tmp_path / "raw_weak_signals.csv"
    weak_signals = tmp_path / "weak_signals.csv"
    confounders = tmp_path / "confounders.csv"

    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2021-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(label_changes, index=False)
    pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 1.0},
            {"active_ingredient": "drug_b", "target_gene": "GENE2", "target_weight": 1.0},
            {"active_ingredient": "drug_c", "target_gene": "GENE3", "target_weight": 0.1},
            {"active_ingredient": "drug_d", "target_gene": "GENE4", "target_weight": 0.1},
        ]
    ).to_csv(target_edges, index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "tissue": "heart_left_ventricle",
                "expression_value": 8.0,
                "specificity_value": 0.25,
                "atlas_name": "manual_bulk_tissue_atlas",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "cardiac",
                "tissue": "heart_atrial_appendage",
                "expression_value": 6.0,
                "specificity_value": 0.2,
                "atlas_name": "manual_bulk_tissue_atlas",
            },
        ]
    ).to_csv(tissue_expression, index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "expression_value": 5.0,
                "specificity_value": 0.5,
                "atlas_name": "manual_pilot_atlas",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "expression_value": 4.0,
                "specificity_value": 0.5,
                "atlas_name": "manual_pilot_atlas",
            },
        ]
    ).to_csv(cell_expression, index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "phenotype": "cardiac arrhythmia",
                "evidence_type": "gwas",
                "association_score": 0.8,
                "source_name": "gwas_catalog",
            },
            {
                "target_gene": "GENE2",
                "phenotype": "heart failure",
                "evidence_type": "phewas",
                "association_score": 0.7,
                "source_name": "open_targets_genetics",
            },
        ]
    ).to_csv(raw_genetics, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "arrhythmia",
                "safety_domain": "cardiac",
                "calendar_quarter": "2019Q4",
                "report_count": 12,
                "background_count": 1000,
                "disproportionality_score": 2.2,
                "shrinkage_score": 1.7,
            },
            {
                "active_ingredient": "drug_b",
                "event_term": "heart failure",
                "safety_domain": "cardiac",
                "calendar_quarter": "2022Q4",
                "report_count": 8,
                "background_count": 900,
                "disproportionality_score": 2.0,
                "shrinkage_score": 1.5,
            },
        ]
    ).to_csv(raw_weak_signals, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "therapeutic_class": "C01",
                "indication": "arrhythmia",
                "drug_age_years": 10,
                "label_length_chars": 12000,
                "active_ingredient_family": "family_alpha",
            },
            {
                "active_ingredient": "drug_b",
                "therapeutic_class": "C01",
                "indication": "heart failure",
                "drug_age_years": 7,
                "label_length_chars": 11500,
                "active_ingredient_family": "family_alpha",
            },
            {
                "active_ingredient": "drug_c",
                "therapeutic_class": "A05",
                "indication": "cholestasis",
                "drug_age_years": 5,
                "label_length_chars": 9000,
                "active_ingredient_family": "family_beta",
            },
            {
                "active_ingredient": "drug_d",
                "therapeutic_class": "C03",
                "indication": "edema",
                "drug_age_years": 3,
                "label_length_chars": 8000,
                "active_ingredient_family": "family_gamma",
            },
        ]
    ).to_csv(confounders, index=False)

    build_outcomes = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_outcomes.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--label-changes",
            str(label_changes),
            "--active-ingredients",
            "drug_a,drug_b,drug_c,drug_d",
            "--index-years",
            "2020,2023",
            "--horizons",
            "1",
            "--label-sections",
            "warnings_and_precautions",
            "--safety-domains",
            "cardiac",
            "--output-outcomes",
            str(outcomes),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_outcomes.returncode == 0

    build_bulk_tissue = subprocess.run(
        [
            sys.executable,
            "scripts/build_bulk_tissue_exposure_seed.py",
            "--target-edges",
            str(target_edges),
            "--tissue-expression",
            str(tissue_expression),
            "--output-bulk-tissue-exposure",
            str(bulk_tissue_exposure),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_bulk_tissue.returncode == 0

    build_exposure = subprocess.run(
        [
            sys.executable,
            "scripts/build_cell_type_exposure_seed.py",
            "--target-edges",
            str(target_edges),
            "--cell-expression",
            str(cell_expression),
            "--output-cell-type-exposure",
            str(cell_type_exposure),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_exposure.returncode == 0

    build_genetics = subprocess.run(
        [
            sys.executable,
            "scripts/build_genetics_seed.py",
            "--raw-genetics",
            str(raw_genetics),
            "--output-genetics",
            str(genetics),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_genetics.returncode == 0

    build_weak_signals = subprocess.run(
        [
            sys.executable,
            "scripts/build_weak_signals.py",
            "--raw-weak-signals",
            str(raw_weak_signals),
            "--output-weak-signals",
            str(weak_signals),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_weak_signals.returncode == 0

    build_features = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_features.py",
            "--outcomes",
            str(outcomes),
            "--label-changes",
            str(label_changes),
            "--target-edges",
            str(target_edges),
            "--bulk-tissue-exposure",
            str(bulk_tissue_exposure),
            "--cell-type-exposure",
            str(cell_type_exposure),
            "--genetics",
            str(genetics),
            "--weak-signals",
            str(weak_signals),
            "--confounders",
            str(confounders),
            "--output-features",
            str(features),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_features.returncode == 0
    feature_frame = pd.read_csv(features)
    assert feature_frame["prior_domain_label_change_count"].max() > 0
    assert feature_frame["bulk_tissue_exposure_score"].max() > 0
    assert feature_frame["cell_type_exposure_score"].max() > 0
    assert feature_frame["genetics_support_score"].max() > 0
    assert feature_frame["weak_signal_score"].max() > 0
    assert "max_prior_label_change_year" in feature_frame.columns
    assert "max_weak_signal_year" in feature_frame.columns
    assert "therapeutic_class" in feature_frame.columns
    assert "therapeutic_class_code" in feature_frame.columns
    assert feature_frame["therapeutic_class_code"].max() > 0
    prior_years = feature_frame["max_prior_label_change_year"].dropna()
    weak_signal_years = feature_frame["max_weak_signal_year"].dropna()
    assert (prior_years < feature_frame.loc[prior_years.index, "index_year"]).all()
    assert (weak_signal_years < feature_frame.loc[weak_signal_years.index, "index_year"]).all()

    run_pilot = subprocess.run(
        [
            sys.executable,
            "scripts/run_pilot.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--prepared-dir",
            str(outcomes.parent),
            "--output-dir",
            str(output_dir),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert run_pilot.returncode == 0
    metrics = pd.read_csv(output_dir / "metrics.csv")
    assert {
        "calibration_slope",
        "decision_curve_threshold",
        "decision_curve_net_benefit",
        "median_lead_time_years",
        "time_dependent_auroc",
        "sample_count",
        "positive_count",
    }.issubset(metrics.columns)
    assert metrics["sample_count"].notna().all()
    assert metrics["positive_count"].notna().all()
    assert set(metrics["model_variant"]) >= {
        "label_history",
        "therapeutic_class",
        "target",
        "bulk_tissue",
        "cell_type",
        "genetics",
        "weak_signal",
        "mechanism_evidence",
        "full_evidence",
    }
    predictions = pd.read_csv(output_dir / "predictions.csv")
    assert set(predictions["model_variant"]) >= {
        "label_history",
        "therapeutic_class",
        "mechanism_evidence",
        "full_evidence",
    }

    signal_genetics_summary = output_dir / "signal_genetics_summary.csv"
    build_signal_genetics_summary = subprocess.run(
        [
            sys.executable,
            "scripts/summarize_signal_genetics.py",
            "--outcomes",
            str(outcomes),
            "--features",
            str(features),
            "--output-summary",
            str(signal_genetics_summary),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_signal_genetics_summary.returncode == 0
    signal_genetics_frame = pd.read_csv(signal_genetics_summary)
    assert "weak_signal_with_genetics" in set(signal_genetics_frame["evidence_group"])
    assert signal_genetics_frame["interpretation_caveat"].str.contains("not causality").all()

    case_studies = output_dir / "case_studies.csv"
    build_case_studies = subprocess.run(
        [
            sys.executable,
            "scripts/make_case_studies.py",
            "--predictions",
            str(output_dir / "predictions.csv"),
            "--model-variant",
            "full_evidence",
            "--split",
            "test",
            "--per-type",
            "2",
            "--output-case-studies",
            str(case_studies),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_case_studies.returncode == 0
    case_study_frame = pd.read_csv(case_studies)
    assert set(case_study_frame["case_type"]).intersection(
        {"true_positive", "plausible_false_positive", "false_negative"}
    )
    assert case_study_frame["case_study_caveat"].str.contains("candidate").all()

    watchlist = output_dir / "watchlist.csv"
    build_watchlist = subprocess.run(
        [
            sys.executable,
            "scripts/make_watchlist.py",
            "--predictions",
            str(output_dir / "predictions.csv"),
            "--model-variant",
            "full_evidence",
            "--split",
            "test",
            "--top-n",
            "3",
            "--output-watchlist",
            str(watchlist),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_watchlist.returncode == 0
    watchlist_frame = pd.read_csv(watchlist)
    assert len(watchlist_frame) <= 3
    assert watchlist_frame["research_caveat"].str.contains("not clinical").all()

    evidence_cards = output_dir / "evidence_cards"
    evidence_card_manifest = output_dir / "evidence_card_manifest.csv"
    build_cards = subprocess.run(
        [
            sys.executable,
            "scripts/make_evidence_cards.py",
            "--predictions",
            str(watchlist),
            "--target-edges",
            str(target_edges),
            "--cell-type-exposure",
            str(cell_type_exposure),
            "--genetics",
            str(genetics),
            "--weak-signals",
            str(weak_signals),
            "--output-dir",
            str(evidence_cards),
            "--output-manifest",
            str(evidence_card_manifest),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_cards.returncode == 0
    assert evidence_card_manifest.exists()
    card_paths = list(evidence_cards.glob("*.json"))
    assert len(card_paths) == len(watchlist_frame)
    evidence_card_manifest_frame = pd.read_csv(evidence_card_manifest)
    assert len(evidence_card_manifest_frame) == len(watchlist_frame)
    assert evidence_card_manifest_frame["evidence_layer_count"].max() > 0
    cards = [json.loads(path.read_text(encoding="utf-8")) for path in card_paths]
    assert any(card["supporting_targets"] for card in cards)

    report_tables = output_dir / "report_tables"
    build_report_tables = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_report_tables.py",
            "--label-changes",
            str(label_changes),
            "--metrics",
            str(output_dir / "metrics.csv"),
            "--predictions",
            str(output_dir / "predictions.csv"),
            "--features",
            str(features),
            "--case-studies",
            str(case_studies),
            "--watchlist",
            str(watchlist),
            "--signal-genetics-summary",
            str(signal_genetics_summary),
            "--target-edges",
            str(target_edges),
            "--bulk-tissue-exposure",
            str(bulk_tissue_exposure),
            "--cell-type-exposure",
            str(cell_type_exposure),
            "--genetics",
            str(genetics),
            "--weak-signals",
            str(weak_signals),
            "--output-dir",
            str(report_tables),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert build_report_tables.returncode == 0
    assert (report_tables / "evidence_layer_counts.csv").exists()
    assert (report_tables / "label_history_autocorrelation_audit.csv").exists()
    assert (report_tables / "mechanism_evidence_gain_audit.csv").exists()
    assert (report_tables / "baseline_comparison_audit.csv").exists()
    assert (report_tables / "model_variant_coverage_audit.csv").exists()
    assert (report_tables / "model_comparison.csv").exists()
    assert (report_tables / "label_change_timeline.csv").exists()
    assert (report_tables / "cell_type_exposure_heatmap.csv").exists()
    assert (report_tables / "evidence_graph_nodes.csv").exists()
    assert (report_tables / "evidence_graph_edges.csv").exists()
    assert (report_tables / "evidence_graph_domain_coverage.csv").exists()
    assert (report_tables / "evidence_graph_type_counts.csv").exists()
    evidence_graph_nodes = pd.read_csv(report_tables / "evidence_graph_nodes.csv")
    evidence_graph_edges = pd.read_csv(report_tables / "evidence_graph_edges.csv")
    evidence_graph_domain_coverage = pd.read_csv(
        report_tables / "evidence_graph_domain_coverage.csv"
    )
    evidence_graph_type_counts = pd.read_csv(report_tables / "evidence_graph_type_counts.csv")
    assert "cardiac" in set(evidence_graph_domain_coverage["safety_domain"])
    assert evidence_graph_domain_coverage["target_count"].max() > 0
    assert evidence_graph_domain_coverage["time_bin_count"].max() > 0
    assert {"node_type", "edge_type"}.issubset(
        set(evidence_graph_type_counts["graph_element"])
    )
    assert "element_count" in evidence_graph_type_counts.columns
    assert "genetic_phenotype" in set(evidence_graph_nodes["node_type"])
    assert "time_bin" in set(evidence_graph_nodes["node_type"])
    assert {"targets", "expressed_in"}.issubset(set(evidence_graph_edges["edge_type"]))
    phenotype_edges = evidence_graph_edges[
        evidence_graph_edges["target_node_type"] == "genetic_phenotype"
    ]
    assert not phenotype_edges.empty
    assert set(phenotype_edges["edge_type"]) == {"genetically_associated_with"}
    time_edges = evidence_graph_edges[evidence_graph_edges["target_node_type"] == "time_bin"]
    assert not time_edges.empty
    assert set(time_edges["edge_type"]) == {"observed_in_time_bin"}
    assert {
        "regulatory_label_changes",
        "weak_pharmacovigilance",
    }.issubset(set(time_edges["evidence_layer"]))
    assert evidence_graph_edges["report_table_caveat"].str.contains("not clinical").all()
    assert (report_tables / "temporal_leakage_audit.csv").exists()
    assert (report_tables / "benchmark_split_balance.csv").exists()
    assert (report_tables / "domain_review_budget.csv").exists()
    assert (report_tables / "section_review_budget.csv").exists()
    assert (report_tables / "calibration_curve.csv").exists()
    assert (report_tables / "decision_curve.csv").exists()
    assert (report_tables / "lead_time_summary.csv").exists()
    assert (report_tables / "confounder_coverage_audit.csv").exists()
    assert (report_tables / "confounder_stratified_performance.csv").exists()
    assert (report_tables / "figure_readiness_matrix.csv").exists()
    assert (report_tables / "report_table_manifest.csv").exists()
    figure_readiness = pd.read_csv(report_tables / "figure_readiness_matrix.csv")
    assert set(figure_readiness["figure_id"]) == {
        "figure_1",
        "figure_2",
        "figure_3",
        "figure_4",
        "figure_5",
        "figure_6",
        "figure_7",
    }
    assert set(figure_readiness["readiness_status"]) == {"ready"}
    report_table_manifest = pd.read_csv(report_tables / "report_table_manifest.csv")
    assert {
        "evidence_graph_domain_coverage.csv",
        "baseline_comparison_audit.csv",
        "model_variant_coverage_audit.csv",
        "model_comparison.csv",
    }.issubset(set(report_table_manifest["table_name"]))
    assert report_table_manifest["row_count"].notna().all()
    assert report_table_manifest["report_table_caveat"].str.contains("not clinical").all()
    confounder_performance = pd.read_csv(report_tables / "confounder_stratified_performance.csv")
    assert "confounder" in confounder_performance.columns
    assert confounder_performance["audit_caveat"].str.contains("not proof").all()
    assert (report_tables / "watchlist_evidence_support.csv").exists()
    assert (report_tables / "watchlist_review_package.csv").exists()
    watchlist_review_package = pd.read_csv(report_tables / "watchlist_review_package.csv")
    assert "review_priority" in watchlist_review_package.columns
    assert watchlist_review_package["review_caveat"].str.contains("not clinical").all()
    report_model_comparison = pd.read_csv(report_tables / "model_comparison.csv")
    assert report_model_comparison["sample_count"].notna().all()
    assert report_model_comparison["positive_count"].notna().all()
    assert report_model_comparison["report_table_caveat"].str.contains("not clinical").all()

    source_snapshots = output_dir / "source_snapshots.csv"
    export_source_snapshots = subprocess.run(
        [
            sys.executable,
            "scripts/export_source_snapshots.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--output-source-snapshots",
            str(source_snapshots),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert export_source_snapshots.returncode == 0
    assert source_snapshots.exists()

    pd.read_csv(label_changes).to_csv(outcomes.parent / "srlc_label_changes.csv", index=False)
    artifact_manifest = output_dir / "artifact_manifest.csv"
    artifact_summary = output_dir / "artifact_summary.json"
    check_artifacts = subprocess.run(
        [
            sys.executable,
            "scripts/check_pilot_artifacts.py",
            "--processed-dir",
            str(outcomes.parent),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(artifact_manifest),
            "--output-json",
            str(artifact_summary),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert check_artifacts.returncode == 0
    artifact_summary_payload = json.loads(artifact_summary.read_text(encoding="utf-8"))
    assert artifact_summary_payload["missing_required_count"] == 0
    artifact_manifest_frame = pd.read_csv(artifact_manifest)
    assert artifact_manifest_frame["claim_boundary"].str.contains("not proof").all()
