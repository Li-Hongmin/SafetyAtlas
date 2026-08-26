"""openFDA drug adverse-event count ingestion for weak signal seeds."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name


OPENFDA_EVENT_ENDPOINT = "https://api.fda.gov/drug/event.json"
SUBSTANCE_COUNT_FIELD = "patient.drug.openfda.substance_name.exact"
REACTION_EXACT_FIELD = "patient.reaction.reactionmeddrapt.exact"


@dataclass(frozen=True)
class OpenFDAEventTerm:
    """A MedDRA preferred-term style weak-signal query mapped to a safety domain."""

    safety_domain: str
    event_term: str


@dataclass(frozen=True)
class OpenFDAEventCountSnapshot:
    """Parsed openFDA count response metadata and term counts."""

    last_updated: str | None
    total: int
    counts: dict[str, int]


DEFAULT_CARDIO_HEPATO_RENAL_TERMS = (
    OpenFDAEventTerm("cardiac", "ARRHYTHMIA"),
    OpenFDAEventTerm("cardiac", "ATRIAL FIBRILLATION"),
    OpenFDAEventTerm("cardiac", "ELECTROCARDIOGRAM QT PROLONGED"),
    OpenFDAEventTerm("cardiac", "CARDIAC FAILURE"),
    OpenFDAEventTerm("cardiac", "MYOCARDIAL INFARCTION"),
    OpenFDAEventTerm("hepatic", "DRUG-INDUCED LIVER INJURY"),
    OpenFDAEventTerm("hepatic", "HEPATIC FAILURE"),
    OpenFDAEventTerm("hepatic", "HEPATITIS"),
    OpenFDAEventTerm("hepatic", "ALANINE AMINOTRANSFERASE INCREASED"),
    OpenFDAEventTerm("hepatic", "ASPARTATE AMINOTRANSFERASE INCREASED"),
    OpenFDAEventTerm("hepatic", "BLOOD BILIRUBIN INCREASED"),
    OpenFDAEventTerm("hepatic", "JAUNDICE"),
    OpenFDAEventTerm("hepatic", "CHOLESTASIS"),
    OpenFDAEventTerm("renal", "ACUTE KIDNEY INJURY"),
    OpenFDAEventTerm("renal", "RENAL FAILURE"),
    OpenFDAEventTerm("renal", "BLOOD CREATININE INCREASED"),
    OpenFDAEventTerm("renal", "GLOMERULAR FILTRATION RATE DECREASED"),
    OpenFDAEventTerm("renal", "PROTEINURIA"),
    OpenFDAEventTerm("renal", "NEPHROPATHY"),
)


def build_event_count_url(
    year: int,
    event_term: str | None = None,
    *,
    count_field: str = SUBSTANCE_COUNT_FIELD,
    limit: int = 1000,
) -> str:
    """Build an openFDA drug/event count URL for one calendar year."""
    query = {
        "search": _event_search(year, event_term=event_term),
        "count": count_field,
        "limit": str(limit),
    }
    return f"{OPENFDA_EVENT_ENDPOINT}?{urlencode(query)}"


def build_event_total_url(
    year: int,
    event_term: str | None = None,
    *,
    limit: int = 1,
) -> str:
    """Build an openFDA drug/event URL used only to retrieve meta.results.total."""
    query = {
        "search": _event_search(year, event_term=event_term),
        "limit": str(limit),
    }
    return f"{OPENFDA_EVENT_ENDPOINT}?{urlencode(query)}"


def parse_event_count_snapshot(payload: dict) -> OpenFDAEventCountSnapshot:
    """Parse an openFDA count response."""
    meta = payload.get("meta", {})
    result_meta = meta.get("results", {})
    counts = {
        str(result["term"]): int(result["count"])
        for result in payload.get("results", [])
        if "term" in result and "count" in result
    }
    return OpenFDAEventCountSnapshot(
        last_updated=meta.get("last_updated"),
        total=int(result_meta.get("total") or 0),
        counts=counts,
    )


class OpenFDAEventClient:
    """Minimal openFDA drug/event count client with injectable transport and cache."""

    def __init__(
        self,
        transport: Callable[[str], str] | None = None,
        *,
        cache_dir: Path | None = None,
        offline: bool = False,
        sleep_seconds: float = 0.0,
    ) -> None:
        self._transport = transport or _default_transport
        self._cache_dir = cache_dir
        self._offline = offline
        self._sleep_seconds = sleep_seconds

    def fetch_count(
        self,
        year: int,
        event_term: str | None = None,
        *,
        limit: int = 1000,
    ) -> OpenFDAEventCountSnapshot:
        """Fetch a substance-name count snapshot for a year and optional event term."""
        url = build_event_count_url(year, event_term=event_term, limit=limit)
        return parse_event_count_snapshot(json.loads(self._fetch_text(url)))

    def fetch_total(
        self,
        year: int,
        event_term: str | None = None,
    ) -> OpenFDAEventCountSnapshot:
        """Fetch only response metadata for total matching report count."""
        url = build_event_total_url(year, event_term=event_term)
        payload = json.loads(self._fetch_text(url))
        meta = payload.get("meta", {})
        result_meta = meta.get("results", {})
        return OpenFDAEventCountSnapshot(
            last_updated=meta.get("last_updated"),
            total=int(result_meta.get("total") or 0),
            counts={},
        )

    def _fetch_text(self, url: str) -> str:
        if self._cache_dir is not None:
            cache_path = self._cache_dir / cache_key_for_url(url)
            if cache_path.exists():
                return cache_path.read_text(encoding="utf-8")
            if self._offline:
                raise FileNotFoundError(f"missing cached openFDA response: {cache_path}")
        if self._sleep_seconds > 0:
            time.sleep(self._sleep_seconds)
        text = self._transport(url)
        if self._cache_dir is not None:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(text, encoding="utf-8")
        return text


def fetch_openfda_weak_signal_rows(
    *,
    client: OpenFDAEventClient,
    years: Iterable[int],
    terms: Iterable[OpenFDAEventTerm],
    active_ingredients: set[str],
    minimum_report_count: int = 3,
    limit: int = 1000,
    source_snapshot_date: str | None = None,
) -> pd.DataFrame:
    """Fetch openFDA count-derived weak reporting-enrichment rows."""
    active_set = {normalize_active_ingredient_name(value) for value in active_ingredients}
    rows: list[dict[str, object]] = []
    term_list = list(terms)
    for year in years:
        background = client.fetch_count(year, limit=limit)
        background_total = client.fetch_total(year)
        normalized_background = _normalize_count_map(background.counts)
        for term in term_list:
            event_snapshot = client.fetch_count(year, event_term=term.event_term, limit=limit)
            event_total = client.fetch_total(year, event_term=term.event_term)
            snapshot_date = (
                source_snapshot_date
                or event_snapshot.last_updated
                or event_total.last_updated
                or background.last_updated
                or background_total.last_updated
            )
            rows.extend(
                _event_rows(
                    year=year,
                    term=term,
                    active_set=active_set,
                    event_counts=_normalize_count_map(event_snapshot.counts),
                    background_counts=normalized_background,
                    term_total=event_total.total,
                    year_total=background_total.total,
                    minimum_report_count=minimum_report_count,
                    source_snapshot_date=snapshot_date or "",
                )
            )
    return pd.DataFrame(
        rows,
        columns=[
            "active_ingredient",
            "event_term",
            "safety_domain",
            "calendar_quarter",
            "signal_year",
            "report_count",
            "background_count",
            "disproportionality_score",
            "evidence_source",
            "source_snapshot_date",
        ],
    )


def cache_key_for_url(url: str) -> str:
    """Return the deterministic cache filename for an openFDA URL."""
    return f"{hashlib.sha256(url.encode('utf-8')).hexdigest()}.json"


def _event_search(year: int, *, event_term: str | None = None) -> str:
    search = f"receivedate:[{year}0101 TO {year}1231]"
    if event_term:
        search = f'{search} AND {REACTION_EXACT_FIELD}:"{event_term}"'
    return search


def _event_rows(
    *,
    year: int,
    term: OpenFDAEventTerm,
    active_set: set[str],
    event_counts: dict[str, int],
    background_counts: dict[str, int],
    term_total: int,
    year_total: int,
    minimum_report_count: int,
    source_snapshot_date: str,
) -> list[dict[str, object]]:
    rows = []
    for active_ingredient, report_count in event_counts.items():
        if active_ingredient not in active_set or report_count < minimum_report_count:
            continue
        background_count = background_counts.get(active_ingredient, 0)
        if background_count <= 0 or term_total <= 0 or year_total <= 0:
            continue
        rows.append(
            {
                "active_ingredient": active_ingredient,
                "event_term": term.event_term,
                "safety_domain": term.safety_domain,
                "calendar_quarter": "",
                "signal_year": year,
                "report_count": report_count,
                "background_count": background_count,
                "disproportionality_score": _reporting_enrichment(
                    report_count=report_count,
                    background_count=background_count,
                    term_total=term_total,
                    year_total=year_total,
                ),
                "evidence_source": "openfda_drug_event",
                "source_snapshot_date": source_snapshot_date,
            }
        )
    return rows


def _reporting_enrichment(
    *,
    report_count: int,
    background_count: int,
    term_total: int,
    year_total: int,
) -> float:
    if background_count <= 0 or term_total <= 0 or year_total <= 0:
        return 0.0
    drug_term_fraction = report_count / background_count
    background_term_fraction = term_total / year_total
    return drug_term_fraction / background_term_fraction


def _normalize_count_map(counts: dict[str, int]) -> dict[str, int]:
    normalized: dict[str, int] = {}
    for term, count in counts.items():
        key = normalize_active_ingredient_name(term)
        if key:
            normalized[key] = normalized.get(key, 0) + int(count)
    return normalized


def _default_transport(url: str) -> str:
    request = Request(url, headers={"User-Agent": "SafetyAtlas pilot ingestion/0.1"})
    with urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")
