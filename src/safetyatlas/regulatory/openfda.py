"""Small openFDA drug label client for reproducible label snapshots."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen


OPENFDA_LABEL_ENDPOINT = "https://api.fda.gov/drug/label.json"


@dataclass(frozen=True)
class OpenFDALabelRecord:
    """A compact openFDA label record for provenance joins."""

    set_id: str | None
    effective_time: str | None
    brand_names: list[str]
    substance_names: list[str]
    application_numbers: list[str]


@dataclass(frozen=True)
class OpenFDALabelSnapshot:
    """Parsed openFDA label response metadata and compact records."""

    last_updated: str | None
    total: int | None
    records: list[OpenFDALabelRecord]


def build_label_query_url(substance_name: str, limit: int = 10) -> str:
    """Build an openFDA label query URL for one substance name."""
    query = {
        "search": f'openfda.substance_name:"{substance_name}"',
        "limit": str(limit),
    }
    return f"{OPENFDA_LABEL_ENDPOINT}?{urlencode(query)}"


def parse_label_snapshot(payload: dict) -> OpenFDALabelSnapshot:
    """Parse the small subset of openFDA label JSON needed for provenance."""
    meta = payload.get("meta", {})
    result_meta = meta.get("results", {})
    records: list[OpenFDALabelRecord] = []
    for result in payload.get("results", []):
        openfda = result.get("openfda", {})
        records.append(
            OpenFDALabelRecord(
                set_id=result.get("id") or result.get("set_id"),
                effective_time=result.get("effective_time"),
                brand_names=list(openfda.get("brand_name", [])),
                substance_names=list(openfda.get("substance_name", [])),
                application_numbers=list(openfda.get("application_number", [])),
            )
        )
    return OpenFDALabelSnapshot(
        last_updated=meta.get("last_updated"),
        total=result_meta.get("total"),
        records=records,
    )


class OpenFDALabelClient:
    """Minimal openFDA client with injectable transport for tests."""

    def __init__(self, transport: Callable[[str], str] | None = None) -> None:
        self._transport = transport or _default_transport

    def fetch_by_substance(self, substance_name: str, limit: int = 10) -> OpenFDALabelSnapshot:
        """Fetch and parse labels for one substance name."""
        url = build_label_query_url(substance_name, limit=limit)
        return parse_label_snapshot(json.loads(self._transport(url)))


def _default_transport(url: str) -> str:
    request = Request(url, headers={"User-Agent": "SafetyAtlas pilot ingestion/0.1"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")
