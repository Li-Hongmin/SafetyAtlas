"""Outcome-table construction for SafetyLabelBench pilot endpoints."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from datetime import date
from pathlib import Path

import pandas as pd

from safetyatlas.benchmark.prediction_units import (
    ObservableLabelHistory,
    build_endpoint_outcomes,
    generate_prediction_units,
)
from safetyatlas.features.common import UNIT_KEY_COLUMNS
from safetyatlas.schemas import EndpointOutcome, LabelChangeRecord, LabelSection, SafetyDomain


def read_label_changes_csv(path: Path) -> list[LabelChangeRecord]:
    """Read normalized label-change records from CSV."""
    frame = pd.read_csv(path)
    records: list[LabelChangeRecord] = []
    for row in frame.to_dict(orient="records"):
        records.append(
            LabelChangeRecord(
                active_ingredient=str(row["active_ingredient"]),
                safety_domain=SafetyDomain(str(row["safety_domain"])),
                label_section=LabelSection(str(row["label_section"])),
                change_date=pd.to_datetime(row["change_date"]).date(),
                source=str(row["source"]),
                source_snapshot_date=_nullable_date(row.get("source_snapshot_date")),
                evidence_url=_nullable(row.get("evidence_url")),
                normalized_event=_nullable(row.get("normalized_event")),
                application_number=_nullable(row.get("application_number")),
                application_type=_nullable(row.get("application_type")),
                drug_name=_nullable(row.get("drug_name")),
                section_title=_nullable(row.get("section_title")),
                source_row_number=_nullable_int(row.get("source_row_number")),
            )
        )
    return records


def build_outcome_table(
    label_changes: list[LabelChangeRecord],
    active_ingredients: list[str],
    safety_domains: list[SafetyDomain],
    label_sections: list[LabelSection],
    index_years: list[int],
    horizons_years: list[int],
    first_observed_year: int,
    last_observed_year: int,
    train_outcome_end_year: int,
    validation_outcome_end_year: int,
    ingredient_index_years: Mapping[str, Collection[int]] | None = None,
) -> pd.DataFrame:
    """Build a time-aware outcome table from normalized label changes."""
    units = generate_prediction_units(
        active_ingredients=active_ingredients,
        safety_domains=safety_domains,
        label_sections=label_sections,
        index_years=index_years,
        horizons_years=horizons_years,
        ingredient_index_years=ingredient_index_years,
    )
    histories = [
        ObservableLabelHistory(
            active_ingredient=active_ingredient,
            first_observed_year=first_observed_year,
            last_observed_year=last_observed_year,
        )
        for active_ingredient in active_ingredients
    ]
    outcomes = build_endpoint_outcomes(units, label_changes, histories)
    return endpoint_outcomes_to_frame(
        outcomes,
        train_outcome_end_year=train_outcome_end_year,
        validation_outcome_end_year=validation_outcome_end_year,
    )


def endpoint_outcomes_to_frame(
    outcomes: list[EndpointOutcome],
    train_outcome_end_year: int,
    validation_outcome_end_year: int,
) -> pd.DataFrame:
    """Serialize endpoint outcomes into the prepared outcomes.csv format."""
    rows = []
    for outcome in outcomes:
        unit = outcome.unit
        observed_change = outcome.observed_label_change
        outcome_end_year = unit.index_year + unit.horizon_years
        rows.append(
            {
                "active_ingredient": unit.active_ingredient,
                "safety_domain": unit.safety_domain.value,
                "label_section": unit.label_section.value,
                "index_year": unit.index_year,
                "horizon_years": unit.horizon_years,
                "split": split_for_outcome_end_year(
                    outcome_end_year,
                    train_outcome_end_year=train_outcome_end_year,
                    validation_outcome_end_year=validation_outcome_end_year,
                ),
                "label": int(outcome.label),
                "observed_change_date": (
                    observed_change.change_date.isoformat() if observed_change else ""
                ),
                "observed_evidence_url": observed_change.evidence_url if observed_change else "",
                "observed_source_snapshot_date": (
                    observed_change.source_snapshot_date.isoformat()
                    if observed_change and observed_change.source_snapshot_date
                    else ""
                ),
                "endpoint_name": outcome.endpoint_name,
            }
        )
    return pd.DataFrame(rows, columns=UNIT_KEY_COLUMNS + [
        "split",
        "label",
        "observed_change_date",
        "observed_evidence_url",
        "observed_source_snapshot_date",
        "endpoint_name",
    ])


def split_for_outcome_end_year(
    outcome_end_year: int,
    train_outcome_end_year: int,
    validation_outcome_end_year: int,
) -> str:
    """Assign split based on the end of the future outcome window."""
    if outcome_end_year <= train_outcome_end_year:
        return "train"
    if outcome_end_year <= validation_outcome_end_year:
        return "validation"
    return "test"


def _nullable(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value)
    return text if text else None


def _nullable_int(value: object) -> int | None:
    if value is None or pd.isna(value) or value == "":
        return None
    return int(value)


def _nullable_date(value: object) -> date | None:
    if value is None or pd.isna(value) or value == "":
        return None
    return pd.to_datetime(value).date()
