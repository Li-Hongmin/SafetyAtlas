import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_srlc_window_ingestion_cli_wires_search_manifest_and_local_details(
    tmp_path: Path,
) -> None:
    saved_html = tmp_path / "search.html"
    detail_dir = tmp_path / "details"
    output_dir = tmp_path / "srlc_window"
    detail_dir.mkdir()
    saved_html.write_text(
        """
<table id="example"><tbody>
<tr>
  <td><a href="/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=123"><strong>EXAMPLECARD</strong></a></td>
  <td>CARDIOTINIB</td><td>123456</td><td>NDA</td>
  <td data-value="20240520">05/20/2024</td><td>05/21/2024</td>
  <td>https://www.accessdata.fda.gov/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=123</td>
</tr>
</tbody></table>
""",
        encoding="utf-8",
    )
    (detail_dir / "123.csv").write_text(
        '''"Section Title","Title","Description","Appl No","Appl Type","Drug Name","Active Ingredient","Sub No","Sub Type","URL","URL Text"
"Warnings and Precautions","5.1 QT Prolongation","<u>QT prolongation</u> and ventricular arrhythmia were reported.","123456","NDA","EXAMPLECARD","CARDIOTINIB","12","SUPPL","https://example.test/label.pdf","Approved Drug Label"
''',
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_srlc_window_ingestion.py",
            "--start-date",
            "2024-05-20",
            "--end-date",
            "2024-05-20",
            "--snapshot-date",
            "2026-06-12",
            "--saved-html",
            str(saved_html),
            "--detail-csv-dir",
            str(detail_dir),
            "--output-dir",
            str(output_dir),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    manifest = pd.read_csv(output_dir / "srlc_search_manifest.csv")
    label_changes = pd.read_csv(output_dir / "srlc_label_changes.csv")
    summary = json.loads((output_dir / "srlc_window_summary.json").read_text())

    assert manifest.loc[0, "detail_csv_path"].endswith("123.csv")
    assert label_changes.loc[0, "active_ingredient"] == "cardiotinib"
    assert label_changes.loc[0, "safety_domain"] == "cardiac"
    assert label_changes.loc[0, "label_section"] == "warnings_and_precautions"
    assert label_changes.loc[0, "change_date"] == "2024-05-20"
    assert label_changes.loc[0, "source_snapshot_date"] == "2026-06-12"
    assert summary["manifest_rows"] == 1
    assert summary["local_detail_rows"] == 1
    assert summary["detail_rows"] == 1
    assert summary["label_change_records"] == 1
    assert summary["start_date"] == "2024-05-20"
    assert summary["end_date"] == "2024-05-20"
    assert summary["snapshot_date"] == "2026-06-12"
    assert "not causality" in summary["claim_boundary"]
