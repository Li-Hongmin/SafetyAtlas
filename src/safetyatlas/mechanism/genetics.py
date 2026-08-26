"""Human-genetics seed-table normalization for pilot mechanism evidence."""

from __future__ import annotations

import math
from collections.abc import Iterable

import pandas as pd


GENETICS_SEED_COLUMNS = [
    "target_gene",
    "safety_domain",
    "association_score",
    "evidence_count",
    "evidence_type",
    "source_name",
    "source_snapshot_date",
    "first_evidence_available_year",
    "last_evidence_available_year",
    "supporting_phenotypes",
    "ontology_ids",
    "min_p_value",
    "effect_direction",
]

_PILOT_DOMAINS = {"cardiac", "hepatic", "renal"}
_DOMAIN_KEYWORDS = {
    "cardiac": (
        "arrhythm",
        "atrial",
        "cardiac",
        "cardio",
        "cardiovascular",
        "coronary",
        "heart",
        "myocard",
        "qt",
        "ventricular",
    ),
    "hepatic": (
        "bilirubin",
        "cholest",
        "cirrhosis",
        "hepatic",
        "hepatocyte",
        "liver",
        "transaminase",
    ),
    "renal": (
        "albuminuria",
        "creatinine",
        "glomerul",
        "kidney",
        "nephro",
        "proteinuria",
        "renal",
    ),
}
_OPTIONAL_TEXT_COLUMNS = [
    "phenotype",
    "ontology_id",
    "evidence_type",
    "source_name",
    "source_snapshot_date",
    "evidence_available_date",
    "effect_direction",
]


def build_genetics_seed(raw_evidence: pd.DataFrame) -> pd.DataFrame:
    """Normalize raw gene-phenotype evidence into one row per target-domain pair."""
    if raw_evidence.empty:
        return pd.DataFrame(columns=GENETICS_SEED_COLUMNS)
    _require_columns(raw_evidence, ["target_gene", "association_score"])

    frame = raw_evidence.copy()
    for column in _OPTIONAL_TEXT_COLUMNS:
        if column not in frame:
            frame[column] = ""

    frame["target_gene"] = frame["target_gene"].map(_normalize_gene_symbol)
    frame["safety_domain"] = frame.apply(_resolve_safety_domain, axis=1)
    frame["association_score"] = pd.to_numeric(
        frame["association_score"], errors="coerce"
    ).fillna(0.0)
    if "p_value" not in frame:
        frame["p_value"] = math.nan
    frame["p_value"] = pd.to_numeric(frame["p_value"], errors="coerce")
    frame["evidence_available_year"] = _evidence_available_years(
        frame["evidence_available_date"]
    )

    frame = frame[(frame["target_gene"] != "") & frame["safety_domain"].notna()].copy()
    if frame.empty:
        return pd.DataFrame(columns=GENETICS_SEED_COLUMNS)

    grouped = (
        frame.groupby(["target_gene", "safety_domain"], sort=True)
        .agg(
            association_score=("association_score", "max"),
            evidence_count=("association_score", "size"),
            evidence_type=("evidence_type", _join_unique),
            source_name=("source_name", _join_unique),
            source_snapshot_date=("source_snapshot_date", _join_unique),
            first_evidence_available_year=("evidence_available_year", _min_or_nan),
            last_evidence_available_year=("evidence_available_year", _max_or_nan),
            supporting_phenotypes=("phenotype", _join_unique),
            ontology_ids=("ontology_id", _join_unique),
            min_p_value=("p_value", _min_or_nan),
            effect_direction=("effect_direction", _join_unique),
        )
        .reset_index()
    )
    return grouped[GENETICS_SEED_COLUMNS]


def _require_columns(frame: pd.DataFrame, columns: Iterable[str]) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"raw genetics evidence missing required columns: {', '.join(missing)}")


def _normalize_gene_symbol(value: object) -> str:
    return str(value).strip().upper()


def _resolve_safety_domain(row: pd.Series) -> str | None:
    explicit = str(row.get("safety_domain", "")).strip().lower()
    if explicit in _PILOT_DOMAINS:
        return explicit

    evidence_text = " ".join(
        str(row.get(column, "")).lower()
        for column in ("phenotype", "ontology_id")
        if pd.notna(row.get(column, ""))
    )
    for domain, keywords in _DOMAIN_KEYWORDS.items():
        if any(keyword in evidence_text for keyword in keywords):
            return domain
    return None


def _join_unique(values: pd.Series) -> str:
    unique_values = sorted(
        {
            str(value).strip()
            for value in values
            if pd.notna(value) and str(value).strip()
        }
    )
    return ";".join(unique_values)


def _min_or_nan(values: pd.Series) -> float:
    valid_values = pd.to_numeric(values, errors="coerce").dropna()
    if valid_values.empty:
        return math.nan
    return float(valid_values.min())


def _max_or_nan(values: pd.Series) -> float:
    valid_values = pd.to_numeric(values, errors="coerce").dropna()
    if valid_values.empty:
        return math.nan
    return float(valid_values.max())


def _evidence_available_years(values: pd.Series) -> pd.Series:
    dates = pd.to_datetime(values, errors="coerce")
    return dates.dt.year
