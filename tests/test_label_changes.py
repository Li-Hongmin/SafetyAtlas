import pytest

from safetyatlas.regulatory.label_changes import (
    normalize_active_ingredient_name,
    parse_label_section,
)
from safetyatlas.schemas import LabelSection


@pytest.mark.parametrize(
    ("source_value", "expected"),
    [
        ("Boxed Warning", LabelSection.BOXED_WARNING),
        ("BOXED WARNING", LabelSection.BOXED_WARNING),
        ("Contraindications", LabelSection.CONTRAINDICATIONS),
        ("Warnings and Precautions", LabelSection.WARNINGS_AND_PRECAUTIONS),
        ("warnings_and_precautions", LabelSection.WARNINGS_AND_PRECAUTIONS),
        ("Adverse Reactions", LabelSection.ADVERSE_REACTIONS),
        ("Drug Interactions", LabelSection.DRUG_INTERACTIONS),
        ("Use in Specific Populations", LabelSection.USE_IN_SPECIFIC_POPULATIONS),
    ],
)
def test_parse_label_section_accepts_fda_section_strings(
    source_value: str, expected: LabelSection
) -> None:
    assert parse_label_section(source_value) == expected


def test_parse_label_section_rejects_unknown_section() -> None:
    with pytest.raises(ValueError, match="unknown label section"):
        parse_label_section("Clinical Pharmacology")


def test_normalize_active_ingredient_name_collapses_case_and_spacing() -> None:
    assert normalize_active_ingredient_name("  Example   Drug  ") == "example drug"


def test_normalize_active_ingredient_name_allows_future_external_hook() -> None:
    def hook(normalized: str) -> str:
        return {"apap": "acetaminophen"}.get(normalized, normalized)

    assert normalize_active_ingredient_name(" APAP ", normalization_hook=hook) == "acetaminophen"
