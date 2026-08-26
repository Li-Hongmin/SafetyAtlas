import zipfile
from pathlib import Path

import pandas as pd
import pytest

from safetyatlas.mechanism.gwas_catalog import (
    build_raw_genetics_from_gwas_associations,
    read_gwas_associations,
)


def test_build_raw_genetics_from_gwas_associations_filters_targets_and_scores() -> None:
    associations = pd.DataFrame(
        [
            {
                "DATE ADDED TO CATALOG": "2020-09-21",
                "PUBMEDID": "32888493",
                "MAPPED_GENE": "PCSK9, HMGCR - ACE",
                "DISEASE/TRAIT": "Low density lipoprotein cholesterol measurement",
                "MAPPED_TRAIT": "cardiac arrhythmia, serum creatinine measurement",
                "MAPPED_TRAIT_URI": (
                    "http://www.ebi.ac.uk/efo/EFO_0004269, "
                    "http://www.ebi.ac.uk/efo/EFO_0004712"
                ),
                "P-VALUE": "1E-10",
                "PVALUE_MLOG": "10",
                "OR or BETA": "1.20",
                "STUDY ACCESSION": "GCST90002322",
            },
            {
                "DATE ADDED TO CATALOG": "2024-01-15",
                "PUBMEDID": "123",
                "MAPPED_GENE": "PCSK9",
                "DISEASE/TRAIT": "skin pigmentation",
                "MAPPED_TRAIT": "skin pigmentation",
                "MAPPED_TRAIT_URI": "http://www.ebi.ac.uk/efo/EFO_0004717",
                "P-VALUE": "1E-4",
                "PVALUE_MLOG": "4",
                "OR or BETA": "0.80",
                "STUDY ACCESSION": "GCST00000001",
            },
        ]
    )

    raw = build_raw_genetics_from_gwas_associations(
        associations,
        target_genes=["ACE", "PCSK9"],
        source_snapshot_date="2026-06-01",
        max_p_value=5e-8,
    )

    assert list(raw["target_gene"]) == ["ACE", "PCSK9"]
    assert set(raw["phenotype"]) == {
        "Low density lipoprotein cholesterol measurement;cardiac arrhythmia;serum creatinine measurement"
    }
    assert set(raw["ontology_id"]) == {"EFO_0004269;EFO_0004712"}
    assert set(raw["evidence_type"]) == {"gwas_catalog_association"}
    assert set(raw["source_name"]) == {"gwas_catalog"}
    assert set(raw["source_snapshot_date"]) == {"2026-06-01"}
    assert set(raw["evidence_available_date"]) == {"2020-09-21"}
    assert set(raw["pubmed_id"]) == {"32888493"}
    assert set(raw["study_accession"]) == {"GCST90002322"}
    assert set(raw["effect_direction"]) == {"1.20"}
    assert raw["association_score"].tolist() == [pytest.approx(0.2), pytest.approx(0.2)]
    assert raw["p_value"].tolist() == [pytest.approx(1e-10), pytest.approx(1e-10)]


def test_read_gwas_associations_reads_single_member_zip(tmp_path: Path) -> None:
    tsv = tmp_path / "associations.tsv"
    tsv.write_text(
        "MAPPED GENE(S)\tDISEASE/TRAIT\tMAPPED_TRAIT\tMAPPED_TRAIT_URI\tP-VALUE\tPVALUE_MLOG\tOR or BETA\n"
        "ACE\theart disease\tcardiac arrhythmia\thttp://www.ebi.ac.uk/efo/EFO_0004269\t1E-9\t9\t1.1\n"
    )
    archive = tmp_path / "gwas_catalog.zip"
    with zipfile.ZipFile(archive, "w") as zip_file:
        zip_file.write(tsv, arcname="gwas_catalog-associations.tsv")

    frame = read_gwas_associations(archive)

    assert frame.loc[0, "MAPPED GENE(S)"] == "ACE"
    assert frame.loc[0, "P-VALUE"] == "1E-9"


def test_read_gwas_associations_preserves_current_official_mapped_gene_header(
    tmp_path: Path,
) -> None:
    tsv = tmp_path / "associations.tsv"
    tsv.write_text(
        "MAPPED_GENE\tDISEASE/TRAIT\tMAPPED_TRAIT\tMAPPED_TRAIT_URI\tP-VALUE\tPVALUE_MLOG\tOR or BETA\n"
        "PCSK9\theart disease\tcardiac arrhythmia\thttp://www.ebi.ac.uk/efo/EFO_0004269\t1E-9\t9\t1.1\n"
    )

    frame = read_gwas_associations(tsv)

    assert frame.loc[0, "MAPPED_GENE"] == "PCSK9"
