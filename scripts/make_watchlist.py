#!/usr/bin/env python3
"""Write a research-only pharmacovigilance watchlist from ranked predictions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


RESEARCH_CAVEAT = (
    "research-prioritized pharmacovigilance hypothesis; not clinical guidance, "
    "regulatory conclusion, or confirmed adverse reaction"
)


def build_watchlist(
    predictions: pd.DataFrame,
    model_variant: str,
    split: str,
    top_n: int,
) -> pd.DataFrame:
    """Filter ranked predictions into a top-N research watchlist."""
    if top_n <= 0:
        raise ValueError("top_n must be positive")
    _require_columns(predictions, ["model_variant", "split", "risk_score"])

    watchlist = predictions[
        (predictions["model_variant"].astype(str) == model_variant)
        & (predictions["split"].astype(str) == split)
    ].copy()
    watchlist = watchlist.sort_values("risk_score", ascending=False).head(top_n)
    watchlist["research_caveat"] = RESEARCH_CAVEAT
    return watchlist.reset_index(drop=True)


def _require_columns(frame: pd.DataFrame, columns: list[str]) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"predictions.csv missing columns: {', '.join(missing)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--model-variant", default="full_evidence")
    parser.add_argument("--split", default="test")
    parser.add_argument("--top-n", type=int, default=50)
    parser.add_argument("--output-watchlist", type=Path, required=True)
    args = parser.parse_args()

    predictions = pd.read_csv(args.predictions)
    watchlist = build_watchlist(
        predictions,
        model_variant=args.model_variant,
        split=args.split,
        top_n=args.top_n,
    )

    args.output_watchlist.parent.mkdir(parents=True, exist_ok=True)
    watchlist.to_csv(args.output_watchlist, index=False)
    print(
        json.dumps(
            {
                "watchlist_rows": len(watchlist),
                "output_watchlist": str(args.output_watchlist),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
