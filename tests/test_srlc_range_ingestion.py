import json
from datetime import date
from pathlib import Path

import pandas as pd

from safetyatlas.regulatory.srlc_range import date_windows, run_srlc_range_ingestion


def test_date_windows_split_inclusive_date_ranges() -> None:
    windows = list(
        date_windows(
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 5),
            window_days=2,
        )
    )

    assert windows == [
        (date(2024, 1, 1), date(2024, 1, 2)),
        (date(2024, 1, 3), date(2024, 1, 4)),
        (date(2024, 1, 5), date(2024, 1, 5)),
    ]


def test_run_srlc_range_ingestion_writes_merged_outputs(tmp_path: Path) -> None:
    calls = []

    def fake_window_runner(**kwargs):
        calls.append(kwargs)
        window_start = kwargs["start_date"]
        window_end = kwargs["end_date"]
        output_dir = kwargs["output_dir"]
        output_dir.mkdir(parents=True)
        drug_id = window_start.strftime("%Y%m%d")
        pd.DataFrame(
            [
                {
                    "drug_name": f"DRUG{drug_id}",
                    "active_ingredient": f"ingredient_{drug_id}",
                    "application_number": drug_id,
                    "application_type": "NDA",
                    "supplement_date": window_start.isoformat(),
                    "database_updated": window_end.isoformat(),
                    "detail_url": f"https://example.test/{drug_id}",
                    "detail_csv_url": f"https://example.test/{drug_id}.csv",
                    "drug_name_id": drug_id,
                }
            ]
        ).to_csv(output_dir / "srlc_search_manifest.csv", index=False)
        pd.DataFrame(
            [
                {
                    "active_ingredient": f"ingredient_{drug_id}",
                    "safety_domain": "cardiac",
                    "label_section": "warnings_and_precautions",
                    "change_date": window_start.isoformat(),
                    "source": "fda_srlc",
                    "source_snapshot_date": kwargs["snapshot_date"].isoformat(),
                    "evidence_url": f"https://example.test/{drug_id}.pdf",
                    "normalized_event": "qt prolongation",
                    "application_number": drug_id,
                    "application_type": "NDA",
                    "drug_name": f"DRUG{drug_id}",
                    "section_title": "5.1 QT Prolongation",
                    "source_row_number": 1,
                }
            ]
        ).to_csv(output_dir / "srlc_label_changes.csv", index=False)
        (output_dir / "srlc_window_summary.json").write_text(
            json.dumps(
                {
                    "start_date": window_start.isoformat(),
                    "end_date": window_end.isoformat(),
                    "manifest_rows": 1,
                    "detail_rows": 2,
                    "label_change_records": 1,
                }
            ),
            encoding="utf-8",
        )
        return {
            "start_date": window_start.isoformat(),
            "end_date": window_end.isoformat(),
            "manifest_rows": 1,
            "detail_rows": 2,
            "label_change_records": 1,
            "manifest_path": str(output_dir / "srlc_search_manifest.csv"),
            "label_changes_path": str(output_dir / "srlc_label_changes.csv"),
            "summary_path": str(output_dir / "srlc_window_summary.json"),
        }

    summary = run_srlc_range_ingestion(
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 3),
        snapshot_date=date(2026, 6, 13),
        output_dir=tmp_path,
        section_codes=["WP", "AR"],
        window_days=2,
        window_runner=fake_window_runner,
    )

    assert [call["start_date"] for call in calls] == [
        date(2024, 1, 1),
        date(2024, 1, 3),
    ]
    assert [call["end_date"] for call in calls] == [
        date(2024, 1, 2),
        date(2024, 1, 3),
    ]
    assert all(call["section_codes"] == ["WP", "AR"] for call in calls)

    manifest = pd.read_csv(tmp_path / "srlc_search_manifest.csv")
    label_changes = pd.read_csv(tmp_path / "srlc_label_changes.csv")
    window_summary = pd.read_csv(tmp_path / "srlc_range_window_summary.csv")
    summary_payload = json.loads((tmp_path / "srlc_range_summary.json").read_text())

    assert len(manifest) == 2
    assert len(label_changes) == 2
    assert list(window_summary["manifest_rows"]) == [1, 1]
    assert summary["window_count"] == 2
    assert summary["manifest_rows"] == 2
    assert summary["detail_rows"] == 4
    assert summary["label_change_records"] == 2
    assert summary["unique_active_ingredients"] == 2
    assert summary_payload["label_changes_path"] == str(tmp_path / "srlc_label_changes.csv")
