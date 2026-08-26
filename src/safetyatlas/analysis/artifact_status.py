"""Pilot artifact manifest and readiness status utilities."""

from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pandas as pd

from safetyatlas.analysis.signal_genetics import GROUP_ORDER
from safetyatlas.schemas import LabelSection, SafetyDomain


CLAIM_BOUNDARY = (
    "artifact readiness status only; not proof of scientific validity, causality, clinical guidance, "
    "or regulatory conclusion"
)
INDEX_YEAR_RANGE = (2016, 2026)
HORIZON_YEARS_RANGE = (1, 5)
CORE_SPLITS = frozenset({"train", "validation", "test"})
CORE_SPLIT_ARTIFACT_IDS = frozenset({"outcomes", "predictions", "metrics"})
BOOLEAN_TEXT_VALUES = frozenset({"true", "false", "1", "0", "yes", "no"})
SAFETY_DOMAIN_VALUES = frozenset(domain.value for domain in SafetyDomain)
LABEL_SECTION_VALUES = frozenset(section.value for section in LabelSection)
SIGNAL_GENETICS_EVIDENCE_GROUP_VALUES = frozenset(GROUP_ORDER)
TAXONOMY_ARTIFACT_IDS = frozenset(
    {
        "label_changes",
        "srlc_window_label_changes",
        "outcomes",
        "features",
        "predictions",
        "case_studies",
        "watchlist",
        "evidence_card_manifest",
        "interim_bulk_tissue_exposure",
        "interim_cell_type_exposure",
        "interim_genetics",
        "interim_weak_signals",
    }
)
INTERIM_NONNEGATIVE_NUMERIC_COLUMNS_BY_ARTIFACT_ID = {
    "interim_target_edges": ("target_weight",),
    "interim_bulk_tissue_exposure": ("target_weight", "expression_value"),
    "interim_cell_type_exposure": ("target_weight", "expression_value"),
    "interim_weak_signals": ("signal_score",),
    "interim_confounders": ("drug_age_years", "label_length_chars"),
}
INTERIM_PROBABILITY_COLUMNS_BY_ARTIFACT_ID = {
    "interim_bulk_tissue_exposure": ("specificity_value",),
    "interim_cell_type_exposure": ("specificity_value",),
    "interim_genetics": ("association_score",),
}
INTERIM_COUNT_COLUMNS_BY_ARTIFACT_ID = {
    "interim_genetics": ("evidence_count",),
    "interim_weak_signals": ("report_count",),
}
INTERIM_DUPLICATE_KEY_RULES = {
    "interim_target_edges": (
        ("active_ingredient", "target_gene"),
        "target_edge[duplicate]",
    ),
    "interim_bulk_tissue_exposure": (
        ("active_ingredient", "target_gene", "safety_domain", "tissue"),
        "bulk_tissue_exposure[duplicate]",
    ),
    "interim_cell_type_exposure": (
        ("active_ingredient", "target_gene", "safety_domain", "cell_type"),
        "cell_type_exposure[duplicate]",
    ),
    "interim_genetics": (("target_gene", "safety_domain"), "genetics[duplicate]"),
    "interim_weak_signals": (
        ("active_ingredient", "event_term", "safety_domain", "signal_year"),
        "weak_signal[duplicate]",
    ),
    "interim_confounders": (("active_ingredient",), "confounder[duplicate]"),
}
FEATURE_NONNEGATIVE_NUMERIC_COLUMNS = (
    "cell_type_exposure_score",
    "bulk_tissue_exposure_score",
    "genetics_support_score",
    "weak_signal_score",
    "drug_age_years",
    "label_length_chars",
)
FEATURE_COUNT_COLUMNS = (
    "target_count",
    "target_evidence_count",
    "prior_domain_label_change_count",
    "prior_section_label_change_count",
    "prior_any_label_change_count",
    "implicated_cell_type_count",
    "implicated_tissue_count",
    "genetics_supported_target_count",
    "weak_signal_event_count",
    "weak_signal_report_count",
    "therapeutic_class_code",
    "indication_code",
    "active_ingredient_family_code",
)
FEATURE_BINARY_COLUMNS = ("has_prior_domain_label_change",)

ArtifactKind = Literal["csv", "json", "json_dir"]
ArtifactBase = Literal["interim", "processed", "output"]


@dataclass(frozen=True)
class ArtifactSpec:
    """Expected artifact produced by the pilot workflow."""

    artifact_id: str
    base: ArtifactBase
    relative_path: str
    kind: ArtifactKind
    required: bool = True
    expected_columns: tuple[str, ...] = ()
    required_value_columns: tuple[str, ...] = ()
    positive_label_required_value_columns: tuple[str, ...] = ()


ARTIFACT_SPECS = [
    ArtifactSpec(
        "label_changes",
        "processed",
        "srlc_label_changes.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "safety_domain",
            "label_section",
            "change_date",
            "source",
            "source_snapshot_date",
        ),
        required_value_columns=("change_date", "source_snapshot_date"),
    ),
    ArtifactSpec(
        "outcomes",
        "processed",
        "outcomes.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "safety_domain",
            "label_section",
            "index_year",
            "horizon_years",
            "split",
            "label",
            "observed_change_date",
            "observed_source_snapshot_date",
        ),
        positive_label_required_value_columns=(
            "observed_change_date",
            "observed_source_snapshot_date",
        ),
    ),
    ArtifactSpec(
        "features",
        "processed",
        "features.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "safety_domain",
            "label_section",
            "index_year",
            "horizon_years",
            "max_prior_label_change_year",
            "max_weak_signal_year",
            "max_genetics_evidence_year",
        ),
    ),
    ArtifactSpec(
        "source_snapshots",
        "output",
        "source_snapshots.csv",
        "csv",
        expected_columns=(
            "source_name",
            "source_url",
            "local_path",
            "snapshot_date",
            "license_note",
            "allowed_use",
            "time_invariant_biology",
            "provenance_caveat",
        ),
        required_value_columns=(
            "source_name",
            "license_note",
            "allowed_use",
            "provenance_caveat",
        ),
    ),
    ArtifactSpec(
        "metrics",
        "output",
        "metrics.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "sample_count",
            "positive_count",
            "time_dependent_auroc",
            "average_precision",
            "precision_at_k",
            "number_needed_to_review",
            "decision_curve_net_benefit",
        ),
    ),
    ArtifactSpec(
        "predictions",
        "output",
        "predictions.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "active_ingredient",
            "safety_domain",
            "label_section",
            "index_year",
            "horizon_years",
            "label",
            "risk_score",
            "observed_change_date",
            "observed_source_snapshot_date",
        ),
        positive_label_required_value_columns=(
            "observed_change_date",
            "observed_source_snapshot_date",
        ),
    ),
    ArtifactSpec(
        "signal_genetics_summary",
        "output",
        "signal_genetics_summary.csv",
        "csv",
        expected_columns=(
            "evidence_group",
            "prediction_unit_count",
            "future_label_change_count",
            "future_label_change_rate",
        ),
    ),
    ArtifactSpec(
        "case_studies",
        "output",
        "case_studies.csv",
        "csv",
        expected_columns=(
            "case_type",
            "active_ingredient",
            "safety_domain",
            "label_section",
            "risk_score",
            "observed_source_snapshot_date",
        ),
    ),
    ArtifactSpec(
        "watchlist",
        "output",
        "watchlist.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "safety_domain",
            "label_section",
            "risk_score",
            "observed_source_snapshot_date",
            "research_caveat",
        ),
    ),
    ArtifactSpec("evidence_cards", "output", "evidence_cards", "json_dir"),
    ArtifactSpec(
        "evidence_card_manifest",
        "output",
        "evidence_card_manifest.csv",
        "csv",
        expected_columns=(
            "card_path",
            "active_ingredient",
            "safety_domain",
            "label_section",
            "risk_score",
            "source_timestamp_count",
            "evidence_layer_count",
            "card_caveat",
        ),
    ),
    ArtifactSpec(
        "report_label_change_timeline",
        "output",
        "report_tables/label_change_timeline.csv",
        "csv",
        expected_columns=(
            "change_year",
            "safety_domain",
            "label_section",
            "label_change_count",
        ),
    ),
    ArtifactSpec(
        "report_evidence_layer_counts",
        "output",
        "report_tables/evidence_layer_counts.csv",
        "csv",
        expected_columns=(
            "evidence_layer",
            "row_count",
            "active_ingredient_count",
            "target_gene_count",
            "safety_domain_count",
        ),
    ),
    ArtifactSpec(
        "report_evidence_graph_nodes",
        "output",
        "report_tables/evidence_graph_nodes.csv",
        "csv",
        expected_columns=(
            "node_id",
            "node_type",
            "node_label",
            "evidence_layer_count",
            "report_table_caveat",
        ),
    ),
    ArtifactSpec(
        "report_evidence_graph_edges",
        "output",
        "report_tables/evidence_graph_edges.csv",
        "csv",
        expected_columns=(
            "source_node_id",
            "source_node_type",
            "target_node_id",
            "target_node_type",
            "edge_type",
            "evidence_layer",
            "source_name",
            "source_snapshot_date",
            "report_table_caveat",
        ),
    ),
    ArtifactSpec(
        "report_evidence_graph_domain_coverage",
        "output",
        "report_tables/evidence_graph_domain_coverage.csv",
        "csv",
        expected_columns=(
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
        ),
    ),
    ArtifactSpec(
        "report_evidence_graph_type_counts",
        "output",
        "report_tables/evidence_graph_type_counts.csv",
        "csv",
        expected_columns=(
            "graph_element",
            "element_type",
            "element_count",
            "report_table_caveat",
        ),
    ),
    ArtifactSpec(
        "report_table_manifest",
        "output",
        "report_tables/report_table_manifest.csv",
        "csv",
        expected_columns=(
            "table_name",
            "relative_path",
            "figure_hint",
            "table_role",
            "row_count",
            "column_count",
            "report_table_caveat",
        ),
    ),
    ArtifactSpec(
        "report_figure_readiness_matrix",
        "output",
        "report_tables/figure_readiness_matrix.csv",
        "csv",
        expected_columns=(
            "figure_id",
            "figure_title",
            "required_tables",
            "required_table_count",
            "available_table_count",
            "missing_table_count",
            "readiness_status",
            "report_table_caveat",
        ),
    ),
    ArtifactSpec(
        "report_label_history_autocorrelation_audit",
        "output",
        "report_tables/label_history_autocorrelation_audit.csv",
        "csv",
        expected_columns=(
            "split",
            "average_precision_delta",
            "time_dependent_auroc_delta",
            "audit_caveat",
        ),
    ),
    ArtifactSpec(
        "report_mechanism_evidence_gain_audit",
        "output",
        "report_tables/mechanism_evidence_gain_audit.csv",
        "csv",
        expected_columns=(
            "split",
            "mechanism_vs_label_history_ap_delta",
            "full_vs_mechanism_ap_delta",
            "audit_caveat",
        ),
    ),
    ArtifactSpec(
        "report_baseline_comparison_audit",
        "output",
        "report_tables/baseline_comparison_audit.csv",
        "csv",
        expected_columns=(
            "split",
            "model_variant",
            "ap_delta_vs_therapeutic_class",
            "ap_delta_vs_label_history",
            "ap_delta_vs_label_history_adjusted",
            "auroc_delta_vs_therapeutic_class",
            "auroc_delta_vs_label_history",
            "auroc_delta_vs_label_history_adjusted",
            "audit_caveat",
        ),
    ),
    ArtifactSpec(
        "report_model_variant_coverage_audit",
        "output",
        "report_tables/model_variant_coverage_audit.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "expected_role",
            "present",
            "metric_row_count",
            "split_count",
            "audit_status",
            "audit_caveat",
        ),
    ),
    ArtifactSpec(
        "report_temporal_leakage_audit",
        "output",
        "report_tables/temporal_leakage_audit.csv",
        "csv",
        expected_columns=(
            "audit_check",
            "violating_unit_count",
            "max_year_over_index",
            "audit_caveat",
        ),
    ),
    ArtifactSpec(
        "report_confounder_coverage_audit",
        "output",
        "report_tables/confounder_coverage_audit.csv",
        "csv",
        expected_columns=(
            "confounder",
            "expected_column",
            "available",
            "readiness_status",
            "audit_caveat",
        ),
    ),
    ArtifactSpec(
        "report_confounder_stratified_performance",
        "output",
        "report_tables/confounder_stratified_performance.csv",
        "csv",
        expected_columns=(
            "confounder",
            "confounder_value",
            "model_variant",
            "split",
            "prediction_unit_count",
            "positive_rate",
            "mean_risk_score",
            "average_precision",
            "audit_status",
            "audit_caveat",
        ),
    ),
    ArtifactSpec(
        "report_benchmark_split_balance",
        "output",
        "report_tables/benchmark_split_balance.csv",
        "csv",
        expected_columns=(
            "split",
            "prediction_unit_count",
            "positive_count",
            "positive_rate",
        ),
    ),
    ArtifactSpec(
        "report_domain_review_budget",
        "output",
        "report_tables/domain_review_budget.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "safety_domain",
            "recall_at_k",
            "number_needed_to_review",
        ),
    ),
    ArtifactSpec(
        "report_section_review_budget",
        "output",
        "report_tables/section_review_budget.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "label_section",
            "precision_at_k",
            "number_needed_to_review",
        ),
    ),
    ArtifactSpec(
        "report_model_comparison",
        "output",
        "report_tables/model_comparison.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "average_precision",
            "prediction_row_count",
        ),
    ),
    ArtifactSpec(
        "report_calibration_curve",
        "output",
        "report_tables/calibration_curve.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "risk_bin",
            "mean_predicted_risk",
            "observed_event_rate",
        ),
    ),
    ArtifactSpec(
        "report_decision_curve",
        "output",
        "report_tables/decision_curve.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "decision_threshold",
            "net_benefit",
            "treat_all_net_benefit",
            "treat_none_net_benefit",
        ),
    ),
    ArtifactSpec(
        "report_lead_time_summary",
        "output",
        "report_tables/lead_time_summary.csv",
        "csv",
        expected_columns=(
            "model_variant",
            "split",
            "observed_positive_count",
            "median_lead_time_years",
            "captured_observed_positive_at_k",
            "median_captured_lead_time_years",
        ),
    ),
    ArtifactSpec(
        "report_cell_type_exposure_heatmap",
        "output",
        "report_tables/cell_type_exposure_heatmap.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "safety_domain",
            "cell_type",
            "target_gene_count",
            "exposure_score",
        ),
    ),
    ArtifactSpec(
        "report_case_study_counts",
        "output",
        "report_tables/case_study_counts.csv",
        "csv",
        expected_columns=(
            "case_type",
            "safety_domain",
            "label_section",
            "case_study_count",
        ),
    ),
    ArtifactSpec(
        "report_watchlist_by_domain",
        "output",
        "report_tables/watchlist_by_domain.csv",
        "csv",
        expected_columns=(
            "safety_domain",
            "label_section",
            "watchlist_entry_count",
            "max_risk_score",
        ),
    ),
    ArtifactSpec(
        "report_watchlist_evidence_support",
        "output",
        "report_tables/watchlist_evidence_support.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "safety_domain",
            "label_section",
            "evidence_layer_count",
            "evidence_support_status",
            "source_timestamp_count",
        ),
    ),
    ArtifactSpec(
        "report_watchlist_review_package",
        "output",
        "report_tables/watchlist_review_package.csv",
        "csv",
        expected_columns=(
            "review_rank",
            "active_ingredient",
            "safety_domain",
            "label_section",
            "review_priority",
            "source_timestamp_count",
            "mechanism_summary",
            "recommended_review_action",
            "research_question",
            "review_caveat",
        ),
    ),
    ArtifactSpec(
        "report_signal_genetics_conversion",
        "output",
        "report_tables/signal_genetics_conversion.csv",
        "csv",
        expected_columns=(
            "evidence_group",
            "prediction_unit_count",
            "future_label_change_count",
            "future_label_change_rate",
        ),
    ),
]

INTERIM_ARTIFACT_SPECS = [
    ArtifactSpec(
        "srlc_window_manifest",
        "interim",
        "srlc_window/srlc_search_manifest.csv",
        "csv",
        expected_columns=(
            "drug_name",
            "active_ingredient",
            "application_number",
            "application_type",
            "supplement_date",
            "detail_url",
            "detail_csv_url",
            "drug_name_id",
        ),
    ),
    ArtifactSpec(
        "srlc_window_label_changes",
        "interim",
        "srlc_window/srlc_label_changes.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "safety_domain",
            "label_section",
            "change_date",
            "source",
            "source_snapshot_date",
        ),
        required_value_columns=("change_date", "source_snapshot_date"),
    ),
    ArtifactSpec("srlc_window_summary", "interim", "srlc_window/srlc_window_summary.json", "json"),
    ArtifactSpec(
        "interim_target_edges",
        "interim",
        "target_edges.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "target_gene",
            "target_weight",
            "evidence_source",
            "source_snapshot_date",
        ),
        required_value_columns=("evidence_source", "source_snapshot_date"),
    ),
    ArtifactSpec(
        "interim_bulk_tissue_exposure",
        "interim",
        "bulk_tissue_exposure.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "target_gene",
            "safety_domain",
            "tissue",
            "target_weight",
            "expression_value",
            "specificity_value",
            "atlas_name",
            "source_snapshot_date",
        ),
        required_value_columns=("atlas_name", "source_snapshot_date"),
    ),
    ArtifactSpec(
        "interim_cell_type_exposure",
        "interim",
        "cell_type_exposure.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "target_gene",
            "safety_domain",
            "cell_type",
            "target_weight",
            "expression_value",
            "specificity_value",
            "atlas_name",
            "source_snapshot_date",
        ),
        required_value_columns=("atlas_name", "source_snapshot_date"),
    ),
    ArtifactSpec(
        "interim_genetics",
        "interim",
        "genetics.csv",
        "csv",
        expected_columns=(
            "target_gene",
            "safety_domain",
            "association_score",
            "evidence_count",
            "evidence_type",
            "source_name",
            "source_snapshot_date",
        ),
        required_value_columns=("source_name", "source_snapshot_date"),
    ),
    ArtifactSpec(
        "interim_weak_signals",
        "interim",
        "weak_signals.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "event_term",
            "safety_domain",
            "signal_year",
            "report_count",
            "signal_score",
            "evidence_source",
            "source_snapshot_date",
        ),
        required_value_columns=("evidence_source", "source_snapshot_date"),
    ),
    ArtifactSpec(
        "interim_confounders",
        "interim",
        "confounders.csv",
        "csv",
        expected_columns=(
            "active_ingredient",
            "therapeutic_class",
            "indication",
            "drug_age_years",
            "label_length_chars",
            "active_ingredient_family",
        ),
        required_value_columns=(
            "active_ingredient",
            "therapeutic_class",
            "indication",
            "active_ingredient_family",
        ),
    ),
]

MANIFEST_COLUMNS = [
    "artifact_id",
    "relative_path",
    "required",
    "exists",
    "status",
    "row_count",
    "file_count",
    "expected_columns",
    "missing_columns",
    "missing_value_columns",
    "byte_count",
    "sha256",
    "claim_boundary",
]

GROUP_SUMMARY_COLUMNS = [
    "artifact_group",
    "artifact_count",
    "ready_count",
    "missing_count",
    "empty_count",
    "schema_mismatch_count",
    "unreadable_count",
    "not_ready_required_count",
    "claim_boundary",
]


def build_artifact_manifest(processed_dir: Path, output_dir: Path) -> pd.DataFrame:
    """Inspect expected pilot artifacts and return one readiness row per artifact."""
    return build_artifact_manifest_with_interim(
        processed_dir=processed_dir,
        output_dir=output_dir,
        interim_dir=None,
    )


def build_artifact_manifest_with_interim(
    processed_dir: Path,
    output_dir: Path,
    interim_dir: Path | None = None,
) -> pd.DataFrame:
    """Inspect expected pilot artifacts, optionally including interim ingestion artifacts."""
    specs = [*ARTIFACT_SPECS]
    if interim_dir is not None:
        specs = [*INTERIM_ARTIFACT_SPECS, *specs]
    rows = [
        _inspect_artifact(
            spec,
            interim_dir=interim_dir,
            processed_dir=processed_dir,
            output_dir=output_dir,
        )
        for spec in specs
    ]
    manifest = pd.DataFrame(rows, columns=MANIFEST_COLUMNS)
    _apply_outcome_unit_uniqueness_check(
        manifest,
        processed_dir=processed_dir,
    )
    _apply_label_change_uniqueness_check(
        manifest,
        processed_dir=processed_dir,
        interim_dir=interim_dir,
    )
    _apply_label_change_date_validity_check(
        manifest,
        processed_dir=processed_dir,
        interim_dir=interim_dir,
    )
    _apply_source_snapshot_uniqueness_check(
        manifest,
        output_dir=output_dir,
    )
    _apply_source_snapshot_policy_check(
        manifest,
        output_dir=output_dir,
    )
    _apply_observed_label_change_match_check(
        manifest,
        processed_dir=processed_dir,
        output_dir=output_dir,
    )
    _apply_prediction_outcome_match_check(
        manifest,
        processed_dir=processed_dir,
        output_dir=output_dir,
    )
    _apply_feature_outcome_coverage_check(
        manifest,
        processed_dir=processed_dir,
    )
    _apply_metrics_prediction_match_check(
        manifest,
        output_dir=output_dir,
    )
    return manifest


def artifact_summary(manifest: pd.DataFrame) -> dict[str, int]:
    """Return aggregate readiness counts for a manifest."""
    required = manifest[manifest["required"].astype(bool)]
    missing_required = required[required["status"] == "missing"]
    return {
        "artifact_count": int(len(manifest)),
        "ready_count": int((manifest["status"] == "ready").sum()),
        "missing_required_count": int(len(missing_required)),
        "not_ready_required_count": required_not_ready_count(manifest),
        "empty_count": int((manifest["status"] == "empty").sum()),
        "schema_mismatch_count": int((manifest["status"] == "schema_mismatch").sum()),
        "unreadable_count": int((manifest["status"] == "unreadable").sum()),
    }


def required_not_ready_count(manifest: pd.DataFrame) -> int:
    """Count required artifacts that are not ready."""
    required = manifest[manifest["required"].astype(bool)]
    return int((required["status"] != "ready").sum())


def artifact_group_summary(manifest: pd.DataFrame) -> pd.DataFrame:
    """Summarize artifact readiness by handoff group."""
    if manifest.empty:
        return pd.DataFrame(columns=GROUP_SUMMARY_COLUMNS)

    frame = manifest.copy()
    frame["artifact_group"] = frame["artifact_id"].map(_artifact_group)
    rows = []
    for artifact_group, group in frame.groupby("artifact_group", sort=True):
        required = group[group["required"].map(_truthy)]
        rows.append(
            {
                "artifact_group": artifact_group,
                "artifact_count": int(len(group)),
                "ready_count": int((group["status"] == "ready").sum()),
                "missing_count": int((group["status"] == "missing").sum()),
                "empty_count": int((group["status"] == "empty").sum()),
                "schema_mismatch_count": int((group["status"] == "schema_mismatch").sum()),
                "unreadable_count": int((group["status"] == "unreadable").sum()),
                "not_ready_required_count": int((required["status"] != "ready").sum()),
                "claim_boundary": CLAIM_BOUNDARY,
            }
        )
    return pd.DataFrame(rows, columns=GROUP_SUMMARY_COLUMNS)


def write_artifact_status(
    processed_dir: Path,
    output_dir: Path,
    output_manifest_path: Path,
    interim_dir: Path | None = None,
    output_group_summary_path: Path | None = None,
) -> pd.DataFrame:
    """Write artifact status CSV and return the manifest frame."""
    manifest = build_artifact_manifest_with_interim(
        interim_dir=interim_dir,
        processed_dir=processed_dir,
        output_dir=output_dir,
    )
    output_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(output_manifest_path, index=False)
    if output_group_summary_path is not None:
        output_group_summary_path.parent.mkdir(parents=True, exist_ok=True)
        artifact_group_summary(manifest).to_csv(output_group_summary_path, index=False)
    return manifest


def _inspect_artifact(
    spec: ArtifactSpec,
    interim_dir: Path | None,
    processed_dir: Path,
    output_dir: Path,
) -> dict[str, object]:
    path = _artifact_path(
        spec,
        interim_dir=interim_dir,
        processed_dir=processed_dir,
        output_dir=output_dir,
    )
    row: dict[str, object] = {
        "artifact_id": spec.artifact_id,
        "relative_path": spec.relative_path,
        "required": spec.required,
        "exists": path.exists(),
        "status": "missing",
        "row_count": pd.NA,
        "file_count": pd.NA,
        "expected_columns": ";".join(spec.expected_columns),
        "missing_columns": "",
        "missing_value_columns": "",
        "byte_count": pd.NA,
        "sha256": pd.NA,
        "claim_boundary": CLAIM_BOUNDARY,
    }
    if not path.exists():
        return row

    _add_artifact_fingerprint(path, row)

    if spec.kind == "csv":
        return _inspect_csv(path, row, spec)
    if spec.kind == "json":
        return _inspect_json(path, row)
    return _inspect_json_dir(path, row)


def _artifact_path(
    spec: ArtifactSpec,
    interim_dir: Path | None,
    processed_dir: Path,
    output_dir: Path,
) -> Path:
    if spec.base == "interim":
        if interim_dir is None:
            raise ValueError("interim_dir is required for interim artifacts")
        base = interim_dir
    elif spec.base == "processed":
        base = processed_dir
    else:
        base = output_dir
    return base / spec.relative_path


def _artifact_group(artifact_id: object) -> str:
    artifact_id_text = str(artifact_id)
    if artifact_id_text.startswith("srlc_window_"):
        return "srlc_window"
    if artifact_id_text.startswith("interim_"):
        return "interim_evidence"
    if artifact_id_text in {"label_changes", "outcomes", "features"}:
        return "prepared_data"
    if artifact_id_text.startswith("report_"):
        return "report_tables"
    if artifact_id_text in {"evidence_cards", "evidence_card_manifest"}:
        return "evidence_cards"
    if artifact_id_text == "source_snapshots":
        return "source_provenance"
    return "pilot_outputs"


def _truthy(value: object) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes"}
    return bool(value)


def _add_artifact_fingerprint(path: Path, row: dict[str, object]) -> None:
    try:
        if path.is_dir():
            byte_count, digest = _directory_fingerprint(path)
        else:
            data = path.read_bytes()
            byte_count = len(data)
            digest = hashlib.sha256(data).hexdigest()
    except OSError:
        return
    row["byte_count"] = int(byte_count)
    row["sha256"] = digest


def _directory_fingerprint(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    byte_count = 0
    for artifact_path in sorted(path.glob("*.json")):
        data = artifact_path.read_bytes()
        relative_name = artifact_path.relative_to(path).as_posix().encode("utf-8")
        digest.update(relative_name)
        digest.update(b"\0")
        digest.update(data)
        digest.update(b"\0")
        byte_count += len(data)
    return byte_count, digest.hexdigest()


def _inspect_csv(path: Path, row: dict[str, object], spec: ArtifactSpec) -> dict[str, object]:
    try:
        frame = pd.read_csv(path)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError):
        row["status"] = "unreadable"
        return row

    row["row_count"] = int(len(frame))
    if len(frame) == 0:
        row["status"] = "empty"
        return row

    missing_columns = [column for column in spec.expected_columns if column not in frame.columns]
    if missing_columns:
        row["status"] = "schema_mismatch"
        row["missing_columns"] = ";".join(missing_columns)
        return row

    missing_value_columns = [
        column
        for column in spec.required_value_columns
        if column in frame.columns and _has_blank_values(frame[column])
    ]
    if "change_date" in frame.columns and _has_invalid_nonblank_date_values(
        frame["change_date"],
    ):
        missing_value_columns.append("change_date[invalid]")
    if "source_snapshot_date" in frame.columns and _has_invalid_nonblank_date_values(
        frame["source_snapshot_date"],
    ):
        missing_value_columns.append("source_snapshot_date[invalid]")
    if "label" in frame.columns and _has_non_binary_label_values(frame["label"]):
        missing_value_columns.append("label[binary]")
    if "risk_score" in frame.columns and _has_invalid_probability_values(frame["risk_score"]):
        missing_value_columns.append("risk_score[probability]")
    missing_value_columns.extend(_invalid_prediction_window_columns(frame))
    missing_value_columns.extend(_invalid_feature_provenance_year_columns(frame, spec))
    missing_value_columns.extend(_invalid_feature_numeric_columns(frame, spec))
    missing_value_columns.extend(_invalid_taxonomy_columns(frame, spec))
    missing_value_columns.extend(_invalid_interim_numeric_columns(frame, spec))
    duplicate_marker = _duplicate_interim_seed_key_marker(frame, spec)
    if duplicate_marker is not None:
        missing_value_columns.append(duplicate_marker)
    if spec.artifact_id in CORE_SPLIT_ARTIFACT_IDS and "split" in frame.columns:
        if _has_invalid_core_split_values(frame["split"]):
            missing_value_columns.append("split[value]")
    if spec.artifact_id == "metrics":
        missing_value_columns.extend(_invalid_metrics_count_columns(frame))
        missing_value_columns.extend(_invalid_metrics_score_columns(frame))
    if spec.artifact_id in {
        "signal_genetics_summary",
        "report_signal_genetics_conversion",
    }:
        missing_value_columns.extend(_invalid_signal_genetics_summary_columns(frame))
    if spec.artifact_id == "report_calibration_curve":
        missing_value_columns.extend(_invalid_report_calibration_curve_columns(frame))
    missing_value_columns.extend(
        f"{column}[label=1]"
        for column in spec.positive_label_required_value_columns
        if column in frame.columns and "label" in frame.columns and _has_blank_positive_label_values(
            frame,
            column,
        )
    )
    missing_value_columns.extend(_invalid_positive_label_observed_date_columns(frame))
    if _has_positive_label_observed_change_dates_outside_horizon(frame):
        missing_value_columns.append("observed_change_date[horizon,label=1]")
    if missing_value_columns:
        row["status"] = "schema_mismatch"
        row["missing_value_columns"] = ";".join(missing_value_columns)
        return row

    row["status"] = "ready"
    return row


def _has_blank_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    return bool(normalized.eq("").any())


def _has_invalid_nonblank_date_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    nonblank = normalized.ne("")
    parsed = pd.to_datetime(normalized.where(nonblank), errors="coerce")
    return bool((nonblank & parsed.isna()).any())


def _has_non_binary_label_values(labels: pd.Series) -> bool:
    normalized = labels.fillna("").astype(str).str.strip()
    parsed = pd.to_numeric(normalized, errors="coerce")
    return bool((parsed.isna() | ~parsed.isin([0, 1])).any())


def _has_invalid_probability_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    parsed = pd.to_numeric(normalized, errors="coerce")
    return not bool(parsed.between(0, 1).all())


def _has_invalid_core_split_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip().str.lower()
    return bool((normalized.eq("") | ~normalized.isin(CORE_SPLITS)).any())


def _invalid_taxonomy_columns(frame: pd.DataFrame, spec: ArtifactSpec) -> list[str]:
    if spec.artifact_id not in TAXONOMY_ARTIFACT_IDS:
        return []

    invalid_columns = []
    if "safety_domain" in frame.columns and _has_values_outside_set(
        frame["safety_domain"],
        allowed_values=SAFETY_DOMAIN_VALUES,
    ):
        invalid_columns.append("safety_domain[taxonomy]")
    if "label_section" in frame.columns and _has_values_outside_set(
        frame["label_section"],
        allowed_values=LABEL_SECTION_VALUES,
    ):
        invalid_columns.append("label_section[taxonomy]")
    return invalid_columns


def _invalid_interim_numeric_columns(frame: pd.DataFrame, spec: ArtifactSpec) -> list[str]:
    invalid_columns = []
    for column in INTERIM_NONNEGATIVE_NUMERIC_COLUMNS_BY_ARTIFACT_ID.get(spec.artifact_id, ()):
        if column in frame.columns and _has_invalid_nonnegative_numeric_values(frame[column]):
            invalid_columns.append(f"{column}[nonnegative]")
    for column in INTERIM_PROBABILITY_COLUMNS_BY_ARTIFACT_ID.get(spec.artifact_id, ()):
        if column in frame.columns and _has_invalid_probability_values(frame[column]):
            invalid_columns.append(f"{column}[probability]")
    for column in INTERIM_COUNT_COLUMNS_BY_ARTIFACT_ID.get(spec.artifact_id, ()):
        if column in frame.columns and not bool(_valid_nonnegative_integer_mask(frame[column]).all()):
            invalid_columns.append(f"{column}[count]")
    if spec.artifact_id == "interim_weak_signals" and "signal_year" in frame.columns:
        if _has_invalid_signal_year_values(frame["signal_year"]):
            invalid_columns.append("signal_year[year]")
    return invalid_columns


def _has_invalid_nonnegative_numeric_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    parsed = pd.to_numeric(normalized, errors="coerce")
    finite = parsed.notna() & parsed.ne(float("inf")) & parsed.ne(float("-inf"))
    return not bool((finite & parsed.ge(0)).all())


def _has_invalid_signal_year_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    parsed = pd.to_numeric(normalized, errors="coerce")
    valid = parsed.notna() & parsed.mod(1).eq(0) & parsed.le(INDEX_YEAR_RANGE[1])
    return not bool(valid.all())


def _duplicate_interim_seed_key_marker(frame: pd.DataFrame, spec: ArtifactSpec) -> str | None:
    rule = INTERIM_DUPLICATE_KEY_RULES.get(spec.artifact_id)
    if rule is None:
        return None

    key_columns, marker = rule
    if not set(key_columns).issubset(frame.columns):
        return None
    if frame.duplicated(list(key_columns)).any():
        return marker
    return None


def _has_values_outside_set(values: pd.Series, *, allowed_values: frozenset[str]) -> bool:
    normalized = values.fillna("").astype(str).str.strip().str.lower()
    return bool((normalized.eq("") | ~normalized.isin(allowed_values)).any())


def _invalid_prediction_window_columns(frame: pd.DataFrame) -> list[str]:
    invalid_columns = []
    if "index_year" in frame.columns and _has_invalid_integer_range_values(
        frame["index_year"],
        minimum=INDEX_YEAR_RANGE[0],
        maximum=INDEX_YEAR_RANGE[1],
    ):
        invalid_columns.append("index_year[prediction_window]")
    if "horizon_years" in frame.columns and _has_invalid_integer_range_values(
        frame["horizon_years"],
        minimum=HORIZON_YEARS_RANGE[0],
        maximum=HORIZON_YEARS_RANGE[1],
    ):
        invalid_columns.append("horizon_years[prediction_window]")
    return invalid_columns


def _invalid_feature_provenance_year_columns(
    frame: pd.DataFrame,
    spec: ArtifactSpec,
) -> list[str]:
    if spec.artifact_id != "features" or "index_year" not in frame.columns:
        return []

    invalid_columns = []
    for column in (
        "max_prior_label_change_year",
        "max_weak_signal_year",
        "max_genetics_evidence_year",
    ):
        if column in frame.columns and _has_invalid_optional_pre_index_year_values(
            frame[column],
            frame["index_year"],
        ):
            invalid_columns.append(f"{column}[pre_index]")
    return invalid_columns


def _has_invalid_optional_pre_index_year_values(
    values: pd.Series,
    index_years: pd.Series,
) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    nonblank = normalized.ne("")
    parsed_values = pd.to_numeric(normalized.where(nonblank), errors="coerce")
    parsed_index_years = pd.to_numeric(index_years, errors="coerce")
    valid = (
        parsed_values.notna()
        & parsed_values.mod(1).eq(0)
        & parsed_index_years.notna()
        & parsed_values.lt(parsed_index_years)
    )
    return bool((nonblank & ~valid).any())


def _invalid_feature_numeric_columns(frame: pd.DataFrame, spec: ArtifactSpec) -> list[str]:
    if spec.artifact_id != "features":
        return []

    invalid_columns = []
    for column in FEATURE_NONNEGATIVE_NUMERIC_COLUMNS:
        if column in frame.columns and _has_invalid_nonnegative_numeric_values(frame[column]):
            invalid_columns.append(f"{column}[nonnegative]")
    for column in FEATURE_COUNT_COLUMNS:
        if column in frame.columns and not bool(_valid_nonnegative_integer_mask(frame[column]).all()):
            invalid_columns.append(f"{column}[count]")
    for column in FEATURE_BINARY_COLUMNS:
        if column in frame.columns and _has_non_binary_label_values(frame[column]):
            invalid_columns.append(f"{column}[binary]")
    return invalid_columns


def _has_invalid_integer_range_values(
    values: pd.Series,
    *,
    minimum: int,
    maximum: int,
) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    parsed = pd.to_numeric(normalized, errors="coerce")
    valid = parsed.notna() & parsed.mod(1).eq(0) & parsed.between(minimum, maximum)
    return not bool(valid.all())


def _invalid_metrics_count_columns(frame: pd.DataFrame) -> list[str]:
    invalid_columns = []
    valid_sample_counts = pd.Series(True, index=frame.index)
    valid_positive_counts = pd.Series(True, index=frame.index)

    if "sample_count" in frame.columns:
        valid_sample_counts = _valid_nonnegative_integer_mask(frame["sample_count"])
        if not bool(valid_sample_counts.all()):
            invalid_columns.append("sample_count[count]")
    if "positive_count" in frame.columns:
        valid_positive_counts = _valid_nonnegative_integer_mask(frame["positive_count"])
        if not bool(valid_positive_counts.all()):
            invalid_columns.append("positive_count[count]")
    if {"sample_count", "positive_count"}.issubset(frame.columns):
        sample_counts = pd.to_numeric(frame["sample_count"], errors="coerce")
        positive_counts = pd.to_numeric(frame["positive_count"], errors="coerce")
        comparable = valid_sample_counts & valid_positive_counts
        if bool(comparable.any()) and not bool((positive_counts[comparable] <= sample_counts[comparable]).all()):
            invalid_columns.append("positive_count[<=sample_count]")
    return invalid_columns


def _invalid_metrics_score_columns(frame: pd.DataFrame) -> list[str]:
    invalid_columns = []
    for column in ("average_precision", "precision_at_k"):
        if column in frame.columns and _has_invalid_probability_values(frame[column]):
            invalid_columns.append(f"{column}[probability]")
    if "time_dependent_auroc" in frame.columns and _has_invalid_optional_probability_values(
        frame["time_dependent_auroc"],
    ):
        invalid_columns.append("time_dependent_auroc[probability]")
    if "number_needed_to_review" in frame.columns and _has_invalid_optional_positive_values(
        frame["number_needed_to_review"],
    ):
        invalid_columns.append("number_needed_to_review[positive]")
    if "decision_curve_net_benefit" in frame.columns and _has_invalid_optional_finite_values(
        frame["decision_curve_net_benefit"],
    ):
        invalid_columns.append("decision_curve_net_benefit[numeric]")
    return invalid_columns


def _invalid_signal_genetics_summary_columns(frame: pd.DataFrame) -> list[str]:
    invalid_columns = []
    valid_prediction_counts = pd.Series(True, index=frame.index)
    valid_future_counts = pd.Series(True, index=frame.index)

    if "evidence_group" in frame.columns and _has_values_outside_set(
        frame["evidence_group"],
        allowed_values=SIGNAL_GENETICS_EVIDENCE_GROUP_VALUES,
    ):
        invalid_columns.append("evidence_group[value]")
    if "prediction_unit_count" in frame.columns:
        valid_prediction_counts = _valid_nonnegative_integer_mask(
            frame["prediction_unit_count"],
        )
        if not bool(valid_prediction_counts.all()):
            invalid_columns.append("prediction_unit_count[count]")
    if "future_label_change_count" in frame.columns:
        valid_future_counts = _valid_nonnegative_integer_mask(
            frame["future_label_change_count"],
        )
        if not bool(valid_future_counts.all()):
            invalid_columns.append("future_label_change_count[count]")
    if {"prediction_unit_count", "future_label_change_count"}.issubset(frame.columns):
        prediction_counts = pd.to_numeric(frame["prediction_unit_count"], errors="coerce")
        future_counts = pd.to_numeric(frame["future_label_change_count"], errors="coerce")
        comparable = valid_prediction_counts & valid_future_counts
        if bool(comparable.any()) and not bool(
            (future_counts[comparable] <= prediction_counts[comparable]).all(),
        ):
            invalid_columns.append("future_label_change_count[<=prediction_unit_count]")
    if "future_label_change_rate" in frame.columns and _has_invalid_optional_probability_values(
        frame["future_label_change_rate"],
    ):
        invalid_columns.append("future_label_change_rate[probability]")
    return invalid_columns


def _invalid_report_calibration_curve_columns(frame: pd.DataFrame) -> list[str]:
    invalid_columns = _invalid_metrics_count_columns(frame)
    for column in (
        "risk_bin_lower",
        "risk_bin_upper",
        "mean_predicted_risk",
        "observed_event_rate",
    ):
        if column in frame.columns and _has_invalid_probability_values(frame[column]):
            invalid_columns.append(f"{column}[probability]")
    if {"risk_bin_lower", "risk_bin_upper"}.issubset(frame.columns):
        lower = pd.to_numeric(frame["risk_bin_lower"], errors="coerce")
        upper = pd.to_numeric(frame["risk_bin_upper"], errors="coerce")
        valid_bounds = lower.between(0, 1) & upper.between(0, 1)
        if bool(valid_bounds.any()) and not bool((lower[valid_bounds] < upper[valid_bounds]).all()):
            invalid_columns.append("risk_bin[lower<upper]")
    return invalid_columns


def _has_invalid_optional_probability_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    nonblank = normalized.ne("")
    parsed = pd.to_numeric(normalized.where(nonblank), errors="coerce")
    valid = parsed.between(0, 1)
    return bool((nonblank & ~valid).any())


def _has_invalid_optional_positive_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    nonblank = normalized.ne("")
    parsed = pd.to_numeric(normalized.where(nonblank), errors="coerce")
    valid = parsed.ge(1)
    return bool((nonblank & ~valid).any())


def _has_invalid_optional_finite_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip()
    nonblank = normalized.ne("")
    parsed = pd.to_numeric(normalized.where(nonblank), errors="coerce")
    finite = parsed.notna() & parsed.ne(float("inf")) & parsed.ne(float("-inf"))
    return bool((nonblank & ~finite).any())


def _valid_nonnegative_integer_mask(values: pd.Series) -> pd.Series:
    normalized = values.fillna("").astype(str).str.strip()
    parsed = pd.to_numeric(normalized, errors="coerce")
    return parsed.notna() & parsed.mod(1).eq(0) & parsed.ge(0)


def _has_blank_positive_label_values(frame: pd.DataFrame, column: str) -> bool:
    positive_labels = pd.to_numeric(frame["label"], errors="coerce").fillna(0).eq(1)
    if not bool(positive_labels.any()):
        return False
    return _has_blank_values(frame.loc[positive_labels, column])


def _invalid_positive_label_observed_date_columns(frame: pd.DataFrame) -> list[str]:
    if "label" not in frame.columns:
        return []

    positive_labels = pd.to_numeric(frame["label"], errors="coerce").fillna(0).eq(1)
    if not bool(positive_labels.any()):
        return []

    invalid_columns = []
    for column in ("observed_change_date", "observed_source_snapshot_date"):
        if column not in frame.columns:
            continue
        values = frame.loc[positive_labels, column].fillna("").astype(str).str.strip()
        nonblank_values = values.ne("")
        parsed_values = pd.to_datetime(
            values.where(nonblank_values),
            errors="coerce",
        )
        if bool((nonblank_values & parsed_values.isna()).any()):
            invalid_columns.append(f"{column}[invalid,label=1]")
    return invalid_columns


def _has_positive_label_observed_change_dates_outside_horizon(frame: pd.DataFrame) -> bool:
    required_columns = {"label", "observed_change_date", "index_year", "horizon_years"}
    if not required_columns.issubset(frame.columns):
        return False

    positive_labels = pd.to_numeric(frame["label"], errors="coerce").fillna(0).eq(1)
    if not bool(positive_labels.any()):
        return False

    positives = frame.loc[positive_labels]
    observed_year = pd.to_datetime(
        positives["observed_change_date"],
        errors="coerce",
    ).dt.year
    index_year = pd.to_numeric(positives["index_year"], errors="coerce")
    horizon_years = pd.to_numeric(positives["horizon_years"], errors="coerce")
    in_horizon = observed_year.between(index_year + 1, index_year + horizon_years)
    return not bool(in_horizon.fillna(False).all())


def _apply_observed_label_change_match_check(
    manifest: pd.DataFrame,
    processed_dir: Path,
    output_dir: Path,
) -> None:
    if not _artifact_is_ready(manifest, "label_changes"):
        return

    label_changes = _read_csv_if_available(processed_dir / "srlc_label_changes.csv")
    if label_changes is None:
        return

    label_change_keys = _label_change_keys(label_changes)
    label_change_snapshot_keys = _label_change_snapshot_keys(label_changes)
    if not label_change_keys:
        return

    for artifact_id, path in (
        ("outcomes", processed_dir / "outcomes.csv"),
        ("predictions", output_dir / "predictions.csv"),
    ):
        if not _artifact_is_ready(manifest, artifact_id):
            continue
        frame = _read_csv_if_available(path)
        if frame is None:
            continue
        if _has_positive_observed_change_without_label_change_match(frame, label_change_keys):
            _append_missing_value_column(
                manifest,
                artifact_id,
                "observed_label_change_match[label=1]",
            )
        if label_change_snapshot_keys and _has_positive_observed_snapshot_without_label_change_match(
            frame,
            label_change_snapshot_keys,
        ):
            _append_missing_value_column(
                manifest,
                artifact_id,
                "observed_source_snapshot_date[match,label=1]",
            )


def _artifact_is_ready(manifest: pd.DataFrame, artifact_id: str) -> bool:
    status = manifest.loc[manifest["artifact_id"] == artifact_id, "status"]
    return bool(len(status) == 1 and status.iloc[0] == "ready")


def _apply_outcome_unit_uniqueness_check(
    manifest: pd.DataFrame,
    processed_dir: Path,
) -> None:
    if not _artifact_is_ready(manifest, "outcomes"):
        return

    outcomes = _read_csv_if_available(processed_dir / "outcomes.csv")
    if outcomes is None:
        return

    key_columns = [
        "active_ingredient",
        "safety_domain",
        "label_section",
        "index_year",
        "horizon_years",
    ]
    if not set(key_columns).issubset(outcomes.columns):
        return
    if outcomes.duplicated(key_columns).any():
        _append_missing_value_column(manifest, "outcomes", "prediction_unit[duplicate]")


def _apply_label_change_uniqueness_check(
    manifest: pd.DataFrame,
    processed_dir: Path,
    interim_dir: Path | None,
) -> None:
    for artifact_id, path in _label_change_artifact_paths(processed_dir, interim_dir):
        if not _artifact_is_ready(manifest, artifact_id):
            continue

        label_changes = _read_csv_if_available(path)
        if label_changes is None:
            continue

        key_columns = [
            "active_ingredient",
            "safety_domain",
            "label_section",
            "change_date",
        ]
        if not set(key_columns).issubset(label_changes.columns):
            continue
        if label_changes.duplicated(key_columns).any():
            _append_missing_value_column(manifest, artifact_id, "label_change[duplicate]")


def _label_change_artifact_paths(
    processed_dir: Path,
    interim_dir: Path | None,
) -> list[tuple[str, Path]]:
    artifact_paths = [("label_changes", processed_dir / "srlc_label_changes.csv")]
    if interim_dir is not None:
        artifact_paths.append(
            (
                "srlc_window_label_changes",
                interim_dir / "srlc_window" / "srlc_label_changes.csv",
            )
        )
    return artifact_paths


def _apply_label_change_date_validity_check(
    manifest: pd.DataFrame,
    processed_dir: Path,
    interim_dir: Path | None,
) -> None:
    for artifact_id, path in _label_change_artifact_paths(processed_dir, interim_dir):
        if not _artifact_is_ready(manifest, artifact_id):
            continue

        label_changes = _read_csv_if_available(path)
        if label_changes is None:
            continue

        for column in ("change_date", "source_snapshot_date"):
            if column not in label_changes.columns:
                continue
            values = label_changes[column].fillna("").astype(str).str.strip()
            nonblank_values = values.ne("")
            parsed_values = pd.to_datetime(
                values.where(nonblank_values),
                errors="coerce",
            )
            if bool((nonblank_values & parsed_values.isna()).any()):
                _append_missing_value_column(manifest, artifact_id, f"{column}[invalid]")


def _apply_source_snapshot_uniqueness_check(
    manifest: pd.DataFrame,
    output_dir: Path,
) -> None:
    if not _artifact_is_ready(manifest, "source_snapshots"):
        return

    source_snapshots = _read_csv_if_available(output_dir / "source_snapshots.csv")
    if source_snapshots is None:
        return

    key_columns = ["source_name", "snapshot_date"]
    if not set(key_columns).issubset(source_snapshots.columns):
        return
    if source_snapshots.duplicated(key_columns).any():
        _append_missing_value_column(
            manifest,
            "source_snapshots",
            "source_snapshot[duplicate]",
        )


def _apply_source_snapshot_policy_check(
    manifest: pd.DataFrame,
    output_dir: Path,
) -> None:
    if not _artifact_is_ready(manifest, "source_snapshots"):
        return

    source_snapshots = _read_csv_if_available(output_dir / "source_snapshots.csv")
    if source_snapshots is None:
        return

    required_columns = {
        "source_url",
        "local_path",
        "snapshot_date",
        "time_invariant_biology",
    }
    if not required_columns.issubset(source_snapshots.columns):
        return

    source_url = source_snapshots["source_url"].fillna("").astype(str).str.strip()
    local_path = source_snapshots["local_path"].fillna("").astype(str).str.strip()
    if bool((source_url.eq("") & local_path.eq("")).any()):
        _append_missing_value_column(
            manifest,
            "source_snapshots",
            "source_location[url_or_local_path]",
        )

    if _has_invalid_boolean_values(source_snapshots["time_invariant_biology"]):
        _append_missing_value_column(
            manifest,
            "source_snapshots",
            "time_invariant_biology[boolean]",
        )

    time_invariant = source_snapshots["time_invariant_biology"].map(_truthy)
    snapshot_date = source_snapshots["snapshot_date"].fillna("").astype(str).str.strip()
    if bool((snapshot_date.eq("") & ~time_invariant).any()):
        _append_missing_value_column(
            manifest,
            "source_snapshots",
            "snapshot_date[time_varying]",
        )
    nonblank_snapshot_date = snapshot_date.ne("")
    parsed_snapshot_date = pd.to_datetime(
        snapshot_date.where(nonblank_snapshot_date),
        errors="coerce",
    )
    if bool((nonblank_snapshot_date & parsed_snapshot_date.isna()).any()):
        _append_missing_value_column(
            manifest,
            "source_snapshots",
            "snapshot_date[invalid]",
        )


def _read_csv_if_available(path: Path) -> pd.DataFrame | None:
    try:
        return pd.read_csv(path)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return None


def _has_invalid_boolean_values(values: pd.Series) -> bool:
    normalized = values.fillna("").astype(str).str.strip().str.lower()
    return bool((normalized.eq("") | ~normalized.isin(BOOLEAN_TEXT_VALUES)).any())


def _label_change_keys(label_changes: pd.DataFrame) -> set[tuple[str, str, str, str]]:
    required_columns = {"active_ingredient", "safety_domain", "label_section", "change_date"}
    if not required_columns.issubset(label_changes.columns):
        return set()
    frame = label_changes.copy()
    frame["change_date"] = _date_series_to_iso(frame["change_date"])
    frame = frame.dropna(subset=["change_date"])
    return {
        (
            _normalized_key_value(row.active_ingredient),
            _normalized_key_value(row.safety_domain),
            _normalized_key_value(row.label_section),
            str(row.change_date),
        )
        for row in frame.itertuples(index=False)
    }


def _label_change_snapshot_keys(
    label_changes: pd.DataFrame,
) -> set[tuple[str, str, str, str, str]]:
    required_columns = {
        "active_ingredient",
        "safety_domain",
        "label_section",
        "change_date",
        "source_snapshot_date",
    }
    if not required_columns.issubset(label_changes.columns):
        return set()
    frame = label_changes.copy()
    frame["change_date"] = _date_series_to_iso(frame["change_date"])
    frame["source_snapshot_date"] = _date_series_to_iso(frame["source_snapshot_date"])
    frame = frame.dropna(subset=["change_date", "source_snapshot_date"])
    return {
        (
            _normalized_key_value(row.active_ingredient),
            _normalized_key_value(row.safety_domain),
            _normalized_key_value(row.label_section),
            str(row.change_date),
            str(row.source_snapshot_date),
        )
        for row in frame.itertuples(index=False)
    }


def _has_positive_observed_change_without_label_change_match(
    frame: pd.DataFrame,
    label_change_keys: set[tuple[str, str, str, str]],
) -> bool:
    required_columns = {
        "active_ingredient",
        "safety_domain",
        "label_section",
        "label",
        "observed_change_date",
    }
    if not required_columns.issubset(frame.columns):
        return False

    positive_labels = pd.to_numeric(frame["label"], errors="coerce").fillna(0).eq(1)
    if not bool(positive_labels.any()):
        return False

    positives = frame.loc[positive_labels].copy()
    positives["observed_change_date"] = _date_series_to_iso(positives["observed_change_date"])
    positives = positives.dropna(subset=["observed_change_date"])
    observed_keys = {
        (
            _normalized_key_value(row.active_ingredient),
            _normalized_key_value(row.safety_domain),
            _normalized_key_value(row.label_section),
            str(row.observed_change_date),
        )
        for row in positives.itertuples(index=False)
    }
    return not observed_keys.issubset(label_change_keys)


def _has_positive_observed_snapshot_without_label_change_match(
    frame: pd.DataFrame,
    label_change_snapshot_keys: set[tuple[str, str, str, str, str]],
) -> bool:
    required_columns = {
        "active_ingredient",
        "safety_domain",
        "label_section",
        "label",
        "observed_change_date",
        "observed_source_snapshot_date",
    }
    if not required_columns.issubset(frame.columns):
        return False

    positive_labels = pd.to_numeric(frame["label"], errors="coerce").fillna(0).eq(1)
    if not bool(positive_labels.any()):
        return False

    positives = frame.loc[positive_labels].copy()
    positives["observed_change_date"] = _date_series_to_iso(positives["observed_change_date"])
    positives["observed_source_snapshot_date"] = _date_series_to_iso(
        positives["observed_source_snapshot_date"]
    )
    positives = positives.dropna(subset=["observed_change_date", "observed_source_snapshot_date"])
    observed_keys = {
        (
            _normalized_key_value(row.active_ingredient),
            _normalized_key_value(row.safety_domain),
            _normalized_key_value(row.label_section),
            str(row.observed_change_date),
            str(row.observed_source_snapshot_date),
        )
        for row in positives.itertuples(index=False)
    }
    return not observed_keys.issubset(label_change_snapshot_keys)


def _date_series_to_iso(values: pd.Series) -> pd.Series:
    return pd.to_datetime(values, errors="coerce").dt.strftime("%Y-%m-%d")


def _normalized_key_value(value: object) -> str:
    return str(value).strip().lower()


def _append_missing_value_column(
    manifest: pd.DataFrame,
    artifact_id: str,
    missing_value_column: str,
) -> None:
    row_mask = manifest["artifact_id"] == artifact_id
    if not bool(row_mask.any()):
        return

    current_value = manifest.loc[row_mask, "missing_value_columns"].iloc[0]
    current_values = [
        value
        for value in str(current_value).split(";")
        if value and value.lower() != "nan" and value != "<NA>"
    ]
    if missing_value_column not in current_values:
        current_values.append(missing_value_column)
    manifest.loc[row_mask, "missing_value_columns"] = ";".join(current_values)
    manifest.loc[row_mask, "status"] = "schema_mismatch"


def _apply_prediction_outcome_match_check(
    manifest: pd.DataFrame,
    processed_dir: Path,
    output_dir: Path,
) -> None:
    if not _artifact_is_ready(manifest, "outcomes") or not _artifact_is_ready(
        manifest,
        "predictions",
    ):
        return

    outcomes = _read_csv_if_available(processed_dir / "outcomes.csv")
    predictions = _read_csv_if_available(output_dir / "predictions.csv")
    if outcomes is None or predictions is None:
        return

    for mismatch in _prediction_outcome_mismatch_columns(predictions, outcomes):
        _append_missing_value_column(manifest, "predictions", f"outcome_match[{mismatch}]")
    for mismatch in _prediction_outcome_coverage_mismatch_columns(predictions, outcomes):
        _append_missing_value_column(manifest, "predictions", f"outcome_coverage[{mismatch}]")


def _prediction_outcome_mismatch_columns(
    predictions: pd.DataFrame,
    outcomes: pd.DataFrame,
) -> set[str]:
    key_columns = (
        "active_ingredient",
        "safety_domain",
        "label_section",
        "index_year",
        "horizon_years",
    )
    comparison_columns = (
        "split",
        "label",
        "observed_change_date",
        "observed_source_snapshot_date",
    )
    required_columns = set(key_columns).union(comparison_columns)
    if not required_columns.issubset(predictions.columns) or not required_columns.issubset(
        outcomes.columns
    ):
        return set()

    outcome_rows = {
        _unit_key(row, key_columns): row
        for row in outcomes.itertuples(index=False)
    }
    mismatches: set[str] = set()
    for prediction in predictions.itertuples(index=False):
        outcome = outcome_rows.get(_unit_key(prediction, key_columns))
        if outcome is None:
            mismatches.add("unit")
            continue
        for column in comparison_columns:
            if _comparison_value(prediction, column) != _comparison_value(outcome, column):
                mismatches.add(column)
    return mismatches


def _prediction_outcome_coverage_mismatch_columns(
    predictions: pd.DataFrame,
    outcomes: pd.DataFrame,
) -> set[str]:
    key_columns = (
        "active_ingredient",
        "safety_domain",
        "label_section",
        "index_year",
        "horizon_years",
    )
    required_columns = {"model_variant", *key_columns}
    if not required_columns.issubset(predictions.columns) or not set(key_columns).issubset(
        outcomes.columns
    ):
        return set()

    expected_outcomes = outcomes
    if "split" in expected_outcomes.columns:
        expected_outcomes = expected_outcomes[
            expected_outcomes["split"].astype(str).str.lower() != "train"
        ]
    outcome_keys = {
        _unit_key(row, key_columns)
        for row in expected_outcomes.itertuples(index=False)
    }
    if not outcome_keys:
        return set()

    mismatches: set[str] = set()
    for _, variant_rows in predictions.groupby("model_variant", dropna=False):
        if variant_rows.duplicated(list(key_columns)).any():
            mismatches.add("unit")
        prediction_keys = {
            _unit_key(row, key_columns)
            for row in variant_rows.itertuples(index=False)
        }
        if prediction_keys != outcome_keys:
            mismatches.add("unit")
    return mismatches


def _apply_feature_outcome_coverage_check(
    manifest: pd.DataFrame,
    processed_dir: Path,
) -> None:
    if not _artifact_is_ready(manifest, "outcomes") or not _artifact_is_ready(manifest, "features"):
        return

    outcomes = _read_csv_if_available(processed_dir / "outcomes.csv")
    features = _read_csv_if_available(processed_dir / "features.csv")
    if outcomes is None or features is None:
        return

    for mismatch in _feature_outcome_coverage_mismatch_columns(features, outcomes):
        _append_missing_value_column(manifest, "features", f"outcome_coverage[{mismatch}]")


def _feature_outcome_coverage_mismatch_columns(
    features: pd.DataFrame,
    outcomes: pd.DataFrame,
) -> set[str]:
    key_columns = (
        "active_ingredient",
        "safety_domain",
        "label_section",
        "index_year",
        "horizon_years",
    )
    if not set(key_columns).issubset(features.columns) or not set(key_columns).issubset(
        outcomes.columns
    ):
        return set()

    if features.duplicated(list(key_columns)).any():
        return {"unit"}

    feature_keys = {
        _unit_key(row, key_columns)
        for row in features.itertuples(index=False)
    }
    outcome_keys = {
        _unit_key(row, key_columns)
        for row in outcomes.itertuples(index=False)
    }
    if feature_keys != outcome_keys:
        return {"unit"}
    return set()


def _apply_metrics_prediction_match_check(
    manifest: pd.DataFrame,
    output_dir: Path,
) -> None:
    if not _artifact_is_ready(manifest, "metrics") or not _artifact_is_ready(
        manifest,
        "predictions",
    ):
        return

    metrics = _read_csv_if_available(output_dir / "metrics.csv")
    predictions = _read_csv_if_available(output_dir / "predictions.csv")
    if metrics is None or predictions is None:
        return

    for mismatch in _metrics_prediction_mismatch_columns(metrics, predictions):
        _append_missing_value_column(manifest, "metrics", f"prediction_match[{mismatch}]")


def _metrics_prediction_mismatch_columns(
    metrics: pd.DataFrame,
    predictions: pd.DataFrame,
) -> set[str]:
    required_metric_columns = {"model_variant", "split", "sample_count", "positive_count"}
    required_prediction_columns = {"model_variant", "split", "label"}
    if not required_metric_columns.issubset(metrics.columns) or not required_prediction_columns.issubset(
        predictions.columns
    ):
        return set()

    expected_counts = (
        predictions.assign(label=pd.to_numeric(predictions["label"], errors="coerce").fillna(0))
        .groupby(["model_variant", "split"], dropna=False)
        .agg(sample_count=("label", "size"), positive_count=("label", "sum"))
    )
    expected_by_key = {
        key: row
        for key, row in expected_counts.iterrows()
    }

    mismatches: set[str] = set()
    if metrics.duplicated(["model_variant", "split"]).any():
        mismatches.add("model_split")

    metric_keys = set()
    for _, row in metrics.iterrows():
        key = (row["model_variant"], row["split"])
        metric_keys.add(key)
        expected = expected_by_key.get(key)
        if expected is None:
            mismatches.add("model_split")
            continue
        if _integer_count_value(row["sample_count"]) != int(expected["sample_count"]):
            mismatches.add("sample_count")
        if _integer_count_value(row["positive_count"]) != int(expected["positive_count"]):
            mismatches.add("positive_count")

    if set(expected_by_key).difference(metric_keys):
        mismatches.add("model_split")
    return mismatches


def _integer_count_value(value: object) -> int | None:
    numeric_value = pd.to_numeric(value, errors="coerce")
    if pd.isna(numeric_value):
        return None
    return int(numeric_value)


def _unit_key(row: object, key_columns: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(_comparison_value(row, column) for column in key_columns)


def _comparison_value(row: object, column: str) -> str:
    value = getattr(row, column)
    if column in {"active_ingredient", "safety_domain", "label_section", "split"}:
        return _normalized_key_value(value)
    if column in {"index_year", "horizon_years", "label"}:
        numeric_value = pd.to_numeric(value, errors="coerce")
        if pd.isna(numeric_value):
            return ""
        return str(int(numeric_value))
    if column in {"observed_change_date", "observed_source_snapshot_date"}:
        return _date_value_to_iso_or_blank(value)
    return str(value).strip()


def _date_value_to_iso_or_blank(value: object) -> str:
    if value is None or pd.isna(value) or str(value).strip() == "":
        return ""
    parsed = pd.to_datetime(value, errors="coerce")
    if pd.isna(parsed):
        return ""
    return parsed.strftime("%Y-%m-%d")


def _inspect_json(path: Path, row: dict[str, object]) -> dict[str, object]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        row["status"] = "unreadable"
        return row

    row["row_count"] = 1 if payload else 0
    row["status"] = "ready" if payload else "empty"
    return row


def _inspect_json_dir(path: Path, row: dict[str, object]) -> dict[str, object]:
    if not path.is_dir():
        row["status"] = "unreadable"
        return row

    file_count = len(list(path.glob("*.json")))
    row["file_count"] = int(file_count)
    row["status"] = "ready" if file_count > 0 else "empty"
    return row
