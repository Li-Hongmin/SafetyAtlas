"""FDA SrLC detail CSV ingestion for SafetyAtlas pilot endpoints."""

from __future__ import annotations

import csv
import html
import re
from dataclasses import dataclass
from datetime import date
from io import StringIO
from pathlib import Path

import pandas as pd

from safetyatlas.regulatory.label_changes import (
    normalize_active_ingredient_name,
    parse_label_section,
)
from safetyatlas.schemas import LabelChangeRecord, LabelSection, SafetyDomain


@dataclass(frozen=True)
class SrLCDetailRecord:
    """One row from an FDA SrLC downloadDetails CSV export."""

    label_section: LabelSection
    title: str | None
    description_text: str
    application_number: str | None
    application_type: str | None
    drug_name: str
    active_ingredient: str
    supplement_number: str | None
    supplement_type: str | None
    label_url: str | None
    url_text: str | None
    change_date: date
    source_url: str
    snapshot_date: date
    source_row_number: int


_DOMAIN_KEYWORDS = {
    SafetyDomain.CARDIAC: [
        "arrhythmia",
        "cardiac",
        "cardiomyopathy",
        "heart failure",
        "myocardial",
        "qt",
        "torsade",
        "ventricular",
    ],
    SafetyDomain.HEPATIC: [
        "cholestasis",
        "hepatic",
        "hepatitis",
        "hepatotoxicity",
        "liver",
        "transaminase",
    ],
    SafetyDomain.RENAL: [
        "acute kidney",
        "kidney",
        "nephritis",
        "nephrotoxicity",
        "renal",
        "proteinuria",
    ],
}


def parse_srlc_detail_csv(
    csv_text: str,
    change_date: date,
    source_url: str,
    snapshot_date: date,
    default_active_ingredient: str | None = None,
    default_drug_name: str | None = None,
    default_application_number: str | None = None,
    default_application_type: str | None = None,
) -> list[SrLCDetailRecord]:
    """Parse FDA SrLC detail CSV rows into normalized detail records."""
    reader = csv.DictReader(StringIO(csv_text.lstrip("\ufeff\r\n\t ")))
    records: list[SrLCDetailRecord] = []
    for row_number, row in enumerate(reader, start=1):
        try:
            label_section = parse_label_section(row["Section Title"])
        except ValueError:
            continue
        use_defaults = _metadata_looks_misaligned(row)
        active_ingredient_text = _clean_text(row.get("Active Ingredient", ""))
        if use_defaults and default_active_ingredient is not None:
            active_ingredient_text = default_active_ingredient
        active_ingredient = normalize_active_ingredient_name(active_ingredient_text)
        if not active_ingredient:
            continue
        application_number = row.get("Appl No", "")
        application_type = row.get("Appl Type", "")
        drug_name = _clean_text(row.get("Drug Name", ""))
        if use_defaults:
            application_number = default_application_number or application_number
            application_type = default_application_type or application_type
            drug_name = default_drug_name or drug_name
        records.append(
            SrLCDetailRecord(
                label_section=label_section,
                title=_blank_to_none(_clean_text(row.get("Title", ""))),
                description_text=_clean_text(row.get("Description", "")),
                application_number=_blank_to_none(application_number),
                application_type=_blank_to_none(application_type),
                drug_name=drug_name,
                active_ingredient=active_ingredient,
                supplement_number=_blank_to_none(row.get("Sub No", "")),
                supplement_type=_blank_to_none(_clean_text(row.get("Sub Type", ""))),
                label_url=_blank_to_none(row.get("URL", "")),
                url_text=_blank_to_none(_clean_text(row.get("URL Text", ""))),
                change_date=change_date,
                source_url=source_url,
                snapshot_date=snapshot_date,
                source_row_number=row_number,
            )
        )
    return records


def infer_pilot_safety_domains(text: str) -> list[SafetyDomain]:
    """Infer pilot safety domains from simple transparent keyword rules."""
    normalized = text.lower()
    domains = [
        domain
        for domain, keywords in _DOMAIN_KEYWORDS.items()
        if any(keyword in normalized for keyword in keywords)
    ]
    return domains


def srlc_details_to_label_changes(details: list[SrLCDetailRecord]) -> list[LabelChangeRecord]:
    """Convert detail rows into pilot-domain label-change endpoint records."""
    records: list[LabelChangeRecord] = []
    for detail in details:
        evidence_text = " ".join(
            part
            for part in [
                detail.title or "",
                detail.description_text,
                detail.label_section.value.replace("_", " "),
            ]
            if part
        )
        for domain in infer_pilot_safety_domains(evidence_text):
            records.append(
                LabelChangeRecord(
                    active_ingredient=detail.active_ingredient,
                    safety_domain=domain,
                    label_section=detail.label_section,
                    change_date=detail.change_date,
                    source="fda_srlc",
                    source_snapshot_date=detail.snapshot_date,
                    evidence_url=detail.label_url or detail.source_url,
                    normalized_event=_normalize_event_title(detail.title),
                    application_number=detail.application_number,
                    application_type=detail.application_type,
                    drug_name=detail.drug_name,
                    section_title=detail.title,
                    source_row_number=detail.source_row_number,
                )
            )
    return records


def write_label_changes_csv(records: list[LabelChangeRecord], output_path: Path) -> None:
    """Write pilot label-change records to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame = pd.DataFrame([record.model_dump(mode="json") for record in records])
    if frame.empty:
        frame = pd.DataFrame(
            columns=[
                "active_ingredient",
                "safety_domain",
                "label_section",
                "change_date",
                "source",
                "source_snapshot_date",
                "evidence_url",
                "normalized_event",
                "application_number",
                "application_type",
                "drug_name",
                "section_title",
                "source_row_number",
            ]
        )
    frame.to_csv(output_path, index=False)


def _clean_text(value: str | None) -> str:
    if value is None:
        return ""
    without_tags = re.sub(r"<[^>]+>", " ", value)
    unescaped = html.unescape(without_tags)
    return re.sub(r"\s+", " ", unescaped).strip()


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    if not stripped or stripped.lower() == "n/a":
        return None
    return stripped


def _normalize_event_title(title: str | None) -> str | None:
    if title is None:
        return None
    return re.sub(r"\s+", " ", title.strip().lower())


def _metadata_looks_misaligned(row: dict[str, str | None]) -> bool:
    active_ingredient = _clean_text(row.get("Active Ingredient", ""))
    drug_name = _clean_text(row.get("Drug Name", ""))
    application_number = _clean_text(row.get("Appl No", ""))
    application_type = _clean_text(row.get("Appl Type", ""))
    return (
        _looks_like_dose_fragment(active_ingredient)
        and (_looks_numeric(drug_name) or _looks_unlike_application_number(application_number))
        and _looks_unlike_application_type(application_type)
    )


def _looks_like_dose_fragment(value: str) -> bool:
    normalized = value.lower()
    return bool(
        re.search(
            r"\b\d+(?:\.\d+)?\s*(?:mcg|mg|g|kg|ml|l|units?|iu)(?:/|\b)",
            normalized,
        )
    )


def _looks_numeric(value: str) -> bool:
    return bool(re.fullmatch(r"\d+(?:\.\d+)?", value.strip()))


def _looks_unlike_application_number(value: str) -> bool:
    return not bool(re.fullmatch(r"\d{4,6}", value.strip()))


def _looks_unlike_application_type(value: str) -> bool:
    return value.strip().upper() not in {"ANDA", "BLA", "NDA"}
