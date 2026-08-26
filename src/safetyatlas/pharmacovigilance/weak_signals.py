"""Normalization for weak spontaneous-report signal seed tables."""

from __future__ import annotations

import pandas as pd

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name


WEAK_SIGNAL_COLUMNS = [
    "active_ingredient",
    "event_term",
    "safety_domain",
    "calendar_quarter",
    "signal_year",
    "report_count",
    "background_count",
    "disproportionality_score",
    "shrinkage_score",
    "signal_score",
    "minimum_count_passed",
    "evidence_source",
    "source_snapshot_date",
]


def build_weak_signal_seed(
    raw_signals: pd.DataFrame,
    minimum_report_count: int = 3,
) -> pd.DataFrame:
    """Normalize FAERS/AEMS-like weak signals without treating them as labels."""
    if raw_signals.empty:
        return pd.DataFrame(columns=WEAK_SIGNAL_COLUMNS)
    _require_columns(
        raw_signals,
        [
            "active_ingredient",
            "event_term",
            "safety_domain",
            "report_count",
            "disproportionality_score",
        ],
    )

    frame = raw_signals.copy()
    _ensure_optional_columns(
        frame,
        [
            "calendar_quarter",
            "background_count",
            "shrinkage_score",
            "evidence_source",
            "source_snapshot_date",
        ],
    )

    frame["active_ingredient"] = frame["active_ingredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    frame["event_term"] = frame["event_term"].map(lambda value: str(value).strip())
    frame["safety_domain"] = frame["safety_domain"].map(lambda value: str(value).strip().lower())
    frame["report_count"] = pd.to_numeric(frame["report_count"], errors="coerce").fillna(0)
    frame["background_count"] = pd.to_numeric(
        frame["background_count"], errors="coerce"
    ).fillna(0)
    frame["disproportionality_score"] = pd.to_numeric(
        frame["disproportionality_score"], errors="coerce"
    ).fillna(0.0)
    frame["shrinkage_score"] = pd.to_numeric(frame["shrinkage_score"], errors="coerce")
    frame["signal_score"] = frame["shrinkage_score"].fillna(frame["disproportionality_score"])
    frame["signal_year"] = _resolve_signal_year(frame)

    if "minimum_count_passed" in frame:
        frame["minimum_count_passed"] = frame["minimum_count_passed"].map(_to_bool)
    else:
        frame["minimum_count_passed"] = frame["report_count"] >= minimum_report_count

    frame = frame[
        (frame["active_ingredient"] != "")
        & (frame["event_term"] != "")
        & frame["signal_year"].notna()
        & frame["minimum_count_passed"]
    ].copy()
    if frame.empty:
        return pd.DataFrame(columns=WEAK_SIGNAL_COLUMNS)

    frame["signal_year"] = frame["signal_year"].astype(int)
    frame["minimum_count_passed"] = frame["minimum_count_passed"].astype(bool)
    return frame[WEAK_SIGNAL_COLUMNS].sort_values(
        ["active_ingredient", "safety_domain", "signal_year", "event_term"]
    ).reset_index(drop=True)


def _require_columns(frame: pd.DataFrame, columns: list[str]) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"raw weak signals missing required columns: {', '.join(missing)}")


def _ensure_optional_columns(frame: pd.DataFrame, columns: list[str]) -> None:
    for column in columns:
        if column not in frame:
            frame[column] = ""


def _resolve_signal_year(frame: pd.DataFrame) -> pd.Series:
    if "signal_year" in frame:
        year = pd.to_numeric(frame["signal_year"], errors="coerce")
    else:
        year = pd.Series(pd.NA, index=frame.index)
    quarter_year = frame["calendar_quarter"].map(lambda value: str(value).strip()[:4])
    return year.fillna(pd.to_numeric(quarter_year, errors="coerce"))


def _to_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n", ""}:
        return False
    return bool(value)
