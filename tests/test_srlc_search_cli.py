import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_search_srlc_dates_cli_parses_saved_html_to_manifest(tmp_path: Path) -> None:
    html_path = tmp_path / "search.html"
    manifest_path = tmp_path / "manifest.csv"
    html_path.write_text(
        """
<table id="example"><tbody>
<tr>
  <td><a href="/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=2693"><strong>AMOXIL</strong></a></td>
  <td>AMOXICILLIN</td><td>050542</td><td>NDA</td>
  <td data-value="20240501">05/01/2024</td><td>05/03/2024</td>
  <td>https://www.accessdata.fda.gov/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=2693</td>
</tr>
</tbody></table>
""",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "scripts/search_srlc_dates.py",
            "--saved-html",
            str(html_path),
            "--output-manifest",
            str(manifest_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    manifest = pd.read_csv(manifest_path)
    assert len(manifest) == 1
    assert manifest.loc[0, "supplement_date"] == "2024-05-01"
    assert manifest.loc[0, "detail_csv_url"].endswith("DrugNameID=2693&event=downloadDetails.page")
