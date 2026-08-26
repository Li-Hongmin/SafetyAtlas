from datetime import date

from safetyatlas.benchmark.prediction_units import (
    ObservableLabelHistory,
    build_endpoint_outcomes,
    generate_prediction_units,
)
from safetyatlas.schemas import EndpointOutcome, LabelChangeRecord, LabelSection, SafetyDomain


def test_generate_prediction_units_crosses_inputs_in_stable_order() -> None:
    units = generate_prediction_units(
        active_ingredients=["drug_a", "drug_b"],
        safety_domains=[SafetyDomain.CARDIAC],
        label_sections=[LabelSection.WARNINGS_AND_PRECAUTIONS],
        index_years=[2022, 2023],
        horizons_years=[1, 2],
    )

    assert [unit.active_ingredient for unit in units[:4]] == ["drug_a"] * 4
    assert len(units) == 8
    assert units[0].index_year == 2022
    assert units[0].horizon_years == 1
    assert units[-1].active_ingredient == "drug_b"
    assert units[-1].index_year == 2023
    assert units[-1].horizon_years == 2


def test_generate_prediction_units_respects_ingredient_year_eligibility() -> None:
    units = generate_prediction_units(
        active_ingredients=["drug_a", "drug_b"],
        safety_domains=[SafetyDomain.CARDIAC],
        label_sections=[LabelSection.WARNINGS_AND_PRECAUTIONS],
        index_years=[2022, 2023],
        horizons_years=[1],
        ingredient_index_years={"drug_a": {2022}, "drug_b": {2023}},
    )

    assert [(unit.active_ingredient, unit.index_year) for unit in units] == [
        ("drug_a", 2022),
        ("drug_b", 2023),
    ]


def test_build_endpoint_outcomes_labels_future_changes_by_year_horizon() -> None:
    units = generate_prediction_units(
        active_ingredients=["drug_a"],
        safety_domains=[SafetyDomain.CARDIAC],
        label_sections=[LabelSection.WARNINGS_AND_PRECAUTIONS],
        index_years=[2022, 2023, 2024],
        horizons_years=[1, 2],
    )
    label_changes = [
        LabelChangeRecord(
            active_ingredient="drug_a",
            safety_domain=SafetyDomain.CARDIAC,
            label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
            change_date=date(2024, 5, 20),
            source="fda_srlc",
            source_snapshot_date=date(2026, 6, 12),
        )
    ]
    histories = [
        ObservableLabelHistory(
            active_ingredient="drug_a",
            first_observed_year=2016,
            last_observed_year=2026,
        )
    ]

    outcomes = build_endpoint_outcomes(units, label_changes, histories)
    labels_by_key = {
        (outcome.unit.index_year, outcome.unit.horizon_years): outcome for outcome in outcomes
    }

    assert labels_by_key[(2022, 1)].label is False
    assert labels_by_key[(2022, 2)].label is True
    assert labels_by_key[(2023, 1)].label is True
    assert labels_by_key[(2023, 2)].label is True
    assert labels_by_key[(2024, 1)].label is False
    assert isinstance(labels_by_key[(2023, 1)], EndpointOutcome)
    assert labels_by_key[(2023, 1)].observed_label_change == label_changes[0]


def test_build_endpoint_outcomes_excludes_unobservable_negatives() -> None:
    units = generate_prediction_units(
        active_ingredients=["drug_a", "drug_b"],
        safety_domains=[SafetyDomain.RENAL],
        label_sections=[LabelSection.ADVERSE_REACTIONS],
        index_years=[2023],
        horizons_years=[2],
    )
    histories = [
        ObservableLabelHistory(
            active_ingredient="drug_a",
            first_observed_year=2016,
            last_observed_year=2026,
        )
    ]

    outcomes = build_endpoint_outcomes(units, label_changes=[], observable_histories=histories)

    assert [outcome.unit.active_ingredient for outcome in outcomes] == ["drug_a"]
    assert outcomes[0].label is False


def test_build_endpoint_outcomes_excludes_unobservable_positives() -> None:
    units = generate_prediction_units(
        active_ingredients=["drug_a"],
        safety_domains=[SafetyDomain.RENAL],
        label_sections=[LabelSection.ADVERSE_REACTIONS],
        index_years=[2025],
        horizons_years=[2],
    )
    label_changes = [
        LabelChangeRecord(
            active_ingredient="drug_a",
            safety_domain=SafetyDomain.RENAL,
            label_section=LabelSection.ADVERSE_REACTIONS,
            change_date=date(2026, 5, 20),
            source="fda_srlc",
            source_snapshot_date=date(2026, 6, 12),
        )
    ]
    histories = [
        ObservableLabelHistory(
            active_ingredient="drug_a",
            first_observed_year=2016,
            last_observed_year=2026,
        )
    ]

    outcomes = build_endpoint_outcomes(units, label_changes, histories)

    assert outcomes == []
