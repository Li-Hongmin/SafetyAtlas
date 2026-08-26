"""Source registry for reproducible SafetyAtlas data provenance."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import yaml
from pydantic import BaseModel, Field, model_validator


PROVENANCE_CAVEAT = (
    "source provenance manifest only; not a license grant, not evidence completeness, "
    "and not proof of scientific validity"
)


class SourceSnapshot(BaseModel):
    """Metadata for one planned or materialized data source snapshot."""

    name: str = Field(min_length=1)
    source_url: str | None = None
    local_path: str | None = None
    snapshot_date: date | None = None
    license_note: str = Field(min_length=1)
    allowed_use: str = Field(min_length=1)
    time_invariant_biology: bool = False

    @model_validator(mode="after")
    def require_location_and_time_policy(self) -> SourceSnapshot:
        """Validate provenance fields required for leakage-aware evidence use."""
        if self.source_url is None and self.local_path is None:
            raise ValueError("source_url or local_path is required")
        if self.snapshot_date is None and not self.time_invariant_biology:
            raise ValueError("snapshot_date is required for time-varying sources")
        return self


def load_source_snapshots(config_path: str | Path) -> list[SourceSnapshot]:
    """Load source metadata from a SafetyAtlas YAML config."""
    path = Path(config_path)
    with path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}

    return [SourceSnapshot(**source) for source in config.get("sources", [])]


def source_snapshots_to_frame(snapshots: list[SourceSnapshot]) -> pd.DataFrame:
    """Convert validated source snapshots into a reproducible manifest table."""
    rows = []
    for snapshot in snapshots:
        rows.append(
            {
                "source_name": snapshot.name,
                "source_url": snapshot.source_url or "",
                "local_path": snapshot.local_path or "",
                "snapshot_date": (
                    snapshot.snapshot_date.isoformat()
                    if snapshot.snapshot_date is not None
                    else ""
                ),
                "license_note": snapshot.license_note,
                "allowed_use": snapshot.allowed_use,
                "time_invariant_biology": snapshot.time_invariant_biology,
                "provenance_caveat": PROVENANCE_CAVEAT,
            }
        )
    return pd.DataFrame(rows)
