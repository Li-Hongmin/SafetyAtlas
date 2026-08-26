import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_build_pilot_features_cli_writes_feature_table_without_dropping_units(tmp_path: Path) -> None:
    outcomes = tmp_path / "outcomes.csv"
    label_changes = tmp_path / "label_changes.csv"
    target_edges = tmp_path / "target_edges.csv"
    bulk_tissue_exposure = tmp_path / "bulk_tissue_exposure.csv"
    cell_type_exposure = tmp_path / "cell_type_exposure.csv"
    genetics = tmp_path / "genetics.csv"
    weak_signals = tmp_path / "weak_signals.csv"
    confounders = tmp_path / "confounders.csv"
    features = tmp_path / "features.csv"

    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
                "split": "test",
                "label": 1,
            },
            {
                "active_ingredient": "drug_b",
                "safety_domain": "renal",
                "label_section": "adverse_reactions",
                "index_year": 2023,
                "horizon_years": 2,
                "split": "test",
                "label": 0,
            },
        ]
    ).to_csv(outcomes, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2021-05-20",
            },
            {
                "active_ingredient": "drug_a",
                "safety_domain": "hepatic",
                "label_section": "adverse_reactions",
                "change_date": "2022-03-10",
            },
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-01-01",
            },
        ]
    ).to_csv(label_changes, index=False)
    pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 0.5},
            {"active_ingredient": "drug_a", "target_gene": "GENE2", "target_weight": 1.0},
        ]
    ).to_csv(target_edges, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "tissue": "heart_left_ventricle",
                "target_weight": 0.5,
                "expression_value": 8.0,
                "specificity_value": 0.25,
            },
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE2",
                "safety_domain": "cardiac",
                "tissue": "heart_atrial_appendage",
                "target_weight": 1.0,
                "expression_value": 3.0,
                "specificity_value": 0.5,
            },
        ]
    ).to_csv(bulk_tissue_exposure, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "target_weight": 0.5,
                "expression_value": 10.0,
                "specificity_value": 0.2,
            },
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE2",
                "safety_domain": "cardiac",
                "cell_type": "endothelial_cell",
                "target_weight": 1.0,
                "expression_value": 2.0,
                "specificity_value": 0.5,
            },
        ]
    ).to_csv(cell_type_exposure, index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "association_score": 0.6,
                "first_evidence_available_year": 2020,
                "last_evidence_available_year": 2020,
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "cardiac",
                "association_score": 0.2,
                "first_evidence_available_year": 2024,
                "last_evidence_available_year": 2024,
            },
        ]
    ).to_csv(genetics, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2022,
                "report_count": 8,
                "signal_score": 2.5,
            },
            {
                "active_ingredient": "drug_a",
                "event_term": "future event",
                "safety_domain": "cardiac",
                "signal_year": 2024,
                "report_count": 100,
                "signal_score": 9.0,
            },
        ]
    ).to_csv(weak_signals, index=False)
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
                "therapeutic_class": "R01",
                "indication": "renal disease",
                "drug_age_years": 5,
                "label_length_chars": 8000,
                "active_ingredient_family": "family_beta",
            },
        ]
    ).to_csv(confounders, index=False)

    result = subprocess.run(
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

    assert result.returncode == 0
    frame = pd.read_csv(features)
    assert len(frame) == 2
    assert frame.loc[0, "prior_domain_label_change_count"] == 1
    assert frame.loc[0, "prior_any_label_change_count"] == 2
    assert frame.loc[0, "max_prior_label_change_year"] == 2022
    assert frame.loc[0, "target_count"] == 2
    assert frame.loc[0, "bulk_tissue_exposure_score"] == 2.5
    assert frame.loc[0, "cell_type_exposure_score"] == 2.0
    assert frame.loc[0, "genetics_support_score"] == 0.3
    assert frame.loc[0, "genetics_supported_target_count"] == 1
    assert frame.loc[0, "max_genetics_evidence_year"] == 2020
    assert frame.loc[0, "weak_signal_score"] == 2.5
    assert frame.loc[0, "weak_signal_event_count"] == 1
    assert frame.loc[0, "max_weak_signal_year"] == 2022
    assert frame.loc[0, "therapeutic_class"] == "C01"
    assert frame.loc[0, "therapeutic_class_code"] > 0
    assert frame.loc[0, "indication"] == "arrhythmia"
    assert frame.loc[0, "indication_code"] > 0
    assert frame.loc[0, "drug_age_years"] == 10
    assert frame.loc[0, "label_length_chars"] == 12000
    assert frame.loc[0, "active_ingredient_family"] == "family_alpha"
    assert frame.loc[0, "active_ingredient_family_code"] > 0
    assert frame.loc[1, "target_count"] == 0
    assert frame.loc[1, "prior_domain_label_change_count"] == 0
    assert pd.isna(frame.loc[1, "max_prior_label_change_year"])
    assert frame.loc[1, "bulk_tissue_exposure_score"] == 0.0
    assert frame.loc[1, "cell_type_exposure_score"] == 0.0
    assert frame.loc[1, "weak_signal_score"] == 0.0
    assert frame.loc[1, "therapeutic_class"] == "R01"
    assert frame.loc[1, "therapeutic_class_code"] > 0
    assert frame.loc[0, "therapeutic_class_code"] != frame.loc[1, "therapeutic_class_code"]
