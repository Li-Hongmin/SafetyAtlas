"""Summaries for weak-signal conversion stratified by genetics support."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from safetyatlas.features.common import UNIT_KEY_COLUMNS


INTERPRETATION_CAVEAT = (
    "association summary for research triage; not causality, incidence, clinical guidance, "
    "or regulatory conclusion"
)

GROUP_ORDER = [
    "weak_signal_with_genetics",
    "weak_signal_without_genetics",
    "genetics_without_weak_signal",
    "neither_signal_nor_genetics",
]

GROUP_FLAGS = {
    "weak_signal_with_genetics": (True, True),
    "weak_signal_without_genetics": (True, False),
    "genetics_without_weak_signal": (False, True),
    "neither_signal_nor_genetics": (False, False),
}

SUMMARY_COLUMNS = [
    "evidence_group",
    "weak_signal_present",
    "genetics_supported",
    "prediction_unit_count",
    "future_label_change_count",
    "future_label_change_rate",
    "median_weak_signal_score",
    "median_genetics_support_score",
    "interpretation_caveat",
]


def summarize_signal_genetics_conversion(
    outcomes: pd.DataFrame,
    features: pd.DataFrame,
) -> pd.DataFrame:
    """Summarize future label-change rates by weak-signal and genetics support strata."""
    _require_columns(outcomes, [*UNIT_KEY_COLUMNS, "label"], "outcomes")
    _require_columns(
        features,
        [*UNIT_KEY_COLUMNS, "weak_signal_score", "genetics_support_score"],
        "features",
    )

    merged = outcomes[[*UNIT_KEY_COLUMNS, "label"]].merge(
        features[[*UNIT_KEY_COLUMNS, "weak_signal_score", "genetics_support_score"]],
        on=UNIT_KEY_COLUMNS,
        how="left",
    )
    merged["label"] = pd.to_numeric(merged["label"], errors="coerce").fillna(0).astype(int)
    merged["weak_signal_score"] = pd.to_numeric(
        merged["weak_signal_score"], errors="coerce"
    ).fillna(0.0)
    merged["genetics_support_score"] = pd.to_numeric(
        merged["genetics_support_score"], errors="coerce"
    ).fillna(0.0)
    merged["weak_signal_present"] = merged["weak_signal_score"] > 0
    merged["genetics_supported"] = merged["genetics_support_score"] > 0
    merged["evidence_group"] = merged.apply(_evidence_group, axis=1)

    grouped = (
        merged.groupby("evidence_group", sort=False)
        .agg(
            prediction_unit_count=("label", "size"),
            future_label_change_count=("label", "sum"),
            median_weak_signal_score=("weak_signal_score", "median"),
            median_genetics_support_score=("genetics_support_score", "median"),
        )
        .reset_index()
    )

    summary = _empty_summary_frame().merge(grouped, on="evidence_group", how="left")
    summary["prediction_unit_count"] = (
        summary["prediction_unit_count"].fillna(0).astype(int)
    )
    summary["future_label_change_count"] = (
        summary["future_label_change_count"].fillna(0).astype(int)
    )
    summary["future_label_change_rate"] = summary.apply(_future_label_change_rate, axis=1)
    summary["interpretation_caveat"] = INTERPRETATION_CAVEAT
    return summary[SUMMARY_COLUMNS]


def write_signal_genetics_summary(
    outcomes_path: Path,
    features_path: Path,
    output_summary_path: Path,
) -> pd.DataFrame:
    """Write the weak-signal/genetics conversion summary table."""
    summary = summarize_signal_genetics_conversion(
        pd.read_csv(outcomes_path),
        pd.read_csv(features_path),
    )
    output_summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output_summary_path, index=False)
    return summary


def _empty_summary_frame() -> pd.DataFrame:
    rows = [
        {
            "evidence_group": group,
            "weak_signal_present": weak_signal_present,
            "genetics_supported": genetics_supported,
        }
        for group in GROUP_ORDER
        for weak_signal_present, genetics_supported in [GROUP_FLAGS[group]]
    ]
    return pd.DataFrame(rows)


def _evidence_group(row: pd.Series) -> str:
    key = (bool(row["weak_signal_present"]), bool(row["genetics_supported"]))
    for group, flags in GROUP_FLAGS.items():
        if flags == key:
            return group
    raise ValueError(f"unsupported evidence flags: {key}")


def _future_label_change_rate(row: pd.Series) -> float:
    if row["prediction_unit_count"] == 0:
        return float("nan")
    return float(row["future_label_change_count"] / row["prediction_unit_count"])


def _require_columns(frame: pd.DataFrame, columns: list[str], table_name: str) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"{table_name} table missing required columns: {', '.join(missing)}")
