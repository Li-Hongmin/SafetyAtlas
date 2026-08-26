import pandas as pd
import pytest

from safetyatlas.mechanism.hpa_cell_type import build_hpa_cell_expression_seed


def test_build_hpa_cell_expression_seed_maps_hpa_cell_types_to_pilot_domains() -> None:
    expression = pd.DataFrame(
        [
            {"Gene": "ENSG1", "Gene name": "egfr", "Cell type": "cardiomyocytes", "nCPM": 5.0},
            {
                "Gene": "ENSG1",
                "Gene name": "egfr",
                "Cell type": "vascular endothelial cells",
                "nCPM": 10.0,
            },
            {"Gene": "ENSG1", "Gene name": "egfr", "Cell type": "b-cells", "nCPM": 100.0},
            {"Gene": "ENSG2", "Gene name": "ALB", "Cell type": "hepatocytes", "nCPM": 30.0},
            {"Gene": "ENSG3", "Gene name": "SLC22A2", "Cell type": "podocytes", "nCPM": 0.0},
            {
                "Gene": "ENSG3",
                "Gene name": "SLC22A2",
                "Cell type": "proximal tubule cells",
                "nCPM": 20.0,
            },
        ]
    )
    cell_types = pd.DataFrame(
        [
            {
                "Cell type": "cardiomyocytes",
                "Cell type group": "myocytes",
                "Cell type class": "muscle cells",
            },
            {
                "Cell type": "vascular endothelial cells",
                "Cell type group": "endothelial cells",
                "Cell type class": "endothelial and mural cells",
            },
            {
                "Cell type": "hepatocytes",
                "Cell type group": "hepatocytes",
                "Cell type class": "specialized epithelial cells",
            },
            {
                "Cell type": "podocytes",
                "Cell type group": "renal nephron cells",
                "Cell type class": "specialized epithelial cells",
            },
            {
                "Cell type": "proximal tubule cells",
                "Cell type group": "renal nephron cells",
                "Cell type class": "specialized epithelial cells",
            },
        ]
    )

    seed = build_hpa_cell_expression_seed(
        expression,
        cell_types,
        target_genes={"EGFR", "ALB", "SLC22A2"},
        source_snapshot_date="2026-06-13",
    )

    assert list(seed["target_gene"]) == ["EGFR", "EGFR", "ALB", "SLC22A2", "SLC22A2"]
    assert list(seed["safety_domain"]) == ["cardiac", "cardiac", "hepatic", "renal", "renal"]
    assert list(seed["cell_type"]) == [
        "cardiomyocyte",
        "vascular_endothelial_cell",
        "hepatocyte",
        "podocyte",
        "proximal_tubule_cell",
    ]
    assert seed.loc[0, "expression_value"] == 5.0
    assert seed.loc[0, "specificity_value"] == pytest.approx(0.05)
    assert seed.loc[1, "specificity_value"] == pytest.approx(0.10)
    assert seed.loc[2, "specificity_value"] == pytest.approx(1.0)
    assert seed.loc[3, "specificity_value"] == pytest.approx(0.0)
    assert seed.loc[4, "specificity_value"] == pytest.approx(1.0)
    assert set(seed["atlas_name"]) == {"human_protein_atlas_single_cell_type_rna_v25_1"}
    assert set(seed["source_snapshot_date"]) == {"2026-06-13"}


def test_build_hpa_cell_expression_seed_filters_to_target_genes() -> None:
    expression = pd.DataFrame(
        [
            {"Gene": "ENSG1", "Gene name": "GENE1", "Cell type": "hepatocytes", "nCPM": 10.0},
            {"Gene": "ENSG2", "Gene name": "GENE2", "Cell type": "hepatocytes", "nCPM": 8.0},
        ]
    )
    cell_types = pd.DataFrame(
        [
            {
                "Cell type": "hepatocytes",
                "Cell type group": "hepatocytes",
                "Cell type class": "specialized epithelial cells",
            }
        ]
    )

    seed = build_hpa_cell_expression_seed(
        expression,
        cell_types,
        target_genes={"GENE2"},
        source_snapshot_date="2026-06-13",
    )

    assert list(seed["target_gene"]) == ["GENE2"]


def test_build_hpa_cell_expression_seed_requires_hpa_expression_columns() -> None:
    with pytest.raises(ValueError, match="missing required HPA expression columns"):
        build_hpa_cell_expression_seed(
            pd.DataFrame([{"Gene name": "EGFR", "nCPM": 10.0}]),
            pd.DataFrame([{"Cell type": "cardiomyocytes"}]),
            source_snapshot_date="2026-06-13",
        )
