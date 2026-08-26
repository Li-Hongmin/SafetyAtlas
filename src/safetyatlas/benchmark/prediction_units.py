"""Time-aware prediction-unit construction for SafetyLabelBench."""

from __future__ import annotations

from collections.abc import Collection, Mapping

from pydantic import BaseModel, Field, model_validator

from safetyatlas.schemas import EndpointOutcome, LabelChangeRecord, LabelSection, PredictionUnit
from safetyatlas.schemas import SafetyDomain


class ObservableLabelHistory(BaseModel):
    """Observed label-history coverage for one active ingredient."""

    active_ingredient: str = Field(min_length=1)
    first_observed_year: int = Field(ge=1900, le=2026)
    last_observed_year: int = Field(ge=1900, le=2026)

    @model_validator(mode="after")
    def require_ordered_window(self) -> ObservableLabelHistory:
        """Require a coherent observation window."""
        if self.last_observed_year < self.first_observed_year:
            raise ValueError("last_observed_year must be >= first_observed_year")
        return self

    def covers(self, unit: PredictionUnit) -> bool:
        """Return whether this history covers the evidence and outcome window."""
        return (
            self.active_ingredient == unit.active_ingredient
            and self.first_observed_year <= unit.index_year
            and self.last_observed_year >= unit.index_year + unit.horizon_years
        )


def generate_prediction_units(
    active_ingredients: list[str],
    safety_domains: list[SafetyDomain],
    label_sections: list[LabelSection],
    index_years: list[int],
    horizons_years: list[int],
    ingredient_index_years: Mapping[str, Collection[int]] | None = None,
) -> list[PredictionUnit]:
    """Generate the Cartesian product of benchmark unit dimensions."""
    return [
        PredictionUnit(
            active_ingredient=active_ingredient,
            safety_domain=safety_domain,
            label_section=label_section,
            index_year=index_year,
            horizon_years=horizon_years,
        )
        for active_ingredient in active_ingredients
        for safety_domain in safety_domains
        for label_section in label_sections
        for index_year in index_years
        if ingredient_index_years is None
        or index_year in ingredient_index_years.get(active_ingredient, ())
        for horizon_years in horizons_years
    ]


def build_endpoint_outcomes(
    units: list[PredictionUnit],
    label_changes: list[LabelChangeRecord],
    observable_histories: list[ObservableLabelHistory],
) -> list[EndpointOutcome]:
    """Assign endpoint labels only when the complete outcome window is observable."""
    outcomes: list[EndpointOutcome] = []
    histories_by_ingredient = {
        history.active_ingredient: history for history in observable_histories
    }
    changes_by_unit_key: dict[tuple[str, SafetyDomain, LabelSection], list[LabelChangeRecord]] = {}
    for change in label_changes:
        key = (change.active_ingredient, change.safety_domain, change.label_section)
        changes_by_unit_key.setdefault(key, []).append(change)
    for changes in changes_by_unit_key.values():
        changes.sort(key=lambda change: change.change_date)

    for unit in units:
        history = histories_by_ingredient.get(unit.active_ingredient)
        if history is None or not history.covers(unit):
            continue

        candidate_changes = changes_by_unit_key.get(
            (unit.active_ingredient, unit.safety_domain, unit.label_section), []
        )
        observed_change = next(
            (change for change in candidate_changes if _change_matches_unit_window(change, unit)),
            None,
        )
        if observed_change is not None:
            outcomes.append(
                EndpointOutcome(
                    unit=unit,
                    label=True,
                    observed_label_change=observed_change,
                )
            )
            continue

        outcomes.append(EndpointOutcome(unit=unit, label=False))

    return outcomes


def _change_matches_unit_window(change: LabelChangeRecord, unit: PredictionUnit) -> bool:
    return (
        change.active_ingredient == unit.active_ingredient
        and change.safety_domain == unit.safety_domain
        and change.label_section == unit.label_section
        and unit.index_year < change.change_date.year <= unit.index_year + unit.horizon_years
    )
