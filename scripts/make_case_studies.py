#!/usr/bin/env python3
"""Write case-study candidate rows from ranked prediction outputs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


CASE_TYPE_ORDER = ["true_positive", "plausible_false_positive", "false_negative"]
CASE_STUDY_CAVEAT = (
    "case-study candidate for research interpretation; not proof of causality, clinical guidance, "
    "or regulatory conclusion"
)


def build_case_studies(
    predictions: pd.DataFrame,
    model_variant: str,
    split: str,
    per_type: int,
) -> pd.DataFrame:
    """Select true-positive, plausible-false-positive, and false-negative candidates."""
    if per_type <= 0:
        raise ValueError("per_type must be positive")
    _require_columns(predictions, ["model_variant", "split", "label", "risk_score"])

    scoped = predictions[
        (predictions["model_variant"].astype(str) == model_variant)
        & (predictions["split"].astype(str) == split)
    ].copy()
    scoped["label"] = pd.to_numeric(scoped["label"], errors="coerce").fillna(0).astype(int)
    scoped["risk_score"] = pd.to_numeric(scoped["risk_score"], errors="coerce").fillna(0.0)

    true_positives = _select_case_type(
        scoped[(scoped["label"] == 1) & (scoped["risk_score"] > 0)],
        "true_positive",
        per_type,
        ascending=False,
    )
    plausible_false_positives = _select_case_type(
        scoped[scoped["label"] == 0],
        "plausible_false_positive",
        per_type,
        ascending=False,
    )
    false_negative_pool = scoped[
        (scoped["label"] == 1) & ~scoped.index.isin(true_positives.index)
    ]
    false_negatives = _select_case_type(
        false_negative_pool,
        "false_negative",
        per_type,
        ascending=True,
    )

    parts = [true_positives, plausible_false_positives, false_negatives]
    selected = [part for part in parts if not part.empty]
    if not selected:
        return pd.DataFrame(columns=["case_type", "case_study_caveat"])

    case_studies = pd.concat(selected, ignore_index=True)
    case_studies["case_type_order"] = case_studies["case_type"].map(
        {case_type: index for index, case_type in enumerate(CASE_TYPE_ORDER)}
    )
    case_studies = case_studies.sort_values(
        ["case_type_order", "risk_score"],
        ascending=[True, False],
    ).drop(columns=["case_type_order"])
    case_studies["case_study_caveat"] = CASE_STUDY_CAVEAT
    return case_studies.reset_index(drop=True)


def _select_case_type(
    frame: pd.DataFrame,
    case_type: str,
    per_type: int,
    ascending: bool,
) -> pd.DataFrame:
    selected = frame.sort_values("risk_score", ascending=ascending).head(per_type).copy()
    if selected.empty:
        return selected
    selected.insert(0, "case_type", case_type)
    return selected


def _require_columns(frame: pd.DataFrame, columns: list[str]) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"predictions.csv missing columns: {', '.join(missing)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--model-variant", default="full_evidence")
    parser.add_argument("--split", default="test")
    parser.add_argument("--per-type", type=int, default=3)
    parser.add_argument("--output-case-studies", type=Path, required=True)
    args = parser.parse_args()

    predictions = pd.read_csv(args.predictions)
    case_studies = build_case_studies(
        predictions,
        model_variant=args.model_variant,
        split=args.split,
        per_type=args.per_type,
    )
    args.output_case_studies.parent.mkdir(parents=True, exist_ok=True)
    case_studies.to_csv(args.output_case_studies, index=False)
    print(
        json.dumps(
            {
                "case_study_rows": len(case_studies),
                "output_case_studies": str(args.output_case_studies),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
