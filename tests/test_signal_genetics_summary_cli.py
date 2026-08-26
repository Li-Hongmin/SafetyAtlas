import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest


def test_summarize_signal_genetics_writes_conversion_summary(tmp_path: Path) -> None:
    outcomes_path = tmp_path / "outcomes.csv"
    features_path = tmp_path / "features.csv"
    output_path = tmp_path / "signal_genetics_summary.csv"
    unit_rows = [
        {
            "active_ingredient": "drug_a",
            "safety_domain": "cardiac",
            "label_section": "warnings_and_precautions",
            "index_year": 2023,
            "horizon_years": 2,
            "label": 1,
        },
        {
            "active_ingredient": "drug_b",
            "safety_domain": "cardiac",
            "label_section": "warnings_and_precautions",
            "index_year": 2023,
            "horizon_years": 2,
            "label": 0,
        },
        {
            "active_ingredient": "drug_c",
            "safety_domain": "renal",
            "label_section": "adverse_reactions",
            "index_year": 2023,
            "horizon_years": 2,
            "label": 0,
        },
        {
            "active_ingredient": "drug_d",
            "safety_domain": "hepatic",
            "label_section": "warnings_and_precautions",
            "index_year": 2023,
            "horizon_years": 2,
            "label": 1,
        },
        {
            "active_ingredient": "drug_e",
            "safety_domain": "hepatic",
            "label_section": "adverse_reactions",
            "index_year": 2023,
            "horizon_years": 2,
            "label": 0,
        },
    ]
    pd.DataFrame(unit_rows).to_csv(outcomes_path, index=False)
    pd.DataFrame(
        [
            {
                **unit_rows[0],
                "weak_signal_score": 4.0,
                "genetics_support_score": 0.8,
            },
            {
                **unit_rows[1],
                "weak_signal_score": 2.0,
                "genetics_support_score": 0.5,
            },
            {
                **unit_rows[2],
                "weak_signal_score": 1.5,
                "genetics_support_score": 0.0,
            },
            {
                **unit_rows[3],
                "weak_signal_score": 0.0,
                "genetics_support_score": 0.9,
            },
            {
                **unit_rows[4],
                "weak_signal_score": 0.0,
                "genetics_support_score": 0.0,
            },
        ]
    ).drop(columns=["label"]).to_csv(features_path, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/summarize_signal_genetics.py",
            "--outcomes",
            str(outcomes_path),
            "--features",
            str(features_path),
            "--output-summary",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    summary = pd.read_csv(output_path)
    assert list(summary["evidence_group"]) == [
        "weak_signal_with_genetics",
        "weak_signal_without_genetics",
        "genetics_without_weak_signal",
        "neither_signal_nor_genetics",
    ]
    by_group = summary.set_index("evidence_group")
    assert by_group.loc["weak_signal_with_genetics", "prediction_unit_count"] == 2
    assert by_group.loc["weak_signal_with_genetics", "future_label_change_count"] == 1
    assert by_group.loc["weak_signal_with_genetics", "future_label_change_rate"] == pytest.approx(
        0.5
    )
    assert by_group.loc["weak_signal_without_genetics", "future_label_change_rate"] == 0.0
    assert by_group.loc["genetics_without_weak_signal", "future_label_change_rate"] == 1.0
    assert by_group["interpretation_caveat"].str.contains("not causality").all()
