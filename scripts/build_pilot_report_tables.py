#!/usr/bin/env python3
"""Build figure-ready pilot report tables from pipeline artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.analysis.report_tables import write_report_tables  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label-changes", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--case-studies", type=Path, required=True)
    parser.add_argument("--watchlist", type=Path, required=True)
    parser.add_argument("--signal-genetics-summary", type=Path, required=True)
    parser.add_argument("--target-edges", type=Path, required=True)
    parser.add_argument("--bulk-tissue-exposure", type=Path, required=True)
    parser.add_argument("--cell-type-exposure", type=Path, required=True)
    parser.add_argument("--genetics", type=Path, required=True)
    parser.add_argument("--weak-signals", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    written = write_report_tables(
        label_changes_path=args.label_changes,
        metrics_path=args.metrics,
        predictions_path=args.predictions,
        features_path=args.features,
        case_studies_path=args.case_studies,
        watchlist_path=args.watchlist,
        signal_genetics_summary_path=args.signal_genetics_summary,
        target_edges_path=args.target_edges,
        bulk_tissue_exposure_path=args.bulk_tissue_exposure,
        cell_type_exposure_path=args.cell_type_exposure,
        genetics_path=args.genetics,
        weak_signals_path=args.weak_signals,
        output_dir=args.output_dir,
    )
    print(
        json.dumps(
            {
                "output_dir": str(args.output_dir),
                "written_tables": sorted(written),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
