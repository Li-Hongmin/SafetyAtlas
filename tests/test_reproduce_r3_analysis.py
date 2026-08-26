from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd
import pytest


SCRIPT = Path(__file__).parents[1] / "scripts/reproduce_r3_analysis.py"
SPEC = importlib.util.spec_from_file_location("reproduce_r3_analysis", SCRIPT)
assert SPEC and SPEC.loader
reproduce = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = reproduce
SPEC.loader.exec_module(reproduce)


def test_r3_run_contract_is_pinned() -> None:
    assert reproduce.BOOTSTRAP_SEED == 20260633
    assert reproduce.BOOTSTRAP_REPS == 1000
    assert reproduce.SUMMARY_MODELS == [
        "label_history",
        "mechanism_evidence",
        "full_evidence",
    ]
    assert [spec.name for spec in reproduce.RUNS] == [
        "case_enriched",
        "approval_filtered_event",
        "primary",
        "one_year_gap",
    ]
    assert [spec.summary_file for spec in reproduce.RUNS] == [
        "corrected_recalculation_summary.json",
        "corrected_recalculation_summary.json",
        "corrected_recalculation_summary.json",
        "strict_temporal_recalculation_summary.json",
    ]


def test_cluster_bootstrap_is_paired_deterministic_and_order_invariant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    frame = pd.DataFrame(
        {
            "active_ingredient": ["a", "a", "b", "b", "c", "c", "d", "d"],
            "label": [0, 1] * 4,
            "history": [0.4, 0.6, 0.3, 0.7, 0.7, 0.3, 0.5, 0.5],
            "candidate": [0.1, 0.9, 0.8, 0.2, 0.2, 0.8, 0.4, 0.6],
        }
    )
    original = reproduce.metric_difference
    checked_weight_vectors = 0

    def checked_metric_difference(
        sample: pd.DataFrame,
        baseline: str,
        candidate: str,
        weights: object = None,
    ) -> dict:
        nonlocal checked_weight_vectors
        assert weights is not None
        weight_series = pd.Series(weights, index=sample.index)
        assert weight_series.groupby(sample["active_ingredient"]).nunique().eq(1).all()
        checked_weight_vectors += 1
        return original(sample, baseline, candidate, weights)

    monkeypatch.setattr(reproduce, "metric_difference", checked_metric_difference)
    contrasts = {"candidate_minus_history": ("history", "candidate")}
    first = reproduce.bootstrap_differences(frame, contrasts, seed=73, reps=31)
    shuffled = reproduce.bootstrap_differences(
        frame.sample(frac=1, random_state=19).reset_index(drop=True),
        contrasts,
        seed=73,
        reps=31,
    )

    assert checked_weight_vectors == 62
    assert first == shuffled
    interval = first["candidate_minus_history"]
    assert interval["auroc"]["reps"] == 31
    assert interval["ap"]["reps"] == 31
    assert interval["auroc"]["lower"] < interval["auroc"]["upper"]


def test_small_prediction_run_matches_fixed_oracle_and_writes_under_root(
    tmp_path: Path,
) -> None:
    root = tmp_path / "isolated_bundle"
    output = root / "sandbox/results"
    output.mkdir(parents=True)
    unit_rows = [
        ("drug_a", "cardiac", "negative", 2022, 1, 0),
        ("drug_a", "cardiac", "positive", 2022, 1, 1),
        ("drug_b", "renal", "negative", 2022, 1, 0),
        ("drug_b", "renal", "positive", 2022, 1, 1),
    ]
    scores = {
        "label_history": [0.5, 0.5, 0.5, 0.5],
        "mechanism_evidence": [0.2, 0.8, 0.2, 0.8],
        "full_evidence": [0.1, 0.9, 0.1, 0.9],
    }
    prediction_rows = []
    for model, model_scores in scores.items():
        for unit, score in zip(unit_rows, model_scores, strict=True):
            ingredient, domain, section, year, horizon, label = unit
            prediction_rows.append(
                {
                    "model_variant": model,
                    "split": "test",
                    "active_ingredient": ingredient,
                    "safety_domain": domain,
                    "label_section": section,
                    "index_year": year,
                    "horizon_years": horizon,
                    "label": label,
                    "risk_score": score,
                    "observed_change_date": "2023-01-01" if label else "",
                }
            )
    pd.DataFrame(prediction_rows).to_csv(output / "predictions.csv", index=False)
    spec = reproduce.RunSpec(
        name="synthetic",
        prepared="unused",
        output="sandbox/results",
        summary_file="summary.json",
        models=tuple(reproduce.SUMMARY_MODELS),
        horizon_style="direct",
        include_root_prevalence=True,
    )

    wide = reproduce.summarize_prediction_run(root, spec, seed=101, reps=7)
    summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))

    assert len(wide) == 4
    assert summary["rows"] == 4
    assert summary["ingredients"] == 2
    assert summary["positives"] == 2
    assert summary["prevalence"] == pytest.approx(0.5)
    assert summary["models"]["label_history"] == pytest.approx(
        {"auroc": 0.5, "ap": 0.5}
    )
    assert summary["models"]["full_evidence"] == pytest.approx(
        {"auroc": 1.0, "ap": 1.0}
    )
    assert summary["difference"] == pytest.approx({"auroc": 0.5, "ap": 0.5})
    assert summary["bootstrap"] == {
        "ap": {"lower": 0.5, "reps": 7, "upper": 0.5},
        "auroc": {"lower": 0.5, "reps": 7, "upper": 0.5},
    }
    assert not (tmp_path / "summary.json").exists()


def test_topk_ties_use_stable_unit_key_tiebreaks() -> None:
    predictions = pd.DataFrame(
        {
            "model_variant": ["full_evidence"] * 12,
            "horizon_years": [1] * 12,
            "risk_score": [0.5] * 12,
            "active_ingredient": [f"drug_{index:02d}" for index in range(12)],
            "safety_domain": ["cardiac"] * 12,
            "label_section": ["warnings_and_precautions"] * 12,
            "index_year": [2022] * 12,
            "label": [1, *([0] * 9), 1, 0],
        }
    )

    expected = reproduce.topk_by_horizon(predictions)
    shuffled = reproduce.topk_by_horizon(
        predictions.sample(frac=1, random_state=41).reset_index(drop=True)
    )

    assert shuffled == expected
    assert expected["1"]["full_evidence"]["10"] == {"tp": 1, "precision": 0.1}
    assert expected["1"]["full_evidence"]["50"] == {
        "tp": 2,
        "precision": pytest.approx(2 / 12),
    }
