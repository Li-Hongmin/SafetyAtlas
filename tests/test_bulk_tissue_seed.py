import pandas as pd

from safetyatlas.mechanism.bulk_tissue import build_bulk_tissue_exposure_seed


def test_build_bulk_tissue_exposure_seed_joins_target_edges_to_tissue_expression() -> None:
    target_edges = pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 0.5},
            {"active_ingredient": "drug_a", "target_gene": "GENE2", "target_weight": 1.0},
            {"active_ingredient": "drug_b", "target_gene": "GENE3", "target_weight": 1.0},
        ]
    )
    tissue_expression = pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "tissue": "heart_left_ventricle",
                "expression_value": 8.0,
                "specificity_value": 0.4,
                "atlas_name": "manual_bulk_tissue_atlas",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "cardiac",
                "tissue": "heart_atrial_appendage",
                "expression_value": 2.0,
                "specificity_value": 0.3,
                "atlas_name": "manual_bulk_tissue_atlas",
            },
        ]
    )

    seed = build_bulk_tissue_exposure_seed(target_edges, tissue_expression)

    assert len(seed) == 2
    assert list(seed["active_ingredient"]) == ["drug_a", "drug_a"]
    assert list(seed["tissue"]) == ["heart_atrial_appendage", "heart_left_ventricle"]
    assert list(seed["target_gene"]) == ["GENE2", "GENE1"]
    assert set(seed["atlas_name"]) == {"manual_bulk_tissue_atlas"}
    assert "GENE3" not in set(seed["target_gene"])


def test_build_bulk_tissue_exposure_seed_normalizes_symbols_and_defaults_specificity() -> None:
    target_edges = pd.DataFrame(
        [{"active_ingredient": "Drug A", "target_gene": "ptgs2", "target_weight": 1.0}]
    )
    tissue_expression = pd.DataFrame(
        [
            {
                "target_gene": "PTGS2",
                "safety_domain": "Cardiac",
                "tissue": "Heart",
                "expression_value": 3.0,
            }
        ]
    )

    seed = build_bulk_tissue_exposure_seed(target_edges, tissue_expression)

    assert seed.loc[0, "active_ingredient"] == "drug a"
    assert seed.loc[0, "target_gene"] == "PTGS2"
    assert seed.loc[0, "safety_domain"] == "cardiac"
    assert seed.loc[0, "specificity_value"] == 1.0
    assert seed.loc[0, "atlas_name"] == "unspecified_bulk_tissue_atlas"


def test_build_bulk_tissue_exposure_seed_collapses_duplicate_drug_target_edges() -> None:
    target_edges = pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 0.5},
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 1.0},
        ]
    )
    tissue_expression = pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "hepatic",
                "tissue": "liver",
                "expression_value": 8.0,
                "specificity_value": 0.5,
            }
        ]
    )

    seed = build_bulk_tissue_exposure_seed(target_edges, tissue_expression)

    assert len(seed) == 1
    assert seed.loc[0, "target_weight"] == 1.0
