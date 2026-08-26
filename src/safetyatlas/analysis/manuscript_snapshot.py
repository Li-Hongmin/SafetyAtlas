"""Manuscript-facing result snapshots from SafetyAtlas pilot outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


SNAPSHOT_CAVEAT = (
    "This snapshot is a manuscript drafting aid generated from pilot artifacts. It is not "
    "clinical guidance, not proof of causality, not incidence estimation, and not a regulatory "
    "conclusion."
)
PRIMARY_MODEL_ORDER = (
    "therapeutic_class",
    "label_history",
    "mechanism_evidence",
    "mechanism_evidence_normalized",
    "full_evidence",
    "full_evidence_normalized",
    "confounder_adjusted",
    "label_history_adjusted",
    "mechanism_evidence_adjusted",
    "mechanism_evidence_normalized_adjusted",
    "full_evidence_adjusted",
    "full_evidence_normalized_adjusted",
)
MODEL_COLUMNS = [
    "model_variant",
    "time_dependent_auroc",
    "average_precision",
    "precision_at_k",
    "number_needed_to_review",
    "median_lead_time_years",
    "decision_curve_net_benefit",
]


def build_manuscript_results_snapshot(output_dir: Path) -> str:
    """Build a claim-bounded Markdown snapshot for manuscript drafting."""
    report_tables = output_dir / "report_tables"
    artifact_summary = _read_json_if_available(output_dir / "artifact_summary.json")
    benchmark_split_balance = _read_csv_if_available(
        report_tables / "benchmark_split_balance.csv"
    )
    evidence_layer_counts = _read_csv_if_available(report_tables / "evidence_layer_counts.csv")
    model_comparison = _read_csv_if_available(report_tables / "model_comparison.csv")
    baseline_audit = _read_csv_if_available(report_tables / "baseline_comparison_audit.csv")
    confounder_coverage = _read_csv_if_available(report_tables / "confounder_coverage_audit.csv")
    temporal_leakage = _read_csv_if_available(report_tables / "temporal_leakage_audit.csv")
    figure_readiness = _read_csv_if_available(report_tables / "figure_readiness_matrix.csv")

    sections = [
        "# SafetyAtlas Pilot Manuscript Results Snapshot",
        "",
        f"- Source output directory: `{output_dir}`",
        f"- Caveat: {SNAPSHOT_CAVEAT}",
        "",
        "## Study Frame",
        "",
        "- Endpoint: future FDA safety-related label change, treated here as a "
        "regulatory safety knowledge update rather than complete toxicity truth.",
        "- Scope: cardio-hepato-renal pilot unless the input artifacts state otherwise.",
        "- Evidence timing: manuscript claims should remain restricted to evidence available before "
        "the prediction index year.",
        "",
        _split_summary_markdown(benchmark_split_balance),
        "",
        "## Artifact Readiness",
        "",
        _artifact_readiness_markdown(artifact_summary),
        "",
        "## Evidence Layers",
        "",
        _optional_table_markdown(
            evidence_layer_counts,
            [
                "evidence_layer",
                "row_count",
                "active_ingredient_count",
                "target_gene_count",
                "safety_domain_count",
            ],
            max_rows=12,
        ),
        "",
        "## Primary Model Results",
        "",
        _primary_model_results_markdown(model_comparison),
        "",
        "## Interpretation for Manuscript Drafting",
        "",
        _interpretation_markdown(model_comparison),
        "",
        "## Label-Derived Proxy and Leakage Checks",
        "",
        "### Baseline Comparison Audit",
        "",
        _optional_table_markdown(
            baseline_audit,
            [
                "split",
                "model_variant",
                "average_precision",
                "time_dependent_auroc",
                "ap_delta_vs_label_history",
                "ap_delta_vs_label_history_adjusted",
                "auroc_delta_vs_label_history",
                "auroc_delta_vs_label_history_adjusted",
            ],
            max_rows=12,
        ),
        "",
        "### Label-Derived Proxy Coverage",
        "",
        _optional_table_markdown(
            confounder_coverage,
            [
                "confounder",
                "expected_column",
                "available",
                "populated_count",
                "distinct_value_count",
                "readiness_status",
            ],
            max_rows=12,
        ),
        "",
        "### Temporal Leakage Screen",
        "",
        _optional_table_markdown(
            temporal_leakage,
            [
                "audit_check",
                "evidence_unit_count",
                "violating_unit_count",
                "max_year_over_index",
            ],
            max_rows=12,
        ),
        "",
        "## Figure Readiness",
        "",
        _optional_table_markdown(
            figure_readiness,
            [
                "figure_id",
                "figure_title",
                "required_table_count",
                "available_table_count",
                "missing_table_count",
                "readiness_status",
            ],
            max_rows=12,
        ),
        "",
        "## Claim Boundaries",
        "",
        "- FDA safety-related label changes are regulatory safety knowledge updates, not a complete "
        "catalog of true drug toxicity.",
        "- Weak pharmacovigilance signals are early evidence layers, not causal labels and not "
        "incidence estimates.",
        "- Cell-type exposure and human genetics support are mechanism evidence, not proof that a "
        "drug causes an adverse event.",
        "- Proxy-adjusted variants are sensitivity analyses using available label-derived proxies; "
        "they are not causal adjusted estimates.",
        "- Watchlist outputs, if used, are research-prioritized hypotheses for pharmacovigilance "
        "review and are not clinical guidance.",
        "",
    ]
    return "\n".join(sections)


def write_manuscript_results_snapshot(output_dir: Path, output_report_path: Path) -> str:
    """Write a manuscript-facing Markdown snapshot and return its content."""
    content = build_manuscript_results_snapshot(output_dir)
    output_report_path.parent.mkdir(parents=True, exist_ok=True)
    output_report_path.write_text(content, encoding="utf-8")
    return content


def _split_summary_markdown(frame: pd.DataFrame | None) -> str:
    if frame is None or frame.empty:
        return "`benchmark_split_balance.csv` not available."
    required = {"split", "prediction_unit_count", "positive_count"}
    if not required.issubset(frame.columns):
        return "`benchmark_split_balance.csv` is missing split summary columns."

    lines: list[str] = []
    for split in ("train", "validation", "test"):
        split_rows = frame[frame["split"].astype(str) == split]
        if split_rows.empty:
            continue
        row = split_rows.iloc[0]
        unit_count = _format_int(row["prediction_unit_count"])
        positive_count = _format_int(row["positive_count"])
        active_ingredients = _format_optional_int(row.get("active_ingredient_count"))
        year_span = _format_year_span(row.get("min_index_year"), row.get("max_index_year"))
        suffix = ""
        if active_ingredients:
            suffix += f", {active_ingredients} active ingredients"
        if year_span:
            suffix += f", index years {year_span}"
        lines.append(
            f"- {split} split: {unit_count} prediction units with {positive_count} future label "
            f"changes{suffix}."
        )
    return "\n".join(lines) if lines else "`benchmark_split_balance.csv` has no split rows."


def _artifact_readiness_markdown(summary: dict[str, Any] | None) -> str:
    if not summary:
        return "`artifact_summary.json` not available."
    artifact_count = _format_int(summary.get("artifact_count", 0))
    ready_count = _format_int(summary.get("ready_count", 0))
    missing_required = _format_int(summary.get("missing_required_count", 0))
    schema_mismatch = _format_int(summary.get("schema_mismatch_count", 0))
    unreadable = _format_int(summary.get("unreadable_count", 0))
    empty = _format_int(summary.get("empty_count", 0))
    return "\n".join(
        [
            f"- Ready artifacts: {ready_count} / {artifact_count}",
            f"- Missing required artifacts: {missing_required}",
            f"- Empty artifacts: {empty}",
            f"- Schema mismatch artifacts: {schema_mismatch}",
            f"- Unreadable artifacts: {unreadable}",
        ]
    )


def _primary_model_results_markdown(frame: pd.DataFrame | None) -> str:
    if frame is None or frame.empty:
        return "`model_comparison.csv` not available."
    required = {"model_variant", "split"}
    if not required.issubset(frame.columns):
        return "`model_comparison.csv` is missing model comparison columns."

    test = frame[frame["split"].astype(str) == "test"].copy()
    if test.empty:
        return "`model_comparison.csv` has no test split rows."
    order_map = {variant: index for index, variant in enumerate(PRIMARY_MODEL_ORDER)}
    test["variant_order"] = test["model_variant"].map(order_map).fillna(len(order_map))
    selected_columns = [column for column in MODEL_COLUMNS if column in test.columns]
    return _frame_to_markdown(test.sort_values(["variant_order", "model_variant"])[selected_columns])


def _interpretation_markdown(frame: pd.DataFrame | None) -> str:
    if frame is None or frame.empty:
        return "`model_comparison.csv` not available; manuscript interpretation is deferred."

    sentences = [
        _delta_sentence(
            frame,
            primary="full_evidence",
            baseline="label_history",
            label="Unadjusted full-evidence comparison",
        ),
        _delta_sentence(
            frame,
            primary="full_evidence_adjusted",
            baseline="label_history_adjusted",
            label="Label-derived proxy sensitivity comparison",
            adjusted=True,
        ),
    ]
    available_sentences = [sentence for sentence in sentences if sentence]
    available_sentences.append(
        "The current manuscript framing should emphasize feasibility of a time-aware regulatory "
        "safety benchmark and evidence-graph construction; strong mechanism-superiority claims "
        "require larger-scale validation or stronger adjusted gains."
    )
    return "\n".join(f"- {sentence}" for sentence in available_sentences)


def _delta_sentence(
    frame: pd.DataFrame,
    *,
    primary: str,
    baseline: str,
    label: str,
    adjusted: bool = False,
) -> str:
    primary_row = _metric_row(frame, primary)
    baseline_row = _metric_row(frame, baseline)
    if primary_row is None or baseline_row is None:
        return ""

    primary_ap = _to_float(primary_row.get("average_precision"))
    baseline_ap = _to_float(baseline_row.get("average_precision"))
    primary_auroc = _to_float(primary_row.get("time_dependent_auroc"))
    baseline_auroc = _to_float(baseline_row.get("time_dependent_auroc"))
    if primary_ap is None or baseline_ap is None or primary_auroc is None or baseline_auroc is None:
        return ""

    ap_delta = primary_ap - baseline_ap
    auroc_delta = primary_auroc - baseline_auroc
    if adjusted and ap_delta <= 0.005:
        return (
            f"{label}: {primary} versus {baseline} does not support a robust adjusted AP gain "
            f"on the test split (AP delta {_format_delta(ap_delta)}, AUROC delta "
            f"{_format_delta(auroc_delta)}). Treat this as a sensitivity result, not a causal "
            "adjusted estimate."
        )
    if ap_delta > 0 and auroc_delta > 0:
        return (
            f"{label}: {primary} exceeded {baseline} on the test split (AP delta "
            f"{_format_delta(ap_delta)}, AUROC delta {_format_delta(auroc_delta)}). This supports "
            "benchmark feasibility but remains insufficient for causal mechanism claims."
        )
    return (
        f"{label}: {primary} did not consistently exceed {baseline} on the test split (AP delta "
        f"{_format_delta(ap_delta)}, AUROC delta {_format_delta(auroc_delta)}). Manuscript claims "
        "should remain exploratory."
    )


def _metric_row(frame: pd.DataFrame, model_variant: str) -> pd.Series | None:
    rows = frame[
        (frame["model_variant"].astype(str) == model_variant)
        & (frame["split"].astype(str) == "test")
    ]
    if rows.empty:
        return None
    return rows.iloc[0]


def _optional_table_markdown(
    frame: pd.DataFrame | None,
    columns: list[str],
    *,
    max_rows: int,
) -> str:
    if frame is None:
        return "Table not available."
    if frame.empty:
        return "Table is empty."
    selected_columns = [column for column in columns if column in frame.columns]
    if not selected_columns:
        return "Table has no reportable columns."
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


def _read_json_if_available(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _read_csv_if_available(path: Path) -> pd.DataFrame | None:
    if not path.exists():
        return None
    return pd.read_csv(path)


def _format_value(value: object) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, float):
        return f"{value:.4g}"
    return str(value)


def _format_int(value: object) -> str:
    number = _to_float(value)
    if number is None:
        return "0"
    return f"{int(number):,}"


def _format_optional_int(value: object) -> str:
    number = _to_float(value)
    if number is None:
        return ""
    return f"{int(number):,}"


def _format_year_span(min_year: object, max_year: object) -> str:
    start = _to_float(min_year)
    end = _to_float(max_year)
    if start is None or end is None:
        return ""
    if int(start) == int(end):
        return str(int(start))
    return f"{int(start)}-{int(end)}"


def _format_delta(value: float) -> str:
    return f"{value:+.4f}"


def _to_float(value: object) -> float | None:
    if value is None or pd.isna(value):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
