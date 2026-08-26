#!/usr/bin/env python3
"""Fetch openFDA label-derived confounder seeds."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name  # noqa: E402
from safetyatlas.regulatory.openfda_confounders import (  # noqa: E402
    OpenFDAConfounderClient,
    build_confounder_rows,
    fetch_label_confounder_snapshots,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--active-ingredients", type=Path, required=True)
    parser.add_argument("--active-ingredient-column", default="active_ingredient")
    parser.add_argument("--label-changes", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--request-sleep-seconds", type=float, default=0.0)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--as-of-year", type=int, required=True)
    parser.add_argument("--output-confounders", type=Path, required=True)
    args = parser.parse_args()

    active_ingredients = _read_active_ingredients(
        args.active_ingredients,
        column=args.active_ingredient_column,
    )
    label_changes = pd.read_csv(args.label_changes)
    client = OpenFDAConfounderClient(
        cache_dir=args.cache_dir,
        offline=args.offline,
        sleep_seconds=args.request_sleep_seconds,
    )
    snapshots = fetch_label_confounder_snapshots(
        client=client,
        active_ingredients=active_ingredients,
        limit=args.limit,
    )
    confounders = build_confounder_rows(
        active_ingredients=active_ingredients,
        snapshots=snapshots,
        label_changes=label_changes,
        as_of_year=args.as_of_year,
    )
    args.output_confounders.parent.mkdir(parents=True, exist_ok=True)
    confounders.to_csv(args.output_confounders, index=False)
    print(
        json.dumps(
            {
                "active_ingredient_count": len(active_ingredients),
                "confounder_rows": len(confounders),
                "matched_label_snapshot_count": sum(
                    1 for snapshot in snapshots.values() if snapshot.records
                ),
                "output_confounders": str(args.output_confounders),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


def _read_active_ingredients(path: Path, *, column: str) -> list[str]:
    frame = pd.read_csv(path)
    if column not in frame:
        raise ValueError(f"active ingredient file missing column: {column}")
    values = [
        normalized
        for normalized in frame[column].map(
            lambda value: normalize_active_ingredient_name(str(value))
        )
        if normalized
    ]
    return sorted(set(values))


if __name__ == "__main__":
    raise SystemExit(main())
