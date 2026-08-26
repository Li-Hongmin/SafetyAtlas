import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_build_hpa_cell_expression_seed_cli_writes_project_cell_expression(tmp_path: Path) -> None:
    hpa_expression = tmp_path / "rna_single_cell_type.tsv"
    hpa_cell_types = tmp_path / "rna_single_cell_type_cell_types.tsv"
    target_edges = tmp_path / "target_edges.csv"
    output = tmp_path / "cell_expression.csv"

    pd.DataFrame(
        [
            {"Gene": "ENSG1", "Gene name": "EGFR", "Cell type": "cardiomyocytes", "nCPM": 5.0},
            {
                "Gene": "ENSG1",
                "Gene name": "EGFR",
                "Cell type": "vascular endothelial cells",
                "nCPM": 10.0,
            },
            {"Gene": "ENSG1", "Gene name": "EGFR", "Cell type": "b-cells", "nCPM": 100.0},
            {"Gene": "ENSG2", "Gene name": "ALB", "Cell type": "hepatocytes", "nCPM": 25.0},
            {"Gene": "ENSG3", "Gene name": "OTHER", "Cell type": "hepatocytes", "nCPM": 15.0},
        ]
    ).to_csv(hpa_expression, sep="\t", index=False)
    pd.DataFrame(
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
        ]
    ).to_csv(hpa_cell_types, sep="\t", index=False)
    pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "EGFR", "target_weight": 1.0},
            {"active_ingredient": "drug_b", "target_gene": "ALB", "target_weight": 1.0},
        ]
    ).to_csv(target_edges, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_hpa_cell_expression_seed.py",
            "--hpa-expression",
            str(hpa_expression),
            "--hpa-cell-types",
            str(hpa_cell_types),
            "--target-edges",
            str(target_edges),
            "--source-snapshot-date",
            "2026-06-13",
            "--output-cell-expression",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    frame = pd.read_csv(output)
    assert len(frame) == 3
    assert set(frame["target_gene"]) == {"EGFR", "ALB"}
    assert set(frame["safety_domain"]) == {"cardiac", "hepatic"}
    assert set(frame["atlas_name"]) == {"human_protein_atlas_single_cell_type_rna_v25_1"}
    assert set(frame["source_snapshot_date"]) == {"2026-06-13"}
