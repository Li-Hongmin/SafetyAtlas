"""Markdown pilot status reports from artifact manifests and report tables."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


STATUS_REPORT_CAVEAT = (
    "This report summarizes artifact readiness and pilot-derived tables only. It is not proof of "
    "scientific validity, causality, incidence, clinical guidance, or a regulatory conclusion."
)


def build_status_report(output_dir: Path, srlc_window_summary_path: Path | None = None) -> str:
    """Build a Markdown status report from a pilot output directory."""
    artifact_summary = _read_json(output_dir / "artifact_summary.json")
    artifact_manifest = pd.read_csv(output_dir / "artifact_manifest.csv")
    report_tables = output_dir / "report_tables"

    sections = [
        "# SafetyAtlas Pilot Status Report",
        "",
        "## Artifact Readiness",
        "",
        _artifact_readiness_markdown(artifact_summary, artifact_manifest),
        "",
        "## Artifact Group Summary",
        "",
        _optional_table_markdown(
            output_dir / "artifact_group_summary.csv",
            [
                "artifact_group",
                "artifact_count",
                "ready_count",
                "missing_count",
                "empty_count",
                "schema_mismatch_count",
                "unreadable_count",
                "not_ready_required_count",
            ],
        ),
        "",
        "## SrLC Ingestion Readiness",
        "",
        _srlc_ingestion_readiness_markdown(artifact_manifest),
        "",
        "## SrLC Window Summary",
        "",
        _srlc_window_summary_markdown(srlc_window_summary_path),
        "",
        "## Source Snapshots",
        "",
        _optional_table_markdown(
            output_dir / "source_snapshots.csv",
            [
                "source_name",
                "source_url",
                "snapshot_date",
                "allowed_use",
                "time_invariant_biology",
            ],
        ),
        "",
        "## Evidence Card Manifest",
        "",
        _optional_table_markdown(
            output_dir / "evidence_card_manifest.csv",
            [
                "active_ingredient",
                "safety_domain",
                "label_section",
                "risk_score",
                "supporting_target_count",
                "implicated_cell_type_count",
                "genetics_support_count",
                "weak_signal_count",
                "uncertainty_count",
                "source_timestamp_count",
                "evidence_layer_count",
            ],
        ),
        "",
        "## Evidence Layer Counts",
        "",
        _optional_table_markdown(
            report_tables / "evidence_layer_counts.csv",
            [
                "evidence_layer",
                "row_count",
                "active_ingredient_count",
                "target_gene_count",
                "safety_domain_count",
            ],
        ),
        "",
        "## Report Table Manifest",
        "",
        _optional_table_markdown(
            report_tables / "report_table_manifest.csv",
            [
                "table_name",
                "figure_hint",
                "table_role",
                "row_count",
                "column_count",
            ],
            max_rows=32,
        ),
        "",
        "## Figure Readiness Matrix",
        "",
        _optional_table_markdown(
            report_tables / "figure_readiness_matrix.csv",
            [
                "figure_id",
                "figure_title",
                "required_table_count",
                "available_table_count",
                "missing_table_count",
                "readiness_status",
            ],
        ),
        "",
        "## Evidence Graph Nodes",
        "",
        _optional_table_markdown(
            report_tables / "evidence_graph_nodes.csv",
            [
                "node_id",
                "node_type",
                "node_label",
                "evidence_layer_count",
            ],
            max_rows=32,
        ),
        "",
        "## Evidence Graph Edges",
        "",
        _optional_table_markdown(
            report_tables / "evidence_graph_edges.csv",
            [
                "source_node_id",
                "target_node_id",
                "edge_type",
                "evidence_layer",
                "active_ingredient",
                "safety_domain",
                "label_section",
                "source_name",
                "source_snapshot_date",
            ],
            max_rows=32,
        ),
        "",
        "## Evidence Graph Type Counts",
        "",
        _optional_table_markdown(
            report_tables / "evidence_graph_type_counts.csv",
            [
                "graph_element",
                "element_type",
                "element_count",
            ],
        ),
        "",
        "## Evidence Graph Domain Coverage",
        "",
        _optional_table_markdown(
            report_tables / "evidence_graph_domain_coverage.csv",
            [
                "safety_domain",
                "edge_count",
                "active_ingredient_count",
                "target_count",
                "cell_type_count",
                "genetic_phenotype_count",
                "weak_signal_count",
                "label_section_count",
                "time_bin_count",
                "evidence_layer_count",
            ],
        ),
        "",
        "## Label-History Autocorrelation Audit",
        "",
        _optional_table_markdown(
            report_tables / "label_history_autocorrelation_audit.csv",
            [
                "split",
                "label_history_average_precision",
                "full_evidence_average_precision",
                "average_precision_delta",
                "time_dependent_auroc_delta",
            ],
        ),
        "",
        "## Mechanism Evidence Gain Audit",
        "",
        _optional_table_markdown(
            report_tables / "mechanism_evidence_gain_audit.csv",
            [
                "split",
                "mechanism_evidence_average_precision",
                "full_evidence_average_precision",
                "mechanism_vs_label_history_ap_delta",
                "full_vs_mechanism_ap_delta",
                "mechanism_vs_label_history_auroc_delta",
            ],
        ),
        "",
        "## Baseline Comparison Audit",
        "",
        _optional_table_markdown(
            report_tables / "baseline_comparison_audit.csv",
            [
                "split",
                "model_variant",
                "average_precision",
                "time_dependent_auroc",
                "ap_delta_vs_therapeutic_class",
                "ap_delta_vs_label_history",
                "auroc_delta_vs_therapeutic_class",
                "auroc_delta_vs_label_history",
            ],
        ),
        "",
        "## Temporal Leakage Audit",
        "",
        _optional_table_markdown(
            report_tables / "temporal_leakage_audit.csv",
            [
                "audit_check",
                "evidence_unit_count",
                "violating_unit_count",
                "max_year_over_index",
            ],
        ),
        "",
        "## Label-Derived Proxy Coverage Audit",
        "",
        _optional_table_markdown(
            report_tables / "confounder_coverage_audit.csv",
            [
                "confounder",
                "expected_column",
                "available",
                "populated_count",
                "distinct_value_count",
                "readiness_status",
            ],
        ),
        "",
        "## Label-Derived Proxy-Stratified Performance",
        "",
        _optional_table_markdown(
            report_tables / "confounder_stratified_performance.csv",
            [
                "confounder",
                "confounder_value",
                "model_variant",
                "split",
                "prediction_unit_count",
                "positive_rate",
                "mean_risk_score",
                "average_precision",
                "audit_status",
            ],
        ),
        "",
        "## Benchmark Split Balance",
        "",
        _optional_table_markdown(
            report_tables / "benchmark_split_balance.csv",
            [
                "split",
                "prediction_unit_count",
                "positive_count",
                "positive_rate",
                "active_ingredient_count",
                "min_index_year",
                "max_index_year",
            ],
        ),
        "",
        "## Domain Review Budget",
        "",
        _optional_table_markdown(
            report_tables / "domain_review_budget.csv",
            [
                "model_variant",
                "split",
                "safety_domain",
                "review_budget_k",
                "domain_positive_count",
                "true_positive_at_k",
                "recall_at_k",
                "number_needed_to_review",
            ],
        ),
        "",
        "## Section Review Budget",
        "",
        _optional_table_markdown(
            report_tables / "section_review_budget.csv",
            [
                "model_variant",
                "split",
                "label_section",
                "review_budget_k",
                "section_positive_count",
                "true_positive_at_k",
                "precision_at_k",
                "number_needed_to_review",
            ],
        ),
        "",
        "## Label-Change Timeline",
        "",
        _optional_table_markdown(
            report_tables / "label_change_timeline.csv",
            [
                "change_year",
                "safety_domain",
                "label_section",
                "label_change_count",
                "active_ingredient_count",
            ],
        ),
        "",
        "## Cell-Type Exposure Heatmap",
        "",
        _optional_table_markdown(
            report_tables / "cell_type_exposure_heatmap.csv",
            [
                "active_ingredient",
                "safety_domain",
                "cell_type",
                "target_gene_count",
                "exposure_score",
            ],
        ),
        "",
        "## Model Comparison",
        "",
        _optional_table_markdown(
            report_tables / "model_comparison.csv",
            [
                "model_variant",
                "split",
                "time_dependent_auroc",
                "average_precision",
                "precision_at_k",
                "decision_curve_net_benefit",
                "median_lead_time_years",
            ],
        ),
        "",
        "## Model Variant Coverage Audit",
        "",
        _optional_table_markdown(
            report_tables / "model_variant_coverage_audit.csv",
            [
                "model_variant",
                "expected_role",
                "present",
                "metric_row_count",
                "split_count",
                "audit_status",
            ],
        ),
        "",
        "## Calibration Curve",
        "",
        _optional_table_markdown(
            report_tables / "calibration_curve.csv",
            [
                "model_variant",
                "split",
                "risk_bin",
                "sample_count",
                "positive_count",
                "mean_predicted_risk",
                "observed_event_rate",
            ],
        ),
        "",
        "## Decision Curve",
        "",
        _optional_table_markdown(
            report_tables / "decision_curve.csv",
            [
                "model_variant",
                "split",
                "decision_threshold",
                "selected_count",
                "true_positive_count",
                "false_positive_count",
                "net_benefit",
                "treat_all_net_benefit",
            ],
        ),
        "",
        "## Lead-Time Summary",
        "",
        _optional_table_markdown(
            report_tables / "lead_time_summary.csv",
            [
                "model_variant",
                "split",
                "observed_positive_count",
                "median_lead_time_years",
                "min_lead_time_years",
                "max_lead_time_years",
                "captured_observed_positive_at_k",
                "median_captured_lead_time_years",
            ],
        ),
        "",
        "## Signal-Genetics Conversion",
        "",
        _optional_table_markdown(
            report_tables / "signal_genetics_conversion.csv",
            [
                "evidence_group",
                "prediction_unit_count",
                "future_label_change_count",
                "future_label_change_rate",
            ],
        ),
        "",
        "## Case Study Counts",
        "",
        _optional_table_markdown(
            report_tables / "case_study_counts.csv",
            ["case_type", "safety_domain", "label_section", "case_study_count"],
        ),
        "",
        "## Watchlist By Domain",
        "",
        _optional_table_markdown(
            report_tables / "watchlist_by_domain.csv",
            ["safety_domain", "label_section", "watchlist_entry_count", "max_risk_score"],
        ),
        "",
        "## Watchlist Evidence Support",
        "",
        _optional_table_markdown(
            report_tables / "watchlist_evidence_support.csv",
            [
                "active_ingredient",
                "safety_domain",
                "label_section",
                "risk_score",
                "target_gene_count",
                "cell_type_count",
                "genetics_supported_target_count",
                "weak_signal_event_count",
                "source_timestamp_count",
                "evidence_layer_count",
                "evidence_support_status",
            ],
        ),
        "",
        "## Watchlist Review Package",
        "",
        _optional_table_markdown(
            report_tables / "watchlist_review_package.csv",
            [
                "review_rank",
                "active_ingredient",
                "safety_domain",
                "label_section",
                "risk_score",
                "review_priority",
                "evidence_layer_count",
                "source_timestamp_count",
                "recommended_review_action",
                "research_question",
            ],
        ),
        "",
        "## Claim Boundaries",
        "",
        f"- {STATUS_REPORT_CAVEAT}",
        "- FAERS/AEMS-like weak signals are not causal labels.",
        "- FDA safety-related labeling changes are regulatory safety knowledge updates, not complete toxicity truth.",
        "- Cell-type exposure and genetics support are mechanism evidence, not proof of adverse reactions.",
        "",
    ]
    return "\n".join(sections)


def write_status_report(
    output_dir: Path,
    output_report_path: Path,
    srlc_window_summary_path: Path | None = None,
) -> str:
    """Write a Markdown status report and return its content."""
    content = build_status_report(
        output_dir,
        srlc_window_summary_path=srlc_window_summary_path,
    )
    output_report_path.parent.mkdir(parents=True, exist_ok=True)
    output_report_path.write_text(content, encoding="utf-8")
    return content


def _artifact_readiness_markdown(summary: dict[str, Any], manifest: pd.DataFrame) -> str:
    artifact_count = int(summary.get("artifact_count", len(manifest)))
    ready_count = int(summary.get("ready_count", (manifest["status"] == "ready").sum()))
    missing_required_count = int(summary.get("missing_required_count", 0))
    empty_count = int(summary.get("empty_count", 0))
    schema_mismatch_count = int(summary.get("schema_mismatch_count", 0))
    unreadable_count = int(summary.get("unreadable_count", 0))

    lines = [
        f"- Ready artifacts: {ready_count} / {artifact_count}",
        f"- Missing required artifacts: {missing_required_count}",
        f"- Empty artifacts: {empty_count}",
        f"- Schema mismatch artifacts: {schema_mismatch_count}",
        f"- Unreadable artifacts: {unreadable_count}",
    ]
    non_ready = manifest[manifest["status"].astype(str) != "ready"].copy()
    if not non_ready.empty:
        lines.extend(["", "Non-ready artifacts:", ""])
        columns = ["artifact_id", "relative_path", "status", "required"]
        if "missing_columns" in non_ready.columns:
            columns.append("missing_columns")
        if "missing_value_columns" in non_ready.columns:
            columns.append("missing_value_columns")
        lines.append(
            _frame_to_markdown(non_ready[columns])
        )
    return "\n".join(lines)


def _srlc_ingestion_readiness_markdown(manifest: pd.DataFrame) -> str:
    if "artifact_id" not in manifest:
        return "SrLC window artifact readiness is not available."
    srlc_rows = manifest[
        manifest["artifact_id"].astype(str).str.startswith("srlc_window_")
    ].copy()
    if srlc_rows.empty:
        return "SrLC window artifact readiness is not available."

    columns = ["artifact_id", "relative_path", "status", "row_count"]
    if "missing_columns" in srlc_rows.columns:
        columns.append("missing_columns")
    if "missing_value_columns" in srlc_rows.columns:
        columns.append("missing_value_columns")
    return _frame_to_markdown(srlc_rows[columns])


def _srlc_window_summary_markdown(summary_path: Path | None) -> str:
    if summary_path is None:
        return "SrLC window summary is not available."
    if not summary_path.exists():
        return f"`{summary_path.name}` not available."

    summary = _read_json(summary_path)
    rows = [
        {"field": field, "value": summary.get(field, "")}
        for field in [
            "source_mode",
            "manifest_rows",
            "local_detail_rows",
            "detail_rows",
            "label_change_records",
            "claim_boundary",
        ]
    ]
    return _frame_to_markdown(pd.DataFrame(rows))


def _optional_table_markdown(path: Path, columns: list[str], max_rows: int = 12) -> str:
    if not path.exists():
        return f"`{path.name}` not available."
    frame = pd.read_csv(path)
    if frame.empty:
        return f"`{path.name}` is empty."
    selected_columns = [column for column in columns if column in frame.columns]
    if not selected_columns:
        return f"`{path.name}` has no reportable columns."
    return _frame_to_markdown(frame[selected_columns].head(max_rows))


def _frame_to_markdown(frame: pd.DataFrame) -> str:
    if frame.empty:
        return ""
    display = frame.copy()
    for column in display.columns:
        display[column] = display[column].map(_format_value)
    headers = list(display.columns)
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in display.itertuples(index=False):
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def _format_value(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.4g}"
    return str(value)


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))
