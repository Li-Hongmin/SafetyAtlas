"""Pure helpers for FDA safety label-change normalization."""

from __future__ import annotations

import re
from collections.abc import Callable

from safetyatlas.schemas import LabelSection


_SECTION_ALIASES = {
    "boxed warning": LabelSection.BOXED_WARNING,
    "boxed warnings": LabelSection.BOXED_WARNING,
    "boxed_warning": LabelSection.BOXED_WARNING,
    "contraindications": LabelSection.CONTRAINDICATIONS,
    "warnings and precautions": LabelSection.WARNINGS_AND_PRECAUTIONS,
    "warning and precautions": LabelSection.WARNINGS_AND_PRECAUTIONS,
    "warnings/precautions": LabelSection.WARNINGS_AND_PRECAUTIONS,
    "warnings_and_precautions": LabelSection.WARNINGS_AND_PRECAUTIONS,
    "adverse reactions": LabelSection.ADVERSE_REACTIONS,
    "adverse_reactions": LabelSection.ADVERSE_REACTIONS,
    "drug interactions": LabelSection.DRUG_INTERACTIONS,
    "drug_interactions": LabelSection.DRUG_INTERACTIONS,
    "use in specific populations": LabelSection.USE_IN_SPECIFIC_POPULATIONS,
    "use_in_specific_populations": LabelSection.USE_IN_SPECIFIC_POPULATIONS,
}


def parse_label_section(source_value: str) -> LabelSection:
    """Map FDA/source section strings to the benchmark section enum."""
    normalized = re.sub(r"\s+", " ", source_value.strip().lower())
    if normalized in _SECTION_ALIASES:
        return _SECTION_ALIASES[normalized]
    raise ValueError(f"unknown label section: {source_value}")


def normalize_active_ingredient_name(
    raw_name: str, normalization_hook: Callable[[str], str] | None = None
) -> str:
    """Normalize ingredient names while preserving a hook for RxNorm/UNII mapping."""
    normalized = re.sub(r"\s+", " ", raw_name.strip().lower())
    if normalization_hook is not None:
        return normalization_hook(normalized)
    return normalized
