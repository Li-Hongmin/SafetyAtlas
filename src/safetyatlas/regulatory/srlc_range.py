"""FDA SrLC range ingestion across multiple bounded date windows."""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

from safetyatlas.regulatory.srlc_window import (
    DEFAULT_LABEL_CHANGES_NAME,
    DEFAULT_MANIFEST_NAME,
    DEFAULT_SECTION_CODES,
    SRLC_WINDOW_CLAIM_BOUNDARY,
    run_srlc_window_ingestion,
)


DEFAULT_RANGE_SUMMARY_NAME = "srlc_range_summary.json"
DEFAULT_WINDOW_SUMMARY_NAME = "srlc_range_window_summary.csv"
WindowRunner = Callable[..., dict[str, object]]


def date_windows(
    *,
    start_date: date,
    end_date: date,
    window_days: int,
) -> Iterator[tuple[date, date]]:
    """Yield inclusive date windows for a larger SrLC ingestion range."""
    if window_days <= 0:
        raise ValueError("window_days must be positive")
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date")

    current = start_date
    step = timedelta(days=window_days - 1)
    one_day = timedelta(days=1)
    while current <= end_date:
        window_end = min(current + step, end_date)
        yield current, window_end
        current = window_end + one_day


def run_srlc_range_ingestion(
    *,
    start_date: date,
    end_date: date,
    snapshot_date: date,
    output_dir: Path,
    section_codes: list[str] | None = None,
    window_days: int = 31,
    window_runner: WindowRunner = run_srlc_window_ingestion,
    manifest_name: str = DEFAULT_MANIFEST_NAME,
    label_changes_name: str = DEFAULT_LABEL_CHANGES_NAME,
    window_summary_name: str = DEFAULT_WINDOW_SUMMARY_NAME,
    range_summary_name: str = DEFAULT_RANGE_SUMMARY_NAME,
) -> dict[str, object]:
    """Run SrLC ingestion over a date range and merge window-level outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    sections = section_codes or DEFAULT_SECTION_CODES
    windows_dir = output_dir / "windows"
    windows_dir.mkdir(parents=True, exist_ok=True)

    window_summaries: list[dict[str, object]] = []
    manifest_frames: list[pd.DataFrame] = []
    label_change_frames: list[pd.DataFrame] = []

    for window_index, (window_start, window_end) in enumerate(
        date_windows(start_date=start_date, end_date=end_date, window_days=window_days),
        start=1,
    ):
        window_output_dir = windows_dir / f"{window_start.isoformat()}_{window_end.isoformat()}"
        summary = window_runner(
            start_date=window_start,
            end_date=window_end,
            snapshot_date=snapshot_date,
            output_dir=window_output_dir,
            section_codes=sections,
        )
        window_summary = _window_summary_row(
            window_index=window_index,
            window_start=window_start,
            window_end=window_end,
            summary=summary,
        )
        window_summaries.append(window_summary)
        manifest_frames.append(
            _read_window_csv(summary, "manifest_path", window_output_dir / manifest_name)
        )
        label_change_frames.append(
            _read_window_csv(summary, "label_changes_path", window_output_dir / label_changes_name)
        )

    manifest = _concat_frames(manifest_frames)
    label_changes = _concat_frames(label_change_frames).drop_duplicates()
    manifest_path = output_dir / manifest_name
    label_changes_path = output_dir / label_changes_name
    manifest.to_csv(manifest_path, index=False)
    label_changes.to_csv(label_changes_path, index=False)

    window_summary_path = output_dir / window_summary_name
    window_summary_frame = pd.DataFrame(window_summaries)
    window_summary_frame.to_csv(window_summary_path, index=False)

    range_summary = {
        "claim_boundary": SRLC_WINDOW_CLAIM_BOUNDARY,
        "detail_rows": int(sum(_summary_int(row, "detail_rows") for row in window_summaries)),
        "end_date": end_date.isoformat(),
        "label_change_records": int(len(label_changes)),
        "label_changes_path": str(label_changes_path),
        "manifest_path": str(manifest_path),
        "manifest_rows": int(len(manifest)),
        "output_dir": str(output_dir),
        "range_summary_path": str(output_dir / range_summary_name),
        "sections": sections,
        "snapshot_date": snapshot_date.isoformat(),
        "source_mode": "fda_search_range",
        "start_date": start_date.isoformat(),
        "unique_active_ingredients": _nunique_if_present(label_changes, "active_ingredient"),
        "window_count": len(window_summaries),
        "window_days": window_days,
        "window_summary_path": str(window_summary_path),
        "windows_dir": str(windows_dir),
    }
    range_summary_path = output_dir / range_summary_name
    range_summary_path.write_text(
        json.dumps(range_summary, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return range_summary


def _window_summary_row(
    *,
    window_index: int,
    window_start: date,
    window_end: date,
    summary: dict[str, object],
) -> dict[str, object]:
    row = {
        "window_index": window_index,
        "start_date": window_start.isoformat(),
        "end_date": window_end.isoformat(),
    }
    for key in (
        "manifest_rows",
        "detail_rows",
        "label_change_records",
        "manifest_path",
        "label_changes_path",
        "summary_path",
    ):
        row[key] = summary.get(key, 0 if key.endswith("rows") or key == "label_change_records" else "")
    return row


def _read_window_csv(
    summary: dict[str, object],
    summary_key: str,
    default_path: Path,
) -> pd.DataFrame:
    path = Path(str(summary.get(summary_key) or default_path))
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _concat_frames(frames: list[pd.DataFrame]) -> pd.DataFrame:
    non_empty = [frame for frame in frames if not frame.empty]
    if not non_empty:
        return pd.DataFrame()
    return pd.concat(non_empty, ignore_index=True)


def _summary_int(summary: dict[str, Any], key: str) -> int:
    try:
        return int(summary.get(key, 0))
    except (TypeError, ValueError):
        return 0


def _nunique_if_present(frame: pd.DataFrame, column: str) -> int:
    if column not in frame:
        return 0
    return int(frame[column].dropna().nunique())
