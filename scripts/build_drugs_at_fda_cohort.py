#!/usr/bin/env python3
"""Build a Drugs@FDA ingredient cohort without using SrLC outcomes."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name  # noqa: E402


def parse_index_years(value: str) -> list[int]:
    """Parse a comma-separated list of index years."""
    return sorted({int(item.strip()) for item in value.split(",") if item.strip()})


def build_drugs_at_fda_cohort(
    products: pd.DataFrame,
    applications: pd.DataFrame,
    submissions: pd.DataFrame,
    *,
    snapshot_date: str,
    index_years: list[int],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return application-level approvals and ingredient-year eligibility."""
    approved_originals = submissions[
        submissions["SubmissionType"].astype(str).str.strip().str.upper().eq("ORIG")
        & submissions["SubmissionStatus"].astype(str).str.strip().str.upper().eq("AP")
    ].copy()
    approved_originals["original_approval_date"] = pd.to_datetime(
        approved_originals["SubmissionStatusDate"], errors="coerce"
    ).dt.normalize()
    approval_dates = (
        approved_originals.dropna(subset=["original_approval_date"])
        .groupby("ApplNo", as_index=False)["original_approval_date"]
        .min()
    )

    product_ingredients = products[["ApplNo", "ActiveIngredient"]].dropna().drop_duplicates()
    product_ingredients["active_ingredient"] = product_ingredients["ActiveIngredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    application_types = applications[["ApplNo", "ApplType"]].drop_duplicates("ApplNo")
    approvals = product_ingredients.merge(application_types, on="ApplNo", how="left").merge(
        approval_dates, on="ApplNo", how="left"
    )
    approvals = approvals.rename(
        columns={
            "ActiveIngredient": "source_active_ingredient",
            "ApplNo": "application_number",
            "ApplType": "application_type",
        }
    )
    approvals["snapshot_date"] = snapshot_date
    approvals = approvals[
        [
            "source_active_ingredient",
            "active_ingredient",
            "application_number",
            "application_type",
            "original_approval_date",
            "snapshot_date",
        ]
    ].sort_values(["active_ingredient", "application_number"], kind="stable")

    ingredient_approvals = (
        approvals.dropna(subset=["original_approval_date"])
        .groupby("active_ingredient", as_index=False)
        .agg(
            original_approval_date=("original_approval_date", "min"),
            application_count=("application_number", "nunique"),
        )
    )
    eligibility_rows = []
    for row in ingredient_approvals.itertuples(index=False):
        for index_year in index_years:
            if row.original_approval_date < pd.Timestamp(year=index_year, month=1, day=1):
                eligibility_rows.append(
                    {
                        "active_ingredient": row.active_ingredient,
                        "index_year": index_year,
                        "original_approval_date": row.original_approval_date,
                        "application_count": row.application_count,
                        "snapshot_date": snapshot_date,
                    }
                )
    eligibility = pd.DataFrame(
        eligibility_rows,
        columns=[
            "active_ingredient",
            "index_year",
            "original_approval_date",
            "application_count",
            "snapshot_date",
        ],
    )
    return approvals.reset_index(drop=True), eligibility


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--products", type=Path, required=True)
    parser.add_argument("--applications", type=Path, required=True)
    parser.add_argument("--submissions", type=Path, required=True)
    parser.add_argument("--snapshot-date", required=True)
    parser.add_argument("--index-years", required=True)
    parser.add_argument("--output-approvals", type=Path, required=True)
    parser.add_argument("--output-eligibility", type=Path, required=True)
    args = parser.parse_args()

    approvals, eligibility = build_drugs_at_fda_cohort(
        pd.read_csv(args.products, sep="\t", dtype={"ApplNo": str}, encoding="cp1252"),
        pd.read_csv(args.applications, sep="\t", dtype={"ApplNo": str}, encoding="cp1252"),
        pd.read_csv(args.submissions, sep="\t", dtype={"ApplNo": str}, encoding="cp1252"),
        snapshot_date=args.snapshot_date,
        index_years=parse_index_years(args.index_years),
    )
    args.output_approvals.parent.mkdir(parents=True, exist_ok=True)
    args.output_eligibility.parent.mkdir(parents=True, exist_ok=True)
    approvals.to_csv(args.output_approvals, index=False, date_format="%Y-%m-%d")
    eligibility.to_csv(args.output_eligibility, index=False, date_format="%Y-%m-%d")
    print(
        json.dumps(
            {
                "approval_rows": len(approvals),
                "dated_ingredients": approvals.dropna(subset=["original_approval_date"])[
                    "active_ingredient"
                ].nunique(),
                "eligibility_rows": len(eligibility),
                "eligible_ingredients": eligibility["active_ingredient"].nunique(),
                "output_approvals": str(args.output_approvals),
                "output_eligibility": str(args.output_eligibility),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
