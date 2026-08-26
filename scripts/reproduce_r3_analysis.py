#!/usr/bin/env python3
"""Reproduce the SafetyAtlas R3 analyses from packaged prepared data."""

from __future__ import annotations

import argparse
import gc
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score


UNIT_KEYS = [
    "active_ingredient",
    "safety_domain",
    "label_section",
    "index_year",
    "horizon_years",
]
PREDICTION_COLUMNS = [
    "model_variant",
    "split",
    *UNIT_KEYS,
    "label",
    "risk_score",
    "observed_change_date",
]
SUMMARY_MODELS = ["label_history", "mechanism_evidence", "full_evidence"]
BOOTSTRAP_SEED = 20260633
BOOTSTRAP_REPS = 1000

LABEL_HISTORY = [
    "prior_domain_label_change_count",
    "prior_section_label_change_count",
    "prior_any_label_change_count",
    "has_prior_domain_label_change",
]
EVIDENCE_SOURCES = {
    "target": ["target_count", "target_evidence_count"],
    "bulk_tissue": ["bulk_tissue_exposure_score", "implicated_tissue_count"],
    "cell_type": ["cell_type_exposure_score", "implicated_cell_type_count"],
    "genetics": ["genetics_support_score", "genetics_supported_target_count"],
    "weak_signal": [
        "weak_signal_score",
        "weak_signal_event_count",
        "weak_signal_report_count",
    ],
}
BIOLOGY = [
    column
    for name, columns in EVIDENCE_SOURCES.items()
    if name != "weak_signal"
    for column in columns
]
PHARMACOVIGILANCE = EVIDENCE_SOURCES["weak_signal"]


@dataclass(frozen=True)
class RunSpec:
    name: str
    prepared: str
    output: str
    summary_file: str
    models: tuple[str, ...]
    horizon_style: str
    include_root_prevalence: bool


RUNS = (
    RunSpec(
        name="case_enriched",
        prepared="data/processed/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched",
        output="outputs/pilot/srlc_range_2016-01-01_2025-12-31_deduplicated_case_enriched",
        summary_file="corrected_recalculation_summary.json",
        models=("label_history", "full_evidence"),
        horizon_style="nested",
        include_root_prevalence=True,
    ),
    RunSpec(
        name="approval_filtered_event",
        prepared="data/processed/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025",
        output="outputs/pilot/drugs_at_fda_eligible_srlc_event_cohort_through_2025",
        summary_file="corrected_recalculation_summary.json",
        models=("label_history", "full_evidence"),
        horizon_style="direct",
        include_root_prevalence=False,
    ),
    RunSpec(
        name="primary",
        prepared="data/processed/pilot/drugs_at_fda_2026-07-29_srlc_through_2025",
        output="outputs/pilot/drugs_at_fda_2026-07-29_srlc_through_2025_full_evidence",
        summary_file="corrected_recalculation_summary.json",
        models=tuple(SUMMARY_MODELS),
        horizon_style="direct",
        include_root_prevalence=True,
    ),
    RunSpec(
        name="one_year_gap",
        prepared="data/processed/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025",
        output="outputs/pilot/drugs_at_fda_2026-07-29_strict_temporal_test_through_2025",
        summary_file="strict_temporal_recalculation_summary.json",
        models=tuple(SUMMARY_MODELS),
        horizon_style="direct",
        include_root_prevalence=False,
    ),
)


def metric_pair(labels: pd.Series, scores: pd.Series, weights: np.ndarray | None = None) -> dict:
    return {
        "auroc": float(roc_auc_score(labels, scores, sample_weight=weights)),
        "ap": float(average_precision_score(labels, scores, sample_weight=weights)),
    }


def metric_difference(
    frame: pd.DataFrame,
    baseline: str,
    candidate: str,
    weights: np.ndarray | None = None,
) -> dict:
    first = metric_pair(frame["label"], frame[baseline], weights)
    second = metric_pair(frame["label"], frame[candidate], weights)
    return {key: second[key] - first[key] for key in first}


def bootstrap_differences(
    frame: pd.DataFrame,
    contrasts: dict[str, tuple[str, str]],
    *,
    seed: int,
    reps: int,
) -> dict[str, dict]:
    ingredients = np.array(sorted(frame["active_ingredient"].unique()))
    ingredient_codes = {value: index for index, value in enumerate(ingredients)}
    row_codes = frame["active_ingredient"].map(ingredient_codes).to_numpy()
    rng = np.random.default_rng(seed)
    draws = {name: [] for name in contrasts}

    for rep in range(reps):
        sampled = rng.integers(0, len(ingredients), len(ingredients))
        counts = np.bincount(sampled, minlength=len(ingredients))
        weights = counts[row_codes]
        for name, (baseline, candidate) in contrasts.items():
            draws[name].append(metric_difference(frame, baseline, candidate, weights))
        if reps >= 100 and (rep + 1) % 100 == 0:
            print(f"bootstrap {rep + 1}/{reps}", flush=True)

    result = {}
    for name, values in draws.items():
        table = pd.DataFrame(values)
        result[name] = {
            metric: {
                "reps": reps,
                "lower": float(table[metric].quantile(0.025)),
                "upper": float(table[metric].quantile(0.975)),
            }
            for metric in ("auroc", "ap")
        }
    return result


def read_prediction_subset(path: Path, models: tuple[str, ...]) -> pd.DataFrame:
    parts = []
    for chunk in pd.read_csv(path, usecols=PREDICTION_COLUMNS, chunksize=500_000):
        selected = chunk[chunk["model_variant"].isin(models) & chunk["split"].eq("test")]
        if not selected.empty:
            parts.append(selected)
    if not parts:
        raise ValueError(f"no requested test predictions in {path}")
    return pd.concat(parts, ignore_index=True)


def prediction_wide(predictions: pd.DataFrame, models: tuple[str, ...]) -> pd.DataFrame:
    keys = [*UNIT_KEYS, "label"]
    wide = predictions.pivot(index=keys, columns="model_variant", values="risk_score").reset_index()
    missing = set(models).difference(wide.columns)
    if missing:
        raise ValueError(f"predictions missing models: {sorted(missing)}")
    return wide


def topk_by_horizon(predictions: pd.DataFrame) -> dict:
    result: dict[str, dict] = {}
    for horizon, horizon_frame in predictions.groupby("horizon_years"):
        horizon_key = str(int(horizon))
        result[horizon_key] = {}
        for model, model_frame in horizon_frame.groupby("model_variant"):
            ordered = model_frame.sort_values(
                ["risk_score", "active_ingredient", "safety_domain", "label_section", "index_year"],
                ascending=[False, True, True, True, True],
                kind="stable",
            )
            result[horizon_key][model] = {
                str(k): {
                    "tp": int(ordered.head(k)["label"].sum()),
                    "precision": float(ordered.head(k)["label"].mean()),
                }
                for k in (10, 50, 100)
            }
    return result


def horizon_metrics(predictions: pd.DataFrame, style: str) -> dict:
    result: dict[str, dict] = {}
    for horizon, horizon_frame in predictions.groupby("horizon_years"):
        horizon_key = str(int(horizon))
        models = {}
        for model, model_frame in horizon_frame.groupby("model_variant"):
            values = metric_pair(model_frame["label"], model_frame["risk_score"])
            models[model] = {
                "rows": len(model_frame),
                "positives": int(model_frame["label"].sum()),
                "prevalence": float(model_frame["label"].mean()),
                **values,
            }
        if style == "nested":
            first = next(iter(models.values()))
            result[horizon_key] = {
                "rows": first["rows"],
                "positives": first["positives"],
                "prevalence": first["prevalence"],
                "models": {
                    model: {"auroc": values["auroc"], "ap": values["ap"]}
                    for model, values in models.items()
                },
            }
        else:
            result[horizon_key] = models
    return result


def summarize_prediction_run(
    root: Path,
    spec: RunSpec,
    *,
    seed: int,
    reps: int,
) -> pd.DataFrame:
    output = root / spec.output
    predictions = read_prediction_subset(output / "predictions.csv", spec.models)
    wide = prediction_wide(predictions, spec.models)
    contrasts = {"candidate_minus_history": ("label_history", "full_evidence")}
    bootstrap = bootstrap_differences(wide, contrasts, seed=seed, reps=reps)

    summary: dict = {
        "rows": len(wide),
        "ingredients": int(wide["active_ingredient"].nunique()),
        "positives": int(wide["label"].sum()),
        "models": {
            model: metric_pair(wide["label"], wide[model]) for model in spec.models
        },
        "difference": metric_difference(wide, "label_history", "full_evidence"),
        "bootstrap": bootstrap["candidate_minus_history"],
        "horizons": horizon_metrics(predictions, spec.horizon_style),
        "topk_by_horizon": topk_by_horizon(predictions),
    }
    if spec.include_root_prevalence:
        summary["prevalence"] = float(wide["label"].mean())
    write_json(output / spec.summary_file, summary)
    del predictions
    gc.collect()
    return wide


def load_prepared(root: Path, prepared: str) -> pd.DataFrame:
    prepared_path = root / prepared
    feature_columns = sorted(
        set(LABEL_HISTORY).union(
            column for columns in EVIDENCE_SOURCES.values() for column in columns
        )
    )
    features = pd.read_csv(
        prepared_path / "features.csv",
        usecols=[*UNIT_KEYS, *feature_columns],
    )
    outcomes = pd.read_csv(
        prepared_path / "outcomes.csv",
        usecols=[*UNIT_KEYS, "split", "label"],
    )
    return outcomes.merge(features, on=UNIT_KEYS, how="left", validate="one_to_one")


def fit_scores(train: pd.DataFrame, test: pd.DataFrame, columns: list[str]) -> tuple[np.ndarray, object]:
    model = LogisticRegression(
        class_weight="balanced",
        solver="liblinear",
        random_state=0,
        max_iter=5000,
    )
    model.fit(train[columns], train["label"])
    return model.predict_proba(test[columns])[:, 1], model


def add_presence_columns(data: pd.DataFrame) -> None:
    for name, columns in EVIDENCE_SOURCES.items():
        numeric = data[columns].apply(pd.to_numeric, errors="coerce").fillna(0)
        data[f"has_{name}"] = numeric.abs().sum(axis=1).gt(0).astype(int)


def write_presence_controls(root: Path, data: pd.DataFrame) -> None:
    source_sets = {
        "evidence_presence_nonhistory": list(EVIDENCE_SOURCES),
        "evidence_presence_target_pv": ["target", "weak_signal"],
        "label_history_presence": ["label_history"],
        "all_presence_including_history": ["label_history", *EVIDENCE_SOURCES],
    }
    data["has_label_history"] = (
        data[LABEL_HISTORY].apply(pd.to_numeric, errors="coerce").fillna(0).abs().sum(axis=1).gt(0)
    ).astype(int)
    train = data[data["split"].eq("train")]
    test = data[data["split"].eq("test")]
    result = {}
    for output_name, source_names in source_sets.items():
        columns = [f"has_{name}" for name in source_names]
        scores, model = fit_scores(train, test, columns)
        result[output_name] = {
            "features": source_names,
            **metric_pair(test["label"], pd.Series(scores, index=test.index)),
            "coefficients": dict(zip(source_names, model.coef_[0].tolist(), strict=True)),
        }
    output = root / RUNS[2].output / "evidence_presence_controls.json"
    write_json(output, result)


def write_presence_adjusted_contrasts(
    root: Path,
    data: pd.DataFrame,
    primary_wide: pd.DataFrame,
    *,
    seed: int,
    reps: int,
) -> None:
    train = data[data["split"].eq("train")]
    test = data[data["split"].eq("test")].copy()
    presence = [f"has_{name}" for name in EVIDENCE_SOURCES]
    test["presence_nonhistory"], _ = fit_scores(train, test, presence)
    test["label_history_plus_presence"], _ = fit_scores(train, test, [*LABEL_HISTORY, *presence])
    keys = [*UNIT_KEYS, "label"]
    wide = primary_wide.merge(
        test[keys + ["presence_nonhistory", "label_history_plus_presence"]],
        on=keys,
        how="inner",
        validate="one_to_one",
    )
    contrasts = {
        "mechanism_minus_presence": ("presence_nonhistory", "mechanism_evidence"),
        "full_minus_history_plus_presence": ("label_history_plus_presence", "full_evidence"),
    }
    bootstrap = bootstrap_differences(wide, contrasts, seed=seed, reps=reps)
    result = {
        "models": {
            model: metric_pair(wide["label"], wide[model])
            for model in (
                "presence_nonhistory",
                "mechanism_evidence",
                "label_history_plus_presence",
                "full_evidence",
            )
        },
        "contrasts": {
            name: {
                "difference": metric_difference(wide, baseline, candidate),
                "bootstrap": bootstrap[name],
            }
            for name, (baseline, candidate) in contrasts.items()
        },
    }
    output = root / RUNS[2].output / "presence_adjusted_contrasts.json"
    write_json(output, result)


def write_layer_increment_contrasts(
    root: Path,
    data: pd.DataFrame,
    primary_wide: pd.DataFrame,
    *,
    seed: int,
    reps: int,
) -> None:
    train = data[data["split"].eq("train")]
    test = data[data["split"].eq("test")].copy()
    test["biology_only"], _ = fit_scores(train, test, BIOLOGY)
    test["history_plus_biology"], _ = fit_scores(train, test, [*LABEL_HISTORY, *BIOLOGY])
    test["history_plus_pv"], _ = fit_scores(
        train,
        test,
        [*LABEL_HISTORY, *PHARMACOVIGILANCE],
    )
    keys = [*UNIT_KEYS, "label"]
    wide = primary_wide[[*keys, "full_evidence"]].merge(
        test[keys + ["biology_only", "history_plus_biology", "history_plus_pv"]],
        on=keys,
        how="inner",
        validate="one_to_one",
    )
    contrasts = {
        "biology_beyond_history_pv": ("history_plus_pv", "full_evidence"),
        "pv_beyond_history_biology": ("history_plus_biology", "full_evidence"),
    }
    bootstrap = bootstrap_differences(wide, contrasts, seed=seed, reps=reps)
    result = {
        "models": {
            model: metric_pair(wide["label"], wide[model])
            for model in (
                "biology_only",
                "history_plus_biology",
                "history_plus_pv",
                "full_evidence",
            )
        },
        "contrasts": {
            name: {
                "difference": metric_difference(wide, baseline, candidate),
                "bootstrap": bootstrap[name],
            }
            for name, (baseline, candidate) in contrasts.items()
        },
    }
    output = root / RUNS[2].output / "layer_increment_contrasts.json"
    write_json(output, result)


def add_strict_controls(root: Path, data: pd.DataFrame) -> None:
    train = data[data["split"].eq("train")]
    test = data[data["split"].eq("test")]
    presence = [f"has_{name}" for name in EVIDENCE_SOURCES]
    model_columns = {
        "presence_nonhistory": presence,
        "label_history_plus_presence": [*LABEL_HISTORY, *presence],
        "biology_only": BIOLOGY,
        "history_plus_biology": [*LABEL_HISTORY, *BIOLOGY],
        "history_plus_pv": [*LABEL_HISTORY, *PHARMACOVIGILANCE],
    }
    controls = {}
    for name, columns in model_columns.items():
        scores, _ = fit_scores(train, test, columns)
        controls[name] = metric_pair(test["label"], pd.Series(scores, index=test.index))
    path = root / RUNS[3].output / RUNS[3].summary_file
    summary = json.loads(path.read_text(encoding="utf-8"))
    summary["strict_controls"] = controls
    write_json(path, summary)


def run_model_fit(root: Path, spec: RunSpec) -> None:
    command = [
        sys.executable,
        str(root / "scripts/run_pilot.py"),
        "--config",
        str(root / "configs/pilot_cardio_hepato_renal.yaml"),
        "--prepared-dir",
        str(root / spec.prepared),
        "--output-dir",
        str(root / spec.output),
    ]
    print(f"fitting {spec.name}", flush=True)
    subprocess.run(command, cwd=root, check=True)


def prune_predictions(root: Path, spec: RunSpec) -> None:
    path = root / spec.output / "predictions.csv"
    if spec.name != "one_year_gap":
        path.unlink(missing_ok=True)
        return
    temporary = path.with_suffix(".selected.csv")
    first = True
    for chunk in pd.read_csv(path, chunksize=500_000):
        selected = chunk[
            chunk["model_variant"].isin(SUMMARY_MODELS) & chunk["split"].eq("test")
        ]
        selected.to_csv(temporary, mode="w" if first else "a", header=first, index=False)
        first = False
    temporary.replace(path)


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--skip-fit", action="store_true")
    parser.add_argument("--keep-predictions", action="store_true")
    parser.add_argument("--bootstrap-seed", type=int, default=BOOTSTRAP_SEED)
    parser.add_argument("--bootstrap-reps", type=int, default=BOOTSTRAP_REPS)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.root.resolve()
    started = time.time()
    for spec in RUNS[:2]:
        if not args.skip_fit:
            run_model_fit(root, spec)
        print(f"summarizing {spec.name}", flush=True)
        summarize_prediction_run(
            root,
            spec,
            seed=args.bootstrap_seed,
            reps=args.bootstrap_reps,
        )
        if not args.keep_predictions:
            prune_predictions(root, spec)
        gc.collect()

    if not args.skip_fit:
        run_model_fit(root, RUNS[2])
    print("summarizing primary", flush=True)
    primary_wide = summarize_prediction_run(
        root,
        RUNS[2],
        seed=args.bootstrap_seed,
        reps=args.bootstrap_reps,
    )
    primary_data = load_prepared(root, RUNS[2].prepared)
    add_presence_columns(primary_data)
    write_presence_controls(root, primary_data)
    write_presence_adjusted_contrasts(
        root,
        primary_data,
        primary_wide,
        seed=args.bootstrap_seed,
        reps=args.bootstrap_reps,
    )
    write_layer_increment_contrasts(
        root,
        primary_data,
        primary_wide,
        seed=args.bootstrap_seed,
        reps=args.bootstrap_reps,
    )
    del primary_wide, primary_data
    if not args.keep_predictions:
        prune_predictions(root, RUNS[2])
    gc.collect()

    if not args.skip_fit:
        run_model_fit(root, RUNS[3])
    print("summarizing one-year-gap sensitivity", flush=True)
    summarize_prediction_run(
        root,
        RUNS[3],
        seed=args.bootstrap_seed,
        reps=args.bootstrap_reps,
    )
    strict_data = load_prepared(root, RUNS[3].prepared)
    add_presence_columns(strict_data)
    add_strict_controls(root, strict_data)
    del strict_data
    if not args.keep_predictions:
        prune_predictions(root, RUNS[3])
    gc.collect()

    manifest = {
        "bootstrap_cluster": "active_ingredient",
        "bootstrap_fixed_predictions": True,
        "bootstrap_reps": args.bootstrap_reps,
        "bootstrap_seed": args.bootstrap_seed,
        "elapsed_seconds": time.time() - started,
        "fits_executed": not args.skip_fit,
        "predictions_retained": args.keep_predictions,
        "runs": [spec.name for spec in RUNS],
    }
    write_json(root / "outputs/r3_reproduction_run.json", manifest)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
