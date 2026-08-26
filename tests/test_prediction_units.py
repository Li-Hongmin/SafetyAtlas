from datetime import date

import pytest
from pydantic import ValidationError

from safetyatlas.schemas import (
    EndpointOutcome,
    LabelChangeRecord,
    LabelSection,
    NormalizedIngredient,
    PredictionUnit,
    SafetyDomain,
)


def test_valid_pilot_prediction_units_cover_domains_and_horizons() -> None:
    domains = [SafetyDomain.CARDIAC, SafetyDomain.HEPATIC, SafetyDomain.RENAL]
    horizons = [1, 2, 3]

    units = [
        PredictionUnit(
            active_ingredient="example_drug",
            safety_domain=domain,
            label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
            index_year=2023,
            horizon_years=horizon,
        )
        for domain in domains
        for horizon in horizons
    ]

    assert len(units) == 9
    assert {unit.safety_domain for unit in units} == set(domains)
    assert {unit.horizon_years for unit in units} == set(horizons)


@pytest.mark.parametrize(
    ("index_year", "horizon_years"),
    [
        (2015, 1),
        (2027, 1),
        (2023, 0),
        (2023, 6),
    ],
)
def test_prediction_unit_rejects_out_of_scope_years_and_horizons(
    index_year: int, horizon_years: int
) -> None:
    with pytest.raises(ValidationError):
        PredictionUnit(
            active_ingredient="example_drug",
            safety_domain=SafetyDomain.CARDIAC,
            label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
            index_year=index_year,
            horizon_years=horizon_years,
        )


def test_positive_endpoint_outcome_requires_label_change_record() -> None:
    unit = PredictionUnit(
        active_ingredient="example_drug",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        index_year=2023,
        horizon_years=2,
    )

    with pytest.raises(ValidationError):
        EndpointOutcome(unit=unit, label=True)

    change = LabelChangeRecord(
        active_ingredient="example_drug",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        change_date=date(2024, 5, 20),
        source="fda_srlc",
        source_snapshot_date=date(2026, 6, 12),
    )
    outcome = EndpointOutcome(unit=unit, label=True, observed_label_change=change)

    assert outcome.endpoint_name == "regulatory_safety_knowledge_update"
    assert outcome.observed_label_change == change


def test_normalized_ingredient_keeps_raw_and_normalized_names() -> None:
    ingredient = NormalizedIngredient(
        raw_name="  Example  Drug ",
        normalized_name="example drug",
        source="manual_seed",
    )

    assert ingredient.raw_name == "  Example  Drug "
    assert ingredient.normalized_name == "example drug"
    assert ingredient.synonyms == []
