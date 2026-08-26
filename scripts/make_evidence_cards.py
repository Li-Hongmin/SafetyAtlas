#!/usr/bin/env python3
"""Write structured evidence-card JSON files from ranked prediction rows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.evidence.cards import write_evidence_cards  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--target-edges", type=Path)
    parser.add_argument("--cell-type-exposure", type=Path)
    parser.add_argument("--genetics", type=Path)
    parser.add_argument("--weak-signals", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--output-manifest", type=Path)
    args = parser.parse_args()

    written = write_evidence_cards(
        args.predictions,
        args.output_dir,
        target_edges_path=args.target_edges,
        cell_type_exposure_path=args.cell_type_exposure,
        genetics_path=args.genetics,
        weak_signals_path=args.weak_signals,
        manifest_path=args.output_manifest,
    )
    payload: dict[str, object] = {"written": [str(path) for path in written]}
    if args.output_manifest is not None:
        payload["manifest"] = str(args.output_manifest)
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
