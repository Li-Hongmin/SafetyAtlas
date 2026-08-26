import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from safetyatlas.benchmark.outcomes import read_label_changes_csv


def test_read_label_changes_csv_preserves_source_snapshot_date(tmp_path: Path) -> None:
    label_changes = tmp_path / "label_changes.csv"
    pd.DataFrame(
        [
            {
                "active_ingredient": "cardiotinib",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(label_changes, index=False)

    records = read_label_changes_csv(label_changes)

    assert records[0].source_snapshot_date == date(2026, 6, 12)


def test_build_pilot_outcomes_cli_writes_time_aware_outcomes(tmp_path: Path) -> None:
    label_changes = tmp_path / "label_changes.csv"
    outcomes = tmp_path / "outcomes.csv"
    pd.DataFrame(
        [
            {
                "active_ingredient": "cardiotinib",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
                "evidence_url": "https://example.test/label.pdf",
                "normalized_event": "5.1 qt prolongation",
            }
        ]
    ).to_csv(label_changes, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_outcomes.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--label-changes",
            str(label_changes),
            "--active-ingredients",
            "cardiotinib,nochange",
            "--index-years",
            "2020,2023",
            "--label-sections",
            "warnings_and_precautions",
            "--safety-domains",
            "cardiac",
            "--output-outcomes",
            str(outcomes),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    frame = pd.read_csv(outcomes)
    assert {"active_ingredient", "split", "label"}.issubset(frame.columns)
    assert frame["label"].sum() >= 1
    assert {"train", "test"}.issubset(set(frame["split"]))
    positive = frame[frame["label"] == 1].iloc[0]
    assert positive["active_ingredient"] == "cardiotinib"
    assert positive["observed_change_date"] == "2024-05-20"
    assert positive["observed_source_snapshot_date"] == "2026-06-12"


def test_build_pilot_outcomes_cli_respects_ingredient_year_eligibility(tmp_path: Path) -> None:
    label_changes = tmp_path / "label_changes.csv"
    eligibility = tmp_path / "eligibility.csv"
    outcomes = tmp_path / "outcomes.csv"
    pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "change_date": "2024-05-20",
                "source": "fda_srlc",
                "source_snapshot_date": "2026-06-12",
            }
        ]
    ).to_csv(label_changes, index=False)
    pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "index_year": 2023},
            {"active_ingredient": "nochange", "index_year": 2020},
        ]
    ).to_csv(eligibility, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_outcomes.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--label-changes",
            str(label_changes),
            "--ingredient-eligibility",
            str(eligibility),
            "--index-years",
            "2020,2023",
            "--horizons",
            "1",
            "--label-sections",
            "warnings_and_precautions",
            "--safety-domains",
            "cardiac",
            "--output-outcomes",
            str(outcomes),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    frame = pd.read_csv(outcomes)
    assert set(zip(frame["active_ingredient"], frame["index_year"])) == {
        ("drug_a", 2023),
        ("nochange", 2020),
    }
