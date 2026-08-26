import pandas as pd
import pytest

from safetyatlas.pharmacovigilance.weak_signals import build_weak_signal_seed


def test_build_weak_signal_seed_normalizes_report_signals_and_years() -> None:
    raw_signals = pd.DataFrame(
        [
            {
                "active_ingredient": "Drug A",
                "event_term": "Arrhythmia",
                "safety_domain": "CARDIAC",
                "calendar_quarter": "2022Q4",
                "report_count": 10,
                "background_count": 1000,
                "disproportionality_score": 2.1,
                "shrinkage_score": 1.4,
                "minimum_count_passed": True,
                "evidence_source": "faers",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "active_ingredient": "Drug A",
                "event_term": "QT prolongation",
                "safety_domain": "cardiac",
                "calendar_quarter": "2022Q4",
                "report_count": 1,
                "background_count": 1000,
                "disproportionality_score": 8.0,
                "shrinkage_score": 7.0,
                "minimum_count_passed": False,
                "evidence_source": "faers",
            },
        ]
    )

    seed = build_weak_signal_seed(raw_signals)

    assert len(seed) == 1
    assert seed.loc[0, "active_ingredient"] == "drug a"
    assert seed.loc[0, "event_term"] == "Arrhythmia"
    assert seed.loc[0, "safety_domain"] == "cardiac"
    assert seed.loc[0, "signal_year"] == 2022
    assert seed.loc[0, "signal_score"] == pytest.approx(1.4)
    assert seed.loc[0, "minimum_count_passed"]


def test_build_weak_signal_seed_computes_minimum_count_when_flag_is_missing() -> None:
    raw_signals = pd.DataFrame(
        [
            {
                "active_ingredient": "drug_b",
                "event_term": "creatinine increased",
                "safety_domain": "renal",
                "calendar_quarter": "2023Q1",
                "report_count": 5,
                "background_count": 500,
                "disproportionality_score": 2.5,
            }
        ]
    )

    seed = build_weak_signal_seed(raw_signals, minimum_report_count=3)

    assert len(seed) == 1
    assert seed.loc[0, "minimum_count_passed"]
    assert seed.loc[0, "signal_score"] == pytest.approx(2.5)
