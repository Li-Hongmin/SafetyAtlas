import pandas as pd
import pytest

from safetyatlas.mechanism.hpa_tissue import build_hpa_tissue_expression_seed


def test_build_hpa_tissue_expression_seed_maps_consensus_tissues_to_pilot_domains() -> None:
    expression = pd.DataFrame(
        [
            {"Gene": "ENSG1", "Gene name": "EGFR", "Tissue": "heart muscle", "nTPM": 8.0},
            {"Gene": "ENSG1", "Gene name": "EGFR", "Tissue": "liver", "nTPM": 2.0},
            {"Gene": "ENSG1", "Gene name": "EGFR", "Tissue": "kidney", "nTPM": 4.0},
            {"Gene": "ENSG1", "Gene name": "EGFR", "Tissue": "brain", "nTPM": 16.0},
            {"Gene": "ENSG2", "Gene name": "ALB", "Tissue": "liver", "nTPM": 30.0},
            {"Gene": "ENSG3", "Gene name": "SLC22A2", "Tissue": "kidney", "nTPM": 0.0},
        ]
    )

    seed = build_hpa_tissue_expression_seed(
        expression,
        target_genes={"EGFR", "ALB", "SLC22A2"},
        source_snapshot_date="2026-06-13",
    )

    assert set(zip(seed["target_gene"], seed["safety_domain"], seed["tissue"])) == {
        ("EGFR", "cardiac", "heart_muscle"),
        ("EGFR", "hepatic", "liver"),
        ("EGFR", "renal", "kidney"),
        ("ALB", "hepatic", "liver"),
        ("SLC22A2", "renal", "kidney"),
    }
    by_key = seed.set_index(["target_gene", "safety_domain", "tissue"])
    assert by_key.loc[("EGFR", "cardiac", "heart_muscle"), "expression_value"] == 8.0
    assert by_key.loc[("EGFR", "cardiac", "heart_muscle"), "specificity_value"] == pytest.approx(
        0.5
    )
    assert by_key.loc[("EGFR", "hepatic", "liver"), "specificity_value"] == pytest.approx(0.125)
    assert by_key.loc[("EGFR", "renal", "kidney"), "specificity_value"] == pytest.approx(0.25)
    assert by_key.loc[("ALB", "hepatic", "liver"), "specificity_value"] == pytest.approx(1.0)
    assert by_key.loc[("SLC22A2", "renal", "kidney"), "specificity_value"] == pytest.approx(0.0)
    assert set(seed["atlas_name"]) == {"human_protein_atlas_consensus_tissue_rna_v25_1"}
    assert set(seed["source_snapshot_date"]) == {"2026-06-13"}


def test_build_hpa_tissue_expression_seed_filters_to_target_genes() -> None:
    expression = pd.DataFrame(
        [
            {"Gene": "ENSG1", "Gene name": "GENE1", "Tissue": "liver", "nTPM": 10.0},
            {"Gene": "ENSG2", "Gene name": "GENE2", "Tissue": "liver", "nTPM": 8.0},
        ]
    )

    seed = build_hpa_tissue_expression_seed(
        expression,
        target_genes={"GENE2"},
        source_snapshot_date="2026-06-13",
    )

    assert list(seed["target_gene"]) == ["GENE2"]


def test_build_hpa_tissue_expression_seed_requires_expression_columns() -> None:
    with pytest.raises(ValueError, match="missing required HPA tissue expression columns"):
        build_hpa_tissue_expression_seed(
            pd.DataFrame([{"Gene name": "EGFR", "nTPM": 10.0}]),
            source_snapshot_date="2026-06-13",
        )
