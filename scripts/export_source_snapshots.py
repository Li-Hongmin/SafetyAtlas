#!/usr/bin/env python3
"""Export validated SafetyAtlas source snapshots as a CSV manifest."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.source_registry import load_source_snapshots, source_snapshots_to_frame  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-source-snapshots", type=Path, required=True)
    args = parser.parse_args()

    snapshots = load_source_snapshots(args.config)
    manifest = source_snapshots_to_frame(snapshots)
    args.output_source_snapshots.parent.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(args.output_source_snapshots, index=False)
    print(
        json.dumps(
            {
                "source_snapshot_rows": len(manifest),
                "output_source_snapshots": str(args.output_source_snapshots),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
