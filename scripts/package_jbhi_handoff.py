#!/usr/bin/env python3
"""Build a clean JBHI collaborator handoff package for SafetyAtlas."""

from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RUN_ID = "srlc_range_2016-01-01_2026-06-12"
PACKAGE_STEM = "SafetyAtlas_JBHI_collaborator_handoff"

TEXT_SUFFIXES = {
    ".bib",
    ".csv",
    ".json",
    ".md",
    ".py",
    ".tex",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}

MANUSCRIPT_FILES = [
    "manuscript/jbhi/README.md",
    "manuscript/jbhi/Makefile",
    "manuscript/jbhi/build_jbhi_tables.py",
    "manuscript/jbhi/tables.tex",
    "manuscript/jbhi/safetyatlas_jbhi_framework.tex",
    "manuscript/jbhi/safetyatlas_jbhi_framework.pdf",
    "manuscript/jbhi/safetyatlas_jbhi_supplementary_appendix.tex",
    "manuscript/jbhi/safetyatlas_jbhi_supplementary_appendix.pdf",
    "manuscript/references.bib",
]

PROJECT_DOCS = [
    "README.md",
    "AGENTS.md",
    "docs/00_project_charter.md",
    "docs/01_pilot_cardio_hepato_renal.md",
    "docs/02_data_sources_and_schema.md",
    "docs/03_benchmark_protocol.md",
    "docs/04_evidence_graph_and_models.md",
    "docs/05_claim_boundaries_and_risks.md",
    "docs/06_publication_roadmap.md",
    "docs/ingestion_workflow.md",
    "docs/pilot_report_outline.md",
    "references/citation_matrix.md",
]

PRE_RELEASE_DOCS = [
    "docs/pre_release/README.md",
    "docs/pre_release/DATA_USE_NOTES.md",
    "docs/pre_release/KNOWN_LIMITATIONS.md",
    "docs/pre_release/RELEASE_CHECKLIST.md",
    "docs/pre_release/SUPPLEMENTARY_INFORMATION_DRAFT.md",
    "docs/pre_release/author_contributions_funding_competing_interests.md",
    "docs/pre_release/collaborator_handoff_checklist.md",
    "docs/pre_release/cover_letter_draft.md",
    "docs/pre_release/figure_plan.md",
    "docs/pre_release/manuscript_language_cleanup_list.md",
    "docs/pre_release/manuscript_placeholder_register.csv",
    "docs/pre_release/reproducibility_notes.md",
    "docs/pre_release/reviewer_faq.md",
    "docs/pre_release/source_manifest_draft.csv",
    "docs/pre_release/source_provenance_report.csv",
    "docs/pre_release/license_decision_matrix.csv",
    "docs/pre_release/license_matrix_draft.csv",
    "docs/pre_release/column_dictionary.csv",
    "docs/pre_release/controlled_vocabularies.csv",
    "docs/pre_release/entity_dictionary.csv",
    "docs/pre_release/feature_dictionary.csv",
    "docs/pre_release/domain_mapping_audit.csv",
    "docs/pre_release/ingredient_normalization_audit.csv",
    "docs/pre_release/relational_integrity_report.csv",
    "docs/pre_release/validation_report_index.csv",
]

CODE_DIRS = ["src", "scripts", "tests", "configs"]

DATA_DIRS = [
    "data/raw/pilot",
    "data/interim/pilot/chembl_targets_2016-2026",
    f"data/interim/pilot/{DEFAULT_RUN_ID}",
    f"data/processed/pilot/{DEFAULT_RUN_ID}",
    f"outputs/pilot/{DEFAULT_RUN_ID}",
]

CODE_ROOT_FILES = ["pyproject.toml", "uv.lock"]

IGNORE_NAMES = {
    ".DS_Store",
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "test_latex_manuscript.py",
}

IGNORE_SUFFIXES = {
    ".aux",
    ".blg",
    ".fdb_latexmk",
    ".fls",
    ".log",
    ".out",
    ".pyc",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT.parent)
    parser.add_argument("--package-date", default=datetime.now().strftime("%Y%m%d"))
    parser.add_argument("--run-id", default=DEFAULT_RUN_ID)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    package_root = args.output_dir / f"{PACKAGE_STEM}_{args.package_date}"
    zip_path = args.output_dir / f"{package_root.name}.zip"
    checksum_path = args.output_dir / f"{zip_path.name}.sha256"

    if package_root.exists():
        if not args.overwrite:
            print(f"Package directory already exists: {package_root}", file=sys.stderr)
            return 2
        shutil.rmtree(package_root)
    if zip_path.exists():
        if not args.overwrite:
            print(f"Package archive already exists: {zip_path}", file=sys.stderr)
            return 2
        zip_path.unlink()
    if checksum_path.exists() and args.overwrite:
        checksum_path.unlink()

    package_root.mkdir(parents=True)
    _copy_manuscript(package_root)
    _copy_docs(package_root)
    _copy_code(package_root)
    _copy_data(package_root, args.run_id)
    _sanitize_packaged_absolute_paths(package_root)
    _write_handoff_docs(package_root, args.run_id, args.package_date)
    _write_package_file_list(package_root)
    _write_manifest(package_root)
    _write_zip(package_root, zip_path)
    checksum_path.write_text(f"{_sha256(zip_path)}  {zip_path.name}\n", encoding="utf-8")

    print(zip_path)
    print(checksum_path)
    return 0


def _copy_manuscript(package_root: Path) -> None:
    for relative in MANUSCRIPT_FILES:
        _copy_path(ROOT / relative, package_root / relative)


def _copy_docs(package_root: Path) -> None:
    for relative in PROJECT_DOCS:
        _copy_path(ROOT / relative, package_root / relative)
    for relative in PRE_RELEASE_DOCS:
        _copy_path(ROOT / relative, package_root / relative)


def _copy_code(package_root: Path) -> None:
    for relative in CODE_ROOT_FILES:
        _copy_path(ROOT / relative, package_root / relative)
    for relative in CODE_DIRS:
        _copy_path(ROOT / relative, package_root / relative)


def _copy_data(package_root: Path, run_id: str) -> None:
    data_dirs = [
        "data/raw/pilot",
        "data/interim/pilot/chembl_targets_2016-2026",
        f"data/interim/pilot/{run_id}",
        f"data/processed/pilot/{run_id}",
        f"outputs/pilot/{run_id}",
    ]
    for relative in data_dirs:
        _copy_path(ROOT / relative, package_root / relative)


def _copy_path(source: Path, destination: Path) -> None:
    if not source.exists():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, destination, ignore=_ignore_patterns, dirs_exist_ok=True)
    else:
        shutil.copy2(source, destination)


def _sanitize_packaged_absolute_paths(package_root: Path) -> None:
    """Remove local project-root paths from small text artifacts in the handoff copy."""
    root_bytes = str(ROOT).encode("utf-8")
    replacements = {
        root_bytes + b"/": b"",
        root_bytes: b".",
    }
    max_scan_bytes = 20 * 1024 * 1024
    for path in _iter_files(package_root):
        if path.suffix not in TEXT_SUFFIXES or path.stat().st_size > max_scan_bytes:
            continue
        content = path.read_bytes()
        updated = content
        for before, after in replacements.items():
            updated = updated.replace(before, after)
        if updated != content:
            path.write_bytes(updated)


def _ignore_patterns(directory: str, names: list[str]) -> set[str]:
    ignored = set()
    for name in names:
        path = Path(directory) / name
        if name in IGNORE_NAMES or path.suffix in IGNORE_SUFFIXES:
            ignored.add(name)
    return ignored


def _write_handoff_docs(package_root: Path, run_id: str, package_date: str) -> None:
    build_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    git_head = _run(["git", "rev-parse", "--short", "HEAD"]) or "unavailable"
    git_status = _run(["git", "status", "--short"]) or "clean or unavailable"
    large_files = _large_file_table(package_root)

    readme = f"""# SafetyAtlas JBHI Collaborator Handoff

Package date: {package_date}
Build time UTC: {build_time}
Internal run ID: `{run_id}`
Base git commit: `{git_head}`

This package is an internal collaborator handoff for the JBHI-style SafetyAtlas manuscript:

`A Time-Aware Biomedical Informatics Framework for Auditing and Modeling Drug Safety Labeling Changes`

It is not a public release package and is not submission-ready. It is intended to let a collaborator
review the manuscript, inspect the data artifacts, rebuild the manuscript tables, and decide the
remaining release and author-confirmation items.

## Start Here

1. Read the main PDF:
   `manuscript/jbhi/safetyatlas_jbhi_framework.pdf`
2. Read the supplementary PDF:
   `manuscript/jbhi/safetyatlas_jbhi_supplementary_appendix.pdf`
3. Inspect the JBHI manuscript source:
   `manuscript/jbhi/safetyatlas_jbhi_framework.tex`
4. Inspect the table-generation code:
   `manuscript/jbhi/build_jbhi_tables.py`
5. Inspect the main pilot run report:
   `outputs/pilot/{run_id}/pilot_status_report.md`
6. Review collaborator actions:
   `COLLABORATOR_ACTION_ITEMS.md`

## Package Contents

- `manuscript/jbhi/`: JBHI manuscript source, supplementary appendix source, generated PDFs,
  generated `tables.tex`, Makefile, and table-generation script.
- `manuscript/references.bib`: bibliography used by the JBHI manuscript.
- `data/raw/pilot/`: local raw pilot source caches available at handoff time.
- `data/interim/pilot/`: intermediate SrLC, target, expression, genetics and weak-signal tables.
- `data/processed/pilot/{run_id}/`: processed feature and outcome tables used by the pilot.
- `outputs/pilot/{run_id}/`: prediction outputs, report tables, evidence cards, watchlist,
  case studies, artifact manifests and validation outputs.
- `src/`, `scripts/`, `tests/`, `configs/`: project code, command-line scripts, tests and config.
- `docs/`: project design notes and pre-release documentation.
- `PACKAGE_FILE_LIST.tsv`: package inventory with byte size and SHA256 for each file.
- `MANIFEST.sha256`: checksum manifest for package files.

## Rebuild Commands

Run from the package root after installing `uv` and a LaTeX distribution with `latexmk`:

```bash
UV_LINK_MODE=copy uv run --extra dev ruff check manuscript/jbhi/build_jbhi_tables.py
make -C manuscript/jbhi all
```

The manuscript build regenerates `manuscript/jbhi/tables.tex` from
`outputs/pilot/{run_id}/report_tables/` and then builds both PDFs.

Optional focused checks:

```bash
UV_LINK_MODE=copy uv run --extra dev python -m pytest -q \\
  tests/test_latex_tables_cli.py \\
  tests/test_report_tables_cli.py \\
  tests/test_pilot_artifact_status_cli.py
```

## Scientific Boundary

- FDA safety-related labeling changes are treated as regulatory safety knowledge updates, not as
  complete toxicity truth.
- FAERS/openFDA event-derived files are weak pharmacovigilance evidence only; they should not be
  read as causal evidence or incidence estimates.
- Cell-type, genetics and weak-signal layers are mechanism-oriented evidence layers and
  mechanism-support annotations, not causal proof.
- The current JBHI version argues for a time-aware audit and modeling framework. It does not claim
  robust mechanism-evidence superiority after label-derived proxy sensitivity.

## Large Files Included

{large_files}

## Current Worktree Status at Packaging

The package was generated from a working tree that may contain uncommitted development files.
This is expected for an internal handoff. Treat `PACKAGE_BUILD_RECORD.md`, `PACKAGE_FILE_LIST.tsv`,
and `MANIFEST.sha256` as the package-level provenance for this handoff.

```text
{git_status}
```
"""
    actions = """# Collaborator Action Items

This checklist is for collaborator review before public release or journal submission.

## Manuscript Review

- Confirm the JBHI positioning: biomedical informatics framework and audit system, not a flagship
  causal mechanism-discovery claim.
- Confirm that the endpoint is consistently described as FDA safety-related labeling changes or
  regulatory safety knowledge updates.
- Confirm that FAERS/openFDA event-derived signals are described only as weak evidence.
- Review `manuscript/jbhi/safetyatlas_jbhi_framework.pdf` and
  `manuscript/jbhi/safetyatlas_jbhi_supplementary_appendix.pdf`.
- Decide whether formal figures should be created for JBHI submission or whether table-centered
  presentation is sufficient.

## Author and Submission Metadata

- Confirm author list, order, affiliations and ORCID identifiers.
- Decide corresponding author before adding any correspondence line.
- Complete author contributions, funding, competing interests and acknowledgements.
- Replace pending Data Availability and Code Availability placeholders only after final release
  decisions are made.

## Data and Licence Review

- Review `docs/pre_release/source_manifest_draft.csv`.
- Review `docs/pre_release/license_decision_matrix.csv` and
  `docs/pre_release/license_matrix_draft.csv`.
- Decide which raw/source-derived files are safe to redistribute publicly.
- Decide which files should remain as derived summaries only or regeneration scripts only.
- Check that public repository contents do not expose restricted source data.

## Reproducibility Review

- Run `UV_LINK_MODE=copy uv run --extra dev ruff check manuscript/jbhi/build_jbhi_tables.py`.
- Run `make -C manuscript/jbhi all`.
- Optionally run the focused pytest command in `README_JBHI_HANDOFF.md`.
- Record the final public code commit hash, environment file, random seeds and one-command rebuild
  instruction after release finalization.

## Release Decisions Still Pending

- Public repository URL.
- Zenodo/Figshare/other DOI.
- Exact redistributable data file list.
- Final licence text.
- Final JBHI/IEEE formatting requirements.
- Cover letter finalization.
"""
    record = f"""# Package Build Record

- Package: `{package_root.name}`
- Package date: {package_date}
- Build time UTC: {build_time}
- Internal run ID: `{run_id}`
- Base git commit: `{git_head}`

## Included Primary Manuscript Artifacts

- `manuscript/jbhi/safetyatlas_jbhi_framework.tex`
- `manuscript/jbhi/safetyatlas_jbhi_framework.pdf`
- `manuscript/jbhi/safetyatlas_jbhi_supplementary_appendix.tex`
- `manuscript/jbhi/safetyatlas_jbhi_supplementary_appendix.pdf`
- `manuscript/jbhi/tables.tex`
- `manuscript/jbhi/build_jbhi_tables.py`

## Included Primary Data Artifacts

- `data/raw/pilot/`
- `data/interim/pilot/chembl_targets_2016-2026/`
- `data/interim/pilot/{run_id}/`
- `data/processed/pilot/{run_id}/`
- `outputs/pilot/{run_id}/`

## Integrity Files

- `PACKAGE_FILE_LIST.tsv`
- `MANIFEST.sha256`
- Outer archive checksum: see `{package_root.name}.zip.sha256`

## Worktree Status Snapshot

```text
{git_status}
```
"""
    (package_root / "README_JBHI_HANDOFF.md").write_text(readme, encoding="utf-8")
    (package_root / "COLLABORATOR_ACTION_ITEMS.md").write_text(actions, encoding="utf-8")
    (package_root / "PACKAGE_BUILD_RECORD.md").write_text(record, encoding="utf-8")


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
        writer = csv.DictWriter(
            handle,
            fieldnames=["relative_path", "bytes", "sha256"],
            delimiter="\t",
        )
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
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in _iter_files(package_root):
            archive.write(path, arcname=path.relative_to(package_root.parent))


def _large_file_table(package_root: Path) -> str:
    rows = []
    for path in _iter_files(package_root):
        size = path.stat().st_size
        if size >= 50 * 1024 * 1024:
            rows.append((path.relative_to(package_root).as_posix(), _human_size(size)))
    if not rows:
        return "No files larger than 50 MB."
    return "\n".join(f"- `{relative}` ({size})" for relative, size in rows)


def _iter_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file())


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(command: list[str]) -> str:
    try:
        return subprocess.check_output(
            command,
            cwd=ROOT,
            encoding="utf-8",
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _human_size(size: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{size} B"
        value /= 1024
    return f"{size} B"


if __name__ == "__main__":
    raise SystemExit(main())
