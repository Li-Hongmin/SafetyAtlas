#!/usr/bin/env python3
"""Assemble or archive the clean SafetyAtlas JBHI R3 reproducibility bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import stat
import zipfile
from pathlib import Path


BUNDLE_NAME = "SafetyAtlas_JBHI_R3_reproducibility_20260731"
ROOT = Path(__file__).resolve().parents[1]

DATA_FILES = (
    "data/processed/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched/"
    "features.csv",
    "data/processed/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched/"
    "outcomes.csv",
    "data/processed/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025/features.csv",
    "data/processed/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025/outcomes.csv",
    "data/processed/pilot/drugs_at_fda_2026-07-29_srlc_through_2025/features.csv",
    "data/processed/pilot/drugs_at_fda_2026-07-29_srlc_through_2025/outcomes.csv",
    "data/processed/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025/"
    "features.csv",
    "data/processed/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025/"
    "outcomes.csv",
    "data/interim/pilot/drugs_at_fda_2026-07-29/ingredient_approvals.csv",
    "data/interim/pilot/drugs_at_fda_2026-07-29/ingredient_index_year_eligibility.csv",
)

ANALYSIS_REFERENCE_FILES = (
    "outputs/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched/"
    "corrected_recalculation_summary.json",
    "outputs/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched/metrics.csv",
    "outputs/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025/"
    "corrected_recalculation_summary.json",
    "outputs/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025/metrics.csv",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "corrected_recalculation_summary.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "evidence_presence_controls.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "presence_adjusted_contrasts.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "layer_increment_contrasts.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/metrics.csv",
    "outputs/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025/"
    "strict_temporal_recalculation_summary.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025/metrics.csv",
)

MANUSCRIPT_FILES = (
    "Makefile",
    "README.md",
    "build_jbhi_tables.py",
    "references.bib",
    "safetyatlas_jbhi_framework.tex",
    "safetyatlas_jbhi_supplementary_appendix.tex",
    "tables.tex",
    "supplementary_tables.tex",
    "safetyatlas_jbhi_framework.pdf",
    "safetyatlas_jbhi_supplementary_appendix.pdf",
    "images/figure1.R",
    "images/figure2.R",
    "images/figure3.R",
    "images/figure2_funnel.csv",
    "images/figure2_coverage.csv",
    "images/figure2_eligibility.csv",
    "images/figure3_contrasts.csv",
    "images/figure3_horizon_metrics.csv",
    "images/figure3_topk.csv",
    "images/Fig1.pdf",
    "images/Fig1.jpeg",
    "images/Fig2.pdf",
    "images/Fig2.jpeg",
    "images/Fig3.pdf",
    "images/Fig3.jpeg",
)

MANUSCRIPT_REFERENCE_FILES = (
    "tables.tex",
    "supplementary_tables.tex",
    "images/figure2_funnel.csv",
    "images/figure2_coverage.csv",
    "images/figure2_eligibility.csv",
    "images/figure3_contrasts.csv",
    "images/figure3_horizon_metrics.csv",
    "images/figure3_topk.csv",
)

CODE_FILES = (
    "pyproject.toml",
    "uv.lock",
    "configs/pilot_cardio_hepato_renal.yaml",
    "scripts/run_pilot.py",
    "scripts/reproduce_r3_analysis.py",
    "scripts/verify_r3_reproduction.py",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def copy_file(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def copy_relative(relative: str, destination_root: Path) -> None:
    copy_file(ROOT / relative, destination_root / relative)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def assemble(destination: Path, *, replace: bool) -> None:
    if destination.exists():
        if not replace:
            raise FileExistsError(f"bundle already exists: {destination}")
        if destination.name != BUNDLE_NAME:
            raise ValueError(f"refusing to replace unexpected directory: {destination}")
        shutil.rmtree(destination)
    destination.mkdir(parents=True)

    for relative in CODE_FILES:
        copy_relative(relative, destination)
    shutil.copytree(
        ROOT / "src",
        destination / "src",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )

    for relative in DATA_FILES:
        copy_relative(relative, destination)

    manuscript_source = ROOT / "manuscript/jbhi_r3"
    manuscript_destination = destination / "manuscript/jbhi_r3"
    for relative in MANUSCRIPT_FILES:
        copy_file(manuscript_source / relative, manuscript_destination / relative)

    reference = destination / "reference_outputs"
    for relative in ANALYSIS_REFERENCE_FILES:
        copy_file(ROOT / relative, reference / relative)
    for relative in MANUSCRIPT_REFERENCE_FILES:
        copy_file(
            manuscript_source / relative,
            reference / "manuscript/jbhi_r3" / relative,
        )

    run_reference = {
        "bootstrap_cluster": "active_ingredient",
        "bootstrap_fixed_predictions": True,
        "bootstrap_reps": 1000,
        "bootstrap_seed": 20260633,
        "elapsed_seconds": 0.0,
        "fits_executed": True,
        "predictions_retained": False,
        "runs": [
            "case_enriched",
            "approval_filtered_event",
            "primary",
            "one_year_gap",
        ],
    }
    write_json(reference / "outputs/r3_reproduction_run.json", run_reference)

    input_manifest = {
        "files": [
            {
                "path": relative,
                "sha256": sha256(destination / relative),
                "size": (destination / relative).stat().st_size,
            }
            for relative in DATA_FILES
        ],
        "scope": "analysis-ready prepared cohorts plus manuscript eligibility inputs",
    }
    write_json(reference / "input_manifest.json", input_manifest)

    template = ROOT / "reproducibility/r3"
    copy_file(template / "README_FIRST.md", destination / "README_FIRST.md")
    copy_file(template / "README_FIRST.md", destination / "README.md")
    copy_file(
        template / "R2_TO_R3_CHANGE_SUMMARY.md",
        destination / "R2_TO_R3_CHANGE_SUMMARY.md",
    )
    copy_file(template / "reproduce.sh", destination / "reproduce.sh")
    copy_file(
        template / "REFERENCE_OUTPUTS_README.md",
        reference / "README.md",
    )
    destination.joinpath("reproduce.sh").chmod(
        destination.joinpath("reproduce.sh").stat().st_mode | stat.S_IXUSR
    )


def should_archive(path: Path, bundle: Path) -> bool:
    relative = path.relative_to(bundle)
    if not relative.parts:
        return False
    if relative.parts[0] in {".venv", "outputs"}:
        return False
    if "__pycache__" in relative.parts or path.name == ".DS_Store":
        return False
    return path.suffix not in {
        ".aux",
        ".bbl",
        ".blg",
        ".fdb_latexmk",
        ".fls",
        ".log",
        ".out",
    }


def archive(bundle: Path) -> tuple[Path, Path]:
    if not bundle.is_dir():
        raise FileNotFoundError(bundle)
    archive_path = bundle.with_suffix(".zip")
    temporary = archive_path.with_suffix(".zip.partial")
    temporary.unlink(missing_ok=True)
    with zipfile.ZipFile(
        temporary,
        mode="w",
        compression=zipfile.ZIP_DEFLATED,
        compresslevel=6,
        allowZip64=True,
    ) as output:
        for path in sorted(bundle.rglob("*")):
            if path.is_file() and should_archive(path, bundle):
                output.write(path, Path(bundle.name) / path.relative_to(bundle))
    os.replace(temporary, archive_path)
    checksum_path = archive_path.with_suffix(".zip.sha256")
    checksum_path.write_text(
        f"{sha256(archive_path)}  {archive_path.name}\n",
        encoding="ascii",
    )
    return archive_path, checksum_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "03_share_packages",
    )
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--archive-only", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    bundle = args.output_dir.resolve() / BUNDLE_NAME
    if args.archive_only:
        archive_path, checksum_path = archive(bundle)
        print(json.dumps({"archive": str(archive_path), "checksum": str(checksum_path)}))
        return 0
    assemble(bundle, replace=args.replace)
    print(json.dumps({"bundle": str(bundle)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
