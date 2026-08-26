import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_build_cell_type_exposure_seed_cli_writes_exposure_rows(tmp_path: Path) -> None:
    target_edges = tmp_path / "target_edges.csv"
    expression = tmp_path / "cell_expression.csv"
    output = tmp_path / "cell_type_exposure.csv"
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
                "cell_type": "cardiomyocyte",
                "expression_value": 10.0,
                "specificity_value": 0.2,
                "atlas_name": "manual_pilot_atlas",
                "source_snapshot_date": "2026-06-12",
            },
            {
                "target_gene": "GENE2",
                "safety_domain": "renal",
                "cell_type": "proximal_tubule_cell",
                "expression_value": 4.0,
                "specificity_value": 0.3,
                "atlas_name": "manual_pilot_atlas",
                "source_snapshot_date": "2026-06-12",
            },
        ]
    ).to_csv(expression, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_cell_type_exposure_seed.py",
            "--target-edges",
            str(target_edges),
            "--cell-expression",
            str(expression),
            "--output-cell-type-exposure",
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
    assert set(frame["atlas_name"]) == {"manual_pilot_atlas"}
    assert set(frame["source_snapshot_date"]) == {"2026-06-12"}
