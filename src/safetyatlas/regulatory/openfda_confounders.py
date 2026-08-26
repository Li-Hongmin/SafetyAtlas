"""openFDA label-derived confounder seed utilities."""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pandas as pd

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name
from safetyatlas.regulatory.openfda import build_label_query_url


CONFOUNDER_COLUMNS = [
    "active_ingredient",
    "therapeutic_class",
    "indication",
    "drug_age_years",
    "label_length_chars",
    "active_ingredient_family",
    "confounder_source",
    "source_snapshot_date",
    "drug_age_proxy_source",
]

_PHARM_CLASS_FIELDS = (
    "pharm_class_epc",
    "pharm_class_moa",
    "pharm_class_pe",
    "pharm_class_cs",
)
_LABEL_TEXT_FIELDS = (
    "indications_and_usage",
    "warnings",
    "warnings_and_cautions",
    "adverse_reactions",
    "boxed_warning",
    "contraindications",
    "drug_interactions",
    "use_in_specific_populations",
)
_SALT_WORDS = {
    "acetate",
    "calcium",
    "chloride",
    "hydrobromide",
    "hydrochloride",
    "magnesium",
    "phosphate",
    "potassium",
    "sodium",
    "sulfate",
}
_INDICATION_KEYWORDS = (
    ("cardiovascular", ("hypertension", "heart failure", "angina", "arrhythmia", "coronary")),
    ("renal", ("renal", "kidney", "nephropathy", "dialysis")),
    ("hepatic", ("hepatic", "liver", "hepatitis", "cholestasis", "cirrhosis")),
    ("oncology", ("cancer", "carcinoma", "lymphoma", "leukemia", "tumor", "melanoma")),
    ("infectious_disease", ("infection", "bacterial", "viral", "fungal", "hiv", "influenza")),
    ("endocrine_metabolic", ("diabetes", "glucose", "thyroid", "obesity", "lipid")),
    ("pain_inflammation", ("pain", "inflammation", "arthritis", "fever", "analgesic")),
    ("neuropsychiatric", ("depression", "depressive", "seizure", "epilepsy", "migraine", "psychosis")),
    ("respiratory", ("asthma", "copd", "bronchospasm", "rhinitis")),
    ("gastrointestinal", ("nausea", "ulcer", "reflux", "bowel", "constipation")),
    ("reproductive", ("contraception", "pregnancy", "menopause", "ovulation")),
    ("dermatologic", ("psoriasis", "dermatitis", "acne", "eczema")),
)


@dataclass(frozen=True)
class LabelConfounderRecord:
    """Compact label record fields used for confounder construction."""

    effective_year: int | None
    therapeutic_classes: list[str]
    indications_text: str
    label_length_chars: int


@dataclass(frozen=True)
class LabelConfounderSnapshot:
    """Parsed openFDA label response for confounder construction."""

    last_updated: str | None
    total: int | None
    records: list[LabelConfounderRecord]


class OpenFDAConfounderClient:
    """Minimal openFDA label client with cache/offline support."""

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

    def fetch_by_substance(self, substance_name: str, *, limit: int = 10) -> LabelConfounderSnapshot:
        """Fetch and parse label confounder fields for one substance."""
        url = build_label_query_url(substance_name, limit=limit)
        return parse_label_confounder_snapshot(json.loads(self._fetch_text(url)))

    def _fetch_text(self, url: str) -> str:
        if self._cache_dir is not None:
            cache_path = self._cache_dir / cache_key_for_url(url)
            if cache_path.exists():
                return cache_path.read_text(encoding="utf-8")
            if self._offline:
                raise FileNotFoundError(f"missing cached openFDA label response: {cache_path}")
        if self._sleep_seconds > 0:
            time.sleep(self._sleep_seconds)
        try:
            text = self._transport(url)
        except HTTPError as error:
            if error.code in {400, 404}:
                text = _empty_response_text()
            else:
                raise
        if self._cache_dir is not None:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(text, encoding="utf-8")
        return text


def parse_label_confounder_snapshot(payload: dict) -> LabelConfounderSnapshot:
    """Parse openFDA label JSON into compact confounder fields."""
    meta = payload.get("meta", {})
    result_meta = meta.get("results", {})
    records = [
        LabelConfounderRecord(
            effective_year=_effective_year(result.get("effective_time")),
            therapeutic_classes=_therapeutic_classes(result.get("openfda", {})),
            indications_text=" ".join(_text_values(result.get("indications_and_usage", []))),
            label_length_chars=_label_length_chars(result),
        )
        for result in payload.get("results", [])
    ]
    return LabelConfounderSnapshot(
        last_updated=meta.get("last_updated"),
        total=result_meta.get("total"),
        records=records,
    )


def build_confounder_rows(
    *,
    active_ingredients: Iterable[str],
    snapshots: Mapping[str, LabelConfounderSnapshot],
    label_changes: pd.DataFrame,
    as_of_year: int,
) -> pd.DataFrame:
    """Build one active-ingredient confounder row when openFDA label evidence is available."""
    label_change_years = _label_change_years_by_active_ingredient(label_changes)
    rows = []
    for value in active_ingredients:
        active_ingredient = normalize_active_ingredient_name(str(value))
        if not active_ingredient:
            continue
        snapshot = snapshots.get(active_ingredient)
        if snapshot is None or not snapshot.records:
            continue
        earliest_year, age_source = _earliest_proxy_year(
            active_ingredient,
            snapshot,
            label_change_years,
        )
        rows.append(
            {
                "active_ingredient": active_ingredient,
                "therapeutic_class": _first_therapeutic_class(snapshot),
                "indication": classify_indication(_joined_indications(snapshot)),
                "drug_age_years": max(as_of_year - earliest_year, 0) if earliest_year else 0,
                "label_length_chars": sum(record.label_length_chars for record in snapshot.records),
                "active_ingredient_family": active_ingredient_family(active_ingredient),
                "confounder_source": "openfda_label",
                "source_snapshot_date": snapshot.last_updated or "",
                "drug_age_proxy_source": age_source,
            }
        )
    return pd.DataFrame(rows, columns=CONFOUNDER_COLUMNS).drop_duplicates(
        "active_ingredient",
    )


def classify_indication(indications_text: str) -> str:
    """Map indication text to a broad deterministic research confounder proxy."""
    lowered = indications_text.lower()
    if not lowered.strip():
        return "unmapped_indication"
    for label, keywords in _INDICATION_KEYWORDS:
        if any(keyword in lowered for keyword in keywords):
            return label
    return "other_indication"


def active_ingredient_family(active_ingredient: str) -> str:
    """Return a deterministic active-ingredient-family proxy."""
    tokens = [
        token
        for token in normalize_active_ingredient_name(active_ingredient).replace("/", " ").split()
        if token and token not in _SALT_WORDS
    ]
    return tokens[0] if tokens else "unmapped_active_ingredient_family"


def fetch_label_confounder_snapshots(
    *,
    client: OpenFDAConfounderClient,
    active_ingredients: Iterable[str],
    limit: int = 10,
) -> dict[str, LabelConfounderSnapshot]:
    """Fetch label confounder snapshots keyed by normalized active ingredient."""
    snapshots = {}
    for value in active_ingredients:
        active_ingredient = normalize_active_ingredient_name(str(value))
        if not active_ingredient or active_ingredient in snapshots:
            continue
        snapshots[active_ingredient] = client.fetch_by_substance(active_ingredient, limit=limit)
    return snapshots


def cache_key_for_url(url: str) -> str:
    """Return the deterministic cache filename for an openFDA label URL."""
    return f"{hashlib.sha256(url.encode('utf-8')).hexdigest()}.json"


def _therapeutic_classes(openfda: object) -> list[str]:
    if not isinstance(openfda, dict):
        return []
    classes: list[str] = []
    for field in _PHARM_CLASS_FIELDS:
        classes.extend(_text_values(openfda.get(field, [])))
    return _unique_preserving_order(classes)


def _label_length_chars(result: dict) -> int:
    return sum(
        len(text)
        for field in _LABEL_TEXT_FIELDS
        for text in _text_values(result.get(field, []))
    )


def _text_values(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value.strip()]
    return []


def _effective_year(value: object) -> int | None:
    text = str(value or "").strip()
    if len(text) < 4 or not text[:4].isdigit():
        return None
    return int(text[:4])


def _label_change_years_by_active_ingredient(label_changes: pd.DataFrame) -> dict[str, int]:
    if label_changes.empty or "active_ingredient" not in label_changes or "change_date" not in label_changes:
        return {}
    frame = label_changes[["active_ingredient", "change_date"]].copy()
    frame["active_ingredient"] = frame["active_ingredient"].map(
        lambda value: normalize_active_ingredient_name(str(value))
    )
    frame["change_year"] = pd.to_datetime(frame["change_date"], errors="coerce").dt.year
    frame = frame.dropna(subset=["active_ingredient", "change_year"])
    if frame.empty:
        return {}
    return {
        active_ingredient: int(group["change_year"].min())
        for active_ingredient, group in frame.groupby("active_ingredient")
    }


def _earliest_proxy_year(
    active_ingredient: str,
    snapshot: LabelConfounderSnapshot,
    label_change_years: Mapping[str, int],
) -> tuple[int | None, str]:
    if active_ingredient in label_change_years:
        return label_change_years[active_ingredient], "first_srlc_change_year"
    effective_years = [
        record.effective_year for record in snapshot.records if record.effective_year is not None
    ]
    if effective_years:
        return min(effective_years), "first_openfda_label_effective_year"
    return None, "not_available"


def _first_therapeutic_class(snapshot: LabelConfounderSnapshot) -> str:
    for record in snapshot.records:
        if record.therapeutic_classes:
            return record.therapeutic_classes[0]
    return "unmapped_therapeutic_class"


def _joined_indications(snapshot: LabelConfounderSnapshot) -> str:
    return " ".join(record.indications_text for record in snapshot.records if record.indications_text)


def _unique_preserving_order(values: Iterable[str]) -> list[str]:
    seen = set()
    unique = []
    for value in values:
        if value not in seen:
            unique.append(value)
            seen.add(value)
    return unique


def _default_transport(url: str) -> str:
    request = Request(url, headers={"User-Agent": "SafetyAtlas pilot ingestion/0.1"})
    try:
        with urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8")
    except HTTPError as error:
        if error.code in {400, 404}:
            return _empty_response_text()
        raise


def _empty_response_text() -> str:
    return json.dumps({"meta": {"results": {"total": 0}}, "results": []})
