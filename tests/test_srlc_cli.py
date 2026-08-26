import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_ingest_srlc_cli_writes_label_change_table_from_local_csv(tmp_path: Path) -> None:
    input_csv = tmp_path / "detail.csv"
    output_csv = tmp_path / "label_changes.csv"
    input_csv.write_text(
        '''"Section Title","Title","Description","Appl No","Appl Type","Drug Name","Active Ingredient","Sub No","Sub Type","URL","URL Text"
"Warnings and Precautions","5.1 QT Prolongation","QT prolongation and arrhythmia.","123456","NDA","EXAMPLECARD","CARDIOTINIB","12","SUPPL","https://example.test/label.pdf","Approved Drug Label"
''',
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "scripts/ingest_srlc.py",
            "--input-csv",
            str(input_csv),
            "--change-date",
            "2024-05-20",
            "--snapshot-date",
            "2026-06-12",
            "--source-url",
            "https://www.accessdata.fda.gov/example",
            "--output-label-changes",
            str(output_csv),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    frame = pd.read_csv(output_csv)
    assert len(frame) == 1
    assert frame.loc[0, "active_ingredient"] == "cardiotinib"
    assert frame.loc[0, "safety_domain"] == "cardiac"
    assert frame.loc[0, "label_section"] == "warnings_and_precautions"
