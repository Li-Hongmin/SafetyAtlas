"""GWAS Catalog association normalization for human-genetics evidence."""

from __future__ import annotations

import math
import re
import zipfile
from collections.abc import Iterable
from pathlib import Path

import pandas as pd


GWAS_ASSOCIATIONS_DOWNLOAD_URL = (
    "https://www.ebi.ac.uk/gwas/api/search/downloads/associations/v1.0.2?split=false"
)

RAW_GENETICS_COLUMNS = [
    "target_gene",
    "phenotype",
    "ontology_id",
    "association_score",
    "p_value",
    "evidence_type",
    "source_name",
    "source_snapshot_date",
    "evidence_available_date",
    "pubmed_id",
    "study_accession",
    "effect_direction",
]

GWAS_ASSOCIATION_COLUMNS = [
    "DATE ADDED TO CATALOG",
    "PUBMEDID",
    "MAPPED_GENE",
    "MAPPED GENE(S)",
    "DISEASE/TRAIT",
    "MAPPED_TRAIT",
    "MAPPED_TRAIT_URI",
    "P-VALUE",
    "PVALUE_MLOG",
    "OR or BETA",
    "STUDY ACCESSION",
]

_NULL_VALUES = {"", "-", "NA", "N/A", "NR", "NONE", "NULL", "NAN"}
_ONTOLOGY_ID_PATTERN = re.compile(r"\b[A-Za-z]+_\d+\b")


def read_gwas_associations(path: Path) -> pd.DataFrame:
    """Read a GWAS Catalog associations TSV or single-member ZIP."""
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zip_file:
            member_name = _select_zip_member(zip_file)
            with zip_file.open(member_name) as handle:
                return pd.read_csv(
                    handle,
                    sep="\t",
                    dtype=str,
                    usecols=lambda column: column in set(GWAS_ASSOCIATION_COLUMNS),
                ).fillna("")
    return pd.read_csv(
        path,
        sep="\t",
        dtype=str,
        usecols=lambda column: column in set(GWAS_ASSOCIATION_COLUMNS),
    ).fillna("")


def build_raw_genetics_from_gwas_associations(
    associations: pd.DataFrame,
    target_genes: Iterable[str],
    *,
    source_snapshot_date: str,
    source_name: str = "gwas_catalog",
    max_p_value: float | None = 5e-8,
) -> pd.DataFrame:
    """Convert GWAS Catalog associations into raw genetics evidence rows."""
    if associations.empty:
        return pd.DataFrame(columns=RAW_GENETICS_COLUMNS)

    target_gene_set = {_normalize_gene_symbol(gene) for gene in target_genes}
    target_gene_set.discard("")
    if not target_gene_set:
        return pd.DataFrame(columns=RAW_GENETICS_COLUMNS)

    rows: list[dict[str, float | str]] = []
    for _, association in associations.iterrows():
        p_value = _parse_float(association.get("P-VALUE", ""))
        if max_p_value is not None and (math.isnan(p_value) or p_value > max_p_value):
            continue

        mapped_genes = _mapped_gene_symbols(
            _first_present(association, ("MAPPED_GENE", "MAPPED GENE(S)"))
        )
        matched_genes = sorted(mapped_genes & target_gene_set)
        if not matched_genes:
            continue

        phenotype = _phenotype_text(association)
        ontology_id = _ontology_ids(association.get("MAPPED_TRAIT_URI", ""))
        association_score = _association_score(
            p_value=p_value,
            pvalue_mlog=_parse_float(association.get("PVALUE_MLOG", "")),
        )
        evidence_available_date = _clean_text(association.get("DATE ADDED TO CATALOG", ""))
        pubmed_id = _clean_text(association.get("PUBMEDID", ""))
        study_accession = _clean_text(association.get("STUDY ACCESSION", ""))
        effect_direction = _clean_text(association.get("OR or BETA", ""))
        for target_gene in matched_genes:
            rows.append(
                {
                    "target_gene": target_gene,
                    "phenotype": phenotype,
                    "ontology_id": ontology_id,
                    "association_score": association_score,
                    "p_value": p_value,
                    "evidence_type": "gwas_catalog_association",
                    "source_name": source_name,
                    "source_snapshot_date": source_snapshot_date,
                    "evidence_available_date": evidence_available_date,
                    "pubmed_id": pubmed_id,
                    "study_accession": study_accession,
                    "effect_direction": effect_direction,
                }
            )

    if not rows:
        return pd.DataFrame(columns=RAW_GENETICS_COLUMNS)
    return pd.DataFrame(rows, columns=RAW_GENETICS_COLUMNS).sort_values(
        ["target_gene", "phenotype", "p_value"], kind="stable"
    ).reset_index(drop=True)


def _select_zip_member(zip_file: zipfile.ZipFile) -> str:
    candidates = [
        name
        for name in zip_file.namelist()
        if not name.endswith("/") and Path(name).suffix.lower() in {".tsv", ".txt", ".csv"}
    ]
    if len(candidates) != 1:
        raise ValueError(
            "GWAS associations ZIP must contain exactly one TSV/TXT/CSV member; "
            f"found {len(candidates)}"
        )
    return candidates[0]


def _mapped_gene_symbols(value: object) -> set[str]:
    text = _clean_text(value)
    if not text:
        return set()
    genes: set[str] = set()
    for comma_token in text.split(","):
        for token in re.split(r"\s+-\s+", comma_token):
            gene = _normalize_gene_symbol(token)
            if gene:
                genes.add(gene)
    return genes


def _first_present(row: pd.Series, columns: tuple[str, ...]) -> object:
    for column in columns:
        value = row.get(column, "")
        if _clean_text(value):
            return value
    return ""


def _phenotype_text(row: pd.Series) -> str:
    values: list[str] = []
    for column in ("DISEASE/TRAIT", "MAPPED_TRAIT"):
        for value in _split_trait_values(row.get(column, "")):
            if value and value not in values:
                values.append(value)
    return ";".join(values)


def _split_trait_values(value: object) -> list[str]:
    text = _clean_text(value)
    if not text:
        return []
    return [_clean_text(token) for token in text.split(",") if _clean_text(token)]


def _ontology_ids(value: object) -> str:
    text = _clean_text(value)
    if not text:
        return ""
    ontology_ids = sorted({match.group(0).upper() for match in _ONTOLOGY_ID_PATTERN.finditer(text)})
    return ";".join(ontology_ids)


def _association_score(*, p_value: float, pvalue_mlog: float) -> float:
    if not math.isnan(pvalue_mlog) and pvalue_mlog > 0:
        mlog = pvalue_mlog
    elif not math.isnan(p_value) and p_value > 0:
        mlog = -math.log10(p_value)
    else:
        return 0.0
    return min(max(mlog, 0.0), 50.0) / 50.0


def _parse_float(value: object) -> float:
    text = _clean_text(value).replace(",", "")
    if not text:
        return math.nan
    try:
        return float(text)
    except ValueError:
        return math.nan


def _normalize_gene_symbol(value: object) -> str:
    text = _clean_text(value).upper()
    if text in _NULL_VALUES:
        return ""
    return text


def _clean_text(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    text = str(value).strip()
    if text.upper() in _NULL_VALUES:
        return ""
    return re.sub(r"\s+", " ", text)
