#!/usr/bin/env python3
"""Write manuscript LaTeX tables from SafetyAtlas pilot report tables."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.analysis.latex_tables import TABLE_COUNT, write_latex_tables  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-tables-dir", type=Path, required=True)
    parser.add_argument("--output-tex", type=Path, required=True)
    args = parser.parse_args()

    content = write_latex_tables(
        report_tables_dir=args.report_tables_dir,
        output_tex_path=args.output_tex,
    )
    print(
        json.dumps(
            {
                "output_tex": str(args.output_tex),
                "report_bytes": len(content.encode("utf-8")),
                "table_count": TABLE_COUNT,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
