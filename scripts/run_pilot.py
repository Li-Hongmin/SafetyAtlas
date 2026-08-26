#!/usr/bin/env python3
"""Run or validate the SafetyAtlas cardio-hepato-renal pilot."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from pandas.api.types import is_numeric_dtype

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.evaluation.metrics import evaluate_binary_ranking  # noqa: E402
from safetyatlas.evaluation.metrics import median_lead_time_years  # noqa: E402
from safetyatlas.features.common import UNIT_KEY_COLUMNS  # noqa: E402
from safetyatlas.models.logistic_hazard import fit_logistic_baseline  # noqa: E402
from safetyatlas.models.logistic_hazard import predict_risk_scores  # noqa: E402
from safetyatlas.source_registry import load_source_snapshots  # noqa: E402


CONFOUNDER_FEATURE_COLUMNS = [
    "therapeutic_class",
    "indication",
    "drug_age_years",
    "label_length_chars",
]

MODEL_VARIANTS = {
    "label_history": [
        "prior_domain_label_change_count",
        "prior_section_label_change_count",
        "prior_any_label_change_count",
        "has_prior_domain_label_change",
    ],
    "therapeutic_class": ["therapeutic_class"],
    "confounder_adjusted": CONFOUNDER_FEATURE_COLUMNS,
    "target": ["target_count", "target_evidence_count"],
    "bulk_tissue": ["bulk_tissue_exposure_score", "implicated_tissue_count"],
    "cell_type": ["cell_type_exposure_score", "implicated_cell_type_count"],
    "cell_type_normalized": [
        "cell_type_exposed_target_count",
        "cell_type_exposure_mean_per_target",
        "cell_type_exposure_mean_per_cell_type",
        "cell_type_exposure_max_score",
    ],
    "genetics": ["genetics_support_score", "genetics_supported_target_count"],
    "weak_signal": [
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
    ],
    "mechanism_evidence": [
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposure_score",
        "implicated_cell_type_count",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
    ],
    "mechanism_evidence_normalized": [
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposed_target_count",
        "cell_type_exposure_mean_per_target",
        "cell_type_exposure_mean_per_cell_type",
        "cell_type_exposure_max_score",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
    ],
    "label_history_adjusted": [
        "prior_domain_label_change_count",
        "prior_section_label_change_count",
        "prior_any_label_change_count",
        "has_prior_domain_label_change",
        *CONFOUNDER_FEATURE_COLUMNS,
    ],
    "mechanism_evidence_adjusted": [
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposure_score",
        "implicated_cell_type_count",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
        *CONFOUNDER_FEATURE_COLUMNS,
    ],
    "mechanism_evidence_normalized_adjusted": [
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposed_target_count",
        "cell_type_exposure_mean_per_target",
        "cell_type_exposure_mean_per_cell_type",
        "cell_type_exposure_max_score",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
        *CONFOUNDER_FEATURE_COLUMNS,
    ],
    "full_evidence": [
        "prior_domain_label_change_count",
        "prior_section_label_change_count",
        "prior_any_label_change_count",
        "has_prior_domain_label_change",
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposure_score",
        "implicated_cell_type_count",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
    ],
    "full_evidence_adjusted": [
        "prior_domain_label_change_count",
        "prior_section_label_change_count",
        "prior_any_label_change_count",
        "has_prior_domain_label_change",
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposure_score",
        "implicated_cell_type_count",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
        *CONFOUNDER_FEATURE_COLUMNS,
    ],
    "full_evidence_normalized": [
        "prior_domain_label_change_count",
        "prior_section_label_change_count",
        "prior_any_label_change_count",
        "has_prior_domain_label_change",
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposed_target_count",
        "cell_type_exposure_mean_per_target",
        "cell_type_exposure_mean_per_cell_type",
        "cell_type_exposure_max_score",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
    ],
    "full_evidence_normalized_adjusted": [
        "prior_domain_label_change_count",
        "prior_section_label_change_count",
        "prior_any_label_change_count",
        "has_prior_domain_label_change",
        "target_count",
        "target_evidence_count",
        "bulk_tissue_exposure_score",
        "implicated_tissue_count",
        "cell_type_exposed_target_count",
        "cell_type_exposure_mean_per_target",
        "cell_type_exposure_mean_per_cell_type",
        "cell_type_exposure_max_score",
        "genetics_support_score",
        "genetics_supported_target_count",
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
        *CONFOUNDER_FEATURE_COLUMNS,
    ],
}


def load_config(config_path: Path) -> dict[str, Any]:
    """Load a pilot YAML config."""
    with config_path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def dry_run_summary(config_path: Path) -> dict[str, Any]:
    """Validate config structure without requiring external prepared data."""
    config = load_config(config_path)
    sources = load_source_snapshots(config_path)
    safety_domains = sorted(config.get("safety_domains", {}).keys())
    horizons = config.get("prediction", {}).get("horizons_years", [])

    if not safety_domains:
        raise ValueError("config must define safety_domains")
    if not horizons:
        raise ValueError("config must define prediction.horizons_years")

    return {
        "dry_run": True,
        "project": config.get("project", {}).get("name"),
        "pilot": config.get("project", {}).get("pilot"),
        "source_count": len(sources),
        "safety_domains": safety_domains,
        "horizons_years": horizons,
    }


def run_prepared_pilot(
    config_path: Path,
    prepared_dir: Path,
    output_dir: Path,
) -> dict[str, Path]:
    """Train baseline variants from prepared endpoint and feature tables."""
    dry_run_summary(config_path)
    outcomes_path = prepared_dir / "outcomes.csv"
    features_path = prepared_dir / "features.csv"
    if not outcomes_path.exists():
        raise FileNotFoundError(f"missing prepared outcomes table: {outcomes_path}")
    if not features_path.exists():
        raise FileNotFoundError(f"missing prepared features table: {features_path}")

    outcomes = pd.read_csv(outcomes_path)
    features = pd.read_csv(features_path)
    _validate_prepared_columns(outcomes, features)

    data = outcomes.merge(features, on=UNIT_KEY_COLUMNS, how="left")
    data["split"] = data["split"].astype(str)
    train = data[data["split"] == "train"]
    eval_splits = [split for split in sorted(data["split"].unique()) if split != "train"]
    if train.empty:
        raise ValueError("outcomes.csv must contain split == 'train'")
    if not eval_splits:
        raise ValueError("outcomes.csv must contain at least one non-train split")

    metric_rows: list[dict[str, Any]] = []
    prediction_frames: list[pd.DataFrame] = []
    for variant_name, columns in MODEL_VARIANTS.items():
        if not set(columns).issubset(data.columns):
            continue
        train_x = _model_matrix(train, columns)
        model = fit_logistic_baseline(train_x, train["label"].to_numpy(dtype=int))
        for split in eval_splits:
            evaluation = data[data["split"] == split].copy()
            evaluation_x = _model_matrix(evaluation, columns).reindex(
                columns=train_x.columns,
                fill_value=0,
            )
            scores = predict_risk_scores(model, evaluation_x)
            metrics = evaluate_binary_ranking(
                evaluation["label"].to_numpy(dtype=int),
                scores,
                top_k=min(10, len(evaluation)),
            )
            metrics["median_lead_time_years"] = median_lead_time_years(
                evaluation["label"].to_numpy(dtype=int),
                _observed_change_dates(evaluation),
                evaluation["index_year"],
            )
            predictions = evaluation[_prediction_metadata_columns(evaluation)].copy()
            predictions["model_variant"] = variant_name
            predictions["risk_score"] = scores
            prediction_frames.append(predictions)
            metric_rows.append(
                {
                    "model_variant": variant_name,
                    "split": split,
                    "n": len(evaluation),
                    "sample_count": len(evaluation),
                    "positive_count": int(evaluation["label"].sum()),
                    **metrics,
                }
            )

    if not metric_rows:
        raise ValueError("no model variants could be trained from features.csv")

    output_dir.mkdir(parents=True, exist_ok=True)
    metrics_path = output_dir / "metrics.csv"
    pd.DataFrame(metric_rows).to_csv(metrics_path, index=False)
    predictions_path = output_dir / "predictions.csv"
    prediction_table = pd.concat(prediction_frames, ignore_index=True)
    rank_tiebreak_columns = [
        column for column in UNIT_KEY_COLUMNS if column in prediction_table.columns
    ]
    prediction_table = prediction_table.sort_values(
        ["model_variant", "split", "risk_score", *rank_tiebreak_columns],
        ascending=[True, True, False, *([True] * len(rank_tiebreak_columns))],
        kind="stable",
    ).reset_index(drop=True)
    prediction_table["rank_within_model_split"] = (
        prediction_table.groupby(["model_variant", "split"]).cumcount() + 1
    )
    prediction_table[_prediction_output_columns(prediction_table)].to_csv(
        predictions_path, index=False
    )
    return {"metrics_path": metrics_path, "predictions_path": predictions_path}


def _prediction_metadata_columns(frame: pd.DataFrame) -> list[str]:
    optional_columns = [
        "observed_change_date",
        "observed_evidence_url",
        "observed_source_snapshot_date",
        "endpoint_name",
    ]
    return UNIT_KEY_COLUMNS + [
        "split",
        "label",
        *[column for column in optional_columns if column in frame.columns],
    ]


def _prediction_output_columns(frame: pd.DataFrame) -> list[str]:
    ordered = [
        "model_variant",
        "split",
        "rank_within_model_split",
        *UNIT_KEY_COLUMNS,
        "label",
        "risk_score",
        "observed_change_date",
        "observed_evidence_url",
        "observed_source_snapshot_date",
        "endpoint_name",
    ]
    return [column for column in ordered if column in frame.columns]


def _observed_change_dates(frame: pd.DataFrame) -> pd.Series:
    if "observed_change_date" in frame:
        return frame["observed_change_date"]
    return pd.Series([pd.NA] * len(frame), index=frame.index)


def _model_matrix(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    matrix = frame[columns].copy()
    categorical_columns = [
        column
        for column in columns
        if not is_numeric_dtype(matrix[column])
    ]
    if categorical_columns:
        matrix[categorical_columns] = matrix[categorical_columns].fillna("").astype(str)
        matrix = pd.get_dummies(matrix, columns=categorical_columns)
    return matrix.fillna(0).astype(float)


def _validate_prepared_columns(outcomes: pd.DataFrame, features: pd.DataFrame) -> None:
    required_outcome_columns = set(UNIT_KEY_COLUMNS + ["split", "label"])
    missing_outcome_columns = required_outcome_columns.difference(outcomes.columns)
    if missing_outcome_columns:
        raise ValueError(f"outcomes.csv missing columns: {sorted(missing_outcome_columns)}")

    missing_feature_keys = set(UNIT_KEY_COLUMNS).difference(features.columns)
    if missing_feature_keys:
        raise ValueError(f"features.csv missing unit key columns: {sorted(missing_feature_keys)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--prepared-dir", type=Path, default=Path("data/processed/pilot"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/pilot"))
    args = parser.parse_args()

    if args.dry_run:
        print(json.dumps(dry_run_summary(args.config), indent=2, sort_keys=True))
        return 0

    output_paths = run_prepared_pilot(args.config, args.prepared_dir, args.output_dir)
    print(
        json.dumps(
            {key: str(value) for key, value in output_paths.items()},
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
