"""Historical regulatory label-change baseline features."""

from __future__ import annotations

from bisect import bisect_left

import pandas as pd

from safetyatlas.features.common import UNIT_KEY_COLUMNS, empty_unit_frame, units_to_frame
from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name
from safetyatlas.schemas import PredictionUnit


LABEL_HISTORY_FEATURE_DEFAULTS = {
    "prior_domain_label_change_count": 0,
    "prior_section_label_change_count": 0,
    "prior_any_label_change_count": 0,
    "has_prior_domain_label_change": 0,
    "max_prior_label_change_year": pd.NA,
}


def build_label_history_features(
    units: list[PredictionUnit],
    label_changes: pd.DataFrame,
) -> pd.DataFrame:
    """Count pre-index regulatory label-change history for each prediction unit."""
    if label_changes.empty:
        return empty_unit_frame(units, LABEL_HISTORY_FEATURE_DEFAULTS)

    changes = label_changes.copy()
    changes["active_ingredient"] = changes["active_ingredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    changes["safety_domain"] = changes["safety_domain"].map(lambda value: str(value).strip().lower())
    changes["label_section"] = changes["label_section"].map(lambda value: str(value).strip().lower())
    changes["change_date"] = pd.to_datetime(changes["change_date"], format="mixed").dt.normalize()
    changes = changes.drop_duplicates(
        ["active_ingredient", "safety_domain", "label_section", "change_date"]
    )
    changes["change_year"] = changes["change_date"].dt.year

    any_years: dict[str, list[int]] = {}
    domain_years: dict[tuple[str, str], list[int]] = {}
    section_years: dict[tuple[str, str], list[int]] = {}
    for change in changes.itertuples(index=False):
        active_ingredient = str(change.active_ingredient)
        change_year = int(change.change_year)
        any_years.setdefault(active_ingredient, []).append(change_year)
        domain_years.setdefault((active_ingredient, str(change.safety_domain)), []).append(
            change_year
        )
        section_years.setdefault((active_ingredient, str(change.label_section)), []).append(
            change_year
        )
    for lookup in (any_years, domain_years, section_years):
        for years in lookup.values():
            years.sort()

    unit_frame = units_to_frame(units)
    rows = []
    for unit in unit_frame.to_dict(orient="records"):
        ingredient_years = any_years.get(unit["active_ingredient"], [])
        ingredient_domain_years = domain_years.get(
            (unit["active_ingredient"], unit["safety_domain"]), []
        )
        ingredient_section_years = section_years.get(
            (unit["active_ingredient"], unit["label_section"]), []
        )
        prior_count = bisect_left(ingredient_years, unit["index_year"])
        prior_domain_count = bisect_left(ingredient_domain_years, unit["index_year"])
        prior_section_count = bisect_left(ingredient_section_years, unit["index_year"])
        rows.append(
            {
                **{column: unit[column] for column in UNIT_KEY_COLUMNS},
                "prior_domain_label_change_count": prior_domain_count,
                "prior_section_label_change_count": prior_section_count,
                "prior_any_label_change_count": prior_count,
                "has_prior_domain_label_change": int(prior_domain_count > 0),
                "max_prior_label_change_year": (
                    ingredient_years[prior_count - 1] if prior_count else pd.NA
                ),
            }
        )
    return pd.DataFrame(rows, columns=UNIT_KEY_COLUMNS + list(LABEL_HISTORY_FEATURE_DEFAULTS))
