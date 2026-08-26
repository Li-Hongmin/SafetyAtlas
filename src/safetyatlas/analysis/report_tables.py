"""Build figure-ready pilot report tables from pipeline artifacts."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from safetyatlas.features.common import UNIT_KEY_COLUMNS
from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name


REPORT_TABLE_CAVEAT = (
    "research report table; not clinical guidance, not causality, not incidence, "
    "and not a regulatory conclusion"
)
DECISION_CURVE_THRESHOLDS = tuple(i / 10 for i in range(1, 10))
CONFOUNDER_CONTROLS = (
    ("therapeutic_class", "therapeutic_class"),
    ("indication", "indication"),
    ("drug_age", "drug_age_years"),
    ("label_length", "label_length_chars"),
    ("active_ingredient_family", "active_ingredient_family"),
)
CONFOUNDER_ADJUSTMENT_FEATURES = (
    "therapeutic_class",
    "indication",
    "drug_age_years",
    "label_length_chars",
)
MODEL_VARIANT_EXPECTATIONS = (
    ("label_history", "label-history-only baseline"),
    ("therapeutic_class", "therapeutic-class-only baseline"),
    ("confounder_adjusted", "label-derived proxy baseline"),
    ("target", "drug-target-only baseline"),
    ("bulk_tissue", "bulk tissue expression baseline"),
    ("cell_type", "cell-type exposure baseline"),
    ("cell_type_normalized", "normalized cell-type exposure baseline"),
    ("genetics", "human genetics-only baseline"),
    ("weak_signal", "weak pharmacovigilance-only baseline"),
    ("mechanism_evidence", "mechanism evidence without label-history features"),
    ("mechanism_evidence_normalized", "normalized mechanism evidence baseline"),
    ("label_history_adjusted", "label-history plus label-derived proxy sensitivity"),
    ("mechanism_evidence_adjusted", "mechanism evidence plus label-derived proxy sensitivity"),
    (
        "mechanism_evidence_normalized_adjusted",
        "normalized mechanism evidence plus label-derived proxy sensitivity",
    ),
    ("full_evidence", "full evidence model"),
    ("full_evidence_normalized", "normalized full evidence model"),
    ("full_evidence_adjusted", "full evidence plus label-derived proxy sensitivity"),
    (
        "full_evidence_normalized_adjusted",
        "normalized full evidence plus label-derived proxy sensitivity",
    ),
)
MODEL_VARIANT_FEATURE_GROUPS = {
    "label_history": (
        (
            "label_history",
            (
                "prior_domain_label_change_count",
                "prior_section_label_change_count",
                "prior_any_label_change_count",
                "has_prior_domain_label_change",
            ),
        ),
    ),
    "therapeutic_class": (("therapeutic_class", ("therapeutic_class",)),),
    "confounder_adjusted": (("confounder_adjustment", CONFOUNDER_ADJUSTMENT_FEATURES),),
    "target": (("target", ("target_count", "target_evidence_count")),),
    "bulk_tissue": (
        (
            "bulk_tissue",
            ("bulk_tissue_exposure_score", "implicated_tissue_count"),
        ),
    ),
    "cell_type": (
        (
            "cell_type",
            ("cell_type_exposure_score", "implicated_cell_type_count"),
        ),
    ),
    "cell_type_normalized": (
        (
            "cell_type_normalized",
            (
                "cell_type_exposed_target_count",
                "cell_type_exposure_mean_per_target",
                "cell_type_exposure_mean_per_cell_type",
                "cell_type_exposure_max_score",
            ),
        ),
    ),
    "genetics": (
        (
            "genetics",
            ("genetics_support_score", "genetics_supported_target_count"),
        ),
    ),
    "weak_signal": (
        (
            "weak_signal",
            (
                "weak_signal_score",
                "weak_signal_event_count",
                "weak_signal_report_count",
            ),
        ),
    ),
}
MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["target"],
    *MODEL_VARIANT_FEATURE_GROUPS["bulk_tissue"],
    *MODEL_VARIANT_FEATURE_GROUPS["cell_type"],
    *MODEL_VARIANT_FEATURE_GROUPS["genetics"],
    *MODEL_VARIANT_FEATURE_GROUPS["weak_signal"],
)
MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence_normalized"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["target"],
    *MODEL_VARIANT_FEATURE_GROUPS["bulk_tissue"],
    *MODEL_VARIANT_FEATURE_GROUPS["cell_type_normalized"],
    *MODEL_VARIANT_FEATURE_GROUPS["genetics"],
    *MODEL_VARIANT_FEATURE_GROUPS["weak_signal"],
)
MODEL_VARIANT_FEATURE_GROUPS["label_history_adjusted"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["label_history"],
    *MODEL_VARIANT_FEATURE_GROUPS["confounder_adjusted"],
)
MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence_adjusted"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence"],
    *MODEL_VARIANT_FEATURE_GROUPS["confounder_adjusted"],
)
MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence_normalized_adjusted"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence_normalized"],
    *MODEL_VARIANT_FEATURE_GROUPS["confounder_adjusted"],
)
MODEL_VARIANT_FEATURE_GROUPS["full_evidence"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["label_history"],
    *MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence"],
)
MODEL_VARIANT_FEATURE_GROUPS["full_evidence_normalized"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["label_history"],
    *MODEL_VARIANT_FEATURE_GROUPS["mechanism_evidence_normalized"],
)
MODEL_VARIANT_FEATURE_GROUPS["full_evidence_adjusted"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["full_evidence"],
    *MODEL_VARIANT_FEATURE_GROUPS["confounder_adjusted"],
)
MODEL_VARIANT_FEATURE_GROUPS["full_evidence_normalized_adjusted"] = (
    *MODEL_VARIANT_FEATURE_GROUPS["full_evidence_normalized"],
    *MODEL_VARIANT_FEATURE_GROUPS["confounder_adjusted"],
)

TABLE_FILENAMES = {
    "evidence_layer_counts": "evidence_layer_counts.csv",
    "evidence_graph_nodes": "evidence_graph_nodes.csv",
    "evidence_graph_edges": "evidence_graph_edges.csv",
    "evidence_graph_domain_coverage": "evidence_graph_domain_coverage.csv",
    "evidence_graph_type_counts": "evidence_graph_type_counts.csv",
    "label_history_autocorrelation_audit": "label_history_autocorrelation_audit.csv",
    "mechanism_evidence_gain_audit": "mechanism_evidence_gain_audit.csv",
    "baseline_comparison_audit": "baseline_comparison_audit.csv",
    "temporal_leakage_audit": "temporal_leakage_audit.csv",
    "confounder_coverage_audit": "confounder_coverage_audit.csv",
    "confounder_stratified_performance": "confounder_stratified_performance.csv",
    "benchmark_split_balance": "benchmark_split_balance.csv",
    "domain_review_budget": "domain_review_budget.csv",
    "section_review_budget": "section_review_budget.csv",
    "label_change_timeline": "label_change_timeline.csv",
    "cell_type_exposure_heatmap": "cell_type_exposure_heatmap.csv",
    "model_comparison": "model_comparison.csv",
    "model_variant_coverage_audit": "model_variant_coverage_audit.csv",
    "calibration_curve": "calibration_curve.csv",
    "decision_curve": "decision_curve.csv",
    "lead_time_summary": "lead_time_summary.csv",
    "case_study_counts": "case_study_counts.csv",
    "watchlist_by_domain": "watchlist_by_domain.csv",
    "watchlist_evidence_support": "watchlist_evidence_support.csv",
    "watchlist_review_package": "watchlist_review_package.csv",
    "signal_genetics_conversion": "signal_genetics_conversion.csv",
    "figure_readiness_matrix": "figure_readiness_matrix.csv",
    "report_table_manifest": "report_table_manifest.csv",
}

FIGURE_TABLE_REQUIREMENTS = (
    (
        "figure_1",
        "Data construction flow",
        (
            "evidence_layer_counts.csv",
            "evidence_graph_nodes.csv",
            "evidence_graph_edges.csv",
            "evidence_graph_type_counts.csv",
            "evidence_graph_domain_coverage.csv",
            "benchmark_split_balance.csv",
        ),
    ),
    (
        "figure_2",
        "2016-2026 label-change timeline",
        ("label_change_timeline.csv",),
    ),
    (
        "figure_3",
        "Drug-target-cell-type exposure heatmap",
        ("cell_type_exposure_heatmap.csv",),
    ),
    (
        "figure_4",
        "Model comparison",
        ("model_comparison.csv", "model_variant_coverage_audit.csv"),
    ),
    (
        "figure_5",
        "Temporal validation and mechanism-supported signal conversion",
        (
            "model_comparison.csv",
            "calibration_curve.csv",
            "decision_curve.csv",
            "lead_time_summary.csv",
            "domain_review_budget.csv",
            "section_review_budget.csv",
            "signal_genetics_conversion.csv",
            "label_history_autocorrelation_audit.csv",
            "mechanism_evidence_gain_audit.csv",
            "baseline_comparison_audit.csv",
            "temporal_leakage_audit.csv",
            "confounder_coverage_audit.csv",
            "confounder_stratified_performance.csv",
        ),
    ),
    (
        "figure_6",
        "Case studies",
        ("case_study_counts.csv",),
    ),
    (
        "figure_7",
        "Prospective research watchlist",
        (
            "watchlist_by_domain.csv",
            "watchlist_evidence_support.csv",
            "watchlist_review_package.csv",
        ),
    ),
)

METRIC_COLUMNS = [
    "model_variant",
    "split",
    "sample_count",
    "positive_count",
    "auroc",
    "time_dependent_auroc",
    "average_precision",
    "precision_at_k",
    "number_needed_to_review",
    "calibration_slope",
    "decision_curve_threshold",
    "decision_curve_net_benefit",
    "median_lead_time_years",
]


def build_report_tables(
    label_changes: pd.DataFrame,
    metrics: pd.DataFrame,
    predictions: pd.DataFrame,
    features: pd.DataFrame,
    case_studies: pd.DataFrame,
    watchlist: pd.DataFrame,
    signal_genetics_summary: pd.DataFrame,
    target_edges: pd.DataFrame,
    bulk_tissue_exposure: pd.DataFrame,
    cell_type_exposure: pd.DataFrame,
    genetics: pd.DataFrame,
    weak_signals: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Return report-ready summary tables for the pilot figure set."""
    evidence_graph_edges = build_evidence_graph_edges(
        label_changes=label_changes,
        target_edges=target_edges,
        cell_type_exposure=cell_type_exposure,
        genetics=genetics,
        weak_signals=weak_signals,
    )
    evidence_graph_nodes = build_evidence_graph_nodes(evidence_graph_edges)
    watchlist_evidence_support = build_watchlist_evidence_support(
        watchlist=watchlist,
        target_edges=target_edges,
        cell_type_exposure=cell_type_exposure,
        genetics=genetics,
        weak_signals=weak_signals,
    )
    tables = {
        TABLE_FILENAMES["evidence_layer_counts"]: build_evidence_layer_counts(
            label_changes=label_changes,
            target_edges=target_edges,
            bulk_tissue_exposure=bulk_tissue_exposure,
            cell_type_exposure=cell_type_exposure,
            genetics=genetics,
            weak_signals=weak_signals,
        ),
        TABLE_FILENAMES["evidence_graph_nodes"]: evidence_graph_nodes,
        TABLE_FILENAMES["evidence_graph_edges"]: evidence_graph_edges,
        TABLE_FILENAMES["evidence_graph_domain_coverage"]: build_evidence_graph_domain_coverage(
            evidence_graph_edges
        ),
        TABLE_FILENAMES["evidence_graph_type_counts"]: build_evidence_graph_type_counts(
            evidence_graph_nodes,
            evidence_graph_edges,
        ),
        TABLE_FILENAMES["label_history_autocorrelation_audit"]: (
            build_label_history_autocorrelation_audit(metrics)
        ),
        TABLE_FILENAMES["mechanism_evidence_gain_audit"]: (
            build_mechanism_evidence_gain_audit(metrics)
        ),
        TABLE_FILENAMES["baseline_comparison_audit"]: build_baseline_comparison_audit(metrics),
        TABLE_FILENAMES["temporal_leakage_audit"]: build_temporal_leakage_audit(features),
        TABLE_FILENAMES["confounder_coverage_audit"]: build_confounder_coverage_audit(features),
        TABLE_FILENAMES["confounder_stratified_performance"]: (
            build_confounder_stratified_performance(predictions, features)
        ),
        TABLE_FILENAMES["benchmark_split_balance"]: build_benchmark_split_balance(predictions),
        TABLE_FILENAMES["domain_review_budget"]: build_domain_review_budget(predictions),
        TABLE_FILENAMES["section_review_budget"]: build_section_review_budget(predictions),
        TABLE_FILENAMES["label_change_timeline"]: build_label_change_timeline(label_changes),
        TABLE_FILENAMES["cell_type_exposure_heatmap"]: build_cell_type_exposure_heatmap(
            cell_type_exposure
        ),
        TABLE_FILENAMES["model_comparison"]: build_model_comparison(metrics, predictions),
        TABLE_FILENAMES["model_variant_coverage_audit"]: build_model_variant_coverage_audit(
            metrics,
            features,
        ),
        TABLE_FILENAMES["calibration_curve"]: build_calibration_curve(predictions),
        TABLE_FILENAMES["decision_curve"]: build_decision_curve(predictions),
        TABLE_FILENAMES["lead_time_summary"]: build_lead_time_summary(predictions),
        TABLE_FILENAMES["case_study_counts"]: build_case_study_counts(case_studies),
        TABLE_FILENAMES["watchlist_by_domain"]: build_watchlist_by_domain(watchlist),
        TABLE_FILENAMES["watchlist_evidence_support"]: watchlist_evidence_support,
        TABLE_FILENAMES["watchlist_review_package"]: build_watchlist_review_package(
            watchlist_evidence_support
        ),
        TABLE_FILENAMES["signal_genetics_conversion"]: build_signal_genetics_conversion(
            signal_genetics_summary
        ),
    }
    tables[TABLE_FILENAMES["figure_readiness_matrix"]] = build_figure_readiness_matrix(tables)
    tables[TABLE_FILENAMES["report_table_manifest"]] = build_report_table_manifest(tables)
    return tables


def write_report_tables(
    label_changes_path: Path,
    metrics_path: Path,
    predictions_path: Path,
    features_path: Path,
    case_studies_path: Path,
    watchlist_path: Path,
    signal_genetics_summary_path: Path,
    target_edges_path: Path,
    bulk_tissue_exposure_path: Path,
    cell_type_exposure_path: Path,
    genetics_path: Path,
    weak_signals_path: Path,
    output_dir: Path,
) -> dict[str, Path]:
    """Write report-ready tables and return their output paths."""
    tables = build_report_tables(
        label_changes=pd.read_csv(label_changes_path),
        metrics=pd.read_csv(metrics_path),
        predictions=pd.read_csv(predictions_path),
        features=pd.read_csv(features_path),
        case_studies=pd.read_csv(case_studies_path),
        watchlist=pd.read_csv(watchlist_path),
        signal_genetics_summary=pd.read_csv(signal_genetics_summary_path),
        target_edges=pd.read_csv(target_edges_path),
        bulk_tissue_exposure=pd.read_csv(bulk_tissue_exposure_path),
        cell_type_exposure=pd.read_csv(cell_type_exposure_path),
        genetics=pd.read_csv(genetics_path),
        weak_signals=pd.read_csv(weak_signals_path),
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for filename, table in tables.items():
        output_path = output_dir / filename
        table.to_csv(output_path, index=False)
        written[filename] = output_path
    return written


def build_evidence_layer_counts(
    label_changes: pd.DataFrame,
    target_edges: pd.DataFrame,
    bulk_tissue_exposure: pd.DataFrame,
    cell_type_exposure: pd.DataFrame,
    genetics: pd.DataFrame,
    weak_signals: pd.DataFrame,
) -> pd.DataFrame:
    """Count rows and key entities for the pilot data-construction flow figure."""
    rows = [
        _summarize_evidence_layer("regulatory_label_changes", label_changes),
        _summarize_evidence_layer("drug_target_edges", target_edges),
        _summarize_evidence_layer("bulk_tissue_exposure", bulk_tissue_exposure),
        _summarize_evidence_layer("cell_type_exposure", cell_type_exposure),
        _summarize_evidence_layer("human_genetics", genetics),
        _summarize_evidence_layer("weak_pharmacovigilance", weak_signals),
    ]
    counts = pd.DataFrame(rows)
    counts["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return counts


def build_evidence_graph_edges(
    label_changes: pd.DataFrame,
    target_edges: pd.DataFrame,
    cell_type_exposure: pd.DataFrame,
    genetics: pd.DataFrame,
    weak_signals: pd.DataFrame,
) -> pd.DataFrame:
    """Build a reusable edge-list handoff for the mechanism evidence graph."""
    edges: list[dict[str, float | str]] = []
    edges.extend(_drug_target_graph_edges(target_edges))
    edges.extend(_cell_type_graph_edges(cell_type_exposure))
    edges.extend(_genetics_graph_edges(genetics))
    edges.extend(_weak_signal_graph_edges(weak_signals))
    edges.extend(_label_change_graph_edges(label_changes))
    columns = [
        "source_node_id",
        "source_node_type",
        "target_node_id",
        "target_node_type",
        "edge_type",
        "evidence_layer",
        "active_ingredient",
        "safety_domain",
        "label_section",
        "source_name",
        "source_snapshot_date",
        "evidence_weight",
        "report_table_caveat",
    ]
    if not edges:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(edges, columns=columns).drop_duplicates().reset_index(drop=True)


def build_evidence_graph_nodes(edges: pd.DataFrame) -> pd.DataFrame:
    """Build node metadata from an evidence-graph edge list."""
    columns = [
        "node_id",
        "node_type",
        "node_label",
        "evidence_layer_count",
        "report_table_caveat",
    ]
    if edges.empty:
        return pd.DataFrame(columns=columns)
    _require_columns(
        edges,
        [
            "source_node_id",
            "source_node_type",
            "target_node_id",
            "target_node_type",
            "evidence_layer",
        ],
        "evidence_graph_edges",
    )
    source_nodes = edges[
        ["source_node_id", "source_node_type", "evidence_layer"]
    ].rename(columns={"source_node_id": "node_id", "source_node_type": "node_type"})
    target_nodes = edges[
        ["target_node_id", "target_node_type", "evidence_layer"]
    ].rename(columns={"target_node_id": "node_id", "target_node_type": "node_type"})
    nodes = pd.concat([source_nodes, target_nodes], ignore_index=True)
    summary = (
        nodes.groupby(["node_id", "node_type"], sort=True)
        .agg(evidence_layer_count=("evidence_layer", "nunique"))
        .reset_index()
    )
    summary["node_label"] = summary["node_id"].map(_graph_node_label)
    summary["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return summary[columns]


def build_evidence_graph_type_counts(nodes: pd.DataFrame, edges: pd.DataFrame) -> pd.DataFrame:
    """Summarize evidence-graph node and edge type counts for QA."""
    columns = ["graph_element", "element_type", "element_count", "report_table_caveat"]
    rows: list[dict[str, int | str]] = []
    if not nodes.empty:
        _require_columns(nodes, ["node_type"], "evidence_graph_nodes")
        rows.extend(_type_count_rows(nodes["node_type"], "node_type"))
    if not edges.empty:
        _require_columns(edges, ["edge_type"], "evidence_graph_edges")
        rows.extend(_type_count_rows(edges["edge_type"], "edge_type"))
    if not rows:
        return pd.DataFrame(columns=columns)
    summary = pd.DataFrame(rows, columns=columns)
    return summary.sort_values(["graph_element", "element_type"]).reset_index(drop=True)


def build_evidence_graph_domain_coverage(edges: pd.DataFrame) -> pd.DataFrame:
    """Summarize evidence-graph coverage by safety domain for pilot QA."""
    columns = [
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
        "report_table_caveat",
    ]
    if edges.empty:
        return pd.DataFrame(columns=columns)
    _require_columns(
        edges,
        [
            "source_node_id",
            "source_node_type",
            "target_node_id",
            "target_node_type",
            "evidence_layer",
            "active_ingredient",
            "safety_domain",
        ],
        "evidence_graph_edges",
    )
    frame = edges.copy()
    frame["_safety_domain_norm"] = frame["safety_domain"].map(_normalize_text)
    frame = frame[frame["_safety_domain_norm"] != ""]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    rows = [
        _domain_coverage_row(group, safety_domain)
        for safety_domain, group in frame.groupby("_safety_domain_norm", sort=True)
    ]
    return pd.DataFrame(rows, columns=columns)


def build_report_table_manifest(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build a machine-readable manifest for generated report tables."""
    columns = [
        "table_name",
        "relative_path",
        "figure_hint",
        "table_role",
        "row_count",
        "column_count",
        "report_table_caveat",
    ]
    rows = []
    table_names = sorted(set(tables) | {TABLE_FILENAMES["report_table_manifest"]})
    for table_name in table_names:
        figure_hint, table_role = _report_table_metadata(table_name)
        table = tables.get(table_name)
        rows.append(
            {
                "table_name": table_name,
                "relative_path": f"report_tables/{table_name}",
                "figure_hint": figure_hint,
                "table_role": table_role,
                "row_count": len(table_names) if table is None else int(len(table)),
                "column_count": len(columns) if table is None else int(len(table.columns)),
                "report_table_caveat": REPORT_TABLE_CAVEAT,
            }
        )
    return pd.DataFrame(rows, columns=columns)


def build_figure_readiness_matrix(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Map planned figures to generated report tables for handoff QA."""
    columns = [
        "figure_id",
        "figure_title",
        "required_tables",
        "required_table_count",
        "available_table_count",
        "missing_table_count",
        "readiness_status",
        "report_table_caveat",
    ]
    available_tables = set(tables)
    rows = []
    for figure_id, figure_title, required_tables in FIGURE_TABLE_REQUIREMENTS:
        missing_tables = [
            table_name for table_name in required_tables if table_name not in available_tables
        ]
        missing_table_count = len(missing_tables)
        required_table_count = len(required_tables)
        rows.append(
            {
                "figure_id": figure_id,
                "figure_title": figure_title,
                "required_tables": ";".join(required_tables),
                "required_table_count": required_table_count,
                "available_table_count": required_table_count - missing_table_count,
                "missing_table_count": missing_table_count,
                "readiness_status": (
                    "ready"
                    if required_table_count > 0 and missing_table_count == 0
                    else "missing_required_tables"
                ),
                "report_table_caveat": REPORT_TABLE_CAVEAT,
            }
        )
    return pd.DataFrame(rows, columns=columns)


def build_label_history_autocorrelation_audit(metrics: pd.DataFrame) -> pd.DataFrame:
    """Compare full-evidence performance against label-history-only baseline by split."""
    _require_columns(
        metrics,
        ["model_variant", "split", "average_precision", "time_dependent_auroc"],
        "metrics",
    )
    frame = metrics.copy()
    for column in ["average_precision", "time_dependent_auroc"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    label_history = _metric_variant_for_audit(frame, "label_history", "label_history")
    full_evidence = _metric_variant_for_audit(frame, "full_evidence", "full_evidence")
    audit = label_history.merge(full_evidence, on="split", how="inner")
    if audit.empty:
        return pd.DataFrame(
            columns=[
                "split",
                "label_history_average_precision",
                "full_evidence_average_precision",
                "average_precision_delta",
                "label_history_time_dependent_auroc",
                "full_evidence_time_dependent_auroc",
                "time_dependent_auroc_delta",
                "audit_caveat",
            ]
        )

    audit["average_precision_delta"] = (
        audit["full_evidence_average_precision"]
        - audit["label_history_average_precision"]
    ).round(10)
    audit["time_dependent_auroc_delta"] = (
        audit["full_evidence_time_dependent_auroc"]
        - audit["label_history_time_dependent_auroc"]
    ).round(10)
    audit["_split_order"] = audit["split"].map({"train": 0, "validation": 1, "test": 2})
    audit["_split_order"] = audit["_split_order"].fillna(99)
    audit = audit.sort_values(["_split_order", "split"]).drop(columns="_split_order")
    audit["audit_caveat"] = (
        "label-history-only baseline comparison; high baseline performance can indicate "
        "endpoint autocorrelation but is not proof of leakage or absence of leakage"
    )
    return audit[
        [
            "split",
            "label_history_average_precision",
            "full_evidence_average_precision",
            "average_precision_delta",
            "label_history_time_dependent_auroc",
            "full_evidence_time_dependent_auroc",
            "time_dependent_auroc_delta",
            "audit_caveat",
        ]
    ]


def build_mechanism_evidence_gain_audit(metrics: pd.DataFrame) -> pd.DataFrame:
    """Compare mechanism-evidence gains against label-history and full-evidence models."""
    _require_columns(
        metrics,
        ["model_variant", "split", "average_precision", "time_dependent_auroc"],
        "metrics",
    )
    frame = metrics.copy()
    for column in ["average_precision", "time_dependent_auroc"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    label_history = _metric_variant_for_audit(frame, "label_history", "label_history")
    mechanism = _metric_variant_for_audit(frame, "mechanism_evidence", "mechanism_evidence")
    full_evidence = _metric_variant_for_audit(frame, "full_evidence", "full_evidence")
    audit = label_history.merge(mechanism, on="split", how="inner").merge(
        full_evidence,
        on="split",
        how="inner",
    )
    if audit.empty:
        return pd.DataFrame(
            columns=[
                "split",
                "label_history_average_precision",
                "mechanism_evidence_average_precision",
                "full_evidence_average_precision",
                "mechanism_vs_label_history_ap_delta",
                "full_vs_mechanism_ap_delta",
                "label_history_time_dependent_auroc",
                "mechanism_evidence_time_dependent_auroc",
                "full_evidence_time_dependent_auroc",
                "mechanism_vs_label_history_auroc_delta",
                "full_vs_mechanism_auroc_delta",
                "audit_caveat",
            ]
        )

    audit["mechanism_vs_label_history_ap_delta"] = (
        audit["mechanism_evidence_average_precision"]
        - audit["label_history_average_precision"]
    ).round(10)
    audit["full_vs_mechanism_ap_delta"] = (
        audit["full_evidence_average_precision"]
        - audit["mechanism_evidence_average_precision"]
    ).round(10)
    audit["mechanism_vs_label_history_auroc_delta"] = (
        audit["mechanism_evidence_time_dependent_auroc"]
        - audit["label_history_time_dependent_auroc"]
    ).round(10)
    audit["full_vs_mechanism_auroc_delta"] = (
        audit["full_evidence_time_dependent_auroc"]
        - audit["mechanism_evidence_time_dependent_auroc"]
    ).round(10)
    audit["_split_order"] = audit["split"].map({"train": 0, "validation": 1, "test": 2})
    audit["_split_order"] = audit["_split_order"].fillna(99)
    audit = audit.sort_values(["_split_order", "split"]).drop(columns="_split_order")
    audit["audit_caveat"] = (
        "mechanism-evidence gain audit; performance deltas are model-comparison evidence, "
        "not proof of mechanism causality, clinical utility, or absence of indication or exposure bias"
    )
    return audit[
        [
            "split",
            "label_history_average_precision",
            "mechanism_evidence_average_precision",
            "full_evidence_average_precision",
            "mechanism_vs_label_history_ap_delta",
            "full_vs_mechanism_ap_delta",
            "label_history_time_dependent_auroc",
            "mechanism_evidence_time_dependent_auroc",
            "full_evidence_time_dependent_auroc",
            "mechanism_vs_label_history_auroc_delta",
            "full_vs_mechanism_auroc_delta",
            "audit_caveat",
        ]
    ]


def build_baseline_comparison_audit(metrics: pd.DataFrame) -> pd.DataFrame:
    """Compare each benchmark model against therapeutic-class and label-history baselines."""
    _require_columns(
        metrics,
        [
            "model_variant",
            "split",
            "sample_count",
            "positive_count",
            "average_precision",
            "time_dependent_auroc",
        ],
        "metrics",
    )
    frame = metrics.copy()
    for column in [
        "sample_count",
        "positive_count",
        "average_precision",
        "time_dependent_auroc",
    ]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    variants = [
        "therapeutic_class",
        "confounder_adjusted",
        "label_history",
        "label_history_adjusted",
        "mechanism_evidence",
        "mechanism_evidence_adjusted",
        "mechanism_evidence_normalized_adjusted",
        "full_evidence",
        "full_evidence_adjusted",
        "full_evidence_normalized_adjusted",
    ]
    frame = frame[frame["model_variant"].isin(variants)].copy()
    if frame.empty:
        return pd.DataFrame(columns=_baseline_comparison_columns())

    rows = []
    for split, split_frame in frame.groupby("split", sort=False):
        by_variant = split_frame.drop_duplicates("model_variant").set_index("model_variant")
        therapeutic_ap = _metric_value(by_variant, "therapeutic_class", "average_precision")
        label_history_ap = _metric_value(by_variant, "label_history", "average_precision")
        label_history_adjusted_ap = _metric_value(
            by_variant,
            "label_history_adjusted",
            "average_precision",
        )
        therapeutic_auroc = _metric_value(
            by_variant,
            "therapeutic_class",
            "time_dependent_auroc",
        )
        label_history_auroc = _metric_value(
            by_variant,
            "label_history",
            "time_dependent_auroc",
        )
        label_history_adjusted_auroc = _metric_value(
            by_variant,
            "label_history_adjusted",
            "time_dependent_auroc",
        )
        for variant in variants:
            if variant not in by_variant.index:
                continue
            row = by_variant.loc[variant]
            average_precision = row["average_precision"]
            time_dependent_auroc = row["time_dependent_auroc"]
            rows.append(
                {
                    "split": split,
                    "model_variant": variant,
                    "sample_count": row["sample_count"],
                    "positive_count": row["positive_count"],
                    "average_precision": average_precision,
                    "time_dependent_auroc": time_dependent_auroc,
                    "ap_delta_vs_therapeutic_class": _metric_delta(
                        average_precision,
                        therapeutic_ap,
                    ),
                    "ap_delta_vs_label_history": _metric_delta(
                        average_precision,
                        label_history_ap,
                    ),
                    "ap_delta_vs_label_history_adjusted": _metric_delta(
                        average_precision,
                        label_history_adjusted_ap,
                    ),
                    "auroc_delta_vs_therapeutic_class": _metric_delta(
                        time_dependent_auroc,
                        therapeutic_auroc,
                    ),
                    "auroc_delta_vs_label_history": _metric_delta(
                        time_dependent_auroc,
                        label_history_auroc,
                    ),
                    "auroc_delta_vs_label_history_adjusted": _metric_delta(
                        time_dependent_auroc,
                        label_history_adjusted_auroc,
                    ),
                    "audit_caveat": (
                        "baseline comparison audit; deltas are model-comparison evidence, "
                        "not proof of model superiority, clinical utility, causality, or "
                        "adequate bias control"
                    ),
                }
            )

    audit = pd.DataFrame(rows, columns=_baseline_comparison_columns())
    if audit.empty:
        return audit
    audit["_split_order"] = audit["split"].map({"train": 0, "validation": 1, "test": 2})
    audit["_split_order"] = audit["_split_order"].fillna(99)
    audit["_variant_order"] = audit["model_variant"].map(
        {variant: index for index, variant in enumerate(variants)}
    )
    audit = audit.sort_values(["_split_order", "split", "_variant_order"])
    return audit.drop(columns=["_split_order", "_variant_order"]).reset_index(drop=True)


def _baseline_comparison_columns() -> list[str]:
    return [
        "split",
        "model_variant",
        "sample_count",
        "positive_count",
        "average_precision",
        "time_dependent_auroc",
        "ap_delta_vs_therapeutic_class",
        "ap_delta_vs_label_history",
        "ap_delta_vs_label_history_adjusted",
        "auroc_delta_vs_therapeutic_class",
        "auroc_delta_vs_label_history",
        "auroc_delta_vs_label_history_adjusted",
        "audit_caveat",
    ]


def _metric_value(by_variant: pd.DataFrame, variant: str, column: str) -> float:
    if variant not in by_variant.index:
        return float("nan")
    return float(by_variant.loc[variant, column])


def _metric_delta(value: float, baseline: float) -> float:
    if pd.isna(value) or pd.isna(baseline):
        return float("nan")
    return round(float(value) - float(baseline), 10)


def build_model_variant_coverage_audit(
    metrics: pd.DataFrame,
    features: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Audit whether the configured model ladder produced rows and nonzero evidence features."""
    _require_columns(metrics, ["model_variant", "split"], "metrics")
    frame = metrics.copy()
    frame["model_variant"] = frame["model_variant"].astype(str)
    frame["split"] = frame["split"].astype(str)

    rows = []
    for model_variant, expected_role in MODEL_VARIANT_EXPECTATIONS:
        model_rows = frame[frame["model_variant"] == model_variant]
        present = not model_rows.empty
        feature_audit = _model_variant_feature_audit(model_variant, features)
        rows.append(
            {
                "model_variant": model_variant,
                "expected_role": expected_role,
                "present": present,
                "metric_row_count": int(len(model_rows)),
                "split_count": int(model_rows["split"].nunique()) if present else 0,
                **feature_audit,
                "audit_status": _model_variant_audit_status(present, feature_audit),
                "audit_caveat": (
                    "model-variant coverage and feature-population audit only; not proof of "
                    "benchmark completeness, model superiority, clinical utility, causality, "
                    "or regulatory validity"
                ),
            }
        )
    return pd.DataFrame(
        rows,
        columns=[
            "model_variant",
            "expected_role",
            "present",
            "metric_row_count",
            "split_count",
            "expected_feature_group_count",
            "nonzero_feature_group_count",
            "expected_feature_column_count",
            "available_feature_column_count",
            "nonzero_feature_row_count",
            "audit_status",
            "audit_caveat",
        ],
    )


def _model_variant_feature_audit(
    model_variant: str,
    features: pd.DataFrame | None,
) -> dict[str, int]:
    feature_groups = MODEL_VARIANT_FEATURE_GROUPS.get(model_variant, ())
    expected_columns = [
        column
        for _, columns in feature_groups
        for column in columns
    ]
    if features is None or not expected_columns:
        return {
            "expected_feature_group_count": len(feature_groups),
            "nonzero_feature_group_count": 0,
            "expected_feature_column_count": len(expected_columns),
            "available_feature_column_count": 0,
            "nonzero_feature_row_count": 0,
        }

    available_columns = [column for column in expected_columns if column in features]
    nonzero_group_count = 0
    nonzero_row_mask = pd.Series(False, index=features.index)
    for _, group_columns in feature_groups:
        available_group_columns = [column for column in group_columns if column in features]
        if not available_group_columns:
            continue
        group_nonzero = _nonzero_feature_mask(features[available_group_columns])
        if bool(group_nonzero.any()):
            nonzero_group_count += 1
            nonzero_row_mask = nonzero_row_mask | group_nonzero

    return {
        "expected_feature_group_count": len(feature_groups),
        "nonzero_feature_group_count": nonzero_group_count,
        "expected_feature_column_count": len(expected_columns),
        "available_feature_column_count": len(available_columns),
        "nonzero_feature_row_count": int(nonzero_row_mask.sum()),
    }


def _nonzero_feature_mask(frame: pd.DataFrame) -> pd.Series:
    if frame.empty:
        return pd.Series(False, index=frame.index)
    masks = []
    for column in frame.columns:
        series = frame[column]
        numeric = pd.to_numeric(series, errors="coerce")
        if bool(numeric.notna().any()):
            masks.append(numeric.fillna(0).ne(0))
        else:
            text = series.fillna("").astype(str).str.strip()
            masks.append(text.ne("") & text.str.lower().ne("nan"))
    if not masks:
        return pd.Series(False, index=frame.index)
    nonzero = masks[0]
    for mask in masks[1:]:
        nonzero = nonzero | mask
    return nonzero


def _model_variant_audit_status(present: bool, feature_audit: dict[str, int]) -> str:
    if not present:
        return "missing_model_variant"
    if feature_audit["expected_feature_column_count"] == 0:
        return "present"
    if (
        feature_audit["available_feature_column_count"]
        < feature_audit["expected_feature_column_count"]
    ):
        return "present_missing_feature_columns"
    if feature_audit["nonzero_feature_row_count"] == 0:
        return "present_without_evidence"
    if (
        feature_audit["nonzero_feature_group_count"]
        < feature_audit["expected_feature_group_count"]
    ):
        return "present_with_partial_evidence"
    return "present_with_evidence"


def build_temporal_leakage_audit(features: pd.DataFrame) -> pd.DataFrame:
    """Summarize whether provenance years are not strictly earlier than index year."""
    _require_columns(
        features,
        ["index_year", "max_prior_label_change_year", "max_weak_signal_year"],
        "features",
    )
    return pd.DataFrame(
        [
            _temporal_audit_row(
                features,
                audit_check="label_history_pre_index",
                evidence_year_column="max_prior_label_change_year",
            ),
            _temporal_audit_row(
                features,
                audit_check="weak_signal_pre_index",
                evidence_year_column="max_weak_signal_year",
            ),
        ]
    )


def build_confounder_coverage_audit(features: pd.DataFrame) -> pd.DataFrame:
    """Audit whether planned label-derived proxy fields are present in the feature table."""
    columns = [
        "confounder",
        "expected_column",
        "available",
        "prediction_unit_count",
        "populated_count",
        "distinct_value_count",
        "readiness_status",
        "audit_caveat",
    ]
    rows = [
        _confounder_coverage_row(features, confounder, expected_column)
        for confounder, expected_column in CONFOUNDER_CONTROLS
    ]
    return pd.DataFrame(rows, columns=columns)


def build_confounder_stratified_performance(
    predictions: pd.DataFrame,
    features: pd.DataFrame,
) -> pd.DataFrame:
    """Summarize model behavior within available label-derived proxy strata."""
    _require_columns(
        predictions,
        [*UNIT_KEY_COLUMNS, "model_variant", "split", "label", "risk_score"],
        "predictions",
    )
    _require_columns(features, list(UNIT_KEY_COLUMNS), "features")

    base_predictions = predictions[
        [*UNIT_KEY_COLUMNS, "model_variant", "split", "label", "risk_score"]
    ].copy()
    base_predictions["label"] = pd.to_numeric(
        base_predictions["label"],
        errors="coerce",
    ).fillna(0)
    base_predictions["risk_score"] = pd.to_numeric(
        base_predictions["risk_score"],
        errors="coerce",
    )

    rows: list[dict[str, float | int | str]] = []
    for confounder, expected_column in CONFOUNDER_CONTROLS:
        if expected_column not in features:
            rows.append(_confounder_stratified_audit_row(confounder, expected_column))
            continue

        feature_values = features[[*UNIT_KEY_COLUMNS, expected_column]].copy()
        feature_values["_confounder_value"] = feature_values[expected_column].map(_clean_text)
        feature_values = feature_values[feature_values["_confounder_value"] != ""]
        feature_values = feature_values.drop_duplicates([*UNIT_KEY_COLUMNS, "_confounder_value"])
        if feature_values.empty:
            rows.append(
                _confounder_stratified_audit_row(
                    confounder,
                    expected_column,
                    audit_status="no_populated_matching_units",
                )
            )
            continue

        joined = base_predictions.merge(
            feature_values[[*UNIT_KEY_COLUMNS, "_confounder_value"]],
            on=list(UNIT_KEY_COLUMNS),
            how="inner",
        )
        if joined.empty:
            rows.append(
                _confounder_stratified_audit_row(
                    confounder,
                    expected_column,
                    audit_status="no_populated_matching_units",
                )
            )
            continue

        for (confounder_value, model_variant, split), group in joined.groupby(
            ["_confounder_value", "model_variant", "split"],
            sort=True,
        ):
            rows.append(
                _confounder_performance_row(
                    group,
                    confounder=confounder,
                    expected_column=expected_column,
                    confounder_value=str(confounder_value),
                    model_variant=str(model_variant),
                    split=str(split),
                )
            )

    columns = [
        "confounder",
        "expected_column",
        "confounder_value",
        "model_variant",
        "split",
        "prediction_unit_count",
        "positive_count",
        "positive_rate",
        "mean_risk_score",
        "average_precision",
        "audit_status",
        "audit_caveat",
    ]
    performance = pd.DataFrame(rows, columns=columns)
    performance["_confounder_order"] = performance["confounder"].map(
        {confounder: index for index, (confounder, _) in enumerate(CONFOUNDER_CONTROLS)}
    )
    performance["_split_order"] = performance["split"].map({"train": 0, "validation": 1, "test": 2})
    performance = performance.sort_values(
        [
            "_confounder_order",
            "confounder_value",
            "_split_order",
            "model_variant",
        ],
        na_position="last",
    )
    return performance.drop(columns=["_confounder_order", "_split_order"]).reset_index(drop=True)


def build_benchmark_split_balance(predictions: pd.DataFrame) -> pd.DataFrame:
    """Summarize endpoint balance by split after de-duplicating model-variant rows."""
    _require_columns(predictions, [*UNIT_KEY_COLUMNS, "split", "label"], "predictions")
    frame = predictions[[*UNIT_KEY_COLUMNS, "split", "label"]].copy()
    frame["label"] = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
    frame["index_year"] = pd.to_numeric(frame["index_year"], errors="coerce")
    frame = frame.drop_duplicates([*UNIT_KEY_COLUMNS, "split"])

    if frame.empty:
        return pd.DataFrame(
            columns=[
                "split",
                "prediction_unit_count",
                "positive_count",
                "positive_rate",
                "active_ingredient_count",
                "safety_domain_count",
                "label_section_count",
                "horizon_year_count",
                "min_index_year",
                "max_index_year",
                "report_table_caveat",
            ]
        )

    balance = (
        frame.groupby("split", sort=False)
        .agg(
            prediction_unit_count=("label", "size"),
            positive_count=("label", "sum"),
            active_ingredient_count=("active_ingredient", "nunique"),
            safety_domain_count=("safety_domain", "nunique"),
            label_section_count=("label_section", "nunique"),
            horizon_year_count=("horizon_years", "nunique"),
            min_index_year=("index_year", "min"),
            max_index_year=("index_year", "max"),
        )
        .reset_index()
    )
    balance["positive_rate"] = balance["positive_count"] / balance["prediction_unit_count"]
    balance["_split_order"] = balance["split"].map({"train": 0, "validation": 1, "test": 2})
    balance["_split_order"] = balance["_split_order"].fillna(99)
    balance = balance.sort_values(["_split_order", "split"]).drop(columns="_split_order")
    for column in ["min_index_year", "max_index_year"]:
        balance[column] = balance[column].astype(int)
    balance["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return balance[
        [
            "split",
            "prediction_unit_count",
            "positive_count",
            "positive_rate",
            "active_ingredient_count",
            "safety_domain_count",
            "label_section_count",
            "horizon_year_count",
            "min_index_year",
            "max_index_year",
            "report_table_caveat",
        ]
    ]


def build_domain_review_budget(predictions: pd.DataFrame, top_k: int = 10) -> pd.DataFrame:
    """Summarize per-domain recall and review burden at a fixed review budget."""
    _require_columns(
        predictions,
        ["model_variant", "split", "safety_domain", "label", "risk_score"],
        "predictions",
    )
    if top_k <= 0:
        raise ValueError("top_k must be positive")

    frame = predictions.copy()
    frame["label"] = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
    frame["risk_score"] = pd.to_numeric(frame["risk_score"], errors="coerce")

    rows = [
        _domain_review_budget_row(group, model_variant, split, safety_domain, top_k)
        for (model_variant, split, safety_domain), group in frame.groupby(
            ["model_variant", "split", "safety_domain"],
            sort=True,
        )
    ]
    if not rows:
        return pd.DataFrame(
            columns=[
                "model_variant",
                "split",
                "safety_domain",
                "review_budget_k",
                "domain_unit_count",
                "domain_positive_count",
                "reviewed_count",
                "true_positive_at_k",
                "precision_at_k",
                "recall_at_k",
                "number_needed_to_review",
                "report_table_caveat",
            ]
        )

    budget = pd.DataFrame(rows)
    budget["_split_order"] = budget["split"].map({"train": 0, "validation": 1, "test": 2})
    budget["_split_order"] = budget["_split_order"].fillna(99)
    budget = budget.sort_values(["model_variant", "_split_order", "split", "safety_domain"])
    budget = budget.drop(columns="_split_order")
    budget["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return budget[
        [
            "model_variant",
            "split",
            "safety_domain",
            "review_budget_k",
            "domain_unit_count",
            "domain_positive_count",
            "reviewed_count",
            "true_positive_at_k",
            "precision_at_k",
            "recall_at_k",
            "number_needed_to_review",
            "report_table_caveat",
        ]
    ]


def build_section_review_budget(predictions: pd.DataFrame, top_k: int = 10) -> pd.DataFrame:
    """Summarize section-specific precision and recall at a fixed review budget."""
    _require_columns(
        predictions,
        ["model_variant", "split", "label_section", "label", "risk_score"],
        "predictions",
    )
    if top_k <= 0:
        raise ValueError("top_k must be positive")

    frame = predictions.copy()
    frame["label"] = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
    frame["risk_score"] = pd.to_numeric(frame["risk_score"], errors="coerce")

    rows = [
        _section_review_budget_row(group, model_variant, split, label_section, top_k)
        for (model_variant, split, label_section), group in frame.groupby(
            ["model_variant", "split", "label_section"],
            sort=True,
        )
    ]
    if not rows:
        return pd.DataFrame(
            columns=[
                "model_variant",
                "split",
                "label_section",
                "review_budget_k",
                "section_unit_count",
                "section_positive_count",
                "reviewed_count",
                "true_positive_at_k",
                "precision_at_k",
                "recall_at_k",
                "number_needed_to_review",
                "report_table_caveat",
            ]
        )

    budget = pd.DataFrame(rows)
    budget["_split_order"] = budget["split"].map({"train": 0, "validation": 1, "test": 2})
    budget["_split_order"] = budget["_split_order"].fillna(99)
    budget = budget.sort_values(["model_variant", "_split_order", "split", "label_section"])
    budget = budget.drop(columns="_split_order")
    budget["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return budget[
        [
            "model_variant",
            "split",
            "label_section",
            "review_budget_k",
            "section_unit_count",
            "section_positive_count",
            "reviewed_count",
            "true_positive_at_k",
            "precision_at_k",
            "recall_at_k",
            "number_needed_to_review",
            "report_table_caveat",
        ]
    ]


def build_label_change_timeline(label_changes: pd.DataFrame) -> pd.DataFrame:
    """Aggregate label changes by calendar year, safety domain, and label section."""
    _require_columns(
        label_changes,
        ["active_ingredient", "safety_domain", "label_section", "change_date"],
        "label_changes",
    )
    frame = label_changes.copy()
    frame["change_date"] = pd.to_datetime(frame["change_date"], errors="coerce")
    frame = frame[frame["change_date"].notna()].copy()
    frame["change_year"] = frame["change_date"].dt.year.astype(int)
    if frame.empty:
        return pd.DataFrame(
            columns=[
                "change_year",
                "safety_domain",
                "label_section",
                "label_change_count",
                "active_ingredient_count",
                "report_table_caveat",
            ]
        )
    timeline = (
        frame.groupby(["change_year", "safety_domain", "label_section"], sort=True)
        .agg(
            label_change_count=("active_ingredient", "size"),
            active_ingredient_count=("active_ingredient", "nunique"),
        )
        .reset_index()
    )
    timeline["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return timeline


def build_cell_type_exposure_heatmap(cell_type_exposure: pd.DataFrame) -> pd.DataFrame:
    """Prepare a long-form drug-domain-cell exposure table for heatmap figures."""
    _require_columns(
        cell_type_exposure,
        [
            "active_ingredient",
            "target_gene",
            "safety_domain",
            "cell_type",
            "target_weight",
            "expression_value",
            "specificity_value",
            "atlas_name",
        ],
        "cell_type_exposure",
    )
    frame = cell_type_exposure.copy()
    for column in ["target_weight", "expression_value", "specificity_value"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce").fillna(0.0)
    frame["exposure_score"] = (
        frame["target_weight"] * frame["expression_value"] * frame["specificity_value"]
    )
    heatmap = (
        frame.groupby(["active_ingredient", "safety_domain", "cell_type"], sort=True)
        .agg(
            target_gene_count=("target_gene", "nunique"),
            exposure_score=("exposure_score", "sum"),
            atlas_name=("atlas_name", _join_unique),
        )
        .reset_index()
    )
    heatmap["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return heatmap


def build_model_comparison(metrics: pd.DataFrame, predictions: pd.DataFrame) -> pd.DataFrame:
    """Prepare model metrics with risk-score distribution context."""
    _require_columns(metrics, ["model_variant", "split"], "metrics")
    _require_columns(predictions, ["model_variant", "split", "risk_score"], "predictions")

    model_metrics = metrics.copy()
    for column in METRIC_COLUMNS:
        if column not in model_metrics:
            model_metrics[column] = pd.NA
    score_summary = (
        predictions.assign(risk_score=pd.to_numeric(predictions["risk_score"], errors="coerce"))
        .groupby(["model_variant", "split"], sort=False)
        .agg(
            prediction_row_count=("risk_score", "size"),
            median_risk_score=("risk_score", "median"),
            max_risk_score=("risk_score", "max"),
        )
        .reset_index()
    )
    comparison = model_metrics[METRIC_COLUMNS].merge(
        score_summary,
        on=["model_variant", "split"],
        how="left",
    )
    comparison["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return comparison


def build_calibration_curve(predictions: pd.DataFrame, bin_count: int = 5) -> pd.DataFrame:
    """Bin predicted risks and observed outcomes for calibration-curve figures."""
    _require_columns(predictions, ["model_variant", "split", "label", "risk_score"], "predictions")
    if bin_count <= 0:
        raise ValueError("bin_count must be positive")

    columns = [
        "model_variant",
        "split",
        "risk_bin",
        "risk_bin_lower",
        "risk_bin_upper",
        "sample_count",
        "positive_count",
        "mean_predicted_risk",
        "observed_event_rate",
        "report_table_caveat",
    ]
    frame = predictions[["model_variant", "split", "label", "risk_score"]].copy()
    frame["label"] = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
    frame["risk_score"] = pd.to_numeric(frame["risk_score"], errors="coerce")
    frame = frame[frame["risk_score"].notna()].copy()
    if frame.empty:
        return pd.DataFrame(columns=columns)

    frame["risk_score"] = frame["risk_score"].clip(lower=0.0, upper=1.0)
    frame["risk_bin_index"] = (frame["risk_score"] * bin_count).astype(int).clip(
        lower=0,
        upper=bin_count - 1,
    )
    frame["risk_bin_lower"] = frame["risk_bin_index"] / bin_count
    frame["risk_bin_upper"] = (frame["risk_bin_index"] + 1) / bin_count
    frame["risk_bin"] = frame.apply(
        lambda row: f"[{row['risk_bin_lower']:.1f},{row['risk_bin_upper']:.1f}]",
        axis=1,
    )

    calibration = (
        frame.groupby(
            [
                "model_variant",
                "split",
                "risk_bin_index",
                "risk_bin",
                "risk_bin_lower",
                "risk_bin_upper",
            ],
            sort=True,
        )
        .agg(
            sample_count=("label", "size"),
            positive_count=("label", "sum"),
            mean_predicted_risk=("risk_score", "mean"),
        )
        .reset_index()
    )
    calibration["observed_event_rate"] = (
        calibration["positive_count"] / calibration["sample_count"]
    )
    calibration["mean_predicted_risk"] = calibration["mean_predicted_risk"].round(10)
    calibration["observed_event_rate"] = calibration["observed_event_rate"].round(10)
    calibration["_split_order"] = calibration["split"].map(
        {"train": 0, "validation": 1, "test": 2}
    )
    calibration["_split_order"] = calibration["_split_order"].fillna(99)
    calibration = calibration.sort_values(
        ["model_variant", "_split_order", "split", "risk_bin_index"]
    ).drop(columns=["_split_order", "risk_bin_index"])
    calibration["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return calibration[columns]


def build_decision_curve(
    predictions: pd.DataFrame,
    thresholds: tuple[float, ...] = DECISION_CURVE_THRESHOLDS,
) -> pd.DataFrame:
    """Compute threshold-specific decision-curve net benefit from prediction rows."""
    _require_columns(predictions, ["model_variant", "split", "label", "risk_score"], "predictions")
    if not thresholds:
        raise ValueError("thresholds must not be empty")
    invalid_thresholds = [threshold for threshold in thresholds if threshold <= 0 or threshold >= 1]
    if invalid_thresholds:
        raise ValueError("decision-curve thresholds must be between 0 and 1")

    columns = [
        "model_variant",
        "split",
        "decision_threshold",
        "sample_count",
        "positive_count",
        "selected_count",
        "true_positive_count",
        "false_positive_count",
        "net_benefit",
        "treat_all_net_benefit",
        "treat_none_net_benefit",
        "report_table_caveat",
    ]
    frame = predictions[["model_variant", "split", "label", "risk_score"]].copy()
    frame["label"] = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
    frame["risk_score"] = pd.to_numeric(frame["risk_score"], errors="coerce")
    frame = frame[frame["risk_score"].notna()].copy()
    if frame.empty:
        return pd.DataFrame(columns=columns)

    frame["risk_score"] = frame["risk_score"].clip(lower=0.0, upper=1.0)
    rows = [
        _decision_curve_row(group, model_variant, split, threshold)
        for (model_variant, split), group in frame.groupby(["model_variant", "split"], sort=True)
        for threshold in thresholds
    ]
    decision_curve = pd.DataFrame(rows)
    decision_curve["_split_order"] = decision_curve["split"].map(
        {"train": 0, "validation": 1, "test": 2}
    )
    decision_curve["_split_order"] = decision_curve["_split_order"].fillna(99)
    decision_curve = decision_curve.sort_values(
        ["model_variant", "_split_order", "split", "decision_threshold"]
    ).drop(columns="_split_order")
    decision_curve["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return decision_curve[columns]


def build_lead_time_summary(predictions: pd.DataFrame, top_k: int = 10) -> pd.DataFrame:
    """Summarize observed lead times for future label changes and top-K captured positives."""
    _require_columns(
        predictions,
        ["model_variant", "split", "index_year", "label", "risk_score", "observed_change_date"],
        "predictions",
    )
    if top_k <= 0:
        raise ValueError("top_k must be positive")

    columns = [
        "model_variant",
        "split",
        "sample_count",
        "positive_count",
        "observed_positive_count",
        "median_lead_time_years",
        "min_lead_time_years",
        "max_lead_time_years",
        "review_budget_k",
        "reviewed_count",
        "captured_observed_positive_at_k",
        "median_captured_lead_time_years",
        "report_table_caveat",
    ]
    frame = predictions[
        ["model_variant", "split", "index_year", "label", "risk_score", "observed_change_date"]
    ].copy()
    frame["index_year"] = pd.to_numeric(frame["index_year"], errors="coerce")
    frame["label"] = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
    frame["risk_score"] = pd.to_numeric(frame["risk_score"], errors="coerce")
    frame["observed_change_date"] = pd.to_datetime(
        frame["observed_change_date"],
        errors="coerce",
    )
    frame = frame[frame["risk_score"].notna()].copy()
    if frame.empty:
        return pd.DataFrame(columns=columns)

    frame["lead_time_years"] = frame["observed_change_date"].dt.year - frame["index_year"]
    rows = [
        _lead_time_summary_row(group, model_variant, split, top_k)
        for (model_variant, split), group in frame.groupby(["model_variant", "split"], sort=True)
    ]
    summary = pd.DataFrame(rows)
    summary["_split_order"] = summary["split"].map({"train": 0, "validation": 1, "test": 2})
    summary["_split_order"] = summary["_split_order"].fillna(99)
    summary = summary.sort_values(["model_variant", "_split_order", "split"]).drop(
        columns="_split_order"
    )
    summary["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return summary[columns]


def build_case_study_counts(case_studies: pd.DataFrame) -> pd.DataFrame:
    """Count selected case-study candidates by type and safety domain."""
    _require_columns(case_studies, ["case_type", "safety_domain", "label_section"], "case_studies")
    counts = (
        case_studies.groupby(["case_type", "safety_domain", "label_section"], sort=True)
        .size()
        .reset_index(name="case_study_count")
    )
    counts["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return counts


def build_watchlist_by_domain(watchlist: pd.DataFrame) -> pd.DataFrame:
    """Summarize prospective research watchlist entries by domain and label section."""
    _require_columns(watchlist, ["safety_domain", "label_section", "risk_score"], "watchlist")
    frame = watchlist.copy()
    frame["risk_score"] = pd.to_numeric(frame["risk_score"], errors="coerce")
    summary = (
        frame.groupby(["safety_domain", "label_section"], sort=True)
        .agg(
            watchlist_entry_count=("risk_score", "size"),
            median_risk_score=("risk_score", "median"),
            max_risk_score=("risk_score", "max"),
        )
        .reset_index()
    )
    summary["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return summary


def build_watchlist_evidence_support(
    watchlist: pd.DataFrame,
    target_edges: pd.DataFrame,
    cell_type_exposure: pd.DataFrame,
    genetics: pd.DataFrame,
    weak_signals: pd.DataFrame,
) -> pd.DataFrame:
    """Summarize mechanism-evidence support for each prospective watchlist entry."""
    _require_columns(
        watchlist,
        ["active_ingredient", "safety_domain", "label_section", "risk_score"],
        "watchlist",
    )
    _require_columns(target_edges, ["active_ingredient", "target_gene"], "target_edges")
    _require_columns(
        cell_type_exposure,
        ["active_ingredient", "target_gene", "safety_domain", "cell_type"],
        "cell_type_exposure",
    )
    _require_columns(genetics, ["target_gene", "safety_domain"], "genetics")
    _require_columns(weak_signals, ["active_ingredient", "event_term", "safety_domain"], "weak_signals")

    prepared_watchlist = watchlist.copy()
    prepared_watchlist["_active_ingredient_norm"] = prepared_watchlist["active_ingredient"].map(
        _normalize_active_ingredient
    )
    prepared_watchlist["_safety_domain_norm"] = prepared_watchlist["safety_domain"].map(
        _normalize_text
    )
    prepared_watchlist["risk_score"] = pd.to_numeric(
        prepared_watchlist["risk_score"],
        errors="coerce",
    )
    if "index_year" in prepared_watchlist:
        prepared_watchlist["index_year"] = pd.to_numeric(
            prepared_watchlist["index_year"],
            errors="coerce",
        )

    prepared_targets = _prepare_watchlist_target_edges(target_edges)
    prepared_cell_types = _prepare_watchlist_cell_type_exposure(cell_type_exposure)
    prepared_genetics = _prepare_watchlist_genetics(genetics)
    prepared_weak_signals = _prepare_watchlist_weak_signals(weak_signals)

    rows = [
        _watchlist_evidence_support_row(
            row,
            prepared_targets,
            prepared_cell_types,
            prepared_genetics,
            prepared_weak_signals,
        )
        for _, row in prepared_watchlist.iterrows()
    ]
    columns = [
        "active_ingredient",
        "safety_domain",
        "label_section",
        "risk_score",
        "target_gene_count",
        "supporting_targets",
        "cell_type_count",
        "implicated_cell_types",
        "genetics_supported_target_count",
        "genetics_supported_targets",
        "weak_signal_event_count",
        "weak_signal_events",
        "source_timestamp_count",
        "source_timestamps",
        "evidence_layer_count",
        "evidence_support_status",
        "report_table_caveat",
    ]
    return pd.DataFrame(rows, columns=columns)


def build_watchlist_review_package(watchlist_evidence_support: pd.DataFrame) -> pd.DataFrame:
    """Convert watchlist support rows into a reviewer-facing research triage package."""
    _require_columns(
        watchlist_evidence_support,
        [
            "active_ingredient",
            "safety_domain",
            "label_section",
            "risk_score",
            "supporting_targets",
            "implicated_cell_types",
            "genetics_supported_targets",
            "weak_signal_events",
            "source_timestamp_count",
            "source_timestamps",
            "evidence_layer_count",
            "evidence_support_status",
        ],
        "watchlist_evidence_support",
    )
    package = watchlist_evidence_support.copy()
    package["risk_score"] = pd.to_numeric(package["risk_score"], errors="coerce")
    package["evidence_layer_count"] = pd.to_numeric(
        package["evidence_layer_count"],
        errors="coerce",
    ).fillna(0)
    package = package.sort_values(
        ["risk_score", "evidence_layer_count", "active_ingredient"],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    rows = [
        _watchlist_review_package_row(rank, row)
        for rank, (_, row) in enumerate(package.iterrows(), start=1)
    ]
    columns = [
        "review_rank",
        "active_ingredient",
        "safety_domain",
        "label_section",
        "risk_score",
        "review_priority",
        "evidence_layer_count",
        "evidence_support_status",
        "source_timestamp_count",
        "source_timestamps",
        "mechanism_summary",
        "recommended_review_action",
        "research_question",
        "review_caveat",
    ]
    return pd.DataFrame(rows, columns=columns)


def build_signal_genetics_conversion(signal_genetics_summary: pd.DataFrame) -> pd.DataFrame:
    """Prepare signal-genetics conversion summary for report consumption."""
    _require_columns(
        signal_genetics_summary,
        [
            "evidence_group",
            "prediction_unit_count",
            "future_label_change_count",
            "future_label_change_rate",
        ],
        "signal_genetics_summary",
    )
    conversion = signal_genetics_summary.copy()
    conversion["report_table_caveat"] = REPORT_TABLE_CAVEAT
    return conversion


def _require_columns(frame: pd.DataFrame, columns: list[str], table_name: str) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"{table_name} table missing required columns: {', '.join(missing)}")


def _summarize_evidence_layer(layer_name: str, frame: pd.DataFrame) -> dict[str, int | str]:
    return {
        "evidence_layer": layer_name,
        "row_count": int(len(frame)),
        "active_ingredient_count": _nunique_if_present(frame, "active_ingredient"),
        "target_gene_count": _nunique_if_present(frame, "target_gene"),
        "safety_domain_count": _nunique_if_present(frame, "safety_domain"),
    }


def _metric_variant_for_audit(
    metrics: pd.DataFrame,
    variant_name: str,
    output_prefix: str,
) -> pd.DataFrame:
    frame = metrics[metrics["model_variant"].astype(str) == variant_name].copy()
    return frame[
        [
            "split",
            "average_precision",
            "time_dependent_auroc",
        ]
    ].rename(
        columns={
            "average_precision": f"{output_prefix}_average_precision",
            "time_dependent_auroc": f"{output_prefix}_time_dependent_auroc",
        }
    )


def _temporal_audit_row(
    features: pd.DataFrame,
    audit_check: str,
    evidence_year_column: str,
) -> dict[str, int | str]:
    frame = pd.DataFrame(
        {
            "index_year": pd.to_numeric(features["index_year"], errors="coerce"),
            "evidence_year": pd.to_numeric(features[evidence_year_column], errors="coerce"),
        }
    )
    evidence_rows = frame[frame["evidence_year"].notna() & frame["index_year"].notna()].copy()
    if evidence_rows.empty:
        violating = evidence_rows
        max_year_over_index = 0
    else:
        evidence_rows["year_over_index"] = evidence_rows["evidence_year"] - evidence_rows["index_year"]
        violating = evidence_rows[evidence_rows["year_over_index"] >= 0]
        max_year_over_index = (
            int(violating["year_over_index"].max()) if not violating.empty else 0
        )
    return {
        "audit_check": audit_check,
        "evidence_year_column": evidence_year_column,
        "audited_unit_count": int(len(frame)),
        "evidence_unit_count": int(len(evidence_rows)),
        "violating_unit_count": int(len(violating)),
        "max_year_over_index": max_year_over_index,
        "audit_caveat": "temporal leakage audit only; not proof of absence of all leakage",
    }


def _confounder_coverage_row(
    features: pd.DataFrame,
    confounder: str,
    expected_column: str,
) -> dict[str, int | bool | str]:
    prediction_unit_count = int(len(features))
    if expected_column not in features:
        return {
            "confounder": confounder,
            "expected_column": expected_column,
            "available": False,
            "prediction_unit_count": prediction_unit_count,
            "populated_count": 0,
            "distinct_value_count": 0,
            "readiness_status": "missing",
            "audit_caveat": (
                "label-derived proxy coverage audit only; not proof of adequate bias control "
                "or absence of indication or exposure bias"
            ),
        }

    if expected_column in {"drug_age_years", "label_length_chars"}:
        normalized = pd.to_numeric(features[expected_column], errors="coerce").fillna(0)
        populated = normalized[normalized > 0]
    else:
        normalized = features[expected_column].map(
            lambda value: str(value).strip() if pd.notna(value) else ""
        )
        populated = normalized[normalized != ""]
    populated_count = int(len(populated))
    if populated_count == 0:
        readiness_status = "empty"
    elif populated_count == prediction_unit_count:
        readiness_status = "available"
    else:
        readiness_status = "available_partial"
    return {
        "confounder": confounder,
        "expected_column": expected_column,
        "available": True,
        "prediction_unit_count": prediction_unit_count,
        "populated_count": populated_count,
        "distinct_value_count": int(populated.nunique()),
        "readiness_status": readiness_status,
        "audit_caveat": (
            "label-derived proxy coverage audit only; not proof of adequate bias control "
            "or absence of indication or exposure bias"
        ),
    }


def _confounder_stratified_audit_row(
    confounder: str,
    expected_column: str,
    audit_status: str = "confounder_not_available",
) -> dict[str, float | int | str]:
    return {
        "confounder": confounder,
        "expected_column": expected_column,
        "confounder_value": "not_available",
        "model_variant": "not_available",
        "split": "not_available",
        "prediction_unit_count": 0,
        "positive_count": 0,
        "positive_rate": 0.0,
        "mean_risk_score": float("nan"),
        "average_precision": float("nan"),
        "audit_status": audit_status,
        "audit_caveat": (
            "label-derived proxy stratified audit only; not proof of adequate bias control "
            "or absence of indication or exposure bias"
        ),
    }


def _confounder_performance_row(
    group: pd.DataFrame,
    confounder: str,
    expected_column: str,
    confounder_value: str,
    model_variant: str,
    split: str,
) -> dict[str, float | int | str]:
    labels = pd.to_numeric(group["label"], errors="coerce").fillna(0)
    scores = pd.to_numeric(group["risk_score"], errors="coerce")
    positive_count = int(labels.sum())
    unit_count = int(len(group))
    return {
        "confounder": confounder,
        "expected_column": expected_column,
        "confounder_value": confounder_value,
        "model_variant": model_variant,
        "split": split,
        "prediction_unit_count": unit_count,
        "positive_count": positive_count,
        "positive_rate": float(positive_count / unit_count) if unit_count else 0.0,
        "mean_risk_score": float(scores.mean()) if unit_count else float("nan"),
        "average_precision": _average_precision(labels, scores),
        "audit_status": "within_confounder_summary",
        "audit_caveat": (
            "label-derived proxy stratified audit only; not proof of adequate bias control "
            "or absence of indication or exposure bias"
        ),
    }


def _average_precision(labels: pd.Series, scores: pd.Series) -> float:
    frame = pd.DataFrame({"label": labels, "score": scores}).dropna(subset=["score"])
    if frame.empty:
        return float("nan")
    frame["label"] = pd.to_numeric(frame["label"], errors="coerce").fillna(0).astype(int)
    positive_count = int(frame["label"].sum())
    if positive_count == 0:
        return 0.0
    frame = frame.sort_values("score", ascending=False).reset_index(drop=True)
    true_positive_running = frame["label"].cumsum()
    ranks = pd.Series(range(1, len(frame) + 1), index=frame.index)
    precision_at_positive = true_positive_running[frame["label"] == 1] / ranks[frame["label"] == 1]
    return float(precision_at_positive.sum() / positive_count)


def _domain_review_budget_row(
    group: pd.DataFrame,
    model_variant: str,
    split: str,
    safety_domain: str,
    top_k: int,
) -> dict[str, float | int | str]:
    ranked = group.sort_values("risk_score", ascending=False)
    reviewed = ranked.head(min(top_k, len(ranked)))
    domain_positive_count = int((ranked["label"] == 1).sum())
    true_positive_at_k = int((reviewed["label"] == 1).sum())
    reviewed_count = int(len(reviewed))
    return {
        "model_variant": str(model_variant),
        "split": str(split),
        "safety_domain": str(safety_domain),
        "review_budget_k": int(top_k),
        "domain_unit_count": int(len(ranked)),
        "domain_positive_count": domain_positive_count,
        "reviewed_count": reviewed_count,
        "true_positive_at_k": true_positive_at_k,
        "precision_at_k": (
            float(true_positive_at_k / reviewed_count) if reviewed_count else float("nan")
        ),
        "recall_at_k": (
            float(true_positive_at_k / domain_positive_count)
            if domain_positive_count
            else float("nan")
        ),
        "number_needed_to_review": (
            float(reviewed_count / true_positive_at_k) if true_positive_at_k else float("inf")
        ),
    }


def _section_review_budget_row(
    group: pd.DataFrame,
    model_variant: str,
    split: str,
    label_section: str,
    top_k: int,
) -> dict[str, float | int | str]:
    ranked = group.sort_values("risk_score", ascending=False)
    reviewed = ranked.head(min(top_k, len(ranked)))
    section_positive_count = int((ranked["label"] == 1).sum())
    true_positive_at_k = int((reviewed["label"] == 1).sum())
    reviewed_count = int(len(reviewed))
    return {
        "model_variant": str(model_variant),
        "split": str(split),
        "label_section": str(label_section),
        "review_budget_k": int(top_k),
        "section_unit_count": int(len(ranked)),
        "section_positive_count": section_positive_count,
        "reviewed_count": reviewed_count,
        "true_positive_at_k": true_positive_at_k,
        "precision_at_k": (
            float(true_positive_at_k / reviewed_count) if reviewed_count else float("nan")
        ),
        "recall_at_k": (
            float(true_positive_at_k / section_positive_count)
            if section_positive_count
            else float("nan")
        ),
        "number_needed_to_review": (
            float(reviewed_count / true_positive_at_k) if true_positive_at_k else float("inf")
        ),
    }


def _decision_curve_row(
    group: pd.DataFrame,
    model_variant: str,
    split: str,
    threshold: float,
) -> dict[str, float | int | str]:
    selected = group[group["risk_score"] >= threshold]
    sample_count = int(len(group))
    positive_count = int((group["label"] == 1).sum())
    negative_count = sample_count - positive_count
    true_positive_count = int((selected["label"] == 1).sum())
    false_positive_count = int((selected["label"] == 0).sum())
    threshold_weight = threshold / (1.0 - threshold)
    net_benefit = (
        (true_positive_count / sample_count)
        - (false_positive_count / sample_count) * threshold_weight
    )
    treat_all_net_benefit = (
        (positive_count / sample_count) - (negative_count / sample_count) * threshold_weight
    )
    return {
        "model_variant": str(model_variant),
        "split": str(split),
        "decision_threshold": round(float(threshold), 10),
        "sample_count": sample_count,
        "positive_count": positive_count,
        "selected_count": int(len(selected)),
        "true_positive_count": true_positive_count,
        "false_positive_count": false_positive_count,
        "net_benefit": round(float(net_benefit), 10),
        "treat_all_net_benefit": round(float(treat_all_net_benefit), 10),
        "treat_none_net_benefit": 0.0,
    }


def _lead_time_summary_row(
    group: pd.DataFrame,
    model_variant: str,
    split: str,
    top_k: int,
) -> dict[str, float | int | str]:
    observed_positive = group[
        (group["label"] == 1)
        & group["observed_change_date"].notna()
        & group["lead_time_years"].notna()
    ].copy()
    ranked = group.sort_values("risk_score", ascending=False)
    reviewed = ranked.head(min(top_k, len(ranked)))
    captured = reviewed[
        (reviewed["label"] == 1)
        & reviewed["observed_change_date"].notna()
        & reviewed["lead_time_years"].notna()
    ].copy()
    lead_times = observed_positive["lead_time_years"]
    captured_lead_times = captured["lead_time_years"]
    return {
        "model_variant": str(model_variant),
        "split": str(split),
        "sample_count": int(len(group)),
        "positive_count": int((group["label"] == 1).sum()),
        "observed_positive_count": int(len(observed_positive)),
        "median_lead_time_years": _optional_numeric_median(lead_times),
        "min_lead_time_years": _optional_numeric_min(lead_times),
        "max_lead_time_years": _optional_numeric_max(lead_times),
        "review_budget_k": int(top_k),
        "reviewed_count": int(len(reviewed)),
        "captured_observed_positive_at_k": int(len(captured)),
        "median_captured_lead_time_years": _optional_numeric_median(captured_lead_times),
    }


def _optional_numeric_median(series: pd.Series) -> float:
    return float(series.median()) if not series.empty else float("nan")


def _optional_numeric_min(series: pd.Series) -> float:
    return float(series.min()) if not series.empty else float("nan")


def _optional_numeric_max(series: pd.Series) -> float:
    return float(series.max()) if not series.empty else float("nan")


def _prepare_watchlist_target_edges(target_edges: pd.DataFrame) -> pd.DataFrame:
    prepared = target_edges[["active_ingredient", "target_gene"]].copy()
    prepared["_active_ingredient_norm"] = prepared["active_ingredient"].map(
        _normalize_active_ingredient
    )
    prepared["target_gene"] = prepared["target_gene"].map(_normalize_gene)
    return prepared[prepared["target_gene"] != ""]


def _prepare_watchlist_cell_type_exposure(cell_type_exposure: pd.DataFrame) -> pd.DataFrame:
    prepared = cell_type_exposure[
        ["active_ingredient", "target_gene", "safety_domain", "cell_type"]
    ].copy()
    prepared["_active_ingredient_norm"] = prepared["active_ingredient"].map(
        _normalize_active_ingredient
    )
    prepared["target_gene"] = prepared["target_gene"].map(_normalize_gene)
    prepared["_safety_domain_norm"] = prepared["safety_domain"].map(_normalize_text)
    prepared["cell_type"] = prepared["cell_type"].map(lambda value: str(value).strip())
    return prepared[prepared["cell_type"] != ""]


def _prepare_watchlist_genetics(genetics: pd.DataFrame) -> pd.DataFrame:
    prepared = genetics[["target_gene", "safety_domain"]].copy()
    for column in ("source_name", "source_snapshot_date"):
        prepared[column] = genetics[column] if column in genetics else ""
    prepared["target_gene"] = prepared["target_gene"].map(_normalize_gene)
    prepared["_safety_domain_norm"] = prepared["safety_domain"].map(_normalize_text)
    return prepared[prepared["target_gene"] != ""]


def _prepare_watchlist_weak_signals(weak_signals: pd.DataFrame) -> pd.DataFrame:
    prepared = weak_signals[["active_ingredient", "event_term", "safety_domain"]].copy()
    for column in ("evidence_source", "source_snapshot_date"):
        prepared[column] = weak_signals[column] if column in weak_signals else ""
    prepared["_active_ingredient_norm"] = prepared["active_ingredient"].map(
        _normalize_active_ingredient
    )
    prepared["_safety_domain_norm"] = prepared["safety_domain"].map(_normalize_text)
    prepared["event_term"] = prepared["event_term"].map(lambda value: str(value).strip())
    if "signal_year" in weak_signals:
        prepared["signal_year"] = pd.to_numeric(weak_signals["signal_year"], errors="coerce")
    return prepared[prepared["event_term"] != ""]


def _watchlist_evidence_support_row(
    row: pd.Series,
    target_edges: pd.DataFrame,
    cell_type_exposure: pd.DataFrame,
    genetics: pd.DataFrame,
    weak_signals: pd.DataFrame,
) -> dict[str, float | int | str]:
    active_ingredient = row["_active_ingredient_norm"]
    safety_domain = row["_safety_domain_norm"]
    targets = target_edges[target_edges["_active_ingredient_norm"] == active_ingredient]
    target_genes = sorted(set(targets["target_gene"]))
    target_gene_set = set(target_genes)

    cell_types = cell_type_exposure[
        (cell_type_exposure["_active_ingredient_norm"] == active_ingredient)
        & (cell_type_exposure["_safety_domain_norm"] == safety_domain)
    ]
    genetics_support = genetics[
        (genetics["target_gene"].isin(target_gene_set))
        & (genetics["_safety_domain_norm"] == safety_domain)
    ]
    weak_signal_matches = weak_signals[
        (weak_signals["_active_ingredient_norm"] == active_ingredient)
        & (weak_signals["_safety_domain_norm"] == safety_domain)
    ]
    if "signal_year" in weak_signal_matches and pd.notna(row.get("index_year", pd.NA)):
        weak_signal_matches = weak_signal_matches[
            weak_signal_matches["signal_year"].notna()
            & (weak_signal_matches["signal_year"] < row["index_year"])
        ]

    cell_type_values = sorted(set(cell_types["cell_type"]))
    genetics_target_values = sorted(set(genetics_support["target_gene"]))
    weak_signal_values = sorted(set(weak_signal_matches["event_term"]))
    source_timestamps = _watchlist_source_timestamps(genetics_support, weak_signal_matches)
    layer_count = sum(
        [
            len(target_genes) > 0,
            len(cell_type_values) > 0,
            len(genetics_target_values) > 0,
            len(weak_signal_values) > 0,
        ]
    )
    return {
        "active_ingredient": str(row["active_ingredient"]),
        "safety_domain": str(row["safety_domain"]),
        "label_section": str(row["label_section"]),
        "risk_score": float(row["risk_score"]) if pd.notna(row["risk_score"]) else float("nan"),
        "target_gene_count": len(target_genes),
        "supporting_targets": ";".join(target_genes),
        "cell_type_count": len(cell_type_values),
        "implicated_cell_types": ";".join(cell_type_values),
        "genetics_supported_target_count": len(genetics_target_values),
        "genetics_supported_targets": ";".join(genetics_target_values),
        "weak_signal_event_count": len(weak_signal_values),
        "weak_signal_events": ";".join(weak_signal_values),
        "source_timestamp_count": len(source_timestamps),
        "source_timestamps": ";".join(source_timestamps),
        "evidence_layer_count": layer_count,
        "evidence_support_status": _evidence_support_status(layer_count),
        "report_table_caveat": REPORT_TABLE_CAVEAT,
    }


def _watchlist_review_package_row(rank: int, row: pd.Series) -> dict[str, float | int | str]:
    active_ingredient = str(row["active_ingredient"])
    safety_domain = str(row["safety_domain"])
    label_section = str(row["label_section"])
    risk_score = float(row["risk_score"]) if pd.notna(row["risk_score"]) else float("nan")
    evidence_layer_count = int(row["evidence_layer_count"])
    review_priority = _watchlist_review_priority(risk_score, evidence_layer_count)
    return {
        "review_rank": rank,
        "active_ingredient": active_ingredient,
        "safety_domain": safety_domain,
        "label_section": label_section,
        "risk_score": risk_score,
        "review_priority": review_priority,
        "evidence_layer_count": evidence_layer_count,
        "evidence_support_status": str(row["evidence_support_status"]),
        "source_timestamp_count": int(row.get("source_timestamp_count", 0) or 0),
        "source_timestamps": _clean_text(row.get("source_timestamps", "")),
        "mechanism_summary": _watchlist_mechanism_summary(row),
        "recommended_review_action": _watchlist_review_action(review_priority),
        "research_question": (
            f"Does {active_ingredient} warrant pharmacovigilance review for a "
            f"{safety_domain} {label_section} label-change hypothesis?"
        ),
        "review_caveat": (
            "research prioritization only; not clinical guidance, not causality, "
            "and not a regulatory conclusion"
        ),
    }


def _watchlist_review_priority(risk_score: float, evidence_layer_count: int) -> str:
    if pd.notna(risk_score) and risk_score >= 0.8 and evidence_layer_count >= 3:
        return "high_priority_review"
    if pd.notna(risk_score) and risk_score >= 0.5 and evidence_layer_count >= 2:
        return "standard_priority_review"
    if pd.notna(risk_score) and risk_score >= 0.8:
        return "evidence_gap_review"
    return "exploratory_monitoring"


def _watchlist_review_action(review_priority: str) -> str:
    if review_priority == "high_priority_review":
        return "manual_pharmacovigilance_review"
    if review_priority == "standard_priority_review":
        return "evidence_trace_review"
    if review_priority == "evidence_gap_review":
        return "mechanism_evidence_gap_review"
    return "monitor_or_deprioritize"


def _watchlist_mechanism_summary(row: pd.Series) -> str:
    fields = (
        ("targets", row.get("supporting_targets", "")),
        ("cell_types", row.get("implicated_cell_types", "")),
        ("genetics", row.get("genetics_supported_targets", "")),
        ("weak_signals", row.get("weak_signal_events", "")),
    )
    return "; ".join(f"{label}={_summary_value(value)}" for label, value in fields)


def _watchlist_source_timestamps(
    genetics_support: pd.DataFrame,
    weak_signal_matches: pd.DataFrame,
) -> list[str]:
    values = [
        *_source_timestamp_values(genetics_support, "source_name", "genetics"),
        *_source_timestamp_values(weak_signal_matches, "evidence_source", "weak_signal"),
    ]
    return sorted(dict.fromkeys(values))


def _source_timestamp_values(
    rows: pd.DataFrame,
    source_column: str,
    prefix: str,
) -> list[str]:
    if rows.empty or "source_snapshot_date" not in rows:
        return []
    values = []
    for row in rows.itertuples(index=False):
        snapshot = _clean_text(getattr(row, "source_snapshot_date", ""))
        if not snapshot:
            continue
        source = _clean_text(getattr(row, source_column, "")) or "unknown_source"
        values.append(f"{prefix}:{source} (snapshot={snapshot})")
    return values


def _summary_value(value: object) -> str:
    if pd.isna(value) or str(value).strip() == "":
        return "none"
    return str(value).strip()


def _drug_target_graph_edges(target_edges: pd.DataFrame) -> list[dict[str, float | str]]:
    if target_edges.empty:
        return []
    _require_columns(target_edges, ["active_ingredient", "target_gene"], "target_edges")
    rows = []
    for _, row in target_edges.iterrows():
        active_ingredient = _normalize_active_ingredient(row["active_ingredient"])
        target_gene = _normalize_gene(row["target_gene"])
        if not active_ingredient or not target_gene:
            continue
        rows.append(
            _graph_edge(
                source_type="drug",
                source_label=active_ingredient,
                target_type="target",
                target_label=target_gene,
                edge_type="targets",
                evidence_layer="drug_target_edges",
                active_ingredient=active_ingredient,
                evidence_weight=_first_numeric(row, ["target_weight", "binding_value"]),
                source_name=_first_text(
                    row,
                    ["source_name", "evidence_source", "source", "target_source"],
                ),
                source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
            )
        )
    return rows


def _cell_type_graph_edges(cell_type_exposure: pd.DataFrame) -> list[dict[str, float | str]]:
    if cell_type_exposure.empty:
        return []
    _require_columns(
        cell_type_exposure,
        ["active_ingredient", "target_gene", "safety_domain", "cell_type"],
        "cell_type_exposure",
    )
    rows = []
    for _, row in cell_type_exposure.iterrows():
        active_ingredient = _normalize_active_ingredient(row["active_ingredient"])
        target_gene = _normalize_gene(row["target_gene"])
        safety_domain = _normalize_text(row["safety_domain"])
        cell_type = _clean_text(row["cell_type"])
        if not target_gene or not safety_domain or not cell_type:
            continue
        evidence_weight = _first_numeric(
            row,
            ["exposure_score", "expression_value", "specificity_value"],
        )
        rows.append(
            _graph_edge(
                source_type="target",
                source_label=target_gene,
                target_type="cell_type",
                target_label=cell_type,
                edge_type="expressed_in",
                evidence_layer="cell_type_exposure",
                active_ingredient=active_ingredient,
                safety_domain=safety_domain,
                evidence_weight=evidence_weight,
                source_name=_first_text(row, ["atlas_name", "source_name", "source"]),
                source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
            )
        )
        rows.append(
            _graph_edge(
                source_type="cell_type",
                source_label=cell_type,
                target_type="safety_domain",
                target_label=safety_domain,
                edge_type="maps_to_safety_domain",
                evidence_layer="cell_type_exposure",
                active_ingredient=active_ingredient,
                safety_domain=safety_domain,
                evidence_weight=evidence_weight,
                source_name=_first_text(row, ["atlas_name", "source_name", "source"]),
                source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
            )
        )
    return rows


def _genetics_graph_edges(genetics: pd.DataFrame) -> list[dict[str, float | str]]:
    if genetics.empty:
        return []
    _require_columns(genetics, ["target_gene", "safety_domain"], "genetics")
    rows = []
    for _, row in genetics.iterrows():
        target_gene = _normalize_gene(row["target_gene"])
        safety_domain = _normalize_text(row["safety_domain"])
        if not target_gene or not safety_domain:
            continue
        evidence_weight = _first_numeric(row, ["association_score"])
        rows.append(
            _graph_edge(
                source_type="target",
                source_label=target_gene,
                target_type="safety_domain",
                target_label=safety_domain,
                edge_type="genetically_associated_with",
                evidence_layer="human_genetics",
                safety_domain=safety_domain,
                evidence_weight=evidence_weight,
                source_name=_first_text(row, ["source_name", "source"]),
                source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
            )
        )
        phenotypes = _split_semicolon(row.get("supporting_phenotypes", ""))
        if not phenotypes:
            phenotypes = _split_semicolon(row.get("phenotype", ""))
        for phenotype in phenotypes:
            rows.append(
                _graph_edge(
                    source_type="target",
                    source_label=target_gene,
                    target_type="genetic_phenotype",
                    target_label=phenotype,
                    edge_type="genetically_associated_with",
                    evidence_layer="human_genetics",
                    safety_domain=safety_domain,
                    evidence_weight=evidence_weight,
                    source_name=_first_text(row, ["source_name", "source"]),
                    source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
                )
            )
            rows.append(
                _graph_edge(
                    source_type="genetic_phenotype",
                    source_label=phenotype,
                    target_type="safety_domain",
                    target_label=safety_domain,
                    edge_type="maps_to_safety_domain",
                    evidence_layer="human_genetics",
                    safety_domain=safety_domain,
                    evidence_weight=evidence_weight,
                    source_name=_first_text(row, ["source_name", "source"]),
                    source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
                )
            )
    return rows


def _weak_signal_graph_edges(weak_signals: pd.DataFrame) -> list[dict[str, float | str]]:
    if weak_signals.empty:
        return []
    _require_columns(weak_signals, ["active_ingredient", "event_term", "safety_domain"], "weak_signals")
    rows = []
    for _, row in weak_signals.iterrows():
        active_ingredient = _normalize_active_ingredient(row["active_ingredient"])
        event_term = _clean_text(row["event_term"])
        safety_domain = _normalize_text(row["safety_domain"])
        if not active_ingredient or not event_term or not safety_domain:
            continue
        evidence_weight = _first_numeric(
            row,
            ["signal_score", "shrinkage_score", "disproportionality_score"],
        )
        rows.append(
            _graph_edge(
                source_type="drug",
                source_label=active_ingredient,
                target_type="weak_signal",
                target_label=event_term,
                edge_type="reported_with",
                evidence_layer="weak_pharmacovigilance",
                active_ingredient=active_ingredient,
                safety_domain=safety_domain,
                evidence_weight=evidence_weight,
                source_name=_first_text(row, ["evidence_source", "source_name", "source"]),
                source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
            )
        )
        rows.append(
            _graph_edge(
                source_type="weak_signal",
                source_label=event_term,
                target_type="safety_domain",
                target_label=safety_domain,
                edge_type="maps_to_safety_domain",
                evidence_layer="weak_pharmacovigilance",
                active_ingredient=active_ingredient,
                safety_domain=safety_domain,
                evidence_weight=evidence_weight,
                source_name=_first_text(row, ["evidence_source", "source_name", "source"]),
                source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
            )
        )
        time_bin = _first_year_label(row, ["signal_year", "calendar_quarter"])
        if time_bin:
            rows.append(
                _graph_edge(
                    source_type="weak_signal",
                    source_label=event_term,
                    target_type="time_bin",
                    target_label=time_bin,
                    edge_type="observed_in_time_bin",
                    evidence_layer="weak_pharmacovigilance",
                    active_ingredient=active_ingredient,
                    safety_domain=safety_domain,
                    evidence_weight=evidence_weight,
                    source_name=_first_text(row, ["evidence_source", "source_name", "source"]),
                    source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
                )
            )
    return rows


def _label_change_graph_edges(label_changes: pd.DataFrame) -> list[dict[str, float | str]]:
    if label_changes.empty:
        return []
    _require_columns(
        label_changes,
        ["active_ingredient", "safety_domain", "label_section"],
        "label_changes",
    )
    rows = []
    for _, row in label_changes.iterrows():
        active_ingredient = _normalize_active_ingredient(row["active_ingredient"])
        safety_domain = _normalize_text(row["safety_domain"])
        label_section = _normalize_text(row["label_section"])
        if not active_ingredient or not label_section:
            continue
        rows.append(
            _graph_edge(
                source_type="drug",
                source_label=active_ingredient,
                target_type="label_section",
                target_label=label_section,
                edge_type="label_changed_in",
                evidence_layer="regulatory_label_changes",
                active_ingredient=active_ingredient,
                safety_domain=safety_domain,
                label_section=label_section,
                source_name=_first_text(row, ["source_name", "source"]),
                source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
            )
        )
        time_bin = _first_year_label(row, ["change_date", "change_year"])
        if time_bin:
            rows.append(
                _graph_edge(
                    source_type="label_section",
                    source_label=label_section,
                    target_type="time_bin",
                    target_label=time_bin,
                    edge_type="observed_in_time_bin",
                    evidence_layer="regulatory_label_changes",
                    active_ingredient=active_ingredient,
                    safety_domain=safety_domain,
                    label_section=label_section,
                    source_name=_first_text(row, ["source_name", "source"]),
                    source_snapshot_date=_first_text(row, ["source_snapshot_date", "snapshot_date"]),
                )
            )
    return rows


def _graph_edge(
    source_type: str,
    source_label: str,
    target_type: str,
    target_label: str,
    edge_type: str,
    evidence_layer: str,
    active_ingredient: str = "",
    safety_domain: str = "",
    label_section: str = "",
    evidence_weight: float = float("nan"),
    source_name: str = "",
    source_snapshot_date: str = "",
) -> dict[str, float | str]:
    return {
        "source_node_id": _graph_node_id(source_type, source_label),
        "source_node_type": source_type,
        "target_node_id": _graph_node_id(target_type, target_label),
        "target_node_type": target_type,
        "edge_type": edge_type,
        "evidence_layer": evidence_layer,
        "active_ingredient": active_ingredient,
        "safety_domain": safety_domain,
        "label_section": label_section,
        "source_name": source_name,
        "source_snapshot_date": source_snapshot_date,
        "evidence_weight": evidence_weight,
        "report_table_caveat": REPORT_TABLE_CAVEAT,
    }


def _graph_node_id(node_type: str, node_label: str) -> str:
    return f"{node_type}:{node_label}"


def _graph_node_label(node_id: str) -> str:
    return node_id.split(":", 1)[1] if ":" in node_id else node_id


def _first_numeric(row: pd.Series, columns: list[str]) -> float:
    for column in columns:
        if column not in row:
            continue
        value = pd.to_numeric(pd.Series([row[column]]), errors="coerce").iloc[0]
        if pd.notna(value):
            return float(value)
    return float("nan")


def _first_text(row: pd.Series, columns: list[str]) -> str:
    for column in columns:
        if column not in row:
            continue
        value = _clean_text(row[column])
        if value:
            return value
    return ""


def _first_year_label(row: pd.Series, columns: list[str]) -> str:
    for column in columns:
        if column not in row:
            continue
        year_label = _year_label(row[column])
        if year_label:
            return year_label
    return ""


def _year_label(value: object) -> str:
    if pd.isna(value):
        return ""
    numeric = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
    if pd.notna(numeric):
        year = int(numeric)
        return str(year) if year > 0 else ""
    text = str(value).strip()
    if len(text) >= 4 and text[:4].isdigit():
        return text[:4]
    parsed = pd.to_datetime(pd.Series([text]), errors="coerce").iloc[0]
    if pd.notna(parsed):
        return str(int(parsed.year))
    return ""


def _evidence_support_status(layer_count: int) -> str:
    if layer_count == 4:
        return "complete_mechanistic_support"
    if layer_count >= 2:
        return "partial_mechanistic_support"
    if layer_count == 1:
        return "minimal_support"
    return "no_mechanism_support"


def _normalize_active_ingredient(value: object) -> str:
    return normalize_active_ingredient_name(str(value))


def _normalize_gene(value: object) -> str:
    return str(value).strip().upper()


def _normalize_text(value: object) -> str:
    return str(value).strip().lower()


def _clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    return str(value).strip()


def _split_semicolon(value: object) -> list[str]:
    text = _clean_text(value)
    if not text:
        return []
    return [item.strip() for item in text.split(";") if item.strip()]


def _type_count_rows(values: pd.Series, graph_element: str) -> list[dict[str, int | str]]:
    cleaned = values.dropna().astype(str).str.strip().replace("", pd.NA).dropna()
    counts = cleaned.value_counts().sort_index()
    return [
        {
            "graph_element": graph_element,
            "element_type": str(element_type),
            "element_count": int(element_count),
            "report_table_caveat": REPORT_TABLE_CAVEAT,
        }
        for element_type, element_count in counts.items()
    ]


def _domain_coverage_row(group: pd.DataFrame, safety_domain: str) -> dict[str, int | str]:
    return {
        "safety_domain": safety_domain,
        "edge_count": int(len(group)),
        "active_ingredient_count": _nunique_nonempty(group["active_ingredient"]),
        "target_count": _node_type_count(group, "target"),
        "cell_type_count": _node_type_count(group, "cell_type"),
        "genetic_phenotype_count": _node_type_count(group, "genetic_phenotype"),
        "weak_signal_count": _node_type_count(group, "weak_signal"),
        "label_section_count": _node_type_count(group, "label_section"),
        "time_bin_count": _node_type_count(group, "time_bin"),
        "evidence_layer_count": _nunique_nonempty(group["evidence_layer"]),
        "report_table_caveat": REPORT_TABLE_CAVEAT,
    }


def _report_table_metadata(table_name: str) -> tuple[str, str]:
    metadata = {
        "evidence_layer_counts.csv": ("figure_1", "evidence-layer construction summary"),
        "evidence_graph_nodes.csv": ("figure_1", "mechanism evidence graph node handoff"),
        "evidence_graph_edges.csv": ("figure_1", "mechanism evidence graph edge handoff"),
        "evidence_graph_domain_coverage.csv": ("figure_1", "domain-level graph coverage QA"),
        "evidence_graph_type_counts.csv": ("figure_1", "graph node and edge type QA"),
        "label_change_timeline.csv": ("figure_2", "label-change timeline summary"),
        "cell_type_exposure_heatmap.csv": ("figure_3", "cell-type exposure heatmap handoff"),
        "model_comparison.csv": ("figures_4_5", "model benchmark comparison"),
        "model_variant_coverage_audit.csv": ("figure_4", "model-variant coverage audit"),
        "benchmark_split_balance.csv": ("figures_1_5", "temporal split balance QA"),
        "label_history_autocorrelation_audit.csv": (
            "figure_5",
            "label-history autocorrelation audit",
        ),
        "mechanism_evidence_gain_audit.csv": ("figure_5", "mechanism-evidence gain audit"),
        "baseline_comparison_audit.csv": ("figure_5", "baseline comparison audit"),
        "temporal_leakage_audit.csv": ("figure_5", "pre-index evidence-year audit"),
        "confounder_coverage_audit.csv": ("figure_5", "planned label-derived proxy coverage QA"),
        "confounder_stratified_performance.csv": (
            "figure_5",
            "within-proxy model behavior QA",
        ),
        "calibration_curve.csv": ("figure_5", "calibration curve handoff"),
        "decision_curve.csv": ("figure_5", "decision-curve handoff"),
        "lead_time_summary.csv": ("figure_5", "regulatory lead-time summary"),
        "domain_review_budget.csv": ("figure_5", "domain-level review budget summary"),
        "section_review_budget.csv": ("figure_5", "section-level review budget summary"),
        "signal_genetics_conversion.csv": (
            "figure_5",
            "weak-signal by genetics-support conversion summary",
        ),
        "case_study_counts.csv": ("figure_6", "case-study candidate count summary"),
        "watchlist_by_domain.csv": ("figure_7", "watchlist domain summary"),
        "watchlist_evidence_support.csv": ("figure_7", "watchlist mechanism-support summary"),
        "watchlist_review_package.csv": ("figure_7", "reviewer-facing watchlist triage package"),
        "figure_readiness_matrix.csv": ("all_figures", "figure-to-report-table readiness QA"),
        "report_table_manifest.csv": ("all_figures", "report-table catalog completeness QA"),
    }
    return metadata.get(table_name, ("supplement", "report table handoff"))


def _node_type_count(edges: pd.DataFrame, node_type: str) -> int:
    source_nodes = edges.loc[edges["source_node_type"] == node_type, "source_node_id"]
    target_nodes = edges.loc[edges["target_node_type"] == node_type, "target_node_id"]
    return _nunique_nonempty(pd.concat([source_nodes, target_nodes], ignore_index=True))


def _nunique_nonempty(values: pd.Series) -> int:
    cleaned = values.dropna().astype(str).str.strip().replace("", pd.NA).dropna()
    return int(cleaned.nunique())


def _nunique_if_present(frame: pd.DataFrame, column: str) -> int:
    if column not in frame:
        return 0
    return int(frame[column].dropna().astype(str).str.strip().replace("", pd.NA).dropna().nunique())


def _join_unique(values: pd.Series) -> str:
    return ";".join(sorted({str(value) for value in values if pd.notna(value) and value != ""}))
