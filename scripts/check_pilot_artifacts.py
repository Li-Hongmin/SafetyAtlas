#!/usr/bin/env python3
"""Write a readiness manifest for expected pilot artifacts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.analysis.artifact_status import artifact_summary, write_artifact_status  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interim-dir", type=Path)
    parser.add_argument("--processed-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--output-manifest", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, required=True)
    parser.add_argument("--output-group-summary", type=Path)
    parser.add_argument(
        "--fail-on-not-ready",
        action="store_true",
        help="Exit with status 1 after writing outputs if any required artifact is not ready.",
    )
    args = parser.parse_args()

    manifest = write_artifact_status(
        interim_dir=args.interim_dir,
        processed_dir=args.processed_dir,
        output_dir=args.output_dir,
        output_manifest_path=args.output_manifest,
        output_group_summary_path=args.output_group_summary,
    )
    summary = artifact_summary(manifest)
    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    print(
        json.dumps(
            {
                **summary,
                "output_json": str(args.output_json),
                "output_manifest": str(args.output_manifest),
                **(
                    {"output_group_summary": str(args.output_group_summary)}
                    if args.output_group_summary is not None
                    else {}
                ),
            },
            indent=2,
            sort_keys=True,
        )
    )
    if args.fail_on_not_ready and summary["not_ready_required_count"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
