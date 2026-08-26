#!/usr/bin/env python3
"""Fetch openFDA drug/event count-derived weak signal seeds."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.pharmacovigilance.openfda_event import (  # noqa: E402
    DEFAULT_CARDIO_HEPATO_RENAL_TERMS,
    OpenFDAEventClient,
    OpenFDAEventTerm,
    fetch_openfda_weak_signal_rows,
)
from safetyatlas.pharmacovigilance.weak_signals import build_weak_signal_seed  # noqa: E402
from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--active-ingredients", type=Path, required=True)
    parser.add_argument("--active-ingredient-column", default="active_ingredient")
    parser.add_argument("--term-csv", type=Path)
    parser.add_argument("--start-year", type=int, required=True)
    parser.add_argument("--end-year", type=int, required=True)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--request-sleep-seconds", type=float, default=0.0)
    parser.add_argument("--limit", type=int, default=500)
    parser.add_argument("--minimum-report-count", type=int, default=3)
    parser.add_argument("--source-snapshot-date")
    parser.add_argument("--output-raw-weak-signals", type=Path, required=True)
    parser.add_argument("--output-weak-signals", type=Path)
    args = parser.parse_args()

    active_ingredients = _read_active_ingredients(
        args.active_ingredients,
        column=args.active_ingredient_column,
    )
    terms = _read_terms(args.term_csv)
    years = list(range(args.start_year, args.end_year + 1))
    client = OpenFDAEventClient(
        cache_dir=args.cache_dir,
        offline=args.offline,
        sleep_seconds=args.request_sleep_seconds,
    )
    raw_rows = fetch_openfda_weak_signal_rows(
        client=client,
        years=years,
        terms=terms,
        active_ingredients=active_ingredients,
        minimum_report_count=args.minimum_report_count,
        limit=args.limit,
        source_snapshot_date=args.source_snapshot_date,
    )

    args.output_raw_weak_signals.parent.mkdir(parents=True, exist_ok=True)
    raw_rows.to_csv(args.output_raw_weak_signals, index=False)
    summary: dict[str, object] = {
        "active_ingredient_count": len(active_ingredients),
        "term_count": len(terms),
        "year_count": len(years),
        "raw_weak_signal_rows": len(raw_rows),
        "output_raw_weak_signals": str(args.output_raw_weak_signals),
    }
    if args.output_weak_signals is not None:
        weak_signals = build_weak_signal_seed(
            raw_rows,
            minimum_report_count=args.minimum_report_count,
        )
        args.output_weak_signals.parent.mkdir(parents=True, exist_ok=True)
        weak_signals.to_csv(args.output_weak_signals, index=False)
        summary["weak_signal_rows"] = len(weak_signals)
        summary["output_weak_signals"] = str(args.output_weak_signals)

    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


def _read_active_ingredients(path: Path, *, column: str) -> set[str]:
    frame = pd.read_csv(path)
    if column not in frame:
        raise ValueError(f"active ingredient file missing column: {column}")
    return {
        normalized
        for normalized in frame[column].map(
            lambda value: normalize_active_ingredient_name(str(value))
        )
        if normalized
    }


def _read_terms(path: Path | None) -> list[OpenFDAEventTerm]:
    if path is None:
        return list(DEFAULT_CARDIO_HEPATO_RENAL_TERMS)
    frame = pd.read_csv(path)
    missing = [column for column in ["safety_domain", "event_term"] if column not in frame]
    if missing:
        raise ValueError(f"term CSV missing required columns: {', '.join(missing)}")
    return [
        OpenFDAEventTerm(
            safety_domain=str(row["safety_domain"]).strip().lower(),
            event_term=str(row["event_term"]).strip(),
        )
        for _, row in frame.iterrows()
        if str(row["safety_domain"]).strip() and str(row["event_term"]).strip()
    ]


if __name__ == "__main__":
    raise SystemExit(main())
