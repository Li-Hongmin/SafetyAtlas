#!/usr/bin/env python3
"""Ingest FDA SrLC detail CSV into SafetyAtlas pilot label-change records."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.regulatory.srlc import parse_srlc_detail_csv  # noqa: E402
from safetyatlas.regulatory.srlc import srlc_details_to_label_changes  # noqa: E402
from safetyatlas.regulatory.srlc import write_label_changes_csv  # noqa: E402
from safetyatlas.schemas import LabelChangeRecord  # noqa: E402


def read_srlc_csv(input_csv: Path | None, detail_url: str | None) -> tuple[str, str]:
    """Read SrLC detail CSV from a local file or FDA detail URL."""
    if input_csv is not None and detail_url is not None:
        raise ValueError("provide only one of --input-csv or --detail-url")
    if input_csv is None and detail_url is None:
        raise ValueError("provide --input-csv or --detail-url")
    if input_csv is not None:
        return input_csv.read_text(encoding="utf-8"), str(input_csv)

    assert detail_url is not None
    request = Request(detail_url, headers={"User-Agent": "SafetyAtlas pilot ingestion/0.1"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8-sig"), detail_url


def ingest_single_detail(
    input_csv: Path | None,
    detail_url: str | None,
    change_date: date,
    snapshot_date: date,
    source_url: str | None = None,
    default_active_ingredient: str | None = None,
    default_drug_name: str | None = None,
    default_application_number: str | None = None,
    default_application_type: str | None = None,
) -> tuple[int, list[LabelChangeRecord]]:
    """Ingest one SrLC detail CSV source."""
    csv_text, resolved_source = read_srlc_csv(input_csv, detail_url)
    details = parse_srlc_detail_csv(
        csv_text,
        change_date=change_date,
        source_url=source_url or resolved_source,
        snapshot_date=snapshot_date,
        default_active_ingredient=default_active_ingredient,
        default_drug_name=default_drug_name,
        default_application_number=default_application_number,
        default_application_type=default_application_type,
    )
    return len(details), srlc_details_to_label_changes(details)


def ingest_manifest(manifest_csv: Path, snapshot_date: date) -> tuple[int, list[LabelChangeRecord]]:
    """Ingest all detail CSV sources listed in a date-search manifest."""
    manifest = pd.read_csv(manifest_csv)
    detail_rows = 0
    all_records: list[LabelChangeRecord] = []
    for row in manifest.to_dict(orient="records"):
        detail_csv_path = _manifest_text(row.get("detail_csv_path"))
        detail_csv_url = _manifest_text(row.get("detail_csv_url"))
        input_csv = Path(detail_csv_path) if detail_csv_path else None
        detail_url = None if input_csv else detail_csv_url
        source_url = _manifest_text(row.get("detail_url")) or detail_csv_url
        count, records = ingest_single_detail(
            input_csv=input_csv,
            detail_url=detail_url,
            change_date=date.fromisoformat(str(row["supplement_date"])),
            snapshot_date=snapshot_date,
            source_url=source_url,
            default_active_ingredient=_manifest_text(row.get("active_ingredient")),
            default_drug_name=_manifest_text(row.get("drug_name")),
            default_application_number=_manifest_text(row.get("application_number")),
            default_application_type=_manifest_text(row.get("application_type")),
        )
        detail_rows += count
        all_records.extend(records)
    return detail_rows, all_records


def _manifest_text(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-csv", type=Path)
    parser.add_argument("--detail-url")
    parser.add_argument("--manifest-csv", type=Path)
    parser.add_argument("--change-date", type=date.fromisoformat)
    parser.add_argument("--snapshot-date", required=True, type=date.fromisoformat)
    parser.add_argument("--source-url")
    parser.add_argument("--output-label-changes", required=True, type=Path)
    args = parser.parse_args()

    if args.manifest_csv is not None:
        if args.input_csv is not None or args.detail_url is not None or args.change_date is not None:
            raise SystemExit("--manifest-csv is mutually exclusive with single-detail inputs")
        detail_rows, records = ingest_manifest(args.manifest_csv, args.snapshot_date)
    else:
        if args.change_date is None:
            raise SystemExit("--change-date is required without --manifest-csv")
        detail_rows, records = ingest_single_detail(
            input_csv=args.input_csv,
            detail_url=args.detail_url,
            change_date=args.change_date,
            snapshot_date=args.snapshot_date,
            source_url=args.source_url,
        )
    write_label_changes_csv(records, args.output_label_changes)

    print(
        json.dumps(
            {
                "detail_rows": detail_rows,
                "label_change_records": len(records),
                "output_label_changes": str(args.output_label_changes),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
