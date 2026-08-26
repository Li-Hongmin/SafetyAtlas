"""FDA SrLC date-search result parsing and manifest construction."""

from __future__ import annotations

import csv
import html
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name


SRLC_SEARCH_ENDPOINT = (
    "https://www.accessdata.fda.gov/scripts/cder/safetylabelingchanges/"
    "index.cfm?event=searchResult.page"
)
ACCESSDATA_BASE_URL = "https://www.accessdata.fda.gov"


@dataclass(frozen=True)
class SrLCSearchResult:
    """One row from the FDA SrLC date-search results table."""

    drug_name: str
    active_ingredient: str
    application_number: str
    application_type: str
    supplement_date: date
    database_updated: date
    detail_url: str
    detail_csv_url: str
    drug_name_id: str | None


def build_date_search_payload(
    start_date: date,
    end_date: date,
    section_codes: list[str],
) -> dict[str, object]:
    """Build POST form fields for FDA SrLC date search."""
    return {
        "date_range_from": start_date.strftime("%m/%d/%Y"),
        "date_range_to": end_date.strftime("%m/%d/%Y"),
        "section": section_codes,
        "Datesearch": "Search",
    }


def parse_srlc_search_results_html(html_text: str) -> list[SrLCSearchResult]:
    """Parse FDA SrLC date-search result table rows."""
    parser = _SrLCResultsTableParser()
    parser.feed(html_text)
    results: list[SrLCSearchResult] = []
    for row in parser.rows:
        if len(row.cells) < 7:
            continue
        detail_url = _absolute_accessdata_url(row.href or row.cells[6])
        drug_name_id = _extract_drug_name_id(detail_url)
        results.append(
            SrLCSearchResult(
                drug_name=row.cells[0],
                active_ingredient=normalize_active_ingredient_name(row.cells[1]),
                application_number=row.cells[2],
                application_type=row.cells[3].strip(),
                supplement_date=_parse_us_date(row.cells[4]),
                database_updated=_parse_us_date(row.cells[5]),
                detail_url=detail_url,
                detail_csv_url=_detail_csv_url(drug_name_id, detail_url),
                drug_name_id=drug_name_id,
            )
        )
    return results


def write_srlc_search_manifest(results: list[SrLCSearchResult], output_path: Path) -> None:
    """Write date-search rows to a manifest CSV for downstream detail ingestion."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "drug_name",
        "active_ingredient",
        "application_number",
        "application_type",
        "supplement_date",
        "database_updated",
        "detail_url",
        "detail_csv_url",
        "drug_name_id",
    ]
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "drug_name": result.drug_name,
                    "active_ingredient": result.active_ingredient,
                    "application_number": result.application_number,
                    "application_type": result.application_type,
                    "supplement_date": result.supplement_date.isoformat(),
                    "database_updated": result.database_updated.isoformat(),
                    "detail_url": result.detail_url,
                    "detail_csv_url": result.detail_csv_url,
                    "drug_name_id": result.drug_name_id,
                }
            )


class SrLCSearchClient:
    """Minimal FDA SrLC date-search client with injectable transport."""

    def __init__(
        self,
        transport: Callable[[str, dict[str, object]], str] | None = None,
    ) -> None:
        self._transport = transport or _default_post_transport

    def search_by_date(
        self,
        start_date: date,
        end_date: date,
        section_codes: list[str],
    ) -> list[SrLCSearchResult]:
        """POST the FDA date-search form and parse result rows."""
        payload = build_date_search_payload(start_date, end_date, section_codes)
        html_text = self._transport(SRLC_SEARCH_ENDPOINT, payload)
        return parse_srlc_search_results_html(html_text)


@dataclass
class _ParsedTableRow:
    cells: list[str]
    href: str | None = None


class _SrLCResultsTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[_ParsedTableRow] = []
        self._in_target_table = False
        self._in_tbody = False
        self._in_row = False
        self._in_cell = False
        self._current_cells: list[str] = []
        self._current_text: list[str] = []
        self._current_href: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "table" and attrs_dict.get("id") == "example":
            self._in_target_table = True
        elif self._in_target_table and tag == "tbody":
            self._in_tbody = True
        elif self._in_tbody and tag == "tr":
            self._in_row = True
            self._current_cells = []
            self._current_href = None
        elif self._in_row and tag == "td":
            self._in_cell = True
            self._current_text = []
        elif self._in_cell and tag == "a" and self._current_href is None:
            self._current_href = attrs_dict.get("href")

    def handle_endtag(self, tag: str) -> None:
        if self._in_cell and tag == "td":
            self._current_cells.append(_collapse_text("".join(self._current_text)))
            self._current_text = []
            self._in_cell = False
        elif self._in_row and tag == "tr":
            self.rows.append(_ParsedTableRow(cells=self._current_cells, href=self._current_href))
            self._in_row = False
        elif self._in_target_table and tag == "tbody":
            self._in_tbody = False
        elif self._in_target_table and tag == "table":
            self._in_target_table = False

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._current_text.append(data)


def _collapse_text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value)).strip()


def _parse_us_date(value: str) -> date:
    return datetime.strptime(value.strip(), "%m/%d/%Y").date()


def _absolute_accessdata_url(value: str) -> str:
    return urljoin(ACCESSDATA_BASE_URL, html.unescape(value).strip())


def _extract_drug_name_id(detail_url: str) -> str | None:
    match = re.search(r"DrugNameID=(\d+)", detail_url)
    return match.group(1) if match else None


def _detail_csv_url(drug_name_id: str | None, detail_url: str) -> str:
    if drug_name_id is None:
        return detail_url
    return (
        f"{ACCESSDATA_BASE_URL}/scripts/cder/safetylabelingchanges/"
        f"index.cfm?DrugNameID={drug_name_id}&event=downloadDetails.page"
    )


def _default_post_transport(url: str, payload: dict[str, object]) -> str:
    encoded = urlencode(payload, doseq=True).encode()
    request = Request(
        url,
        data=encoded,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "SafetyAtlas pilot ingestion/0.1",
        },
    )
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", "replace")
