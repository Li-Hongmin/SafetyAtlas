"""Orchestrate a small FDA SrLC date-window ingestion run."""

from __future__ import annotations

import csv
import json
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

from safetyatlas.regulatory.srlc import (
    parse_srlc_detail_csv,
    srlc_details_to_label_changes,
    write_label_changes_csv,
)
from safetyatlas.regulatory.srlc_search import (
    SrLCSearchClient,
    parse_srlc_search_results_html,
    write_srlc_search_manifest,
)
from safetyatlas.schemas import LabelChangeRecord


DEFAULT_SECTION_CODES = ["BW", "C", "WP", "AR", "DI", "USP"]
DEFAULT_MANIFEST_NAME = "srlc_search_manifest.csv"
DEFAULT_LABEL_CHANGES_NAME = "srlc_label_changes.csv"
DEFAULT_SUMMARY_NAME = "srlc_window_summary.json"
SRLC_WINDOW_CLAIM_BOUNDARY = (
    "SrLC date-window ingestion produces regulatory safety knowledge update candidates; "
    "not causality, incidence, clinical guidance, or regulatory conclusion."
)


def run_srlc_window_ingestion(
    *,
    start_date: date,
    end_date: date,
    snapshot_date: date,
    output_dir: Path,
    section_codes: list[str] | None = None,
    saved_html: Path | None = None,
    detail_csv_dir: Path | None = None,
    manifest_name: str = DEFAULT_MANIFEST_NAME,
    label_changes_name: str = DEFAULT_LABEL_CHANGES_NAME,
    summary_name: str = DEFAULT_SUMMARY_NAME,
) -> dict[str, object]:
    """Run SrLC date search and detail ingestion for one bounded date window."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sections = section_codes or DEFAULT_SECTION_CODES
    manifest_path = output_dir / manifest_name
    label_changes_path = output_dir / label_changes_name
    summary_path = output_dir / summary_name

    if saved_html is not None:
        results = parse_srlc_search_results_html(saved_html.read_text(encoding="utf-8"))
    else:
        results = SrLCSearchClient().search_by_date(start_date, end_date, sections)

    write_srlc_search_manifest(results, manifest_path)
    local_detail_rows = 0
    if detail_csv_dir is not None:
        local_detail_rows = add_local_detail_csv_paths(manifest_path, detail_csv_dir)

    detail_rows, records = ingest_srlc_manifest(manifest_path, snapshot_date)
    write_label_changes_csv(records, label_changes_path)

    summary = {
        "claim_boundary": SRLC_WINDOW_CLAIM_BOUNDARY,
        "detail_rows": detail_rows,
        "end_date": end_date.isoformat(),
        "label_change_records": len(records),
        "label_changes_path": str(label_changes_path),
        "manifest_path": str(manifest_path),
        "manifest_rows": len(results),
        "local_detail_rows": local_detail_rows,
        "output_dir": str(output_dir),
        "sections": sections,
        "snapshot_date": snapshot_date.isoformat(),
        "source_mode": "saved_html" if saved_html is not None else "fda_search",
        "start_date": start_date.isoformat(),
    }
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {**summary, "summary_path": str(summary_path)}


def add_local_detail_csv_paths(manifest_path: Path, detail_csv_dir: Path) -> int:
    """Add local detail CSV paths to a search manifest when matching files exist."""
    if not detail_csv_dir.exists():
        raise FileNotFoundError(f"detail CSV directory does not exist: {detail_csv_dir}")

    with manifest_path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    if "detail_csv_path" not in fieldnames:
        fieldnames.append("detail_csv_path")

    missing_rows: list[dict[str, str | None]] = []
    local_detail_rows = 0
    for row in rows:
        detail_csv_path = _find_local_detail_csv(row, detail_csv_dir)
        if detail_csv_path is None:
            missing_rows.append(row)
            row["detail_csv_path"] = ""
            continue
        row["detail_csv_path"] = str(detail_csv_path)
        local_detail_rows += 1

    if missing_rows:
        missing_labels = [
            _missing_detail_label(row)
            for row in missing_rows
        ]
        raise FileNotFoundError(
            "missing local SrLC detail CSV for "
            f"{len(missing_rows)} manifest rows in {detail_csv_dir}: "
            + ", ".join(missing_labels)
        )

    with manifest_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return local_detail_rows


def ingest_srlc_manifest(
    manifest_path: Path,
    snapshot_date: date,
) -> tuple[int, list[LabelChangeRecord]]:
    """Ingest all SrLC detail CSVs referenced by a search manifest."""
    with manifest_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    detail_rows = 0
    records: list[LabelChangeRecord] = []
    for row in rows:
        csv_text, resolved_source = _read_manifest_detail_csv(row)
        source_url = _manifest_text(row.get("detail_url")) or resolved_source
        details = parse_srlc_detail_csv(
            csv_text,
            change_date=date.fromisoformat(str(row["supplement_date"])),
            source_url=source_url,
            snapshot_date=snapshot_date,
            default_active_ingredient=_manifest_text(row.get("active_ingredient")),
            default_drug_name=_manifest_text(row.get("drug_name")),
            default_application_number=_manifest_text(row.get("application_number")),
            default_application_type=_manifest_text(row.get("application_type")),
        )
        detail_rows += len(details)
        records.extend(srlc_details_to_label_changes(details))
    return detail_rows, records


def _read_manifest_detail_csv(row: dict[str, str | None]) -> tuple[str, str]:
    detail_csv_path = _manifest_text(row.get("detail_csv_path"))
    if detail_csv_path is not None:
        path = Path(detail_csv_path)
        return path.read_text(encoding="utf-8"), str(path)

    detail_csv_url = _manifest_text(row.get("detail_csv_url"))
    if detail_csv_url is None:
        raise ValueError("manifest row has neither detail_csv_path nor detail_csv_url")

    request = Request(detail_csv_url, headers={"User-Agent": "SafetyAtlas pilot ingestion/0.1"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8-sig"), detail_csv_url


def _find_local_detail_csv(row: dict[str, str | None], detail_csv_dir: Path) -> Path | None:
    candidates = [
        _manifest_text(row.get("drug_name_id")),
        _manifest_text(row.get("application_number")),
        _manifest_text(row.get("active_ingredient")),
    ]
    for candidate in candidates:
        if candidate is None:
            continue
        for path in (
            detail_csv_dir / f"{candidate}.csv",
            detail_csv_dir / f"DrugNameID_{candidate}.csv",
        ):
            if path.exists():
                return path
    return None


def _missing_detail_label(row: dict[str, str | None]) -> str:
    drug_name_id = _manifest_text(row.get("drug_name_id"))
    active_ingredient = _manifest_text(row.get("active_ingredient"))
    application_number = _manifest_text(row.get("application_number"))
    parts = []
    if drug_name_id is not None:
        parts.append(f"DrugNameID={drug_name_id}")
    if active_ingredient is not None:
        parts.append(f"active_ingredient={active_ingredient}")
    if application_number is not None:
        parts.append(f"application_number={application_number}")
    return " ".join(parts) or "unidentified row"


def _manifest_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
