#!/usr/bin/env python3
"""Run the complete SafetyAtlas demo pilot from bundled fixture seed data."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
DEFAULT_FIXTURE_DIR = ROOT / "tests" / "fixtures" / "pilot_demo"
DEFAULT_CONFIG = ROOT / "configs" / "pilot_cardio_hepato_renal.yaml"

from safetyatlas.analysis.handoff_index import CORE_REPORT_TABLE_HANDOFF_IDS  # noqa: E402
from safetyatlas.analysis.handoff_index import HANDOFF_ENTRIES  # noqa: E402
from safetyatlas.analysis.handoff_index import summarize_handoff_index  # noqa: E402
from safetyatlas.analysis.report_tables import TABLE_FILENAMES  # noqa: E402

RUN_CAVEAT = (
    "demo run manifest only; not proof of scientific validity, causality, clinical guidance, "
    "or regulatory conclusion"
)
INPUT_CAVEAT = (
    "synthetic fixture input manifest only; not real-world evidence, clinical guidance, "
    "or a regulatory conclusion"
)
ENVIRONMENT_CAVEAT = (
    "demo runtime environment provenance only; not scientific validation, clinical guidance, "
    "or a regulatory conclusion"
)
REPRODUCIBILITY_AUDIT_CAVEAT = (
    "demo reproducibility audit only; checks generated provenance file and hash consistency, "
    "not scientific validation, clinical guidance, or a regulatory conclusion"
)


def run_demo_pilot(
    work_dir: Path,
    fixture_dir: Path = DEFAULT_FIXTURE_DIR,
    config_path: Path = DEFAULT_CONFIG,
) -> dict[str, object]:
    """Run the fixture-backed pilot workflow and return artifact readiness summary."""
    fixture_dir = fixture_dir.resolve()
    work_dir = work_dir.resolve()
    interim_dir = work_dir / "interim"
    processed_dir = work_dir / "processed"
    output_dir = work_dir / "outputs"
    for directory in (interim_dir, processed_dir, output_dir):
        directory.mkdir(parents=True, exist_ok=True)

    fixture_paths = _copy_fixture_inputs(fixture_dir, interim_dir)
    srlc_window_dir = interim_dir / "srlc_window"
    bulk_tissue_exposure = interim_dir / "bulk_tissue_exposure.csv"
    cell_type_exposure = interim_dir / "cell_type_exposure.csv"
    genetics = interim_dir / "genetics.csv"
    weak_signals = interim_dir / "weak_signals.csv"
    srlc_window_label_changes = srlc_window_dir / "srlc_label_changes.csv"
    srlc_window_summary = srlc_window_dir / "srlc_window_summary.json"
    outcomes = processed_dir / "outcomes.csv"
    features = processed_dir / "features.csv"
    signal_genetics_summary = output_dir / "signal_genetics_summary.csv"
    case_studies = output_dir / "case_studies.csv"
    watchlist = output_dir / "watchlist.csv"
    source_snapshots = output_dir / "source_snapshots.csv"
    demo_input_manifest = output_dir / "demo_input_manifest.csv"
    evidence_cards = output_dir / "evidence_cards"
    evidence_card_manifest = output_dir / "evidence_card_manifest.csv"
    report_tables = output_dir / "report_tables"
    artifact_manifest = output_dir / "artifact_manifest.csv"
    artifact_summary = output_dir / "artifact_summary.json"
    artifact_group_summary = output_dir / "artifact_group_summary.csv"
    status_report = output_dir / "pilot_status_report.md"
    pilot_run_manifest = output_dir / "pilot_run_manifest.csv"
    pilot_handoff_index = output_dir / "pilot_handoff_index.csv"
    demo_environment_manifest = output_dir / "demo_environment_manifest.json"
    demo_reproducibility_audit = output_dir / "demo_reproducibility_audit.json"
    _write_demo_input_manifest(
        fixture_dir=fixture_dir,
        work_dir=work_dir,
        copied_fixture_paths=fixture_paths,
        output_path=demo_input_manifest,
    )
    _write_demo_environment_manifest(
        config_path=config_path.resolve(),
        output_path=demo_environment_manifest,
    )

    steps = [
        [
            "export_source_snapshots.py",
            "--config",
            str(config_path),
            "--output-source-snapshots",
            str(source_snapshots),
        ],
        [
            "run_srlc_window_ingestion.py",
            "--start-date",
            "2021-05-20",
            "--end-date",
            "2024-05-20",
            "--snapshot-date",
            "2026-06-12",
            "--saved-html",
            str(fixture_paths["srlc_search_html"]),
            "--detail-csv-dir",
            str(fixture_paths["srlc_detail_dir"]),
            "--output-dir",
            str(srlc_window_dir),
        ],
        [
            "build_pilot_outcomes.py",
            "--config",
            str(config_path),
            "--label-changes",
            str(processed_dir / "srlc_label_changes.csv"),
            "--active-ingredients",
            "drug_a,drug_b,drug_c,drug_d",
            "--index-years",
            "2020,2023",
            "--horizons",
            "1",
            "--label-sections",
            "warnings_and_precautions",
            "--safety-domains",
            "cardiac",
            "--output-outcomes",
            str(outcomes),
        ],
        [
            "build_bulk_tissue_exposure_seed.py",
            "--target-edges",
            str(fixture_paths["target_edges"]),
            "--tissue-expression",
            str(fixture_paths["tissue_expression"]),
            "--output-bulk-tissue-exposure",
            str(bulk_tissue_exposure),
        ],
        [
            "build_cell_type_exposure_seed.py",
            "--target-edges",
            str(fixture_paths["target_edges"]),
            "--cell-expression",
            str(fixture_paths["cell_expression"]),
            "--output-cell-type-exposure",
            str(cell_type_exposure),
        ],
        [
            "build_genetics_seed.py",
            "--raw-genetics",
            str(fixture_paths["raw_genetics"]),
            "--output-genetics",
            str(genetics),
        ],
        [
            "build_weak_signals.py",
            "--raw-weak-signals",
            str(fixture_paths["raw_weak_signals"]),
            "--output-weak-signals",
            str(weak_signals),
        ],
        [
            "build_pilot_features.py",
            "--outcomes",
            str(outcomes),
            "--label-changes",
            str(processed_dir / "srlc_label_changes.csv"),
            "--target-edges",
            str(fixture_paths["target_edges"]),
            "--bulk-tissue-exposure",
            str(bulk_tissue_exposure),
            "--cell-type-exposure",
            str(cell_type_exposure),
            "--genetics",
            str(genetics),
            "--weak-signals",
            str(weak_signals),
            "--confounders",
            str(fixture_paths["confounders"]),
            "--output-features",
            str(features),
        ],
        [
            "run_pilot.py",
            "--config",
            str(config_path),
            "--prepared-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
        ],
        [
            "summarize_signal_genetics.py",
            "--outcomes",
            str(outcomes),
            "--features",
            str(features),
            "--output-summary",
            str(signal_genetics_summary),
        ],
        [
            "make_case_studies.py",
            "--predictions",
            str(output_dir / "predictions.csv"),
            "--model-variant",
            "full_evidence",
            "--split",
            "test",
            "--per-type",
            "2",
            "--output-case-studies",
            str(case_studies),
        ],
        [
            "make_watchlist.py",
            "--predictions",
            str(output_dir / "predictions.csv"),
            "--model-variant",
            "full_evidence",
            "--split",
            "test",
            "--top-n",
            "3",
            "--output-watchlist",
            str(watchlist),
        ],
        [
            "make_evidence_cards.py",
            "--predictions",
            str(watchlist),
            "--target-edges",
            str(fixture_paths["target_edges"]),
            "--cell-type-exposure",
            str(cell_type_exposure),
            "--genetics",
            str(genetics),
            "--weak-signals",
            str(weak_signals),
            "--output-dir",
            str(evidence_cards),
            "--output-manifest",
            str(evidence_card_manifest),
        ],
        [
            "build_pilot_report_tables.py",
            "--label-changes",
            str(processed_dir / "srlc_label_changes.csv"),
            "--metrics",
            str(output_dir / "metrics.csv"),
            "--predictions",
            str(output_dir / "predictions.csv"),
            "--features",
            str(features),
            "--case-studies",
            str(case_studies),
            "--watchlist",
            str(watchlist),
            "--signal-genetics-summary",
            str(signal_genetics_summary),
            "--target-edges",
            str(fixture_paths["target_edges"]),
            "--bulk-tissue-exposure",
            str(bulk_tissue_exposure),
            "--cell-type-exposure",
            str(cell_type_exposure),
            "--genetics",
            str(genetics),
            "--weak-signals",
            str(weak_signals),
            "--output-dir",
            str(report_tables),
        ],
        [
            "check_pilot_artifacts.py",
            "--interim-dir",
            str(interim_dir),
            "--processed-dir",
            str(processed_dir),
            "--output-dir",
            str(output_dir),
            "--output-manifest",
            str(artifact_manifest),
            "--output-json",
            str(artifact_summary),
            "--output-group-summary",
            str(artifact_group_summary),
            "--fail-on-not-ready",
        ],
        [
            "write_pilot_status_report.py",
            "--output-dir",
            str(output_dir),
            "--output-report",
            str(status_report),
            "--srlc-window-summary",
            str(srlc_window_summary),
        ],
    ]
    handoff_step = [
        "build_pilot_handoff_index.py",
        "--output-dir",
        str(output_dir),
        "--output-index",
        str(pilot_handoff_index),
        "--fail-on-missing",
    ]

    run_records = []
    for step in steps:
        run_records.append(_run_script(step, step_index=len(run_records) + 1))
        if step[0] == "run_srlc_window_ingestion.py":
            shutil.copyfile(srlc_window_label_changes, processed_dir / "srlc_label_changes.csv")
    _write_run_manifest(run_records, pilot_run_manifest)
    _write_demo_reproducibility_audit(
        work_dir=work_dir,
        config_path=config_path.resolve(),
        input_manifest_path=demo_input_manifest,
        environment_manifest_path=demo_environment_manifest,
        run_manifest_path=pilot_run_manifest,
        artifact_manifest_path=artifact_manifest,
        artifact_summary_path=artifact_summary,
        artifact_group_summary_path=artifact_group_summary,
        output_path=demo_reproducibility_audit,
    )
    _run_script(handoff_step, step_index=len(run_records) + 1)
    handoff_rows = _read_csv_rows(pilot_handoff_index)
    handoff_summary = summarize_handoff_index(pd.read_csv(pilot_handoff_index))

    summary = json.loads(artifact_summary.read_text(encoding="utf-8"))
    return {
        **summary,
        "fixture_dir": str(fixture_dir),
        "interim_dir": str(interim_dir),
        "processed_dir": str(processed_dir),
        "output_dir": str(output_dir),
        "srlc_window_summary": str(srlc_window_summary),
        "artifact_manifest": str(artifact_manifest),
        "artifact_summary": str(artifact_summary),
        "artifact_group_summary": str(artifact_group_summary),
        "status_report": str(status_report),
        "demo_input_manifest": str(demo_input_manifest),
        "demo_environment_manifest": str(demo_environment_manifest),
        "demo_reproducibility_audit": str(demo_reproducibility_audit),
        "pilot_run_manifest": str(pilot_run_manifest),
        "pilot_handoff_index": str(pilot_handoff_index),
        "handoff_rows": len(handoff_rows),
        "handoff_core_report_table_count": _handoff_core_report_table_count(handoff_rows),
        **handoff_summary,
    }


def _copy_fixture_inputs(
    fixture_dir: Path,
    interim_dir: Path,
) -> dict[str, Path]:
    required_files = {
        "srlc_search_html": "srlc_search.html",
        "target_edges": "target_edges.csv",
        "tissue_expression": "tissue_expression.csv",
        "cell_expression": "cell_expression.csv",
        "raw_genetics": "raw_genetics.csv",
        "raw_weak_signals": "raw_weak_signals.csv",
        "confounders": "confounders.csv",
    }
    missing = [
        filename for filename in required_files.values() if not (fixture_dir / filename).exists()
    ]
    if missing:
        raise FileNotFoundError(f"demo fixture missing files: {', '.join(sorted(missing))}")
    srlc_detail_dir = fixture_dir / "srlc_details"
    if not srlc_detail_dir.exists():
        raise FileNotFoundError(f"demo fixture missing directory: {srlc_detail_dir.name}")
    if not any(srlc_detail_dir.glob("*.csv")):
        raise FileNotFoundError(f"demo fixture directory has no detail CSV files: {srlc_detail_dir}")

    copied = {
        "srlc_search_html": interim_dir / "srlc_search.html",
        "srlc_detail_dir": interim_dir / "srlc_details",
        "target_edges": interim_dir / "target_edges.csv",
        "tissue_expression": interim_dir / "tissue_expression.csv",
        "cell_expression": interim_dir / "cell_expression.csv",
        "raw_genetics": interim_dir / "raw_genetics.csv",
        "raw_weak_signals": interim_dir / "raw_weak_signals.csv",
        "confounders": interim_dir / "confounders.csv",
    }
    for key, filename in required_files.items():
        shutil.copyfile(fixture_dir / filename, copied[key])
    shutil.copytree(srlc_detail_dir, copied["srlc_detail_dir"], dirs_exist_ok=True)
    return copied


def _write_demo_input_manifest(
    fixture_dir: Path,
    work_dir: Path,
    copied_fixture_paths: dict[str, Path],
    output_path: Path,
) -> None:
    rows = []
    for input_id, copied_path in copied_fixture_paths.items():
        if copied_path.is_dir():
            continue
        rows.append(
            _input_manifest_row(
                input_id=input_id,
                input_role="fixture_seed_file",
                source_path=fixture_dir / copied_path.name,
                copied_path=copied_path,
                fixture_dir=fixture_dir,
                work_dir=work_dir,
            )
        )
    detail_source_dir = fixture_dir / "srlc_details"
    detail_copied_dir = copied_fixture_paths["srlc_detail_dir"]
    for detail_index, copied_path in enumerate(sorted(detail_copied_dir.glob("*.csv")), start=1):
        rows.append(
            _input_manifest_row(
                input_id=f"srlc_detail_{detail_index}",
                input_role="srlc_detail_csv_fixture",
                source_path=detail_source_dir / copied_path.name,
                copied_path=copied_path,
                fixture_dir=fixture_dir,
                work_dir=work_dir,
            )
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "input_id",
        "source_relative_path",
        "copied_relative_path",
        "input_role",
        "byte_count",
        "sha256",
        "input_caveat",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _input_manifest_row(
    input_id: str,
    input_role: str,
    source_path: Path,
    copied_path: Path,
    fixture_dir: Path,
    work_dir: Path,
) -> dict[str, object]:
    data = copied_path.read_bytes()
    return {
        "input_id": input_id,
        "source_relative_path": source_path.relative_to(fixture_dir).as_posix(),
        "copied_relative_path": copied_path.relative_to(work_dir).as_posix(),
        "input_role": input_role,
        "byte_count": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "input_caveat": INPUT_CAVEAT,
    }


def _write_demo_environment_manifest(config_path: Path, output_path: Path) -> None:
    git_status_short = _git_output(["status", "--short"])
    payload = {
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "system": platform.system(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "git_commit": _git_output(["rev-parse", "HEAD"]),
        "git_dirty": bool(git_status_short),
        "git_status_short": git_status_short,
        "pyproject_toml_sha256": _file_sha256(ROOT / "pyproject.toml"),
        "uv_lock_sha256": _file_sha256(ROOT / "uv.lock"),
        "config_path": str(config_path),
        "config_sha256": _file_sha256(config_path),
        "environment_caveat": ENVIRONMENT_CAVEAT,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _git_output(args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        check=False,
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    if result.returncode != 0:
        return f"unavailable: {result.stderr.strip()}"
    return result.stdout.strip()


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_demo_reproducibility_audit(
    work_dir: Path,
    config_path: Path,
    input_manifest_path: Path,
    environment_manifest_path: Path,
    run_manifest_path: Path,
    artifact_manifest_path: Path,
    artifact_summary_path: Path,
    artifact_group_summary_path: Path,
    output_path: Path,
) -> None:
    input_rows = _read_csv_rows(input_manifest_path)
    run_rows = _read_csv_rows(run_manifest_path)
    artifact_rows = _read_csv_rows(artifact_manifest_path)
    artifact_summary_payload = json.loads(artifact_summary_path.read_text(encoding="utf-8"))
    artifact_group_rows = _read_csv_rows(artifact_group_summary_path)
    artifact_group_totals = _artifact_group_summary_totals(artifact_group_rows)
    handoff_expected_rows = len(HANDOFF_ENTRIES)
    handoff_core_report_table_count = len(CORE_REPORT_TABLE_HANDOFF_IDS)
    report_table_catalog = _report_table_catalog_summary(artifact_summary_path.parent)

    checks = [
        _audit_check(
            "demo_input_manifest_file_hashes",
            checked_count=len(input_rows),
            failures=_input_manifest_failures(work_dir, input_rows),
        ),
        _audit_check(
            "demo_environment_manifest_hashes",
            checked_count=3,
            failures=_environment_manifest_failures(
                config_path=config_path,
                environment_manifest_path=environment_manifest_path,
            ),
        ),
        _audit_check(
            "pilot_run_manifest_returncodes",
            checked_count=len(run_rows),
            failures=[
                str(row.get("script_name", "unknown_script"))
                for row in run_rows
                if str(row.get("returncode")) != "0"
            ],
        ),
        _audit_check(
            "artifact_manifest_ready_status",
            checked_count=len(artifact_rows),
            failures=[
                str(row.get("artifact_id", "unknown_artifact"))
                for row in artifact_rows
                if row.get("status") != "ready"
            ],
        ),
        _audit_check(
            "artifact_summary_ready_counts",
            checked_count=1,
            failures=_artifact_summary_failures(artifact_summary_payload),
        ),
        _audit_check(
            "artifact_group_summary_consistency",
            checked_count=len(artifact_group_rows),
            failures=_artifact_group_summary_failures(
                artifact_rows=artifact_rows,
                artifact_summary=artifact_summary_payload,
                artifact_group_rows=artifact_group_rows,
            ),
        ),
        _audit_check(
            "pilot_handoff_index_contract",
            checked_count=handoff_expected_rows,
            failures=_handoff_contract_failures(),
        ),
        _audit_check(
            "report_table_manifest_catalog",
            checked_count=report_table_catalog["expected_file_count"],
            failures=report_table_catalog["failures"],
        ),
    ]
    not_ready_count = sum(1 for check in checks if check["status"] != "ready")
    payload = {
        "audit_status": "ready" if not_ready_count == 0 else "not_ready",
        "ready_check_count": len(checks) - not_ready_count,
        "not_ready_check_count": not_ready_count,
        "input_manifest_rows": len(input_rows),
        "run_manifest_rows": len(run_rows),
        "artifact_manifest_rows": len(artifact_rows),
        "artifact_group_summary_rows": len(artifact_group_rows),
        "artifact_group_summary_artifact_count": artifact_group_totals["artifact_count"],
        "artifact_group_summary_ready_count": artifact_group_totals["ready_count"],
        "handoff_expected_rows": handoff_expected_rows,
        "handoff_core_report_table_count": handoff_core_report_table_count,
        "report_table_expected_files": report_table_catalog["expected_file_count"],
        "report_table_actual_files": report_table_catalog["actual_file_count"],
        "report_table_manifest_rows": report_table_catalog["manifest_row_count"],
        "checks": checks,
        "audit_caveat": REPRODUCIBILITY_AUDIT_CAVEAT,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _handoff_core_report_table_count(handoff_rows: list[dict[str, str]]) -> int:
    return sum(
        1
        for row in handoff_rows
        if row.get("handoff_id") in CORE_REPORT_TABLE_HANDOFF_IDS
    )


def _handoff_contract_failures() -> list[str]:
    failures = []
    handoff_ids = [entry[0] for entry in HANDOFF_ENTRIES]
    duplicate_ids = sorted(
        {handoff_id for handoff_id in handoff_ids if handoff_ids.count(handoff_id) > 1}
    )
    if duplicate_ids:
        failures.append(f"duplicate handoff ids: {', '.join(duplicate_ids)}")
    handoff_id_set = set(handoff_ids)
    missing_core_ids = sorted(CORE_REPORT_TABLE_HANDOFF_IDS.difference(handoff_id_set))
    if missing_core_ids:
        failures.append(f"missing core report-table handoff ids: {', '.join(missing_core_ids)}")
    return failures


def _report_table_catalog_summary(output_dir: Path) -> dict[str, object]:
    report_tables_dir = output_dir / "report_tables"
    expected_files = sorted(TABLE_FILENAMES.values())
    actual_files = sorted(path.name for path in report_tables_dir.glob("*.csv") if path.is_file())
    manifest_path = report_tables_dir / TABLE_FILENAMES["report_table_manifest"]
    manifest_rows = _read_csv_rows(manifest_path) if manifest_path.is_file() else []
    manifest_files = sorted(str(row.get("table_name", "")) for row in manifest_rows)
    duplicate_manifest_files = sorted(
        {
            table_name
            for table_name in manifest_files
            if table_name and manifest_files.count(table_name) > 1
        }
    )

    failures = []
    failures.extend(_set_delta_failures("expected report-table files", expected_files, actual_files))
    failures.extend(_set_delta_failures("report-table manifest rows", actual_files, manifest_files))
    if duplicate_manifest_files:
        failures.append(f"duplicate report-table manifest rows: {', '.join(duplicate_manifest_files)}")

    return {
        "expected_file_count": len(expected_files),
        "actual_file_count": len(actual_files),
        "manifest_row_count": len(manifest_rows),
        "failures": failures,
    }


def _set_delta_failures(label: str, expected: list[str], observed: list[str]) -> list[str]:
    expected_set = set(expected)
    observed_set = set(observed)
    failures = []
    missing = sorted(expected_set.difference(observed_set))
    extra = sorted(observed_set.difference(expected_set))
    if missing:
        failures.append(f"{label} missing: {', '.join(missing)}")
    if extra:
        failures.append(f"{label} extra: {', '.join(extra)}")
    return failures


def _audit_check(
    check_id: str,
    checked_count: int,
    failures: list[str],
) -> dict[str, object]:
    return {
        "check_id": check_id,
        "status": "ready" if not failures else "not_ready",
        "checked_count": checked_count,
        "failure_count": len(failures),
        "failures": failures,
    }


def _input_manifest_failures(work_dir: Path, rows: list[dict[str, str]]) -> list[str]:
    failures = []
    for row in rows:
        input_id = row.get("input_id", "unknown_input")
        copied_relative_path = row.get("copied_relative_path", "")
        copied_path = work_dir / copied_relative_path
        if not copied_relative_path or not copied_path.is_file():
            failures.append(f"{input_id}: missing copied file")
            continue
        data = copied_path.read_bytes()
        if str(len(data)) != str(row.get("byte_count")):
            failures.append(f"{input_id}: byte_count mismatch")
        if hashlib.sha256(data).hexdigest() != row.get("sha256"):
            failures.append(f"{input_id}: sha256 mismatch")
    return failures


def _environment_manifest_failures(
    config_path: Path,
    environment_manifest_path: Path,
) -> list[str]:
    environment_payload = json.loads(environment_manifest_path.read_text(encoding="utf-8"))
    expected_hashes = {
        "pyproject_toml_sha256": ROOT / "pyproject.toml",
        "uv_lock_sha256": ROOT / "uv.lock",
        "config_sha256": config_path,
    }
    failures = []
    for field, source_path in expected_hashes.items():
        if environment_payload.get(field) != _file_sha256(source_path):
            failures.append(f"{field}: sha256 mismatch")
    return failures


def _artifact_summary_failures(summary: dict[str, object]) -> list[str]:
    failures = []
    zero_count_fields = [
        "missing_required_count",
        "not_ready_required_count",
        "empty_count",
        "schema_mismatch_count",
        "unreadable_count",
    ]
    for field in zero_count_fields:
        if summary.get(field) != 0:
            failures.append(f"{field}: {summary.get(field)}")
    if summary.get("ready_count") != summary.get("artifact_count"):
        failures.append("ready_count does not match artifact_count")
    return failures


def _artifact_group_summary_failures(
    artifact_rows: list[dict[str, str]],
    artifact_summary: dict[str, object],
    artifact_group_rows: list[dict[str, str]],
) -> list[str]:
    failures = []
    if not artifact_group_rows:
        return ["artifact_group_summary.csv has no rows"]

    required_columns = {
        "artifact_group",
        "artifact_count",
        "ready_count",
        "missing_count",
        "empty_count",
        "schema_mismatch_count",
        "unreadable_count",
        "not_ready_required_count",
        "claim_boundary",
    }
    observed_columns = set(artifact_group_rows[0])
    missing_columns = sorted(required_columns.difference(observed_columns))
    if missing_columns:
        failures.append(f"artifact_group_summary.csv missing columns: {', '.join(missing_columns)}")
        return failures

    groups = [str(row.get("artifact_group", "")).strip() for row in artifact_group_rows]
    blank_groups = [str(index) for index, group in enumerate(groups, start=1) if not group]
    if blank_groups:
        failures.append(f"blank artifact_group rows: {', '.join(blank_groups)}")
    duplicate_groups = sorted({group for group in groups if group and groups.count(group) > 1})
    if duplicate_groups:
        failures.append(f"duplicate artifact_group rows: {', '.join(duplicate_groups)}")

    totals = _artifact_group_summary_totals(artifact_group_rows)
    artifact_count = len(artifact_rows)
    ready_count = sum(1 for row in artifact_rows if row.get("status") == "ready")
    if totals["artifact_count"] != artifact_count:
        failures.append(
            "artifact_group_summary artifact_count total "
            f"{totals['artifact_count']} does not match artifact_manifest rows {artifact_count}"
        )
    if totals["ready_count"] != ready_count:
        failures.append(
            "artifact_group_summary ready_count total "
            f"{totals['ready_count']} does not match artifact_manifest ready rows {ready_count}"
        )
    if totals["artifact_count"] != _integer_payload_field(artifact_summary, "artifact_count"):
        failures.append(
            "artifact_group_summary artifact_count total does not match artifact_summary"
        )
    if totals["ready_count"] != _integer_payload_field(artifact_summary, "ready_count"):
        failures.append("artifact_group_summary ready_count total does not match artifact_summary")
    return failures


def _artifact_group_summary_totals(rows: list[dict[str, str]]) -> dict[str, int]:
    return {
        "artifact_count": sum(_integer_csv_field(row, "artifact_count") for row in rows),
        "ready_count": sum(_integer_csv_field(row, "ready_count") for row in rows),
    }


def _integer_csv_field(row: dict[str, str], field: str) -> int:
    value = str(row.get(field, "")).strip()
    return int(value) if value else 0


def _integer_payload_field(payload: dict[str, object], field: str) -> int:
    value = payload.get(field, 0)
    return int(value) if value is not None else 0


def _run_script(args: list[str], step_index: int) -> dict[str, object]:
    script = ROOT / "scripts" / args[0]
    command = [sys.executable, str(script), *args[1:]]
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"demo step failed: {script.name}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    stdout_bytes = result.stdout.encode("utf-8")
    stderr_bytes = result.stderr.encode("utf-8")
    return {
        "step_index": step_index,
        "script_name": script.name,
        "command": json.dumps(command),
        "returncode": result.returncode,
        "stdout_bytes": len(stdout_bytes),
        "stderr_bytes": len(stderr_bytes),
        "stdout_sha256": hashlib.sha256(stdout_bytes).hexdigest(),
        "stderr_sha256": hashlib.sha256(stderr_bytes).hexdigest(),
        "run_caveat": RUN_CAVEAT,
    }


def _write_run_manifest(records: list[dict[str, object]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "step_index",
        "script_name",
        "command",
        "returncode",
        "stdout_bytes",
        "stderr_bytes",
        "stdout_sha256",
        "stderr_sha256",
        "run_caveat",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--fixture-dir", type=Path, default=DEFAULT_FIXTURE_DIR)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()

    summary = run_demo_pilot(
        work_dir=args.work_dir,
        fixture_dir=args.fixture_dir,
        config_path=args.config,
    )
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
