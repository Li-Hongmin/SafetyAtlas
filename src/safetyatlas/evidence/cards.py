"""Evidence-card construction and mechanism-evidence enrichment."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name
from safetyatlas.schemas import EvidenceCard, LabelSection, PredictionUnit, SafetyDomain


def _split_semicolon(value: Any) -> list[str]:
    if pd.isna(value) or value == "":
        return []
    return [part.strip() for part in str(value).split(";") if part.strip()]


def row_to_evidence_card(row: pd.Series) -> EvidenceCard:
    """Convert one prediction row into a validated evidence card."""
    prediction = PredictionUnit(
        active_ingredient=str(row["active_ingredient"]),
        safety_domain=SafetyDomain(str(row["safety_domain"])),
        label_section=LabelSection(str(row["label_section"])),
        index_year=int(row["index_year"]),
        horizon_years=int(row["horizon_years"]),
    )
    uncertainty = _split_semicolon(row.get("uncertainty", ""))
    uncertainty.extend(_split_semicolon(row.get("research_caveat", "")))
    return EvidenceCard(
        prediction=prediction,
        risk_score=float(row["risk_score"]),
        supporting_targets=_split_semicolon(row.get("supporting_targets", "")),
        implicated_cell_types=_split_semicolon(row.get("implicated_cell_types", "")),
        genetics_support=_split_semicolon(row.get("genetics_support", "")),
        weak_pharmacovigilance_signals=_split_semicolon(
            row.get("weak_pharmacovigilance_signals", "")
        ),
        source_timestamps=_split_semicolon(row.get("source_timestamps", "")),
        uncertainty=uncertainty,
    )


def enrich_prediction_rows(
    predictions: pd.DataFrame,
    target_edges: pd.DataFrame | None = None,
    cell_type_exposure: pd.DataFrame | None = None,
    genetics: pd.DataFrame | None = None,
    weak_signals: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Add traceable mechanism evidence strings from optional seed tables."""
    enriched = predictions.copy()
    target_edges = _prepare_target_edges(target_edges)
    cell_type_exposure = _prepare_cell_type_exposure(cell_type_exposure)
    genetics = _prepare_genetics(genetics)
    weak_signals = _prepare_weak_signals(weak_signals)

    for index, row in enriched.iterrows():
        active_ingredient = _normalize_active_ingredient(row["active_ingredient"])
        safety_domain = str(row["safety_domain"]).strip().lower()
        index_year = int(row["index_year"])

        target_genes = _target_genes_for_prediction(target_edges, active_ingredient)
        enriched.at[index, "supporting_targets"] = _merge_evidence_values(
            row.get("supporting_targets", ""),
            target_genes,
        )
        enriched.at[index, "implicated_cell_types"] = _merge_evidence_values(
            row.get("implicated_cell_types", ""),
            _cell_type_evidence_for_prediction(
                cell_type_exposure,
                active_ingredient,
                safety_domain,
            ),
        )
        enriched.at[index, "genetics_support"] = _merge_evidence_values(
            row.get("genetics_support", ""),
            _genetics_evidence_for_prediction(
                genetics,
                target_genes,
                safety_domain,
            ),
        )
        enriched.at[index, "weak_pharmacovigilance_signals"] = _merge_evidence_values(
            row.get("weak_pharmacovigilance_signals", ""),
            _weak_signal_evidence_for_prediction(
                weak_signals,
                active_ingredient,
                safety_domain,
                index_year,
            ),
        )
        enriched.at[index, "source_timestamps"] = _merge_evidence_values(
            row.get("source_timestamps", ""),
            [
                *_genetics_source_timestamps(genetics, target_genes, safety_domain),
                *_weak_signal_source_timestamps(
                    weak_signals,
                    active_ingredient,
                    safety_domain,
                    index_year,
                ),
            ],
        )

    return enriched


def card_filename(card: EvidenceCard, model_variant: str | None = None) -> str:
    """Create a stable evidence-card filename from the prediction unit."""
    unit = card.prediction
    prefix = f"{model_variant}__" if model_variant else ""
    stem = (
        f"{prefix}{unit.active_ingredient}__{unit.safety_domain.value}__{unit.label_section.value}"
        f"__{unit.index_year}__{unit.horizon_years}"
    )
    safe_stem = re.sub(r"[^a-zA-Z0-9_.-]+", "_", stem)
    return f"{safe_stem}.json"


def write_evidence_cards(
    predictions_path: Path,
    output_dir: Path,
    target_edges_path: Path | None = None,
    cell_type_exposure_path: Path | None = None,
    genetics_path: Path | None = None,
    weak_signals_path: Path | None = None,
    manifest_path: Path | None = None,
) -> list[Path]:
    """Write one JSON file per prediction row."""
    predictions = pd.read_csv(predictions_path)
    predictions = enrich_prediction_rows(
        predictions,
        target_edges=_read_optional_csv(target_edges_path),
        cell_type_exposure=_read_optional_csv(cell_type_exposure_path),
        genetics=_read_optional_csv(genetics_path),
        weak_signals=_read_optional_csv(weak_signals_path),
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    manifest_rows: list[dict[str, object]] = []

    for _, row in predictions.iterrows():
        card = row_to_evidence_card(row)
        model_variant = _nullable_text(row.get("model_variant", ""))
        output_path = output_dir / card_filename(card, model_variant=model_variant)
        output_path.write_text(
            json.dumps(card.model_dump(mode="json"), indent=2, sort_keys=True),
            encoding="utf-8",
        )
        written.append(output_path)
        manifest_rows.append(_evidence_card_manifest_row(output_path, card))

    if manifest_path is not None:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(manifest_rows, columns=_EVIDENCE_CARD_MANIFEST_COLUMNS).to_csv(
            manifest_path,
            index=False,
        )

    return written


_EVIDENCE_CARD_CAVEAT = (
    "evidence card for research interpretation only; not clinical guidance, not causality, "
    "and not a regulatory conclusion"
)

_EVIDENCE_CARD_MANIFEST_COLUMNS = [
    "card_path",
    "active_ingredient",
    "safety_domain",
    "label_section",
    "index_year",
    "horizon_years",
    "risk_score",
    "supporting_target_count",
    "implicated_cell_type_count",
    "genetics_support_count",
    "weak_signal_count",
    "uncertainty_count",
    "source_timestamp_count",
    "evidence_layer_count",
    "card_caveat",
]


def _evidence_card_manifest_row(output_path: Path, card: EvidenceCard) -> dict[str, object]:
    unit = card.prediction
    return {
        "card_path": str(output_path),
        "active_ingredient": unit.active_ingredient,
        "safety_domain": unit.safety_domain.value,
        "label_section": unit.label_section.value,
        "index_year": unit.index_year,
        "horizon_years": unit.horizon_years,
        "risk_score": card.risk_score,
        "supporting_target_count": len(card.supporting_targets),
        "implicated_cell_type_count": len(card.implicated_cell_types),
        "genetics_support_count": len(card.genetics_support),
        "weak_signal_count": len(card.weak_pharmacovigilance_signals),
        "uncertainty_count": len(card.uncertainty),
        "source_timestamp_count": len(card.source_timestamps),
        "evidence_layer_count": _evidence_layer_count(card),
        "card_caveat": _EVIDENCE_CARD_CAVEAT,
    }


def _evidence_layer_count(card: EvidenceCard) -> int:
    evidence_layers = (
        card.supporting_targets,
        card.implicated_cell_types,
        card.genetics_support,
        card.weak_pharmacovigilance_signals,
    )
    return sum(1 for layer in evidence_layers if layer)


def _nullable_text(value: Any) -> str | None:
    if pd.isna(value) or value == "":
        return None
    return str(value)


def _read_optional_csv(path: Path | None) -> pd.DataFrame | None:
    if path is None:
        return None
    return pd.read_csv(path)


def _prepare_target_edges(frame: pd.DataFrame | None) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame(columns=["active_ingredient", "target_gene"])
    _require_columns(frame, ["active_ingredient", "target_gene"])
    prepared = frame.copy()
    prepared["active_ingredient"] = prepared["active_ingredient"].map(_normalize_active_ingredient)
    prepared["target_gene"] = prepared["target_gene"].map(_normalize_gene)
    return prepared[prepared["target_gene"] != ""]


def _prepare_cell_type_exposure(frame: pd.DataFrame | None) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame(
            columns=[
                "active_ingredient",
                "target_gene",
                "safety_domain",
                "cell_type",
                "target_weight",
                "expression_value",
                "specificity_value",
                "atlas_name",
                "exposure_score",
            ]
        )
    _require_columns(
        frame,
        [
            "active_ingredient",
            "target_gene",
            "safety_domain",
            "cell_type",
            "target_weight",
            "expression_value",
            "specificity_value",
        ],
    )
    prepared = frame.copy()
    if "atlas_name" not in prepared:
        prepared["atlas_name"] = ""
    prepared["active_ingredient"] = prepared["active_ingredient"].map(_normalize_active_ingredient)
    prepared["target_gene"] = prepared["target_gene"].map(_normalize_gene)
    prepared["safety_domain"] = prepared["safety_domain"].map(lambda value: str(value).lower())
    prepared["target_weight"] = pd.to_numeric(prepared["target_weight"], errors="coerce").fillna(0)
    prepared["expression_value"] = pd.to_numeric(
        prepared["expression_value"], errors="coerce"
    ).fillna(0)
    prepared["specificity_value"] = pd.to_numeric(
        prepared["specificity_value"], errors="coerce"
    ).fillna(0)
    prepared["exposure_score"] = (
        prepared["target_weight"] * prepared["expression_value"] * prepared["specificity_value"]
    )
    return prepared


def _prepare_genetics(frame: pd.DataFrame | None) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame(
            columns=[
                "target_gene",
                "safety_domain",
                "association_score",
                "evidence_type",
                "source_name",
                "source_snapshot_date",
                "supporting_phenotypes",
            ]
        )
    _require_columns(frame, ["target_gene", "safety_domain", "association_score"])
    prepared = frame.copy()
    for column in ("evidence_type", "source_name", "source_snapshot_date", "supporting_phenotypes"):
        if column not in prepared:
            prepared[column] = ""
    prepared["target_gene"] = prepared["target_gene"].map(_normalize_gene)
    prepared["safety_domain"] = prepared["safety_domain"].map(lambda value: str(value).lower())
    prepared["association_score"] = pd.to_numeric(
        prepared["association_score"], errors="coerce"
    ).fillna(0)
    return prepared


def _prepare_weak_signals(frame: pd.DataFrame | None) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame(
            columns=[
                "active_ingredient",
                "event_term",
                "safety_domain",
                "signal_year",
                "report_count",
                "signal_score",
                "evidence_source",
                "source_snapshot_date",
            ]
        )
    _require_columns(
        frame,
        ["active_ingredient", "event_term", "safety_domain", "signal_year", "signal_score"],
    )
    prepared = frame.copy()
    for column, default in (
        ("report_count", 0),
        ("evidence_source", ""),
        ("source_snapshot_date", ""),
    ):
        if column not in prepared:
            prepared[column] = default
    prepared["active_ingredient"] = prepared["active_ingredient"].map(_normalize_active_ingredient)
    prepared["safety_domain"] = prepared["safety_domain"].map(lambda value: str(value).lower())
    prepared["signal_year"] = pd.to_numeric(prepared["signal_year"], errors="coerce")
    prepared["report_count"] = pd.to_numeric(prepared["report_count"], errors="coerce").fillna(0)
    prepared["signal_score"] = pd.to_numeric(prepared["signal_score"], errors="coerce").fillna(0)
    return prepared[prepared["signal_year"].notna()].copy()


def _require_columns(frame: pd.DataFrame, columns: list[str]) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"evidence table missing required columns: {', '.join(missing)}")


def _normalize_active_ingredient(value: object) -> str:
    return normalize_active_ingredient_name(str(value))


def _normalize_gene(value: object) -> str:
    return str(value).strip().upper()


def _target_genes_for_prediction(target_edges: pd.DataFrame, active_ingredient: str) -> list[str]:
    if target_edges.empty:
        return []
    rows = target_edges[target_edges["active_ingredient"] == active_ingredient]
    return sorted(rows["target_gene"].dropna().astype(str).unique())


def _cell_type_evidence_for_prediction(
    cell_type_exposure: pd.DataFrame,
    active_ingredient: str,
    safety_domain: str,
) -> list[str]:
    if cell_type_exposure.empty:
        return []
    rows = cell_type_exposure[
        (cell_type_exposure["active_ingredient"] == active_ingredient)
        & (cell_type_exposure["safety_domain"] == safety_domain)
    ].copy()
    if rows.empty:
        return []
    rows = rows.sort_values(
        ["exposure_score", "target_gene", "cell_type"], ascending=[False, True, True]
    )
    return [
        (
            f"{row.target_gene}:{row.cell_type} "
            f"(atlas={_clean_text(row.atlas_name)}, exposure={_format_number(row.exposure_score)})"
        )
        for row in rows.itertuples(index=False)
    ]


def _genetics_evidence_for_prediction(
    genetics: pd.DataFrame,
    target_genes: list[str],
    safety_domain: str,
) -> list[str]:
    if genetics.empty or not target_genes:
        return []
    rows = genetics[
        genetics["target_gene"].isin(target_genes) & (genetics["safety_domain"] == safety_domain)
    ].copy()
    if rows.empty:
        return []
    rows = rows.sort_values(
        ["association_score", "target_gene"],
        ascending=[False, True],
    )
    return [
        (
            f"{row.target_gene}:{_clean_text(row.supporting_phenotypes) or 'genetic phenotype'} "
            f"(score={_format_number(row.association_score)}, "
            f"evidence={_clean_text(row.evidence_type)}, source={_clean_text(row.source_name)}"
            f"{_snapshot_suffix(row.source_snapshot_date)})"
        )
        for row in rows.itertuples(index=False)
    ]


def _weak_signal_evidence_for_prediction(
    weak_signals: pd.DataFrame,
    active_ingredient: str,
    safety_domain: str,
    index_year: int,
) -> list[str]:
    if weak_signals.empty:
        return []
    rows = weak_signals[
        (weak_signals["active_ingredient"] == active_ingredient)
        & (weak_signals["safety_domain"] == safety_domain)
        & (weak_signals["signal_year"] < index_year)
    ].copy()
    if rows.empty:
        return []
    rows = rows.sort_values(["signal_score", "event_term"], ascending=[False, True])
    return [
        (
            f"{row.event_term} (score={_format_number(row.signal_score)}, "
            f"reports={_format_number(row.report_count)}, source={_clean_text(row.evidence_source)}, "
            f"year={_format_number(row.signal_year)}{_snapshot_suffix(row.source_snapshot_date)})"
        )
        for row in rows.itertuples(index=False)
    ]


def _genetics_source_timestamps(
    genetics: pd.DataFrame,
    target_genes: list[str],
    safety_domain: str,
) -> list[str]:
    if genetics.empty or not target_genes:
        return []
    rows = genetics[
        genetics["target_gene"].isin(target_genes) & (genetics["safety_domain"] == safety_domain)
    ].copy()
    return _source_timestamp_values(rows, source_column="source_name", prefix="genetics")


def _weak_signal_source_timestamps(
    weak_signals: pd.DataFrame,
    active_ingredient: str,
    safety_domain: str,
    index_year: int,
) -> list[str]:
    if weak_signals.empty:
        return []
    rows = weak_signals[
        (weak_signals["active_ingredient"] == active_ingredient)
        & (weak_signals["safety_domain"] == safety_domain)
        & (weak_signals["signal_year"] < index_year)
    ].copy()
    return _source_timestamp_values(rows, source_column="evidence_source", prefix="weak_signal")


def _source_timestamp_values(
    rows: pd.DataFrame,
    source_column: str,
    prefix: str,
) -> list[str]:
    if rows.empty or "source_snapshot_date" not in rows:
        return []
    values = []
    for row in rows.itertuples(index=False):
        snapshot = _clean_text(getattr(row, "source_snapshot_date", ""))
        if not snapshot:
            continue
        source = _clean_text(getattr(row, source_column, "")) or "unknown_source"
        value = f"{prefix}:{source} (snapshot={snapshot})"
        if value not in values:
            values.append(value)
    return sorted(values)


def _merge_evidence_values(existing: Any, additions: list[str]) -> str:
    values: list[str] = []
    for value in [*_split_semicolon(existing), *additions]:
        if value and value not in values:
            values.append(value)
    return ";".join(values)


def _format_number(value: object) -> str:
    numeric = float(value)
    if numeric.is_integer():
        return str(int(numeric))
    return f"{numeric:g}"


def _clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _snapshot_suffix(value: object) -> str:
    snapshot = _clean_text(value)
    if not snapshot:
        return ""
    return f", snapshot={snapshot}"
