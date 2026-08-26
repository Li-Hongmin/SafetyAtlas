import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_run_demo_pilot_writes_complete_artifact_set(tmp_path: Path) -> None:
    work_dir = tmp_path / "demo_run"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_demo_pilot.py",
            "--work-dir",
            str(work_dir),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["missing_required_count"] == 0
    assert payload["processed_dir"].endswith("processed")
    assert payload["output_dir"].endswith("outputs")
    assert payload["srlc_window_summary"].endswith("interim/srlc_window/srlc_window_summary.json")
    assert payload["artifact_group_summary"].endswith("outputs/artifact_group_summary.csv")
    assert payload["pilot_handoff_index"].endswith("outputs/pilot_handoff_index.csv")
    assert payload["handoff_rows"] == 22
    assert payload["handoff_core_report_table_count"] == 3
    assert payload["handoff_missing_count"] == 0
    assert payload["handoff_unfingerprinted_count"] == 0
    assert payload["pilot_run_manifest"].endswith("outputs/pilot_run_manifest.csv")
    assert payload["demo_input_manifest"].endswith("outputs/demo_input_manifest.csv")
    assert payload["demo_environment_manifest"].endswith(
        "outputs/demo_environment_manifest.json"
    )
    assert payload["demo_reproducibility_audit"].endswith(
        "outputs/demo_reproducibility_audit.json"
    )

    srlc_summary = json.loads(
        (work_dir / "interim" / "srlc_window" / "srlc_window_summary.json").read_text(
            encoding="utf-8"
        )
    )
    assert srlc_summary["source_mode"] == "saved_html"
    assert srlc_summary["manifest_rows"] == 2
    assert srlc_summary["local_detail_rows"] == 2
    assert srlc_summary["label_change_records"] == 2

    label_changes = pd.read_csv(work_dir / "processed" / "srlc_label_changes.csv")
    assert set(label_changes["source"]) == {"fda_srlc"}

    outcomes = pd.read_csv(work_dir / "processed" / "outcomes.csv")
    positive_outcomes = outcomes[outcomes["label"] == 1]
    assert set(positive_outcomes["observed_source_snapshot_date"]) == {"2026-06-12"}

    bulk_tissue_exposure = pd.read_csv(work_dir / "interim" / "bulk_tissue_exposure.csv")
    cell_type_exposure = pd.read_csv(work_dir / "interim" / "cell_type_exposure.csv")
    assert set(bulk_tissue_exposure["source_snapshot_date"]) == {"2026-06-12"}
    assert set(cell_type_exposure["source_snapshot_date"]) == {"2026-06-12"}

    artifact_summary = json.loads(
        (work_dir / "outputs" / "artifact_summary.json").read_text(encoding="utf-8")
    )
    assert artifact_summary["missing_required_count"] == 0

    input_manifest = pd.read_csv(work_dir / "outputs" / "demo_input_manifest.csv")
    assert {
        "input_id",
        "source_relative_path",
        "copied_relative_path",
        "input_role",
        "byte_count",
        "sha256",
        "input_caveat",
    }.issubset(input_manifest.columns)
    assert {"srlc_search_html", "target_edges", "raw_genetics", "confounders"}.issubset(
        set(input_manifest["input_id"])
    )
    assert input_manifest["input_id"].str.startswith("srlc_detail_").sum() == 2
    assert len(input_manifest) == 9
    assert input_manifest["byte_count"].gt(0).all()
    assert input_manifest["sha256"].astype(str).str.len().eq(64).all()
    assert input_manifest["input_caveat"].str.contains("synthetic fixture").all()

    environment_manifest = json.loads(
        (work_dir / "outputs" / "demo_environment_manifest.json").read_text(
            encoding="utf-8"
        )
    )
    assert {
        "python_version",
        "python_executable",
        "platform",
        "system",
        "machine",
        "git_commit",
        "git_dirty",
        "pyproject_toml_sha256",
        "uv_lock_sha256",
        "config_sha256",
        "environment_caveat",
    }.issubset(environment_manifest)
    assert len(environment_manifest["pyproject_toml_sha256"]) == 64
    assert len(environment_manifest["uv_lock_sha256"]) == 64
    assert len(environment_manifest["config_sha256"]) == 64
    assert "not scientific validation" in environment_manifest["environment_caveat"]

    reproducibility_audit = json.loads(
        (work_dir / "outputs" / "demo_reproducibility_audit.json").read_text(
            encoding="utf-8"
        )
    )
    group_summary = pd.read_csv(work_dir / "outputs" / "artifact_group_summary.csv")
    assert reproducibility_audit["audit_status"] == "ready"
    assert reproducibility_audit["not_ready_check_count"] == 0
    assert reproducibility_audit["input_manifest_rows"] == 9
    assert reproducibility_audit["run_manifest_rows"] == 16
    assert reproducibility_audit["artifact_manifest_rows"] == 48
    assert reproducibility_audit["artifact_group_summary_rows"] == len(group_summary)
    assert reproducibility_audit["artifact_group_summary_artifact_count"] == 48
    assert reproducibility_audit["artifact_group_summary_ready_count"] == 48
    assert reproducibility_audit["handoff_expected_rows"] == 22
    assert reproducibility_audit["handoff_core_report_table_count"] == 3
    assert reproducibility_audit["report_table_manifest_rows"] == 28
    assert reproducibility_audit["report_table_actual_files"] == 28
    assert "not scientific validation" in reproducibility_audit["audit_caveat"]
    check_ids = {row["check_id"] for row in reproducibility_audit["checks"]}
    assert {
        "demo_input_manifest_file_hashes",
        "demo_environment_manifest_hashes",
        "pilot_run_manifest_returncodes",
        "artifact_manifest_ready_status",
        "artifact_summary_ready_counts",
        "artifact_group_summary_consistency",
        "pilot_handoff_index_contract",
        "report_table_manifest_catalog",
    }.issubset(check_ids)
    audit_checks = {row["check_id"]: row for row in reproducibility_audit["checks"]}
    assert audit_checks["artifact_group_summary_consistency"]["status"] == "ready"
    assert audit_checks["artifact_group_summary_consistency"]["checked_count"] == len(group_summary)

    assert {"srlc_window", "interim_evidence", "prepared_data", "report_tables"}.issubset(
        set(group_summary["artifact_group"])
    )
    group_index = group_summary.set_index("artifact_group")
    assert group_index.loc["interim_evidence", "ready_count"] == 6
    assert group_summary["claim_boundary"].str.contains("not proof").all()

    run_manifest = pd.read_csv(work_dir / "outputs" / "pilot_run_manifest.csv")
    assert {
        "step_index",
        "script_name",
        "command",
        "returncode",
        "stdout_bytes",
        "stderr_bytes",
        "stdout_sha256",
        "stderr_sha256",
        "run_caveat",
    }.issubset(run_manifest.columns)
    assert run_manifest["returncode"].eq(0).all()
    assert run_manifest["step_index"].is_monotonic_increasing
    assert "run_srlc_window_ingestion.py" in set(run_manifest["script_name"])
    assert "write_pilot_status_report.py" in set(run_manifest["script_name"])
    assert "build_pilot_handoff_index.py" not in set(run_manifest["script_name"])
    assert run_manifest["stdout_sha256"].astype(str).str.len().eq(64).all()
    assert run_manifest["stderr_sha256"].astype(str).str.len().eq(64).all()
    assert run_manifest["run_caveat"].str.contains("not proof").all()

    handoff_index = pd.read_csv(work_dir / "outputs" / "pilot_handoff_index.csv")
    assert {
        "artifact_manifest",
        "status_report",
        "report_tables_dir",
        "pilot_run_manifest",
        "demo_input_manifest",
        "demo_environment_manifest",
        "demo_reproducibility_audit",
        "report_model_comparison",
        "report_baseline_comparison_audit",
        "report_model_variant_coverage_audit",
    }.issubset(set(handoff_index["handoff_id"]))
    assert handoff_index["sha256"].dropna().astype(str).str.len().eq(64).all()
    assert handoff_index["handoff_caveat"].str.contains("not proof").all()

    manifest = pd.read_csv(work_dir / "outputs" / "artifact_manifest.csv")
    assert set(manifest["status"]) == {"ready"}
    assert {"byte_count", "sha256"}.issubset(manifest.columns)
    assert manifest["byte_count"].notna().all()
    assert manifest["sha256"].astype(str).str.len().eq(64).all()
    by_artifact = manifest.set_index("artifact_id")
    assert by_artifact.loc["srlc_window_manifest", "status"] == "ready"
    assert by_artifact.loc["srlc_window_summary", "status"] == "ready"
    assert by_artifact.loc["source_snapshots", "status"] == "ready"
    assert by_artifact.loc["report_label_history_autocorrelation_audit", "status"] == "ready"
    assert by_artifact.loc["report_mechanism_evidence_gain_audit", "status"] == "ready"
    assert by_artifact.loc["report_baseline_comparison_audit", "status"] == "ready"
    assert by_artifact.loc["report_model_variant_coverage_audit", "status"] == "ready"
    assert by_artifact.loc["report_temporal_leakage_audit", "status"] == "ready"
    assert by_artifact.loc["report_evidence_graph_nodes", "status"] == "ready"
    assert by_artifact.loc["report_evidence_graph_edges", "status"] == "ready"
    assert by_artifact.loc["report_benchmark_split_balance", "status"] == "ready"
    assert by_artifact.loc["report_domain_review_budget", "status"] == "ready"
    assert by_artifact.loc["report_section_review_budget", "status"] == "ready"
    assert by_artifact.loc["report_calibration_curve", "status"] == "ready"
    assert by_artifact.loc["report_decision_curve", "status"] == "ready"
    assert by_artifact.loc["report_lead_time_summary", "status"] == "ready"
    assert by_artifact.loc["report_confounder_coverage_audit", "status"] == "ready"
    assert by_artifact.loc["report_confounder_stratified_performance", "status"] == "ready"
    assert by_artifact.loc["report_watchlist_evidence_support", "status"] == "ready"
    assert by_artifact.loc["report_watchlist_review_package", "status"] == "ready"
    assert by_artifact.loc["evidence_card_manifest", "status"] == "ready"
    assert (work_dir / "outputs" / "source_snapshots.csv").exists()
    assert (work_dir / "outputs" / "evidence_card_manifest.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "evidence_layer_counts.csv").exists()
    assert (
        work_dir / "outputs" / "report_tables" / "label_history_autocorrelation_audit.csv"
    ).exists()
    assert (work_dir / "outputs" / "report_tables" / "mechanism_evidence_gain_audit.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "baseline_comparison_audit.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "model_variant_coverage_audit.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "model_comparison.csv").exists()
    predictions = pd.read_csv(work_dir / "outputs" / "predictions.csv")
    positive_predictions = predictions[predictions["label"] == 1]
    assert set(positive_predictions["observed_source_snapshot_date"].dropna()) == {
        "2026-06-12"
    }
    assert (work_dir / "outputs" / "report_tables" / "cell_type_exposure_heatmap.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "evidence_graph_nodes.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "evidence_graph_edges.csv").exists()
    graph_edges = pd.read_csv(work_dir / "outputs" / "report_tables" / "evidence_graph_edges.csv")
    target_edge = graph_edges[
        (graph_edges["evidence_layer"] == "drug_target_edges")
        & (graph_edges["edge_type"] == "targets")
    ].iloc[0]
    assert target_edge["source_name"] == "demo_target_seed"
    assert target_edge["source_snapshot_date"] == "2026-06-12"
    cell_edge = graph_edges[
        (graph_edges["evidence_layer"] == "cell_type_exposure")
        & (graph_edges["edge_type"] == "expressed_in")
    ].iloc[0]
    assert cell_edge["source_name"] == "demo_cell_atlas"
    assert cell_edge["source_snapshot_date"] == "2026-06-12"
    assert (work_dir / "outputs" / "report_tables" / "temporal_leakage_audit.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "benchmark_split_balance.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "domain_review_budget.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "section_review_budget.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "calibration_curve.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "decision_curve.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "lead_time_summary.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "confounder_coverage_audit.csv").exists()
    assert (
        work_dir / "outputs" / "report_tables" / "confounder_stratified_performance.csv"
    ).exists()
    assert (work_dir / "outputs" / "report_tables" / "watchlist_evidence_support.csv").exists()
    assert (work_dir / "outputs" / "report_tables" / "watchlist_review_package.csv").exists()
    assert len(list((work_dir / "outputs" / "evidence_cards").glob("*.json"))) > 0
    status_report = work_dir / "outputs" / "pilot_status_report.md"
    assert status_report.exists()
    assert "SafetyAtlas Pilot Status Report" in status_report.read_text(encoding="utf-8")
