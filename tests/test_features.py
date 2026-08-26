import pandas as pd
import pytest

from safetyatlas.features.bulk_tissue import build_bulk_tissue_exposure_features
from safetyatlas.features.cell_type_exposure import build_cell_type_exposure_features
from safetyatlas.features.genetics import build_genetics_support_features
from safetyatlas.features.label_history import build_label_history_features
from safetyatlas.features.target_features import build_target_features
from safetyatlas.features.weak_signals import build_weak_signal_features
from safetyatlas.schemas import LabelSection, PredictionUnit, SafetyDomain


def _units() -> list[PredictionUnit]:
    return [
        PredictionUnit(
            active_ingredient="drug_a",
            safety_domain=SafetyDomain.CARDIAC,
            label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
            index_year=2023,
            horizon_years=2,
        ),
        PredictionUnit(
            active_ingredient="drug_b",
            safety_domain=SafetyDomain.RENAL,
            label_section=LabelSection.ADVERSE_REACTIONS,
            index_year=2023,
            horizon_years=2,
        ),
    ]


def test_target_features_count_targets_without_dropping_units() -> None:
    target_edges = pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "evidence_source": "chembl"},
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "evidence_source": "dgidb"},
            {"active_ingredient": "drug_a", "target_gene": "GENE2", "evidence_source": "chembl"},
        ]
    )

    features = build_target_features(_units(), target_edges)

    assert len(features) == 2
    assert features.loc[0, "target_count"] == 2
    assert features.loc[0, "target_evidence_count"] == 3
    assert features.loc[1, "target_count"] == 0
    assert features.loc[1, "target_evidence_count"] == 0


def test_label_history_features_count_pre_index_regulatory_changes() -> None:
    label_changes = pd.DataFrame(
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
                "change_date": "2022-06-01",
            },
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2023-02-01",
            },
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "adverse_reactions",
                "change_date": "2024-03-01",
            },
        ]
    )

    features = build_label_history_features(_units(), label_changes)

    assert len(features) == 2
    assert features.loc[0, "prior_domain_label_change_count"] == 1
    assert features.loc[0, "prior_section_label_change_count"] == 1
    assert features.loc[0, "prior_any_label_change_count"] == 2
    assert features.loc[0, "has_prior_domain_label_change"] == 1
    assert features.loc[0, "max_prior_label_change_year"] == 2022
    assert features.loc[1, "prior_domain_label_change_count"] == 0
    assert features.loc[1, "prior_any_label_change_count"] == 0
    assert pd.isna(features.loc[1, "max_prior_label_change_year"])


def test_label_history_features_deduplicate_normalized_regulatory_events() -> None:
    label_changes = pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2021-05-20",
            },
            {
                "active_ingredient": " DRUG_A ",
                "safety_domain": " Cardiac ",
                "label_section": " WARNINGS_AND_PRECAUTIONS ",
                "change_date": "2021-05-20T12:30:00",
            },
        ]
    )

    features = build_label_history_features(_units(), label_changes)

    assert features.loc[0, "prior_domain_label_change_count"] == 1
    assert features.loc[0, "prior_section_label_change_count"] == 1
    assert features.loc[0, "prior_any_label_change_count"] == 1


def test_cell_type_exposure_features_aggregate_domain_specific_scores() -> None:
    exposure_rows = pd.DataFrame(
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
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE3",
                "safety_domain": "hepatic",
                "cell_type": "hepatocyte",
                "target_weight": 1.0,
                "expression_value": 100.0,
                "specificity_value": 1.0,
            },
        ]
    )

    features = build_cell_type_exposure_features(_units(), exposure_rows)

    assert len(features) == 2
    assert features.loc[0, "cell_type_exposure_score"] == pytest.approx(2.0)
    assert features.loc[0, "implicated_cell_type_count"] == 2
    assert features.loc[0, "cell_type_exposed_target_count"] == 2
    assert features.loc[0, "cell_type_exposure_mean_per_target"] == pytest.approx(1.0)
    assert features.loc[0, "cell_type_exposure_mean_per_cell_type"] == pytest.approx(1.0)
    assert features.loc[0, "cell_type_exposure_max_score"] == pytest.approx(1.0)
    assert features.loc[1, "cell_type_exposure_score"] == 0.0
    assert features.loc[1, "cell_type_exposed_target_count"] == 0
    assert features.loc[1, "cell_type_exposure_mean_per_target"] == 0.0
    assert features.loc[1, "cell_type_exposure_mean_per_cell_type"] == 0.0
    assert features.loc[1, "cell_type_exposure_max_score"] == 0.0


def test_bulk_tissue_features_aggregate_domain_specific_scores() -> None:
    exposure_rows = pd.DataFrame(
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
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE3",
                "safety_domain": "hepatic",
                "tissue": "liver",
                "target_weight": 1.0,
                "expression_value": 100.0,
                "specificity_value": 1.0,
            },
        ]
    )

    features = build_bulk_tissue_exposure_features(_units(), exposure_rows)

    assert len(features) == 2
    assert features.loc[0, "bulk_tissue_exposure_score"] == pytest.approx(2.5)
    assert features.loc[0, "implicated_tissue_count"] == 2
    assert features.loc[1, "bulk_tissue_exposure_score"] == 0.0


def test_genetics_features_join_targets_to_domain_phenotypes() -> None:
    target_edges = pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 0.5},
            {"active_ingredient": "drug_a", "target_gene": "GENE2", "target_weight": 1.0},
        ]
    )
    genetics_rows = pd.DataFrame(
        [
            {"target_gene": "GENE1", "safety_domain": "cardiac", "association_score": 0.6},
            {"target_gene": "GENE2", "safety_domain": "cardiac", "association_score": 0.2},
            {"target_gene": "GENE2", "safety_domain": "renal", "association_score": 9.0},
        ]
    )

    features = build_genetics_support_features(_units(), target_edges, genetics_rows)

    assert len(features) == 2
    assert features.loc[0, "genetics_support_score"] == pytest.approx(0.5)
    assert features.loc[0, "genetics_supported_target_count"] == 2
    assert features.loc[1, "genetics_support_score"] == 0.0


def test_genetics_features_exclude_evidence_available_after_index_year() -> None:
    target_edges = pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 1.0},
            {"active_ingredient": "drug_a", "target_gene": "GENE2", "target_weight": 1.0},
        ]
    )
    genetics_rows = pd.DataFrame(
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
                "association_score": 0.9,
                "first_evidence_available_year": 2024,
                "last_evidence_available_year": 2024,
            },
        ]
    )

    features = build_genetics_support_features(_units(), target_edges, genetics_rows)

    assert features.loc[0, "genetics_support_score"] == pytest.approx(0.6)
    assert features.loc[0, "genetics_supported_target_count"] == 1
    assert features.loc[0, "max_genetics_evidence_year"] == 2020
    assert features.loc[1, "genetics_support_score"] == 0.0
    assert pd.isna(features.loc[1, "max_genetics_evidence_year"])


def test_weak_signal_features_use_strictly_pre_index_spontaneous_report_signals() -> None:
    weak_signal_rows = pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "event_term": "arrhythmia",
                "safety_domain": "cardiac",
                "signal_year": 2022,
                "report_count": 12,
                "signal_score": 3.0,
            },
            {
                "active_ingredient": "drug_a",
                "event_term": "qt prolongation",
                "safety_domain": "cardiac",
                "signal_year": 2024,
                "report_count": 100,
                "signal_score": 9.0,
            },
            {
                "active_ingredient": "drug_b",
                "event_term": "creatinine increased",
                "safety_domain": "renal",
                "signal_year": 2022,
                "report_count": 4,
                "signal_score": 1.5,
            },
            {
                "active_ingredient": "drug_b",
                "event_term": "renal failure",
                "safety_domain": "renal",
                "signal_year": 2023,
                "report_count": 5,
                "signal_score": 2.0,
            },
        ]
    )

    features = build_weak_signal_features(_units(), weak_signal_rows)

    assert len(features) == 2
    assert features.loc[0, "weak_signal_score"] == pytest.approx(3.0)
    assert features.loc[0, "weak_signal_event_count"] == 1
    assert features.loc[0, "weak_signal_report_count"] == 12
    assert features.loc[0, "max_weak_signal_year"] == 2022
    assert features.loc[1, "weak_signal_score"] == pytest.approx(1.5)
    assert features.loc[1, "weak_signal_event_count"] == 1
    assert features.loc[1, "weak_signal_report_count"] == 4
    assert features.loc[1, "max_weak_signal_year"] == 2022
