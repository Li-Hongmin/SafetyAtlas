from datetime import date
from pathlib import Path

import pytest

from safetyatlas.regulatory import srlc_window


def test_srlc_window_requires_complete_local_detail_cache_without_network(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved_html = tmp_path / "search.html"
    detail_dir = tmp_path / "details"
    output_dir = tmp_path / "out"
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

    def fail_network(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("network fallback must not be used for local detail cache mode")

    monkeypatch.setattr(srlc_window, "urlopen", fail_network)

    with pytest.raises(FileNotFoundError, match="missing local SrLC detail CSV"):
        srlc_window.run_srlc_window_ingestion(
            start_date=date(2024, 5, 20),
            end_date=date(2024, 5, 20),
            snapshot_date=date(2026, 6, 12),
            output_dir=output_dir,
            saved_html=saved_html,
            detail_csv_dir=detail_dir,
        )
