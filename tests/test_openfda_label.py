import json

from safetyatlas.regulatory.openfda import (
    OpenFDALabelClient,
    build_label_query_url,
    parse_label_snapshot,
)


def test_build_label_query_url_encodes_substance_name_search() -> None:
    url = build_label_query_url("semaglutide", limit=2)

    assert url.startswith("https://api.fda.gov/drug/label.json?")
    assert "limit=2" in url
    assert "openfda.substance_name%3A%22semaglutide%22" in url


def test_parse_label_snapshot_extracts_meta_and_label_identifiers() -> None:
    payload = {
        "meta": {"last_updated": "2026-06-11", "results": {"total": 1}},
        "results": [
            {
                "id": "abc",
                "effective_time": "20240520",
                "openfda": {
                    "brand_name": ["OZEMPIC"],
                    "substance_name": ["SEMAGLUTIDE"],
                    "application_number": ["NDA209637"],
                },
                "warnings": ["warning text"],
            }
        ],
    }

    snapshot = parse_label_snapshot(payload)

    assert snapshot.last_updated == "2026-06-11"
    assert snapshot.total == 1
    assert snapshot.records[0].set_id == "abc"
    assert snapshot.records[0].substance_names == ["SEMAGLUTIDE"]
    assert snapshot.records[0].application_numbers == ["NDA209637"]


def test_openfda_client_uses_injected_transport() -> None:
    calls = []

    def transport(url: str) -> str:
        calls.append(url)
        return json.dumps({"meta": {"last_updated": "2026-06-11"}, "results": []})

    client = OpenFDALabelClient(transport=transport)
    snapshot = client.fetch_by_substance("semaglutide", limit=1)

    assert calls
    assert snapshot.last_updated == "2026-06-11"
    assert snapshot.records == []
