import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_build_weak_signals_cli_writes_normalized_signal_rows(tmp_path: Path) -> None:
    raw_weak_signals = tmp_path / "raw_weak_signals.csv"
    output = tmp_path / "weak_signals.csv"
    pd.DataFrame(
        [
            {
                "active_ingredient": "Drug A",
                "event_term": "Arrhythmia",
                "safety_domain": "cardiac",
                "calendar_quarter": "2022Q4",
                "report_count": 7,
                "background_count": 1000,
                "disproportionality_score": 2.4,
                "shrinkage_score": 1.8,
            },
            {
                "active_ingredient": "Drug A",
                "event_term": "low-count event",
                "safety_domain": "cardiac",
                "calendar_quarter": "2022Q4",
                "report_count": 1,
                "background_count": 1000,
                "disproportionality_score": 9.9,
            },
        ]
    ).to_csv(raw_weak_signals, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_weak_signals.py",
            "--raw-weak-signals",
            str(raw_weak_signals),
            "--output-weak-signals",
            str(output),
            "--minimum-report-count",
            "3",
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    summary = json.loads(result.stdout)
    assert summary["weak_signal_rows"] == 1
    frame = pd.read_csv(output)
    assert len(frame) == 1
    assert frame.loc[0, "active_ingredient"] == "drug a"
    assert frame.loc[0, "signal_year"] == 2022
    assert frame.loc[0, "signal_score"] == 1.8
