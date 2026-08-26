from datetime import date

from safetyatlas.regulatory.srlc_search import (
    SrLCSearchClient,
    build_date_search_payload,
    parse_srlc_search_results_html,
    write_srlc_search_manifest,
)


SAMPLE_SEARCH_HTML = """
<table width="100%" class="display" id="example">
<thead>
<tr>
<th>Drug Name</th><th>Active Ingredient</th><th>Application Number</th>
<th>Application Type</th><th>Supplement Date</th><th>Database Updated</th><th>Link</th>
</tr>
</thead>
<tbody>
<tr>
  <td><a href="/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=2693" title="AMOXIL"><strong>AMOXIL</strong></a></td>
  <td>AMOXICILLIN</td>
  <td>050542</td>
  <td>NDA  </td>
  <td data-value="20240501">05/01/2024</td>
  <td>05/03/2024</td>
  <td>https://www.accessdata.fda.gov/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=2693</td>
</tr>
<tr>
  <td><a href="/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=2661" title="AUGMENTIN '125'"><strong>AUGMENTIN '125'</strong></a></td>
  <td>AMOXICILLIN; CLAVULANATE POTASSIUM</td>
  <td>050575</td>
  <td>NDA  </td>
  <td data-value="20240501">05/01/2024</td>
  <td>05/03/2024</td>
  <td>https://www.accessdata.fda.gov/scripts/cder/safetylabelingchanges/index.cfm?event=searchdetail.page&amp;DrugNameID=2661</td>
</tr>
</tbody>
</table>
"""


def test_build_date_search_payload_uses_fda_form_field_names() -> None:
    payload = build_date_search_payload(
        start_date=date(2024, 5, 1),
        end_date=date(2024, 5, 4),
        section_codes=["WP", "AR"],
    )

    assert payload["date_range_from"] == "05/01/2024"
    assert payload["date_range_to"] == "05/04/2024"
    assert payload["section"] == ["WP", "AR"]
    assert payload["Datesearch"] == "Search"


def test_parse_srlc_search_results_html_extracts_manifest_rows() -> None:
    results = parse_srlc_search_results_html(SAMPLE_SEARCH_HTML)

    assert len(results) == 2
    first = results[0]
    assert first.drug_name == "AMOXIL"
    assert first.active_ingredient == "amoxicillin"
    assert first.application_number == "050542"
    assert first.application_type == "NDA"
    assert first.supplement_date == date(2024, 5, 1)
    assert first.database_updated == date(2024, 5, 3)
    assert first.drug_name_id == "2693"
    assert first.detail_url.endswith("event=searchdetail.page&DrugNameID=2693")
    assert first.detail_csv_url.endswith("DrugNameID=2693&event=downloadDetails.page")


def test_write_srlc_search_manifest_round_trips_urls(tmp_path) -> None:
    results = parse_srlc_search_results_html(SAMPLE_SEARCH_HTML)
    output_path = tmp_path / "manifest.csv"

    write_srlc_search_manifest(results, output_path)

    text = output_path.read_text(encoding="utf-8")
    assert "supplement_date" in text
    assert "downloadDetails.page" in text
    assert "amoxicillin; clavulanate potassium" in text


def test_srlc_search_client_uses_injected_transport() -> None:
    calls = []

    def transport(url: str, payload: dict[str, object]) -> str:
        calls.append((url, payload))
        return SAMPLE_SEARCH_HTML

    client = SrLCSearchClient(transport=transport)
    results = client.search_by_date(
        start_date=date(2024, 5, 1),
        end_date=date(2024, 5, 4),
        section_codes=["WP"],
    )

    assert len(results) == 2
    assert calls[0][1]["section"] == ["WP"]
