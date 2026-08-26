from datetime import date

import pytest

from safetyatlas.schemas import EndpointOutcome, LabelChangeRecord, LabelSection, PredictionUnit
from safetyatlas.schemas import SafetyDomain


def test_label_change_record_names_endpoint_as_regulatory_update() -> None:
    record = LabelChangeRecord(
        active_ingredient="example_drug",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        change_date=date(2024, 1, 15),
        source="fda_srlc",
        normalized_event="qt_prolongation",
    )

    assert record.source == "fda_srlc"
    assert record.safety_domain == SafetyDomain.CARDIAC


def test_positive_endpoint_outcome_requires_observed_source_snapshot_date() -> None:
    unit = PredictionUnit(
        active_ingredient="example_drug",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        index_year=2023,
        horizon_years=1,
    )
    observed_change = LabelChangeRecord(
        active_ingredient="example_drug",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        change_date=date(2024, 1, 15),
        source="fda_srlc",
    )

    with pytest.raises(ValueError, match="source_snapshot_date"):
        EndpointOutcome(
            unit=unit,
            label=True,
            observed_label_change=observed_change,
        )


def test_negative_endpoint_outcome_allows_missing_observed_source_snapshot_date() -> None:
    unit = PredictionUnit(
        active_ingredient="example_drug",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        index_year=2023,
        horizon_years=1,
    )

    outcome = EndpointOutcome(unit=unit, label=False)

    assert outcome.observed_label_change is None


@pytest.mark.parametrize(
    ("change_updates", "message"),
    [
        ({"active_ingredient": "other_drug"}, "active_ingredient"),
        ({"safety_domain": SafetyDomain.RENAL}, "safety_domain"),
        ({"label_section": LabelSection.ADVERSE_REACTIONS}, "label_section"),
    ],
)
def test_positive_endpoint_outcome_requires_observed_change_to_match_unit(
    change_updates: dict[str, object],
    message: str,
) -> None:
    unit = _endpoint_unit()
    observed_change = _observed_change(**change_updates)

    with pytest.raises(ValueError, match=message):
        EndpointOutcome(
            unit=unit,
            label=True,
            observed_label_change=observed_change,
        )


@pytest.mark.parametrize(
    "change_date",
    [
        date(2023, 12, 31),
        date(2025, 1, 1),
    ],
)
def test_positive_endpoint_outcome_requires_observed_change_inside_future_horizon(
    change_date: date,
) -> None:
    unit = _endpoint_unit(index_year=2023, horizon_years=1)
    observed_change = _observed_change(change_date=change_date)

    with pytest.raises(ValueError, match="horizon"):
        EndpointOutcome(
            unit=unit,
            label=True,
            observed_label_change=observed_change,
        )


def _endpoint_unit(index_year: int = 2023, horizon_years: int = 1) -> PredictionUnit:
    return PredictionUnit(
        active_ingredient="example_drug",
        safety_domain=SafetyDomain.CARDIAC,
        label_section=LabelSection.WARNINGS_AND_PRECAUTIONS,
        index_year=index_year,
        horizon_years=horizon_years,
    )


def _observed_change(**updates: object) -> LabelChangeRecord:
    payload = {
        "active_ingredient": "example_drug",
        "safety_domain": SafetyDomain.CARDIAC,
        "label_section": LabelSection.WARNINGS_AND_PRECAUTIONS,
        "change_date": date(2024, 1, 15),
        "source": "fda_srlc",
        "source_snapshot_date": date(2026, 6, 12),
    }
    payload.update(updates)
    return LabelChangeRecord(**payload)
