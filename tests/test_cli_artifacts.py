import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_run_pilot_dry_run_validates_config_without_external_data() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_pilot.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--dry-run",
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["dry_run"] is True
    assert payload["source_count"] >= 5
    assert payload["safety_domains"] == ["cardiac", "hepatic", "renal"]


def test_make_evidence_cards_writes_structured_json(tmp_path: Path) -> None:
    predictions_path = tmp_path / "predictions.csv"
    output_dir = tmp_path / "cards"
    manifest_path = tmp_path / "evidence_card_manifest.csv"
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "risk_score": 0.82,
                "supporting_targets": "GENE1;GENE2",
                "implicated_cell_types": "cardiomyocyte",
                "genetics_support": "GENE1:cardiac phenotype",
                "weak_pharmacovigilance_signals": "pre-index FAERS disproportionality",
                "uncertainty": "research hypothesis only",
                "research_caveat": "not clinical guidance",
            }
        ]
    ).to_csv(predictions_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/make_evidence_cards.py",
            "--predictions",
            str(predictions_path),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(manifest_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    cards = sorted(output_dir.glob("*.json"))
    assert len(cards) == 1

    card = json.loads(cards[0].read_text(encoding="utf-8"))
    assert card["prediction"]["active_ingredient"] == "drug_a"
    assert card["risk_score"] == 0.82
    assert card["supporting_targets"] == ["GENE1", "GENE2"]
    assert card["uncertainty"] == ["research hypothesis only", "not clinical guidance"]
    assert card["source_timestamps"] == []

    manifest = pd.read_csv(manifest_path)
    assert {
        "card_path",
        "active_ingredient",
        "safety_domain",
        "label_section",
        "index_year",
        "horizon_years",
        "risk_score",
        "supporting_target_count",
        "implicated_cell_type_count",
        "genetics_support_count",
        "weak_signal_count",
        "uncertainty_count",
        "source_timestamp_count",
        "evidence_layer_count",
        "card_caveat",
    }.issubset(manifest.columns)
    row = manifest.iloc[0]
    assert row["active_ingredient"] == "drug_a"
    assert row["supporting_target_count"] == 2
    assert row["implicated_cell_type_count"] == 1
    assert row["genetics_support_count"] == 1
    assert row["weak_signal_count"] == 1
    assert row["uncertainty_count"] == 2
    assert row["source_timestamp_count"] == 0
    assert row["evidence_layer_count"] == 4
    assert "not clinical guidance" in row["card_caveat"]


def test_make_evidence_cards_keeps_model_variant_rows_distinct(tmp_path: Path) -> None:
    predictions_path = tmp_path / "predictions.csv"
    output_dir = tmp_path / "cards"
    pd.DataFrame(
        [
            {
                "model_variant": "label_history",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "risk_score": 0.2,
            },
            {
                "model_variant": "full_evidence",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "risk_score": 0.8,
            },
        ]
    ).to_csv(predictions_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/make_evidence_cards.py",
            "--predictions",
            str(predictions_path),
            "--output-dir",
            str(output_dir),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    cards = sorted(output_dir.glob("*.json"))
    assert len(cards) == 2
    assert {path.name.split("__", maxsplit=1)[0] for path in cards} == {
        "full_evidence",
        "label_history",
    }


def test_make_evidence_cards_enriches_from_seed_evidence_tables(tmp_path: Path) -> None:
    predictions_path = tmp_path / "predictions.csv"
    target_edges_path = tmp_path / "target_edges.csv"
    cell_type_exposure_path = tmp_path / "cell_type_exposure.csv"
    genetics_path = tmp_path / "genetics.csv"
    weak_signals_path = tmp_path / "weak_signals.csv"
    output_dir = tmp_path / "cards"
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "risk_score": 0.82,
            }
        ]
    ).to_csv(predictions_path, index=False)
    pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 1.0},
            {"active_ingredient": "drug_a", "target_gene": "GENE2", "target_weight": 0.5},
            {"active_ingredient": "drug_b", "target_gene": "GENE3", "target_weight": 1.0},
        ]
    ).to_csv(target_edges_path, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "target_weight": 1.0,
                "expression_value": 2.0,
                "specificity_value": 0.5,
                "atlas_name": "tabula_sapiens",
            },
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE2",
                "safety_domain": "renal",
                "cell_type": "proximal_tubule_cell",
                "target_weight": 0.5,
                "expression_value": 1.0,
                "specificity_value": 0.8,
                "atlas_name": "tabula_sapiens",
            },
        ]
    ).to_csv(cell_type_exposure_path, index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "association_score": 0.7,
                "evidence_type": "gwas",
                "source_name": "gwas_catalog",
                "source_snapshot_date": "2026-06-12",
                "supporting_phenotypes": "QT interval",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "renal",
                "association_score": 0.4,
                "evidence_type": "phewas",
                "source_name": "open_targets_genetics",
                "source_snapshot_date": "2026-06-12",
                "supporting_phenotypes": "creatinine",
            },
        ]
    ).to_csv(genetics_path, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "QT prolongation",
                "safety_domain": "cardiac",
                "signal_year": 2022,
                "report_count": 8,
                "signal_score": 3.2,
                "evidence_source": "faers",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_a",
                "event_term": "post-index arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2024,
                "report_count": 5,
                "signal_score": 4.1,
                "evidence_source": "faers",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "drug_a",
                "event_term": "same-year arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2023,
                "report_count": 6,
                "signal_score": 5.2,
                "evidence_source": "faers",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(weak_signals_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/make_evidence_cards.py",
            "--predictions",
            str(predictions_path),
            "--target-edges",
            str(target_edges_path),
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
    cards = sorted(output_dir.glob("*.json"))
    assert len(cards) == 1
    card = json.loads(cards[0].read_text(encoding="utf-8"))
    assert card["supporting_targets"] == ["GENE1", "GENE2"]
    assert card["implicated_cell_types"] == [
        "GENE1:cardiomyocyte (atlas=tabula_sapiens, exposure=1)"
    ]
    assert card["genetics_support"] == [
        "GENE1:QT interval (score=0.7, evidence=gwas, source=gwas_catalog, "
        "snapshot=2026-06-12)"
    ]
    assert card["weak_pharmacovigilance_signals"] == [
        "QT prolongation (score=3.2, reports=8, source=faers, year=2022, "
        "snapshot=2026-06-12)"
    ]
    assert card["source_timestamps"] == [
        "genetics:gwas_catalog (snapshot=2026-06-12)",
        "weak_signal:faers (snapshot=2026-06-12)",
    ]


def test_make_watchlist_filters_full_evidence_test_predictions(tmp_path: Path) -> None:
    predictions_path = tmp_path / "predictions.csv"
    output_path = tmp_path / "watchlist.csv"
    pd.DataFrame(
        [
            {
                "model_variant": "target",
                "split": "test",
                "rank_within_model_split": 1,
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 0,
                "risk_score": 0.9,
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "rank_within_model_split": 2,
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 0,
                "risk_score": 0.7,
                "observed_source_snapshot_date": "",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "rank_within_model_split": 1,
                "active_ingredient": "drug_c",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.8,
                "observed_source_snapshot_date": "2026-06-12",
            },
            {
                "model_variant": "full_evidence",
                "split": "validation",
                "rank_within_model_split": 1,
                "active_ingredient": "drug_d",
                "safety_domain": "hepatic",
                "label_section": "warnings_and_precautions",
                "index_year": 2022,
                "horizon_years": 1,
                "label": 0,
                "risk_score": 0.95,
            },
        ]
    ).to_csv(predictions_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/make_watchlist.py",
            "--predictions",
            str(predictions_path),
            "--model-variant",
            "full_evidence",
            "--split",
            "test",
            "--top-n",
            "2",
            "--output-watchlist",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    watchlist = pd.read_csv(output_path)
    assert list(watchlist["active_ingredient"]) == ["drug_c", "drug_b"]
    assert set(watchlist["model_variant"]) == {"full_evidence"}
    assert set(watchlist["split"]) == {"test"}
    assert set(watchlist["observed_source_snapshot_date"].fillna("")) == {
        "",
        "2026-06-12",
    }
    assert watchlist["research_caveat"].str.contains("not clinical").all()


def test_make_case_studies_writes_true_positive_false_positive_and_false_negative_candidates(
    tmp_path: Path,
) -> None:
    predictions_path = tmp_path / "predictions.csv"
    output_path = tmp_path / "case_studies.csv"
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "rank_within_model_split": 1,
                "active_ingredient": "drug_tp",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.95,
                "observed_change_date": "2024-05-20",
                "observed_source_snapshot_date": "2026-06-12",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "rank_within_model_split": 2,
                "active_ingredient": "drug_fp",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 0,
                "risk_score": 0.9,
                "observed_change_date": "",
                "observed_source_snapshot_date": "",
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "rank_within_model_split": 10,
                "active_ingredient": "drug_fn",
                "safety_domain": "hepatic",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.1,
                "observed_change_date": "2025-01-10",
                "observed_source_snapshot_date": "2026-06-12",
            },
            {
                "model_variant": "target",
                "split": "test",
                "rank_within_model_split": 1,
                "active_ingredient": "drug_other_model",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.99,
            },
        ]
    ).to_csv(predictions_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/make_case_studies.py",
            "--predictions",
            str(predictions_path),
            "--model-variant",
            "full_evidence",
            "--split",
            "test",
            "--per-type",
            "1",
            "--output-case-studies",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    case_studies = pd.read_csv(output_path)
    assert list(case_studies["case_type"]) == [
        "true_positive",
        "plausible_false_positive",
        "false_negative",
    ]
    assert list(case_studies["active_ingredient"]) == ["drug_tp", "drug_fp", "drug_fn"]
    assert set(case_studies["model_variant"]) == {"full_evidence"}
    assert set(case_studies["observed_source_snapshot_date"].fillna("")) == {
        "",
        "2026-06-12",
    }
    assert case_studies["case_study_caveat"].str.contains("candidate").all()


def test_make_case_studies_does_not_reuse_true_positive_as_false_negative(
    tmp_path: Path,
) -> None:
    predictions_path = tmp_path / "predictions.csv"
    output_path = tmp_path / "case_studies.csv"
    pd.DataFrame(
        [
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_only_positive",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 1,
                "risk_score": 0.9,
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "active_ingredient": "drug_negative",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2023,
                "horizon_years": 2,
                "label": 0,
                "risk_score": 0.8,
            },
        ]
    ).to_csv(predictions_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/make_case_studies.py",
            "--predictions",
            str(predictions_path),
            "--per-type",
            "1",
            "--output-case-studies",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    case_studies = pd.read_csv(output_path)
    assert "false_negative" not in set(case_studies["case_type"])
    assert case_studies["active_ingredient"].is_unique


def test_run_pilot_trains_from_prepared_tables_and_writes_metrics(tmp_path: Path) -> None:
    prepared_dir = tmp_path / "prepared"
    output_dir = tmp_path / "outputs"
    prepared_dir.mkdir()

    unit_rows = [
        {
            "active_ingredient": f"drug_{idx}",
            "safety_domain": "cardiac" if idx % 2 == 0 else "renal",
            "label_section": "warnings_and_precautions",
            "index_year": 2023,
            "horizon_years": 2,
            "split": "train" if idx < 6 else "test",
            "label": 1 if idx in {3, 4, 7} else 0,
            "observed_change_date": (
                f"202{4 + (idx % 2)}-05-20" if idx in {3, 4, 7} else ""
            ),
            "observed_source_snapshot_date": "2026-06-12" if idx in {3, 4, 7} else "",
        }
        for idx in range(8)
    ]
    feature_rows = [
        {
            "active_ingredient": row["active_ingredient"],
            "safety_domain": row["safety_domain"],
            "label_section": row["label_section"],
            "index_year": row["index_year"],
            "horizon_years": row["horizon_years"],
            "prior_domain_label_change_count": float(idx % 2),
            "prior_section_label_change_count": float(idx % 3),
            "prior_any_label_change_count": float(idx),
            "has_prior_domain_label_change": float(idx % 2),
            "target_count": float(idx),
            "target_evidence_count": float(idx + 1),
            "bulk_tissue_exposure_score": float(idx) / 8,
            "implicated_tissue_count": float(idx % 2),
            "cell_type_exposure_score": float(idx) / 10,
            "implicated_cell_type_count": float(idx % 3),
            "cell_type_exposed_target_count": float(idx % 4),
            "cell_type_exposure_mean_per_target": float(idx) / 12,
            "cell_type_exposure_mean_per_cell_type": float(idx) / 14,
            "cell_type_exposure_max_score": float(idx) / 9,
            "genetics_support_score": float(idx) / 5,
            "genetics_supported_target_count": float(idx % 2),
            "weak_signal_score": float(idx) / 4,
            "weak_signal_event_count": float(idx % 4),
            "weak_signal_report_count": float(idx * 2),
            "therapeutic_class": "C01" if idx % 2 == 0 else "R01",
            "indication": "cardiovascular" if idx % 2 == 0 else "renal",
            "drug_age_years": float(idx + 1),
            "label_length_chars": float(1000 + idx),
        }
        for idx, row in enumerate(unit_rows)
    ]
    pd.DataFrame(unit_rows).to_csv(prepared_dir / "outcomes.csv", index=False)
    pd.DataFrame(feature_rows).to_csv(prepared_dir / "features.csv", index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_pilot.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--prepared-dir",
            str(prepared_dir),
            "--output-dir",
            str(output_dir),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["metrics_path"] == str(output_dir / "metrics.csv")
    assert payload["predictions_path"] == str(output_dir / "predictions.csv")

    metrics_path = output_dir / "metrics.csv"
    assert metrics_path.exists()
    metrics = pd.read_csv(metrics_path)
    assert set(metrics["model_variant"]) >= {
        "target",
        "label_history",
        "bulk_tissue",
        "cell_type",
        "genetics",
        "weak_signal",
        "confounder_adjusted",
        "label_history_adjusted",
        "mechanism_evidence_adjusted",
        "mechanism_evidence_normalized_adjusted",
        "full_evidence",
        "full_evidence_adjusted",
        "full_evidence_normalized_adjusted",
    }
    assert set(metrics["split"]) == {"test"}
    assert metrics["average_precision"].notna().all()
    assert "time_dependent_auroc" in metrics.columns
    assert "calibration_slope" in metrics.columns
    assert "decision_curve_threshold" in metrics.columns
    assert "decision_curve_net_benefit" in metrics.columns
    assert "median_lead_time_years" in metrics.columns
    assert metrics["median_lead_time_years"].notna().any()

    predictions_path = output_dir / "predictions.csv"
    assert predictions_path.exists()
    predictions = pd.read_csv(predictions_path)
    assert set(predictions["model_variant"]) >= {"label_history", "full_evidence"}
    assert set(predictions["split"]) == {"test"}
    assert predictions["risk_score"].between(0, 1).all()
    assert {
        "active_ingredient",
        "safety_domain",
        "label_section",
        "index_year",
        "horizon_years",
        "label",
    }.issubset(predictions.columns)
    positive_predictions = predictions[predictions["label"] == 1]
    assert "observed_source_snapshot_date" in positive_predictions.columns
    assert set(positive_predictions["observed_source_snapshot_date"].dropna()) == {"2026-06-12"}
