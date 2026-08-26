import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_build_bulk_tissue_exposure_seed_cli_writes_exposure_rows(tmp_path: Path) -> None:
    target_edges = tmp_path / "target_edges.csv"
    tissue_expression = tmp_path / "tissue_expression.csv"
    output = tmp_path / "bulk_tissue_exposure.csv"
    pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "GENE1", "target_weight": 0.5},
            {"active_ingredient": "drug_a", "target_gene": "GENE2", "target_weight": 1.0},
        ]
    ).to_csv(target_edges, index=False)
    pd.DataFrame(
        [
            {
                "target_gene": "GENE1",
                "safety_domain": "cardiac",
                "tissue": "heart_left_ventricle",
                "expression_value": 8.0,
                "specificity_value": 0.4,
                "atlas_name": "manual_bulk_tissue_atlas",
                "snapshot_date": "2026-06-12",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "renal",
                "tissue": "kidney_cortex",
                "expression_value": 3.0,
                "specificity_value": 0.5,
                "atlas_name": "manual_bulk_tissue_atlas",
                "snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(tissue_expression, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_bulk_tissue_exposure_seed.py",
            "--target-edges",
            str(target_edges),
            "--tissue-expression",
            str(tissue_expression),
            "--output-bulk-tissue-exposure",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    frame = pd.read_csv(output)
    assert len(frame) == 2
    assert set(frame["safety_domain"]) == {"cardiac", "renal"}
    assert set(frame["atlas_name"]) == {"manual_bulk_tissue_atlas"}
    assert set(frame["source_snapshot_date"]) == {"2026-06-12"}
