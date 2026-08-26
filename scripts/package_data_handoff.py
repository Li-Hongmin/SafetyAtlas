#!/usr/bin/env python3
"""Build a clean SafetyLabelBench data-only handoff package."""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUN_ID = "srlc_range_2016-01-01_2026-06-12"
PACKAGE_STEM = "SafetyLabelBench_v0.1_data_handoff"


PRE_RELEASE_FILES = {
    "metadata/source_manifest_draft.csv": "docs/pre_release/source_manifest_draft.csv",
    "metadata/source_provenance_report.csv": "docs/pre_release/source_provenance_report.csv",
    "metadata/license_decision_matrix.csv": "docs/pre_release/license_decision_matrix.csv",
    "metadata/license_matrix_draft.csv": "docs/pre_release/license_matrix_draft.csv",
    "metadata/dictionaries/column_dictionary.csv": "docs/pre_release/column_dictionary.csv",
    "metadata/dictionaries/controlled_vocabularies.csv": "docs/pre_release/controlled_vocabularies.csv",
    "metadata/dictionaries/entity_dictionary.csv": "docs/pre_release/entity_dictionary.csv",
    "metadata/dictionaries/feature_dictionary.csv": "docs/pre_release/feature_dictionary.csv",
    "validation/relational_integrity_report.csv": "docs/pre_release/relational_integrity_report.csv",
    "validation/domain_mapping_audit.csv": "docs/pre_release/domain_mapping_audit.csv",
    "validation/ingredient_normalization_audit.csv": (
        "docs/pre_release/ingredient_normalization_audit.csv"
    ),
    "validation/validation_report_index.csv": "docs/pre_release/validation_report_index.csv",
    "documentation/pre_release_README.md": "docs/pre_release/README.md",
    "documentation/DATA_USE_NOTES.md": "docs/pre_release/DATA_USE_NOTES.md",
    "documentation/KNOWN_LIMITATIONS.md": "docs/pre_release/KNOWN_LIMITATIONS.md",
    "documentation/RELEASE_CHECKLIST.md": "docs/pre_release/RELEASE_CHECKLIST.md",
    "supplementary/SUPPLEMENTARY_INFORMATION_DRAFT.md": (
        "docs/pre_release/SUPPLEMENTARY_INFORMATION_DRAFT.md"
    ),
}


VALIDATION_OUTPUT_FILES = {
    "validation/reports/artifact_group_summary.csv": "artifact_group_summary.csv",
    "validation/reports/artifact_manifest.csv": "artifact_manifest.csv",
    "validation/reports/artifact_status.csv": "artifact_status.csv",
    "validation/reports/artifact_status.json": "artifact_status.json",
    "validation/reports/artifact_status_by_group.csv": "artifact_status_by_group.csv",
    "validation/reports/artifact_summary.json": "artifact_summary.json",
    "validation/reports/temporal_leakage_audit.csv": "report_tables/temporal_leakage_audit.csv",
    "validation/reports/evidence_layer_counts.csv": "report_tables/evidence_layer_counts.csv",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT.parent)
    parser.add_argument("--package-date", default="20260613")
    parser.add_argument("--run-id", default=DEFAULT_RUN_ID)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    package_root = args.output_dir / f"{PACKAGE_STEM}_{args.package_date}"
    zip_path = Path(f"{package_root}.zip")
    checksum_path = Path(f"{zip_path}.sha256")

    if package_root.exists():
        if not args.overwrite:
            print(f"Package directory already exists: {package_root}", file=sys.stderr)
            return 2
        shutil.rmtree(package_root)
    if zip_path.exists() and not args.overwrite:
        print(f"Package archive already exists: {zip_path}", file=sys.stderr)
        return 2

    package_root.mkdir(parents=True)
    _copy_data_layers(package_root, args.run_id)
    _copy_pre_release_files(package_root)
    _copy_validation_outputs(package_root, args.run_id)
    _copy_run_trace(package_root, args.run_id)
    _write_readme(package_root, args.run_id)
    _write_package_file_list(package_root)
    _write_manifest(package_root)
    _write_zip(package_root, zip_path)
    checksum_path.write_text(f"{_sha256(zip_path)}  {zip_path.name}\n", encoding="utf-8")
    print(zip_path)
    print(checksum_path)
    return 0


def _copy_data_layers(package_root: Path, run_id: str) -> None:
    copies = {
        "data/raw/pilot": "data/raw/pilot",
        "data/interim/chembl_targets_2016_2026": (
            "data/interim/pilot/chembl_targets_2016-2026"
        ),
        "data/interim/srlc_2016_2026": f"data/interim/pilot/{run_id}",
        "data/processed/srlc_2016_2026": f"data/processed/pilot/{run_id}",
    }
    for destination, source in copies.items():
        _copy_path(ROOT / source, package_root / destination)


def _copy_pre_release_files(package_root: Path) -> None:
    for destination, source in PRE_RELEASE_FILES.items():
        _copy_path(ROOT / source, package_root / destination)


def _copy_validation_outputs(package_root: Path, run_id: str) -> None:
    run_output = ROOT / "outputs" / "pilot" / run_id
    for destination, source in VALIDATION_OUTPUT_FILES.items():
        _copy_path(run_output / source, package_root / destination)


def _copy_run_trace(package_root: Path, run_id: str) -> None:
    run_output = ROOT / "outputs" / "pilot" / run_id
    _copy_path(run_output, package_root / "run_trace" / "srlc_2016_2026")


def _copy_path(source: Path, destination: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, destination, dirs_exist_ok=True)
    else:
        shutil.copy2(source, destination)


def _write_readme(package_root: Path, run_id: str) -> None:
    readme = f"""# SafetyLabelBench v0.1 Data Handoff

This is a data-only collaborator handoff package for the SafetyLabelBench v0.1 pre-release
stage. It is not a public release package and is not submission-ready.

## Main Entry Points

- `data/raw/pilot/`: locally available pilot raw source caches.
- `data/interim/srlc_2016_2026/`: intermediate tables for the 2016-01-01 to 2026-06-12 SrLC run.
- `data/processed/srlc_2016_2026/`: processed benchmark tables for the same run.
- `metadata/`: source provenance, draft license decisions, dictionaries and controlled
  vocabularies.
- `validation/`: technical validation and audit files.
- `supplementary/`: a single draft manuscript-side Supplementary Information technical-notes
  scaffold. This is documentation only; it is not the primary data location and does not contain
  large repository data tables.
- `run_trace/srlc_2016_2026/`: provenance trace copied from the internal run `{run_id}`. This is
  retained for exact auditability but is not the primary user-facing entry point.

## Boundary

The package intentionally excludes manuscript files, source code, scripts and tests. Final DOI,
repository URL, code commit hash, environment file, random seeds and one-command rebuild
instructions remain pending collaborator-side release finalization.

## Safety Claim Boundary

FDA safety-related label changes are treated as regulatory safety knowledge updates, not complete
toxicity truth. FAERS/openFDA event-derived files are weak pharmacovigilance evidence only and
should not be interpreted as causal evidence or incidence estimates.

## Integrity Files

- `PACKAGE_FILE_LIST.tsv` lists every file in the package with byte size and SHA256.
- `MANIFEST.sha256` contains one SHA256 checksum per packaged file.
- The outer `.zip.sha256` file records the archive checksum.
"""
    (package_root / "README_DATA_HANDOFF.md").write_text(readme, encoding="utf-8")


def _write_package_file_list(package_root: Path) -> None:
    output = package_root / "PACKAGE_FILE_LIST.tsv"
    rows = []
    for path in _iter_files(package_root):
        if path.name == "PACKAGE_FILE_LIST.tsv":
            continue
        rows.append(
            {
                "relative_path": path.relative_to(package_root).as_posix(),
                "bytes": path.stat().st_size,
                "sha256": _sha256(path),
            }
        )
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["relative_path", "bytes", "sha256"], delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def _write_manifest(package_root: Path) -> None:
    output = package_root / "MANIFEST.sha256"
    lines = []
    for path in _iter_files(package_root):
        if path.name == "MANIFEST.sha256":
            continue
        relative = path.relative_to(package_root).as_posix()
        lines.append(f"{_sha256(path)}  {relative}\n")
    output.write_text("".join(lines), encoding="utf-8")


def _write_zip(package_root: Path, zip_path: Path) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in _iter_files(package_root):
            archive.write(path, arcname=path.relative_to(package_root.parent))


def _iter_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
