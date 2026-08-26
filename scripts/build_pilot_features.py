#!/usr/bin/env python3
"""Build SafetyAtlas prepared features.csv from mechanism seed tables."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.features.bulk_tissue import build_bulk_tissue_exposure_features  # noqa: E402
from safetyatlas.features.cell_type_exposure import build_cell_type_exposure_features  # noqa: E402
from safetyatlas.features.common import UNIT_KEY_COLUMNS  # noqa: E402
from safetyatlas.features.confounders import build_confounder_features  # noqa: E402
from safetyatlas.features.genetics import build_genetics_support_features  # noqa: E402
from safetyatlas.features.label_history import build_label_history_features  # noqa: E402
from safetyatlas.features.target_features import build_target_features  # noqa: E402
from safetyatlas.features.weak_signals import build_weak_signal_features  # noqa: E402
from safetyatlas.schemas import LabelSection, PredictionUnit, SafetyDomain  # noqa: E402


def outcomes_to_units(outcomes: pd.DataFrame) -> list[PredictionUnit]:
    """Convert an outcomes.csv table into prediction units."""
    return [
        PredictionUnit(
            active_ingredient=str(row["active_ingredient"]),
            safety_domain=SafetyDomain(str(row["safety_domain"])),
            label_section=LabelSection(str(row["label_section"])),
            index_year=int(row["index_year"]),
            horizon_years=int(row["horizon_years"]),
        )
        for row in outcomes.to_dict(orient="records")
    ]


def build_prepared_features(
    outcomes: pd.DataFrame,
    label_changes: pd.DataFrame,
    target_edges: pd.DataFrame,
    bulk_tissue_exposure: pd.DataFrame,
    cell_type_exposure: pd.DataFrame,
    genetics: pd.DataFrame,
    weak_signals: pd.DataFrame,
    confounders: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Build the combined features.csv table expected by run_pilot.py."""
    units = outcomes_to_units(outcomes)
    target_features = build_target_features(units, target_edges)
    label_history_features = build_label_history_features(units, label_changes)
    bulk_features = build_bulk_tissue_exposure_features(units, bulk_tissue_exposure)
    cell_features = build_cell_type_exposure_features(units, cell_type_exposure)
    genetics_features = build_genetics_support_features(units, target_edges, genetics)
    weak_signal_features = build_weak_signal_features(units, weak_signals)

    features = target_features.merge(label_history_features, on=UNIT_KEY_COLUMNS, how="left")
    features = features.merge(cell_features, on=UNIT_KEY_COLUMNS, how="left")
    features = features.merge(bulk_features, on=UNIT_KEY_COLUMNS, how="left")
    features = features.merge(genetics_features, on=UNIT_KEY_COLUMNS, how="left")
    features = features.merge(weak_signal_features, on=UNIT_KEY_COLUMNS, how="left")
    if confounders is not None and not confounders.empty:
        confounder_features = build_confounder_features(units, confounders)
        features = features.merge(confounder_features, on=UNIT_KEY_COLUMNS, how="left")
    feature_columns = [
        column
        for column in features.columns
        if column not in UNIT_KEY_COLUMNS and not column.startswith("max_")
    ]
    features[feature_columns] = features[feature_columns].fillna(0)
    return features


def read_optional_csv(path: Path | None) -> pd.DataFrame:
    """Read a CSV or return an empty DataFrame when omitted."""
    if path is None:
        return pd.DataFrame()
    return pd.read_csv(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--outcomes", type=Path, required=True)
    parser.add_argument("--label-changes", type=Path)
    parser.add_argument("--target-edges", type=Path)
    parser.add_argument("--bulk-tissue-exposure", type=Path)
    parser.add_argument("--cell-type-exposure", type=Path)
    parser.add_argument("--genetics", type=Path)
    parser.add_argument("--weak-signals", type=Path)
    parser.add_argument("--confounders", type=Path)
    parser.add_argument("--output-features", type=Path, required=True)
    args = parser.parse_args()

    outcomes = pd.read_csv(args.outcomes)
    features = build_prepared_features(
        outcomes=outcomes,
        label_changes=read_optional_csv(args.label_changes),
        target_edges=read_optional_csv(args.target_edges),
        bulk_tissue_exposure=read_optional_csv(args.bulk_tissue_exposure),
        cell_type_exposure=read_optional_csv(args.cell_type_exposure),
        genetics=read_optional_csv(args.genetics),
        weak_signals=read_optional_csv(args.weak_signals),
        confounders=read_optional_csv(args.confounders),
    )
    args.output_features.parent.mkdir(parents=True, exist_ok=True)
    features.to_csv(args.output_features, index=False)
    print(
        json.dumps(
            {
                "feature_rows": len(features),
                "output_features": str(args.output_features),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
