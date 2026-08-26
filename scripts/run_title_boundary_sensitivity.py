#!/usr/bin/env python3
"""Measure sensitivity to title-visible SrLC substring false matches.

This is a conservative deletion analysis, not a faithful endpoint rebuild: the
original SrLC description text was not retained. It removes every deduplicated
event key whose retained title contains ``adrenal`` for a renal mapping or
``delivery`` for a hepatic mapping, then re-evaluates saved test-set scores.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score


EVENT_KEY = ["active_ingredient", "safety_domain", "label_section", "change_date"]
UNIT_KEY = [
    "active_ingredient",
    "safety_domain",
    "label_section",
    "index_year",
    "horizon_years",
]
MODELS = ("label_history", "full_evidence")


def parse_args() -> argparse.Namespace:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--label-changes",
        type=Path,
        default=root
        / "data/interim/pilot/srlc_range_2016-01-01_2026-06-12/srlc_label_changes.csv",
    )
    parser.add_argument(
        "--predictions",
        type=Path,
        default=root
        / "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/predictions.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root
        / "manuscript/jbhi_r4/endpoint_validation/title_boundary_sensitivity.json",
    )
    return parser.parse_args()


def build_event_index(path: Path) -> tuple[dict[tuple[str, str, str], set[int]], set[tuple]]:
    events = pd.read_csv(path)
    title = events["section_title"].fillna("").str.lower()
    flagged = (
        events["safety_domain"].eq("renal") & title.str.contains("adrenal", regex=False)
    ) | (
        events["safety_domain"].eq("hepatic")
        & title.str.contains("delivery", regex=False)
    )
    flagged_keys = set(
        events.loc[flagged, EVENT_KEY]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    )
    event_years: dict[tuple[str, str, str], set[int]] = defaultdict(set)
    for event in events[EVENT_KEY].drop_duplicates().itertuples(index=False, name=None):
        if event not in flagged_keys:
            event_years[event[:3]].add(pd.Timestamp(event[3]).year)
    return dict(event_years), flagged_keys


def relabel(frame: pd.DataFrame, event_years: dict[tuple[str, str, str], set[int]]) -> pd.Series:
    values = []
    for row in frame.itertuples(index=False):
        years = event_years.get(
            (row.active_ingredient, row.safety_domain, row.label_section), ()
        )
        values.append(
            int(
                any(
                    row.index_year < year <= row.index_year + row.horizon_years
                    for year in years
                )
            )
        )
    return pd.Series(values, index=frame.index, dtype="int8")


def metric(labels: pd.Series, scores: pd.Series) -> dict[str, float]:
    return {
        "auroc": float(roc_auc_score(labels, scores)),
        "ap": float(average_precision_score(labels, scores)),
    }


def topk(frame: pd.DataFrame, label_column: str) -> dict[str, dict[str, dict[str, int]]]:
    result: dict[str, dict[str, dict[str, int]]] = {}
    for horizon, horizon_frame in frame.groupby("horizon_years"):
        result[str(int(horizon))] = {}
        for model in MODELS:
            ordered = horizon_frame.sort_values(
                [model, "active_ingredient", "safety_domain", "label_section", "index_year"],
                ascending=[False, True, True, True, True],
                kind="stable",
            )
            result[str(int(horizon))][model] = {
                str(k): {"tp": int(ordered.head(k)[label_column].sum())}
                for k in (50, 100)
            }
    return result


def main() -> int:
    args = parse_args()
    event_years, flagged_keys = build_event_index(args.label_changes)
    parts = []
    usecols = ["model_variant", "split", *UNIT_KEY, "label", "risk_score"]
    for chunk in pd.read_csv(args.predictions, usecols=usecols, chunksize=250_000):
        selected = chunk[
            chunk["split"].eq("test") & chunk["model_variant"].isin(MODELS)
        ].copy()
        if selected.empty:
            continue
        selected["conservative_label"] = relabel(selected, event_years)
        parts.append(selected.drop(columns="split"))
    predictions = pd.concat(parts, ignore_index=True)

    index = [*UNIT_KEY, "label", "conservative_label"]
    wide = predictions.pivot(index=index, columns="model_variant", values="risk_score").reset_index()
    if set(MODELS).difference(wide.columns):
        raise ValueError("saved predictions do not contain both requested models")

    models = {}
    for model in MODELS:
        old = metric(wide["label"], wide[model])
        conservative = metric(wide["conservative_label"], wide[model])
        models[model] = {
            "reported_labels": old,
            "conservative_deletion_labels": conservative,
            "change": {name: conservative[name] - old[name] for name in old},
        }

    old_difference = {
        name: models["full_evidence"]["reported_labels"][name]
        - models["label_history"]["reported_labels"][name]
        for name in ("auroc", "ap")
    }
    conservative_difference = {
        name: models["full_evidence"]["conservative_deletion_labels"][name]
        - models["label_history"]["conservative_deletion_labels"][name]
        for name in ("auroc", "ap")
    }
    result = {
        "interpretation_boundary": (
            "Conservative title-only deletion sensitivity using unchanged saved model scores; "
            "not a word-boundary endpoint rebuild or model refit because SrLC descriptions were not retained."
        ),
        "flagged_deduplicated_event_keys": len(flagged_keys),
        "test_rows": len(wide),
        "reported_positive_rows": int(wide["label"].sum()),
        "conservative_positive_rows": int(wide["conservative_label"].sum()),
        "positive_to_negative_flips": int(
            (wide["label"].eq(1) & wide["conservative_label"].eq(0)).sum()
        ),
        "models": models,
        "full_minus_history": {
            "reported_labels": old_difference,
            "conservative_deletion_labels": conservative_difference,
            "change": {
                name: conservative_difference[name] - old_difference[name]
                for name in old_difference
            },
        },
        "topk_reported_labels": topk(wide, "label"),
        "topk_conservative_deletion_labels": topk(wide, "conservative_label"),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
