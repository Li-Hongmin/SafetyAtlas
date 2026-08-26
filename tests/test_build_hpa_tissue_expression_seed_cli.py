import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_build_hpa_tissue_expression_seed_cli_writes_project_tissue_expression(
    tmp_path: Path,
) -> None:
    hpa_expression = tmp_path / "rna_tissue_consensus.tsv"
    target_edges = tmp_path / "target_edges.csv"
    output = tmp_path / "tissue_expression.csv"

    pd.DataFrame(
        [
            {"Gene": "ENSG1", "Gene name": "EGFR", "Tissue": "heart muscle", "nTPM": 5.0},
            {"Gene": "ENSG1", "Gene name": "EGFR", "Tissue": "brain", "nTPM": 10.0},
            {"Gene": "ENSG2", "Gene name": "ALB", "Tissue": "liver", "nTPM": 25.0},
            {"Gene": "ENSG3", "Gene name": "OTHER", "Tissue": "kidney", "nTPM": 15.0},
        ]
    ).to_csv(hpa_expression, sep="\t", index=False)
    pd.DataFrame(
        [
            {"active_ingredient": "drug_a", "target_gene": "EGFR", "target_weight": 1.0},
            {"active_ingredient": "drug_b", "target_gene": "ALB", "target_weight": 1.0},
        ]
    ).to_csv(target_edges, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_hpa_tissue_expression_seed.py",
            "--hpa-tissue-expression",
            str(hpa_expression),
            "--target-edges",
            str(target_edges),
            "--source-snapshot-date",
            "2026-06-13",
            "--output-tissue-expression",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    frame = pd.read_csv(output)
    assert len(frame) == 2
    assert set(frame["target_gene"]) == {"EGFR", "ALB"}
    assert set(frame["safety_domain"]) == {"cardiac", "hepatic"}
    assert set(frame["atlas_name"]) == {"human_protein_atlas_consensus_tissue_rna_v25_1"}
    assert set(frame["source_snapshot_date"]) == {"2026-06-13"}
