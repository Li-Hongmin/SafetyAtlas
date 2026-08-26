import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_ingest_srlc_cli_combines_manifest_detail_csvs(tmp_path: Path) -> None:
    detail_csv = tmp_path / "detail.csv"
    detail_csv.write_text(
        '''"Section Title","Title","Description","Appl No","Appl Type","Drug Name","Active Ingredient","Sub No","Sub Type","URL","URL Text"
"Warnings and Precautions","5.1 QT Prolongation","QT prolongation and arrhythmia.","123456","NDA","EXAMPLECARD","CARDIOTINIB","12","SUPPL","https://example.test/label.pdf","Approved Drug Label"
''',
        encoding="utf-8",
    )
    manifest = tmp_path / "manifest.csv"
    pd.DataFrame(
        [
            {
                "drug_name": "EXAMPLECARD",
                "active_ingredient": "cardiotinib",
                "application_number": "123456",
                "application_type": "NDA",
                "supplement_date": "2024-05-20",
                "database_updated": "2024-05-21",
                "detail_url": "https://example.test/detail",
                "detail_csv_url": "https://example.test/detail.csv",
                "detail_csv_path": str(detail_csv),
                "drug_name_id": "999",
            }
        ]
    ).to_csv(manifest, index=False)
    output_csv = tmp_path / "label_changes.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/ingest_srlc.py",
            "--manifest-csv",
            str(manifest),
            "--snapshot-date",
            "2026-06-12",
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
    assert frame.loc[0, "change_date"] == "2024-05-20"
    assert frame.loc[0, "active_ingredient"] == "cardiotinib"
    assert frame.loc[0, "safety_domain"] == "cardiac"
    assert frame.loc[0, "source_snapshot_date"] == "2026-06-12"


def test_manifest_ingestion_uses_manifest_drug_metadata_for_malformed_detail_rows(
    tmp_path: Path,
) -> None:
    detail_csv = tmp_path / "detail.csv"
    detail_csv.write_text(
        '''"Section Title","Title","Description","Appl No","Appl Type","Drug Name","Active Ingredient","Sub No","Sub Type","URL","URL Text"
"Use in Specific Populations","8.4 Pediatric Use","Dose-limiting cardiac toxicity prompted a study amendment.","6","12 mg/kg/day; 8 cycles of dosing 0.3","1.5","6.0 mg/kg/day)","","","https://example.test/sutent.pdf","Approved Drug Label"
''',
        encoding="utf-8",
    )
    manifest = tmp_path / "manifest.csv"
    pd.DataFrame(
        [
            {
                "drug_name": "SUTENT",
                "active_ingredient": "sunitinib malate",
                "application_number": "21938",
                "application_type": "NDA",
                "supplement_date": "2021-08-30",
                "database_updated": "2021-09-02",
                "detail_url": "https://example.test/detail",
                "detail_csv_url": "https://example.test/detail.csv",
                "detail_csv_path": str(detail_csv),
                "drug_name_id": "1368",
            }
        ]
    ).to_csv(manifest, index=False)
    output_csv = tmp_path / "label_changes.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/ingest_srlc.py",
            "--manifest-csv",
            str(manifest),
            "--snapshot-date",
            "2026-06-13",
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
    assert frame.loc[0, "active_ingredient"] == "sunitinib malate"
    assert frame.loc[0, "drug_name"] == "SUTENT"
    assert frame.loc[0, "application_number"] == 21938
    assert frame.loc[0, "application_type"] == "NDA"
    assert frame.loc[0, "safety_domain"] == "cardiac"
