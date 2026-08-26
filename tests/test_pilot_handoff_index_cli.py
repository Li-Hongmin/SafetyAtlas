import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from safetyatlas.analysis.handoff_index import summarize_handoff_index


def test_build_pilot_handoff_index_writes_top_level_review_manifest(tmp_path: Path) -> None:
    output_dir = tmp_path / "outputs"
    report_tables = output_dir / "report_tables"
    evidence_cards = output_dir / "evidence_cards"
    report_tables.mkdir(parents=True)
    evidence_cards.mkdir()

    (output_dir / "artifact_manifest.csv").write_text(
        "artifact_id,status\nmetrics,ready\n",
        encoding="utf-8",
    )
    (output_dir / "artifact_summary.json").write_text(
        json.dumps({"artifact_count": 1, "ready_count": 1}),
        encoding="utf-8",
    )
    (output_dir / "artifact_group_summary.csv").write_text(
        "artifact_group,ready_count\nreport_tables,1\n",
        encoding="utf-8",
    )
    (output_dir / "pilot_status_report.md").write_text(
        "# SafetyAtlas Pilot Status Report\n",
        encoding="utf-8",
    )
    (output_dir / "pilot_run_manifest.csv").write_text(
        "step_index,script_name,returncode\n1,run_pilot.py,0\n",
        encoding="utf-8",
    )
    (output_dir / "demo_input_manifest.csv").write_text(
        "input_id,sha256\nsrlc_search_html,abc\n",
        encoding="utf-8",
    )
    (output_dir / "demo_environment_manifest.json").write_text(
        json.dumps(
            {
                "python_version": "3.12.0",
                "environment_caveat": "not scientific validation",
            }
        ),
        encoding="utf-8",
    )
    (output_dir / "demo_reproducibility_audit.json").write_text(
        json.dumps({"audit_status": "ready", "audit_caveat": "not scientific validation"}),
        encoding="utf-8",
    )
    (output_dir / "source_snapshots.csv").write_text("source_name\nfda_srlc\n", encoding="utf-8")
    (output_dir / "metrics.csv").write_text("model_variant\nfull_evidence\n", encoding="utf-8")
    (output_dir / "predictions.csv").write_text("risk_score\n0.8\n", encoding="utf-8")
    (output_dir / "watchlist.csv").write_text("active_ingredient\ndrug_a\n", encoding="utf-8")
    (output_dir / "case_studies.csv").write_text("case_type\ntrue_positive\n", encoding="utf-8")
    (output_dir / "signal_genetics_summary.csv").write_text(
        "evidence_group\nweak_signal_with_genetics\n",
        encoding="utf-8",
    )
    (output_dir / "evidence_card_manifest.csv").write_text(
        "card_path\nevidence_cards/drug_a.json\n",
        encoding="utf-8",
    )
    (evidence_cards / "drug_a.json").write_text(
        json.dumps({"prediction": {"active_ingredient": "drug_a"}}),
        encoding="utf-8",
    )
    (report_tables / "report_table_manifest.csv").write_text(
        "table_name\nmodel_comparison.csv\n",
        encoding="utf-8",
    )
    (report_tables / "figure_readiness_matrix.csv").write_text(
        "figure_id,readiness_status\nfigure_1,ready\n",
        encoding="utf-8",
    )
    (report_tables / "model_comparison.csv").write_text(
        "model_variant,average_precision\nfull_evidence,0.5\n",
        encoding="utf-8",
    )
    (report_tables / "baseline_comparison_audit.csv").write_text(
        "split,model_variant,ap_delta_vs_therapeutic_class\n"
        "test,full_evidence,0.2\n",
        encoding="utf-8",
    )
    (report_tables / "model_variant_coverage_audit.csv").write_text(
        "model_variant,present,audit_status\nfull_evidence,true,present\n",
        encoding="utf-8",
    )

    output_index = output_dir / "pilot_handoff_index.csv"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_handoff_index.py",
            "--output-dir",
            str(output_dir),
            "--output-index",
            str(output_index),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["output_index"] == str(output_index)
    assert payload["handoff_rows"] >= 10
    assert payload["handoff_core_report_table_count"] == 3
    assert payload["handoff_missing_count"] == 0
    assert payload["handoff_unfingerprinted_count"] == 0
    assert "core_report_table_handoff_count" not in payload

    index = pd.read_csv(output_index)
    assert {
        "handoff_id",
        "relative_path",
        "artifact_kind",
        "handoff_role",
        "exists",
        "file_count",
        "byte_count",
        "sha256",
        "handoff_caveat",
    }.issubset(index.columns)
    by_id = index.set_index("handoff_id")
    assert by_id.loc["artifact_manifest", "exists"]
    assert by_id.loc["pilot_run_manifest", "exists"]
    assert by_id.loc["pilot_run_manifest", "artifact_kind"] == "file"
    assert by_id.loc["demo_input_manifest", "exists"]
    assert by_id.loc["demo_input_manifest", "relative_path"] == "demo_input_manifest.csv"
    assert by_id.loc["demo_environment_manifest", "exists"]
    assert (
        by_id.loc["demo_environment_manifest", "relative_path"]
        == "demo_environment_manifest.json"
    )
    assert by_id.loc["demo_environment_manifest", "artifact_kind"] == "file"
    assert by_id.loc["demo_reproducibility_audit", "exists"]
    assert by_id.loc["demo_reproducibility_audit", "relative_path"] == (
        "demo_reproducibility_audit.json"
    )
    assert by_id.loc["demo_reproducibility_audit", "artifact_kind"] == "file"
    assert by_id.loc["status_report", "relative_path"] == "pilot_status_report.md"
    assert by_id.loc["report_tables_dir", "artifact_kind"] == "directory"
    assert by_id.loc["report_tables_dir", "file_count"] >= 3
    assert by_id.loc["report_model_comparison", "relative_path"] == (
        "report_tables/model_comparison.csv"
    )
    assert by_id.loc["report_baseline_comparison_audit", "relative_path"] == (
        "report_tables/baseline_comparison_audit.csv"
    )
    assert by_id.loc["report_model_variant_coverage_audit", "relative_path"] == (
        "report_tables/model_variant_coverage_audit.csv"
    )
    assert by_id.loc["evidence_cards_dir", "file_count"] == 1
    assert index["sha256"].dropna().astype(str).str.len().eq(64).all()
    assert index["handoff_caveat"].str.contains("not proof").all()


def test_build_pilot_handoff_index_can_fail_when_required_entry_is_missing(
    tmp_path: Path,
) -> None:
    output_dir = tmp_path / "outputs"
    output_dir.mkdir()
    (output_dir / "artifact_manifest.csv").write_text(
        "artifact_id,status\nmetrics,ready\n",
        encoding="utf-8",
    )
    output_index = output_dir / "pilot_handoff_index.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_handoff_index.py",
            "--output-dir",
            str(output_dir),
            "--output-index",
            str(output_index),
            "--fail-on-missing",
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    payload = json.loads(result.stdout)
    assert payload["handoff_missing_count"] > 0
    assert "artifact_summary" in payload["missing_handoff_ids"]
    assert output_index.exists()


def test_summarize_handoff_index_treats_csv_boolean_strings_as_existing() -> None:
    index = pd.DataFrame(
        [
            {
                "handoff_id": "artifact_manifest",
                "exists": "True",
                "file_count": "1",
                "byte_count": "20",
                "sha256": "a" * 64,
            },
            {
                "handoff_id": "artifact_summary",
                "exists": "False",
                "file_count": "",
                "byte_count": "",
                "sha256": "",
            },
        ]
    )

    summary = summarize_handoff_index(index)

    assert summary["handoff_missing_count"] == 1
    assert summary["handoff_unfingerprinted_count"] == 0
    assert summary["missing_handoff_ids"] == ["artifact_summary"]
