import json
from urllib.parse import parse_qs, urlparse

import pytest

from safetyatlas.pharmacovigilance.openfda_event import (
    OpenFDAEventClient,
    OpenFDAEventTerm,
    build_event_count_url,
    build_event_total_url,
    fetch_openfda_weak_signal_rows,
    parse_event_count_snapshot,
)


def test_build_event_count_url_encodes_year_reaction_and_count_field() -> None:
    url = build_event_count_url(
        2024,
        event_term="ACUTE KIDNEY INJURY",
        limit=25,
    )

    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    assert parsed.geturl().startswith("https://api.fda.gov/drug/event.json?")
    assert params["count"] == ["patient.drug.openfda.substance_name.exact"]
    assert params["limit"] == ["25"]
    assert params["search"] == [
        'receivedate:[20240101 TO 20241231] AND '
        'patient.reaction.reactionmeddrapt.exact:"ACUTE KIDNEY INJURY"'
    ]


def test_parse_event_count_snapshot_extracts_total_and_term_counts() -> None:
    payload = {
        "meta": {"last_updated": "2026-06-01", "results": {"total": 200}},
        "results": [
            {"term": "IBUPROFEN", "count": 20},
            {"term": "ACETAMINOPHEN", "count": 2},
        ],
    }

    snapshot = parse_event_count_snapshot(payload)

    assert snapshot.last_updated == "2026-06-01"
    assert snapshot.total == 200
    assert snapshot.counts == {"IBUPROFEN": 20, "ACETAMINOPHEN": 2}


def test_fetch_openfda_weak_signal_rows_computes_reporting_enrichment() -> None:
    responses = {
        build_event_count_url(2024): {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 0}},
            "results": [
                {"term": "IBUPROFEN", "count": 100},
                {"term": "OTHER", "count": 50},
            ],
        },
        build_event_total_url(2024): {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 10000}},
            "results": [{}],
        },
        build_event_count_url(2024, event_term="ACUTE KIDNEY INJURY"): {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 0}},
            "results": [
                {"term": "IBUPROFEN", "count": 20},
                {"term": "ACETAMINOPHEN", "count": 2},
                {"term": "UNMAPPED", "count": 50},
            ],
        },
        build_event_total_url(2024, event_term="ACUTE KIDNEY INJURY"): {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 200}},
            "results": [{}],
        },
    }

    def transport(url: str) -> str:
        return json.dumps(responses[url])

    client = OpenFDAEventClient(transport=transport)
    rows = fetch_openfda_weak_signal_rows(
        client=client,
        years=[2024],
        terms=[OpenFDAEventTerm(safety_domain="renal", event_term="ACUTE KIDNEY INJURY")],
        active_ingredients={"ibuprofen", "acetaminophen", "unmapped"},
        minimum_report_count=3,
    )

    assert len(rows) == 1
    assert rows.loc[0, "active_ingredient"] == "ibuprofen"
    assert rows.loc[0, "event_term"] == "ACUTE KIDNEY INJURY"
    assert rows.loc[0, "safety_domain"] == "renal"
    assert rows.loc[0, "signal_year"] == 2024
    assert rows.loc[0, "report_count"] == 20
    assert rows.loc[0, "background_count"] == 100
    assert rows.loc[0, "disproportionality_score"] == pytest.approx(10.0)
    assert rows.loc[0, "evidence_source"] == "openfda_drug_event"
    assert rows.loc[0, "source_snapshot_date"] == "2026-06-01"
