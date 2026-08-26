import pandas as pd
import pytest

from safetyatlas.mechanism.genetics import build_genetics_seed


def test_build_genetics_seed_maps_phenotypes_and_aggregates_gene_domain_scores() -> None:
    raw_evidence = pd.DataFrame(
        [
            {
                "target_gene": "gene1",
                "phenotype": "Cardiac arrhythmia",
                "evidence_type": "gwas",
                "association_score": 0.4,
                "source_name": "gwas_catalog",
                "source_snapshot_date": "2026-06-12",
                "evidence_available_date": "2020-09-21",
            },
            {
                "target_gene": "GENE1",
                "phenotype": "heart failure",
                "evidence_type": "phewas",
                "association_score": 0.8,
                "source_name": "open_targets_genetics",
                "source_snapshot_date": "2026-06-12",
                "evidence_available_date": "2023-01-15",
            },
            {
                "target_gene": "GENE2",
                "phenotype": "serum creatinine",
                "safety_domain": "RENAL",
                "evidence_type": "gwas",
                "association_score": 0.3,
                "source_name": "gwas_catalog",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    )

    seed = build_genetics_seed(raw_evidence)

    assert list(seed["target_gene"]) == ["GENE1", "GENE2"]
    assert list(seed["safety_domain"]) == ["cardiac", "renal"]
    assert seed.loc[0, "association_score"] == pytest.approx(0.8)
    assert seed.loc[0, "evidence_count"] == 2
    assert seed.loc[0, "evidence_type"] == "gwas;phewas"
    assert seed.loc[0, "source_name"] == "gwas_catalog;open_targets_genetics"
    assert seed.loc[0, "supporting_phenotypes"] == "Cardiac arrhythmia;heart failure"
    assert seed.loc[0, "first_evidence_available_year"] == 2020
    assert seed.loc[0, "last_evidence_available_year"] == 2023


def test_build_genetics_seed_filters_rows_without_pilot_domain() -> None:
    raw_evidence = pd.DataFrame(
        [
            {
                "target_gene": "GENE3",
                "phenotype": "skin rash",
                "evidence_type": "gwas",
                "association_score": 0.9,
                "source_name": "gwas_catalog",
            }
        ]
    )

    seed = build_genetics_seed(raw_evidence)

    assert seed.empty
