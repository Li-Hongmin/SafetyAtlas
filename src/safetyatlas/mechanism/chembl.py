"""ChEMBL mechanism-of-action target ingestion."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd

from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name


CHEMBL_API_BASE = "https://www.ebi.ac.uk/chembl/api/data"


@dataclass(frozen=True)
class ChEMBLMolecule:
    """Resolved ChEMBL molecule identity."""

    chembl_id: str
    pref_name: str | None


@dataclass(frozen=True)
class ChEMBLMechanism:
    """Mechanism row linking a molecule to a ChEMBL target."""

    molecule_chembl_id: str
    target_chembl_id: str
    mechanism_of_action: str | None
    action_type: str | None
    direct_interaction: bool
    molecular_mechanism: bool


@dataclass(frozen=True)
class ChEMBLTargetEdge:
    """Drug-target edge compatible with SafetyAtlas target seed tables."""

    active_ingredient: str
    target_gene: str
    target_weight: float
    evidence_source: str
    molecule_chembl_id: str
    target_chembl_id: str
    mechanism_of_action: str | None
    action_type: str | None
    resolved_query: str
    resolution_strategy: str
    source_snapshot_date: str | None = None

    def to_row(self) -> dict[str, object]:
        return asdict(self)


_SALT_OR_FORM_SUFFIXES = (
    "acetate",
    "besylate",
    "bicarbonate",
    "bisulfate",
    "bitartrate",
    "bromide",
    "calcium",
    "carbonate",
    "chloride",
    "citrate",
    "fumarate",
    "hemifumarate",
    "hydrobromide",
    "hydrochloride",
    "lactate",
    "magnesium",
    "malate",
    "maleate",
    "mesylate",
    "nitrate",
    "phosphate",
    "potassium",
    "sodium",
    "succinate",
    "sulfate",
    "tartrate",
    "tosylate",
)
_GENERIC_PARENT_NAMES = {
    "barium",
    "calcium",
    "chloride",
    "magnesium",
    "potassium",
    "sodium",
}


def build_molecule_search_url(active_ingredient: str, limit: int = 5) -> str:
    """Build ChEMBL molecule search URL."""
    return f"{CHEMBL_API_BASE}/molecule/search.json?{urlencode({'q': active_ingredient, 'limit': limit})}"


def build_mechanism_url(molecule_chembl_id: str, limit: int = 1000) -> str:
    """Build ChEMBL mechanism endpoint URL."""
    return (
        f"{CHEMBL_API_BASE}/mechanism.json?"
        f"{urlencode({'molecule_chembl_id': molecule_chembl_id, 'limit': limit})}"
    )


def build_target_url(target_chembl_id: str) -> str:
    """Build ChEMBL target endpoint URL."""
    return f"{CHEMBL_API_BASE}/target/{target_chembl_id}.json"


def ingredient_query_candidates(active_ingredient: str) -> list[tuple[str, str]]:
    """Return auditable ChEMBL query candidates for an FDA active-ingredient string."""
    normalized = normalize_active_ingredient_name(active_ingredient)
    candidates: list[tuple[str, str]] = [(normalized, "direct")]

    components = _ingredient_components(normalized)
    if len(components) > 1:
        for component in components:
            _append_candidate(candidates, component, "component")
            parent = _salt_stripped_parent(component)
            if parent is not None:
                _append_candidate(candidates, parent, "component_parent")
        return candidates

    parent = _salt_stripped_parent(normalized)
    if parent is not None:
        _append_candidate(candidates, parent, "parent")
    return candidates


def parse_molecule_search(payload: dict, query: str | None = None) -> ChEMBLMolecule | None:
    """Return the best molecule search result for a ChEMBL query."""
    molecules = payload.get("molecules", [])
    if not molecules:
        return None
    if query is not None:
        normalized_query = normalize_active_ingredient_name(query)
        for molecule in molecules:
            if _molecule_matches_query(molecule, normalized_query):
                return _molecule_from_payload(molecule)
    first = molecules[0]
    return _molecule_from_payload(first)


def parse_mechanisms(payload: dict) -> list[ChEMBLMechanism]:
    """Parse ChEMBL mechanism rows."""
    mechanisms: list[ChEMBLMechanism] = []
    for row in payload.get("mechanisms", []):
        target_chembl_id = row.get("target_chembl_id")
        molecule_chembl_id = row.get("molecule_chembl_id")
        if not target_chembl_id or not molecule_chembl_id:
            continue
        mechanisms.append(
            ChEMBLMechanism(
                molecule_chembl_id=str(molecule_chembl_id),
                target_chembl_id=str(target_chembl_id),
                mechanism_of_action=row.get("mechanism_of_action"),
                action_type=row.get("action_type"),
                direct_interaction=bool(row.get("direct_interaction")),
                molecular_mechanism=bool(row.get("molecular_mechanism")),
            )
        )
    return mechanisms


def parse_target_gene_symbols(payload: dict) -> list[str]:
    """Extract human gene symbols from a ChEMBL target payload."""
    if payload.get("organism") != "Homo sapiens":
        return []
    symbols: set[str] = set()
    for component in payload.get("target_components", []):
        for synonym in component.get("target_component_synonyms", []):
            if synonym.get("syn_type") == "GENE_SYMBOL":
                symbols.add(str(synonym["component_synonym"]))
    return sorted(symbols)


class ChEMBLClient:
    """Minimal ChEMBL client with injectable transport."""

    def __init__(
        self,
        transport: Callable[[str], str] | None = None,
        source_snapshot_date: str | None = None,
    ) -> None:
        self._transport = transport or _default_transport
        self._source_snapshot_date = source_snapshot_date

    def fetch_target_edges(self, active_ingredient: str) -> list[ChEMBLTargetEdge]:
        """Fetch mechanism target edges for one active ingredient."""
        normalized_ingredient = normalize_active_ingredient_name(active_ingredient)
        direct_edges = self._fetch_target_edges_for_query(
            active_ingredient=normalized_ingredient,
            resolved_query=normalized_ingredient,
            resolution_strategy="direct",
        )
        if direct_edges:
            return direct_edges

        edges: list[ChEMBLTargetEdge] = []
        components = _ingredient_components(normalized_ingredient)
        if len(components) > 1:
            for component in components:
                component_edges = self._fetch_target_edges_for_query(
                    active_ingredient=normalized_ingredient,
                    resolved_query=component,
                    resolution_strategy="component",
                )
                if component_edges:
                    edges.extend(component_edges)
                    continue
                parent = _salt_stripped_parent(component)
                if parent is not None:
                    edges.extend(
                        self._fetch_target_edges_for_query(
                            active_ingredient=normalized_ingredient,
                            resolved_query=parent,
                            resolution_strategy="component_parent",
                        )
                    )
            return edges

        parent = _salt_stripped_parent(normalized_ingredient)
        if parent is None:
            return []
        return self._fetch_target_edges_for_query(
            active_ingredient=normalized_ingredient,
            resolved_query=parent,
            resolution_strategy="parent",
        )

    def _fetch_target_edges_for_query(
        self,
        *,
        active_ingredient: str,
        resolved_query: str,
        resolution_strategy: str,
    ) -> list[ChEMBLTargetEdge]:
        molecule = parse_molecule_search(
            self._fetch_json(build_molecule_search_url(resolved_query)),
            query=resolved_query,
        )
        if molecule is None:
            return []

        mechanisms = parse_mechanisms(self._fetch_json(build_mechanism_url(molecule.chembl_id)))
        edges: list[ChEMBLTargetEdge] = []
        for mechanism in mechanisms:
            gene_symbols = parse_target_gene_symbols(
                self._fetch_json(build_target_url(mechanism.target_chembl_id))
            )
            for gene_symbol in gene_symbols:
                edges.append(
                    ChEMBLTargetEdge(
                        active_ingredient=active_ingredient,
                        target_gene=gene_symbol,
                        target_weight=1.0 if mechanism.direct_interaction else 0.5,
                        evidence_source="chembl_mechanism",
                        molecule_chembl_id=molecule.chembl_id,
                        target_chembl_id=mechanism.target_chembl_id,
                        mechanism_of_action=mechanism.mechanism_of_action,
                        action_type=mechanism.action_type,
                        resolved_query=resolved_query,
                        resolution_strategy=resolution_strategy,
                        source_snapshot_date=self._source_snapshot_date,
                    )
                )
        return edges

    def _fetch_json(self, url: str) -> dict:
        return json.loads(self._transport(url))


def target_edges_to_frame(edges: list[ChEMBLTargetEdge]) -> pd.DataFrame:
    """Convert target edges to a stable CSV-ready table."""
    columns = [
        "active_ingredient",
        "target_gene",
        "target_weight",
        "evidence_source",
        "molecule_chembl_id",
        "target_chembl_id",
        "mechanism_of_action",
        "action_type",
        "resolved_query",
        "resolution_strategy",
        "source_snapshot_date",
    ]
    if not edges:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame([edge.to_row() for edge in edges], columns=columns)


def _default_transport(url: str) -> str:
    request = Request(url, headers={"User-Agent": "SafetyAtlas pilot ingestion/0.1"})
    with urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def _molecule_from_payload(payload: dict) -> ChEMBLMolecule:
    return ChEMBLMolecule(
        chembl_id=str(payload["molecule_chembl_id"]),
        pref_name=payload.get("pref_name"),
    )


def _molecule_matches_query(molecule: dict, normalized_query: str) -> bool:
    names = [molecule.get("pref_name")]
    names.extend(
        synonym.get("molecule_synonym")
        for synonym in molecule.get("molecule_synonyms", []) or []
    )
    return any(
        normalize_active_ingredient_name(str(name)) == normalized_query
        for name in names
        if name
    )


def _ingredient_components(active_ingredient: str) -> list[str]:
    return [
        component.strip()
        for component in re.split(r"\s*;\s*", active_ingredient)
        if component.strip()
    ]


def _salt_stripped_parent(active_ingredient: str) -> str | None:
    parent = active_ingredient.strip()
    while True:
        stripped = _strip_one_suffix(parent)
        if stripped == parent:
            break
        parent = stripped
    parent = re.sub(r"\s+", " ", parent).strip()
    if parent == active_ingredient or not parent or parent in _GENERIC_PARENT_NAMES:
        return None
    return parent


def _strip_one_suffix(active_ingredient: str) -> str:
    suffix_pattern = "|".join(re.escape(suffix) for suffix in _SALT_OR_FORM_SUFFIXES)
    return re.sub(
        rf"\s+(?:{suffix_pattern})$",
        "",
        active_ingredient,
        flags=re.IGNORECASE,
    ).strip()


def _append_candidate(
    candidates: list[tuple[str, str]],
    query: str,
    strategy: str,
) -> None:
    if query and query not in {candidate[0] for candidate in candidates}:
        candidates.append((query, strategy))
