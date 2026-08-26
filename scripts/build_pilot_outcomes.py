#!/usr/bin/env python3
"""Build SafetyAtlas prepared outcomes.csv from normalized label changes."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.benchmark.outcomes import build_outcome_table  # noqa: E402
from safetyatlas.benchmark.outcomes import read_label_changes_csv  # noqa: E402
from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name  # noqa: E402
from safetyatlas.schemas import LabelSection, SafetyDomain  # noqa: E402


def load_config(config_path: Path) -> dict[str, Any]:
    with config_path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def parse_csv_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def parse_int_list(value: str) -> list[int]:
    return [int(item) for item in parse_csv_list(value)]


def read_ingredient_eligibility(path: Path) -> dict[str, set[int]]:
    """Read an outcome-independent ingredient-by-index-year eligibility table."""
    frame = pd.read_csv(path)
    required = ["active_ingredient", "index_year"]
    missing = set(required).difference(frame.columns)
    if missing:
        raise ValueError(f"ingredient eligibility missing columns: {sorted(missing)}")

    frame = frame[required].dropna().copy()
    frame["active_ingredient"] = frame["active_ingredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    frame["index_year"] = pd.to_numeric(frame["index_year"], errors="raise").astype(int)
    return {
        active_ingredient: set(group["index_year"].tolist())
        for active_ingredient, group in frame.groupby("active_ingredient", sort=True)
        if active_ingredient
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--label-changes", type=Path, required=True)
    parser.add_argument("--active-ingredients")
    parser.add_argument("--ingredient-eligibility", type=Path)
    parser.add_argument("--index-years", required=True)
    parser.add_argument("--horizons")
    parser.add_argument("--label-sections")
    parser.add_argument("--safety-domains")
    parser.add_argument("--first-observed-year", type=int, default=2016)
    parser.add_argument("--last-observed-year", type=int, default=2026)
    parser.add_argument("--output-outcomes", type=Path, required=True)
    args = parser.parse_args()

    config = load_config(args.config)
    label_changes = read_label_changes_csv(args.label_changes)
    if args.active_ingredients and args.ingredient_eligibility:
        raise SystemExit("use only one of --active-ingredients or --ingredient-eligibility")
    ingredient_index_years = None
    if args.ingredient_eligibility:
        ingredient_index_years = read_ingredient_eligibility(args.ingredient_eligibility)
        active_ingredients = sorted(ingredient_index_years)
    elif args.active_ingredients:
        active_ingredients = parse_csv_list(args.active_ingredients)
    else:
        active_ingredients = sorted({record.active_ingredient for record in label_changes})
    safety_domains = (
        [SafetyDomain(value) for value in parse_csv_list(args.safety_domains)]
        if args.safety_domains
        else [SafetyDomain(value) for value in config["safety_domains"]]
    )
    label_sections = (
        [LabelSection(value) for value in parse_csv_list(args.label_sections)]
        if args.label_sections
        else [LabelSection(value) for value in config["regulatory_endpoint"]["label_sections"]]
    )
    horizons = (
        parse_int_list(args.horizons)
        if args.horizons
        else list(config["prediction"]["horizons_years"])
    )
    temporal_splits = config["temporal_splits"]

    frame = build_outcome_table(
        label_changes=label_changes,
        active_ingredients=active_ingredients,
        safety_domains=safety_domains,
        label_sections=label_sections,
        index_years=parse_int_list(args.index_years),
        horizons_years=horizons,
        first_observed_year=args.first_observed_year,
        last_observed_year=args.last_observed_year,
        train_outcome_end_year=temporal_splits["train"]["outcome_end_year"],
        validation_outcome_end_year=temporal_splits["validation"]["outcome_end_year"],
        ingredient_index_years=ingredient_index_years,
    )
    args.output_outcomes.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output_outcomes, index=False)
    print(
        json.dumps(
            {
                "outcome_rows": len(frame),
                "positive_rows": int(frame["label"].sum()) if not frame.empty else 0,
                "output_outcomes": str(args.output_outcomes),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
