"""Final pilot handoff index with checksums for review entrypoints."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd


HANDOFF_CAVEAT = (
    "pilot handoff index only; not proof of scientific validity, causality, clinical guidance, "
    "or regulatory conclusion"
)
CORE_REPORT_TABLE_HANDOFF_IDS = frozenset(
    {
        "report_model_comparison",
        "report_baseline_comparison_audit",
        "report_model_variant_coverage_audit",
    }
)

HANDOFF_ENTRIES = (
    (
        "artifact_manifest",
        "artifact_manifest.csv",
        "file",
        "artifact-level readiness manifest with schema checks and checksums",
    ),
    (
        "artifact_summary",
        "artifact_summary.json",
        "file",
        "artifact readiness count summary",
    ),
    (
        "artifact_group_summary",
        "artifact_group_summary.csv",
        "file",
        "artifact readiness summary by handoff group",
    ),
    (
        "status_report",
        "pilot_status_report.md",
        "file",
        "Markdown review entrypoint for pilot artifact readiness and report tables",
    ),
    (
        "pilot_run_manifest",
        "pilot_run_manifest.csv",
        "file",
        "demo command run manifest with stdout and stderr checksums",
    ),
    (
        "demo_input_manifest",
        "demo_input_manifest.csv",
        "file",
        "synthetic fixture input manifest with checksums",
    ),
    (
        "demo_environment_manifest",
        "demo_environment_manifest.json",
        "file",
        "demo runtime environment provenance manifest",
    ),
    (
        "demo_reproducibility_audit",
        "demo_reproducibility_audit.json",
        "file",
        "demo provenance consistency audit",
    ),
    (
        "source_snapshots",
        "source_snapshots.csv",
        "file",
        "source provenance manifest",
    ),
    (
        "metrics",
        "metrics.csv",
        "file",
        "model metric output table",
    ),
    (
        "predictions",
        "predictions.csv",
        "file",
        "ranked model prediction output table",
    ),
    (
        "signal_genetics_summary",
        "signal_genetics_summary.csv",
        "file",
        "weak-signal by genetics-support conversion summary",
    ),
    (
        "case_studies",
        "case_studies.csv",
        "file",
        "case-study candidate table",
    ),
    (
        "watchlist",
        "watchlist.csv",
        "file",
        "research-prioritized watchlist table",
    ),
    (
        "evidence_card_manifest",
        "evidence_card_manifest.csv",
        "file",
        "evidence-card manifest",
    ),
    (
        "evidence_cards_dir",
        "evidence_cards",
        "directory",
        "evidence-card JSON directory",
    ),
    (
        "report_tables_dir",
        "report_tables",
        "directory",
        "figure-ready report-table directory",
    ),
    (
        "report_table_manifest",
        "report_tables/report_table_manifest.csv",
        "file",
        "machine-readable report-table catalog",
    ),
    (
        "figure_readiness_matrix",
        "report_tables/figure_readiness_matrix.csv",
        "file",
        "figure-to-report-table readiness matrix",
    ),
    (
        "report_model_comparison",
        "report_tables/model_comparison.csv",
        "file",
        "core model-comparison report table",
    ),
    (
        "report_baseline_comparison_audit",
        "report_tables/baseline_comparison_audit.csv",
        "file",
        "therapeutic-class and label-history baseline comparison audit",
    ),
    (
        "report_model_variant_coverage_audit",
        "report_tables/model_variant_coverage_audit.csv",
        "file",
        "model-ladder metric coverage audit",
    ),
)

HANDOFF_COLUMNS = [
    "handoff_id",
    "relative_path",
    "artifact_kind",
    "handoff_role",
    "exists",
    "file_count",
    "byte_count",
    "sha256",
    "handoff_caveat",
]


def build_pilot_handoff_index(output_dir: Path) -> pd.DataFrame:
    """Build a final review index for top-level pilot handoff artifacts."""
    rows = [
        _handoff_row(output_dir, handoff_id, relative_path, artifact_kind, handoff_role)
        for handoff_id, relative_path, artifact_kind, handoff_role in HANDOFF_ENTRIES
    ]
    return pd.DataFrame(rows, columns=HANDOFF_COLUMNS)


def write_pilot_handoff_index(output_dir: Path, output_index: Path) -> pd.DataFrame:
    """Write the pilot handoff index and return it."""
    index = build_pilot_handoff_index(output_dir)
    output_index.parent.mkdir(parents=True, exist_ok=True)
    index.to_csv(output_index, index=False)
    return index


def summarize_handoff_index(index: pd.DataFrame) -> dict[str, object]:
    """Return readiness counts for a generated handoff index."""
    present_mask = _truthy_series(index["exists"])
    missing = index[~present_mask].copy()
    present = index[present_mask].copy()
    unfingerprinted = present[
        _blank_series(present["sha256"])
        | _blank_series(present["byte_count"])
        | _blank_series(present["file_count"])
    ].copy()
    return {
        "handoff_missing_count": int(len(missing)),
        "handoff_unfingerprinted_count": int(len(unfingerprinted)),
        "missing_handoff_ids": missing["handoff_id"].astype(str).tolist(),
        "unfingerprinted_handoff_ids": unfingerprinted["handoff_id"].astype(str).tolist(),
    }


def _truthy_series(values: pd.Series) -> pd.Series:
    normalized = values.astype(str).str.strip().str.lower()
    return values.eq(True) | normalized.isin({"true", "1", "yes"})


def _blank_series(values: pd.Series) -> pd.Series:
    return values.isna() | values.astype(str).str.strip().eq("")


def _handoff_row(
    output_dir: Path,
    handoff_id: str,
    relative_path: str,
    artifact_kind: str,
    handoff_role: str,
) -> dict[str, object]:
    path = output_dir / relative_path
    row: dict[str, object] = {
        "handoff_id": handoff_id,
        "relative_path": relative_path,
        "artifact_kind": artifact_kind,
        "handoff_role": handoff_role,
        "exists": path.exists(),
        "file_count": pd.NA,
        "byte_count": pd.NA,
        "sha256": pd.NA,
        "handoff_caveat": HANDOFF_CAVEAT,
    }
    if not path.exists():
        return row

    if path.is_dir():
        file_count, byte_count, digest = _directory_fingerprint(path)
        row["file_count"] = file_count
        row["byte_count"] = byte_count
        row["sha256"] = digest
        return row

    data = path.read_bytes()
    row["file_count"] = 1
    row["byte_count"] = len(data)
    row["sha256"] = hashlib.sha256(data).hexdigest()
    return row


def _directory_fingerprint(path: Path) -> tuple[int, int, str]:
    digest = hashlib.sha256()
    byte_count = 0
    file_count = 0
    for artifact_path in sorted(item for item in path.rglob("*") if item.is_file()):
        data = artifact_path.read_bytes()
        relative_name = artifact_path.relative_to(path).as_posix().encode("utf-8")
        digest.update(relative_name)
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
        byte_count += len(data)
        file_count += 1
    return file_count, byte_count, digest.hexdigest()
