"""Core typed records for the SafetyAtlas pilot."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class SafetyDomain(StrEnum):
    """Pilot safety domains."""

    CARDIAC = "cardiac"
    HEPATIC = "hepatic"
    RENAL = "renal"


class LabelSection(StrEnum):
    """FDA prescribing-information safety sections tracked in the pilot."""

    BOXED_WARNING = "boxed_warning"
    CONTRAINDICATIONS = "contraindications"
    WARNINGS_AND_PRECAUTIONS = "warnings_and_precautions"
    ADVERSE_REACTIONS = "adverse_reactions"
    DRUG_INTERACTIONS = "drug_interactions"
    USE_IN_SPECIFIC_POPULATIONS = "use_in_specific_populations"


class NormalizedIngredient(BaseModel):
    """An active ingredient name with explicit normalization provenance."""

    raw_name: str = Field(min_length=1)
    normalized_name: str = Field(min_length=1)
    source: str = Field(min_length=1)
    synonyms: list[str] = Field(default_factory=list)


class LabelChangeRecord(BaseModel):
    """A time-stamped regulatory safety knowledge update."""

    active_ingredient: str = Field(min_length=1)
    safety_domain: SafetyDomain
    label_section: LabelSection
    change_date: date
    source: str = Field(min_length=1)
    source_snapshot_date: date | None = None
    evidence_url: str | None = None
    normalized_event: str | None = None
    application_number: str | None = None
    application_type: str | None = None
    drug_name: str | None = None
    section_title: str | None = None
    source_row_number: int | None = None


class PredictionUnit(BaseModel):
    """The atomic benchmark sample."""

    active_ingredient: str = Field(min_length=1)
    safety_domain: SafetyDomain
    label_section: LabelSection
    index_year: int = Field(ge=2016, le=2026)
    horizon_years: int = Field(ge=1, le=5)


class EndpointOutcome(BaseModel):
    """Benchmark label for a future regulatory safety knowledge update."""

    unit: PredictionUnit
    label: bool
    observed_label_change: LabelChangeRecord | None = None
    endpoint_name: Literal["regulatory_safety_knowledge_update"] = (
        "regulatory_safety_knowledge_update"
    )

    @model_validator(mode="after")
    def require_label_change_for_positive_outcome(self) -> EndpointOutcome:
        """Positive labels need auditable regulatory-change evidence."""
        if self.label and self.observed_label_change is None:
            raise ValueError("positive endpoint outcomes require observed_label_change")
        if not self.label or self.observed_label_change is None:
            return self

        observed_change = self.observed_label_change
        if observed_change.source_snapshot_date is None:
            raise ValueError(
                "positive endpoint outcomes require observed_label_change.source_snapshot_date"
            )
        if observed_change.active_ingredient != self.unit.active_ingredient:
            raise ValueError("observed_label_change.active_ingredient must match prediction unit")
        if observed_change.safety_domain != self.unit.safety_domain:
            raise ValueError("observed_label_change.safety_domain must match prediction unit")
        if observed_change.label_section != self.unit.label_section:
            raise ValueError("observed_label_change.label_section must match prediction unit")

        outcome_start_year = self.unit.index_year + 1
        outcome_end_year = self.unit.index_year + self.unit.horizon_years
        if not outcome_start_year <= observed_change.change_date.year <= outcome_end_year:
            raise ValueError("observed_label_change.change_date must fall within prediction horizon")
        return self


class EvidenceCard(BaseModel):
    """Structured explanation for a high-ranked prediction."""

    prediction: PredictionUnit
    risk_score: float = Field(ge=0.0, le=1.0)
    supporting_targets: list[str] = Field(default_factory=list)
    implicated_cell_types: list[str] = Field(default_factory=list)
    genetics_support: list[str] = Field(default_factory=list)
    weak_pharmacovigilance_signals: list[str] = Field(default_factory=list)
    source_timestamps: list[str] = Field(default_factory=list)
    uncertainty: list[str] = Field(default_factory=list)
