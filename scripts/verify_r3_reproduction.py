#!/usr/bin/env python3
"""Verify an unpacked SafetyAtlas R3 reproducibility bundle."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


ANALYSIS_JSON_PATHS = (
    "outputs/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched/"
    "corrected_recalculation_summary.json",
    "outputs/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025/"
    "corrected_recalculation_summary.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "corrected_recalculation_summary.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "evidence_presence_controls.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "presence_adjusted_contrasts.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/"
    "layer_increment_contrasts.json",
    "outputs/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025/"
    "strict_temporal_recalculation_summary.json",
    "outputs/r3_reproduction_run.json",
)

METRICS_SPECS = (
    (
        "outputs/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched/"
        "metrics.csv",
        ("label_history", "full_evidence"),
    ),
    (
        "outputs/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025/metrics.csv",
        ("label_history", "full_evidence"),
    ),
    (
        "outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence/metrics.csv",
        ("label_history", "mechanism_evidence", "full_evidence"),
    ),
    (
        "outputs/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025/metrics.csv",
        ("label_history", "mechanism_evidence", "full_evidence"),
    ),
)

MANUSCRIPT_FILES = (
    "tables.tex",
    "supplementary_tables.tex",
    "images/Fig1.pdf",
    "images/Fig2.pdf",
    "images/Fig3.pdf",
    "images/figure2_funnel.csv",
    "images/figure2_coverage.csv",
    "images/figure2_eligibility.csv",
    "images/figure3_contrasts.csv",
    "images/figure3_horizon_metrics.csv",
    "images/figure3_topk.csv",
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

REPRODUCTION_TIME_FIELDS = {
    "elapsed_seconds",
    "started_at",
    "finished_at",
    "generated_at",
    "timestamp",
}
ABS_TOLERANCE = 1e-12


class VerificationError(RuntimeError):
    """Raised when one or more R3 verification checks fail."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _safe_bundle_path(root: Path, relative: str) -> Path:
    candidate = Path(relative)
    if candidate.is_absolute():
        raise VerificationError(f"manifest path must be relative: {relative}")
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise VerificationError(f"manifest path escapes bundle root: {relative}") from exc
    return resolved


def _load_input_manifest(reference_dir: Path) -> list[dict[str, Any]]:
    path = reference_dir / "input_manifest.json"
    if not path.is_file():
        raise VerificationError(f"missing input manifest: {path}")
    value = json.loads(path.read_text(encoding="utf-8"))
    files = value.get("files") if isinstance(value, dict) else value
    if not isinstance(files, list):
        raise VerificationError("input_manifest.json must be a list or contain a 'files' list")
    return files


def verify_inputs(root: Path, reference_dir: Path) -> list[str]:
    errors: list[str] = []
    for index, entry in enumerate(_load_input_manifest(reference_dir)):
        if not isinstance(entry, dict):
            errors.append(f"input manifest entry {index} is not an object")
            continue
        try:
            relative = entry["path"]
            expected_size = entry["size"]
            expected_sha256 = entry["sha256"]
            if not isinstance(relative, str):
                raise TypeError("path is not a string")
            if not isinstance(expected_size, int) or isinstance(expected_size, bool):
                raise TypeError("size is not an integer")
            if not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
                raise TypeError("sha256 is not a 64-character string")
            path = _safe_bundle_path(root, relative)
        except (KeyError, TypeError, VerificationError) as exc:
            errors.append(f"invalid input manifest entry {index}: {exc}")
            continue
        if not path.is_file():
            errors.append(f"missing input: {relative}")
            continue
        actual_size = path.stat().st_size
        if actual_size != expected_size:
            errors.append(f"size mismatch {relative}: expected {expected_size}, got {actual_size}")
            continue
        actual_sha256 = _sha256(path)
        if actual_sha256.lower() != expected_sha256.lower():
            errors.append(
                f"sha256 mismatch {relative}: expected {expected_sha256.lower()}, "
                f"got {actual_sha256}"
            )
    return errors


def _compare_values(
    actual: Any,
    expected: Any,
    *,
    location: str,
    ignored_keys: set[str] | None = None,
) -> list[str]:
    ignored_keys = ignored_keys or set()
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [f"{location}: expected object, got {type(actual).__name__}"]
        expected_keys = set(expected).difference(ignored_keys)
        actual_keys = set(actual).difference(ignored_keys)
        errors = []
        if expected_keys != actual_keys:
            missing = sorted(expected_keys - actual_keys)
            extra = sorted(actual_keys - expected_keys)
            if missing:
                errors.append(f"{location}: missing keys {missing}")
            if extra:
                errors.append(f"{location}: extra keys {extra}")
        for key in sorted(expected_keys & actual_keys):
            errors.extend(
                _compare_values(
                    actual[key],
                    expected[key],
                    location=f"{location}.{key}",
                    ignored_keys=ignored_keys,
                )
            )
        return errors
    if isinstance(expected, list):
        if not isinstance(actual, list):
            return [f"{location}: expected list, got {type(actual).__name__}"]
        if len(actual) != len(expected):
            return [f"{location}: expected {len(expected)} items, got {len(actual)}"]
        errors = []
        for index, (actual_item, expected_item) in enumerate(zip(actual, expected, strict=True)):
            errors.extend(
                _compare_values(
                    actual_item,
                    expected_item,
                    location=f"{location}[{index}]",
                    ignored_keys=ignored_keys,
                )
            )
        return errors
    if isinstance(expected, bool):
        if not isinstance(actual, bool) or actual != expected:
            return [f"{location}: expected {expected!r}, got {actual!r}"]
        return []
    if isinstance(expected, int):
        if not isinstance(actual, int) or isinstance(actual, bool) or actual != expected:
            return [f"{location}: expected integer {expected!r}, got {actual!r}"]
        return []
    if isinstance(expected, float):
        if not isinstance(actual, (int, float)) or isinstance(actual, bool):
            return [f"{location}: expected float {expected!r}, got {actual!r}"]
        actual_float = float(actual)
        if math.isnan(expected):
            equal = math.isnan(actual_float)
        elif math.isinf(expected):
            equal = actual_float == expected
        else:
            equal = math.isclose(actual_float, expected, rel_tol=0.0, abs_tol=ABS_TOLERANCE)
        if not equal:
            return [f"{location}: expected {expected!r}, got {actual!r}"]
        return []
    if actual != expected or type(actual) is not type(expected):
        return [f"{location}: expected {expected!r}, got {actual!r}"]
    return []


def _load_json(path: Path) -> Any:
    if not path.is_file():
        raise VerificationError(f"missing JSON file: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_csv_scalar(value: str) -> Any:
    stripped = value.strip()
    lowered = stripped.lower()
    if lowered in {"nan", "+nan", "-nan"}:
        return math.nan
    if lowered in {"inf", "+inf", "infinity", "+infinity"}:
        return math.inf
    if lowered in {"-inf", "-infinity"}:
        return -math.inf
    try:
        return int(stripped)
    except ValueError:
        try:
            return float(stripped)
        except ValueError:
            return value


def _read_key_metrics(path: Path, models: tuple[str, ...]) -> dict[tuple[str, str], dict[str, Any]]:
    if not path.is_file():
        raise VerificationError(f"missing metrics file: {path}")
    wanted = {(model, "test") for model in models}
    result: dict[tuple[str, str], dict[str, Any]] = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row.get("model_variant", ""), row.get("split", ""))
            if key not in wanted:
                continue
            if key in result:
                raise VerificationError(f"duplicate metrics row {key!r} in {path}")
            result[key] = {column: _parse_csv_scalar(value) for column, value in row.items()}
    missing = wanted.difference(result)
    if missing:
        raise VerificationError(f"missing key metrics rows in {path}: {sorted(missing)}")
    return result


def verify_analysis(root: Path, reference_dir: Path) -> list[str]:
    errors: list[str] = []
    for relative in ANALYSIS_JSON_PATHS:
        try:
            actual = _load_json(root / relative)
            expected = _load_json(reference_dir / relative)
        except (OSError, json.JSONDecodeError, VerificationError) as exc:
            errors.append(str(exc))
            continue
        ignored = REPRODUCTION_TIME_FIELDS if relative == "outputs/r3_reproduction_run.json" else set()
        errors.extend(
            _compare_values(actual, expected, location=relative, ignored_keys=ignored)
        )
    for relative, models in METRICS_SPECS:
        try:
            actual = _read_key_metrics(root / relative, models)
            expected = _read_key_metrics(reference_dir / relative, models)
        except (OSError, csv.Error, VerificationError) as exc:
            errors.append(str(exc))
            continue
        errors.extend(_compare_values(actual, expected, location=relative))
    return errors


def _pdf_page_count(path: Path) -> int:
    pdfinfo = shutil.which("pdfinfo")
    if pdfinfo:
        completed = subprocess.run(
            [pdfinfo, str(path)],
            check=True,
            capture_output=True,
            text=True,
        )
        for line in completed.stdout.splitlines():
            if line.startswith("Pages:"):
                return int(line.split(":", 1)[1].strip())
        raise VerificationError(f"pdfinfo did not report a page count for {path}")
    page_objects = re.findall(rb"/Type\s*/Page\b", path.read_bytes())
    if not page_objects:
        raise VerificationError(f"could not locate PDF page objects in {path}")
    return len(page_objects)


def verify_manuscript(root: Path, reference_dir: Path | None = None) -> list[str]:
    manuscript = root / "manuscript/jbhi_r3"
    errors = [
        f"missing manuscript artifact: {relative}"
        for relative in MANUSCRIPT_FILES
        if not (manuscript / relative).is_file()
    ]
    if reference_dir is not None:
        reference_manuscript = reference_dir / "manuscript/jbhi_r3"
        for relative in MANUSCRIPT_REFERENCE_FILES:
            actual = manuscript / relative
            expected = reference_manuscript / relative
            if not expected.is_file():
                errors.append(f"missing manuscript reference: {relative}")
            elif actual.is_file() and actual.read_bytes() != expected.read_bytes():
                errors.append(f"manuscript artifact differs from reference: {relative}")
    pdf_pages = {
        "safetyatlas_jbhi_framework.pdf": 13,
        "safetyatlas_jbhi_supplementary_appendix.pdf": 5,
    }
    for relative, expected_pages in pdf_pages.items():
        path = manuscript / relative
        if not path.is_file():
            errors.append(f"missing manuscript PDF: {relative}")
            continue
        try:
            actual_pages = _pdf_page_count(path)
        except (OSError, subprocess.CalledProcessError, ValueError, VerificationError) as exc:
            errors.append(f"could not inspect {relative}: {exc}")
            continue
        if actual_pages != expected_pages:
            errors.append(
                f"page count mismatch {relative}: expected {expected_pages}, got {actual_pages}"
            )
    return errors


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--reference-dir", type=Path, required=True)
    parser.add_argument(
        "--stage",
        choices=("inputs", "analysis", "manuscript", "all"),
        default="all",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    reference_dir = args.reference_dir.resolve()
    stages = ("inputs", "analysis", "manuscript") if args.stage == "all" else (args.stage,)
    errors: list[str] = []
    for stage in stages:
        try:
            if stage == "inputs":
                stage_errors = verify_inputs(root, reference_dir)
            elif stage == "analysis":
                stage_errors = verify_analysis(root, reference_dir)
            else:
                stage_errors = verify_manuscript(root, reference_dir)
        except (OSError, json.JSONDecodeError, VerificationError) as exc:
            stage_errors = [str(exc)]
        if stage_errors:
            errors.extend(f"[{stage}] {message}" for message in stage_errors)
            print(f"FAIL {stage}: {len(stage_errors)} issue(s)", file=sys.stderr)
        else:
            print(f"PASS {stage}")
    if errors:
        for message in errors:
            print(message, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
