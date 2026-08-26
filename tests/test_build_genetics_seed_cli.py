import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_build_genetics_seed_cli_writes_normalized_gene_domain_rows(
    tmp_path: Path,
) -> None:
    raw_genetics = tmp_path / "raw_genetics.csv"
    output = tmp_path / "genetics.csv"
    pd.DataFrame(
        [
            {
                "target_gene": "gene1",
                "phenotype": "Cardiac arrhythmia",
                "evidence_type": "gwas",
                "association_score": 0.7,
                "source_name": "gwas_catalog",
            },
            {
                "target_gene": "GENE2",
                "phenotype": "serum creatinine",
                "evidence_type": "phewas",
                "association_score": 0.2,
                "source_name": "open_targets_genetics",
            },
        ]
    ).to_csv(raw_genetics, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_genetics_seed.py",
            "--raw-genetics",
            str(raw_genetics),
            "--output-genetics",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    summary = json.loads(result.stdout)
    assert summary["genetics_rows"] == 2
    frame = pd.read_csv(output)
    assert list(frame["target_gene"]) == ["GENE1", "GENE2"]
    assert set(frame["safety_domain"]) == {"cardiac", "renal"}
