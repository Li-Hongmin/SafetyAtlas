import pandas as pd

from safetyatlas.mechanism.cell_atlas import build_cell_type_exposure_seed


def test_build_cell_type_exposure_seed_joins_target_edges_to_expression_rows() -> None:
    target_edges = pd.DataFrame(
        [
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE1",
                "target_weight": 0.5,
                "evidence_source": "chembl_mechanism",
            },
            {
                "active_ingredient": "drug_a",
                "target_gene": "GENE2",
                "target_weight": 1.0,
                "evidence_source": "chembl_mechanism",
            },
            {
                "active_ingredient": "drug_b",
                "target_gene": "GENE3",
                "target_weight": 1.0,
                "evidence_source": "chembl_mechanism",
            },
        ]
    )
    expression = pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "cell_type": "cardiomyocyte",
                "expression_value": 10.0,
                "specificity_value": 0.2,
                "atlas_name": "manual_pilot_atlas",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "cardiac",
                "cell_type": "endothelial_cell",
                "expression_value": 2.0,
                "specificity_value": 0.5,
                "atlas_name": "manual_pilot_atlas",
            },
        ]
    )

    seed = build_cell_type_exposure_seed(target_edges, expression)

    assert len(seed) == 2
    assert list(seed["active_ingredient"]) == ["drug_a", "drug_a"]
    assert list(seed["cell_type"]) == ["cardiomyocyte", "endothelial_cell"]
    assert list(seed["target_weight"]) == [0.5, 1.0]
    assert "GENE3" not in set(seed["target_gene"])
    assert set(seed["atlas_name"]) == {"manual_pilot_atlas"}


def test_build_cell_type_exposure_seed_normalizes_gene_symbols_and_domains() -> None:
    target_edges = pd.DataFrame(
        [{"active_ingredient": "Drug A", "target_gene": "ptgs2", "target_weight": 1.0}]
    )
    expression = pd.DataFrame(
        [
            {
                "target_gene": "PTGS2",
                "safety_domain": "Cardiac",
                "cell_type": "cardiomyocyte",
                "expression_value": 3.0,
                "specificity_value": 0.4,
            }
        ]
    )

    seed = build_cell_type_exposure_seed(target_edges, expression)

    assert seed.loc[0, "active_ingredient"] == "drug a"
    assert seed.loc[0, "target_gene"] == "PTGS2"
    assert seed.loc[0, "safety_domain"] == "cardiac"


def test_build_cell_type_exposure_seed_collapses_duplicate_drug_target_edges() -> None:
    target_edges = pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 0.5},
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 1.0},
        ]
    )
    expression = pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "renal",
                "cell_type": "proximal_tubule_cell",
                "expression_value": 4.0,
                "specificity_value": 0.3,
            }
        ]
    )

    seed = build_cell_type_exposure_seed(target_edges, expression)

    assert len(seed) == 1
    assert seed.loc[0, "target_weight"] == 1.0
