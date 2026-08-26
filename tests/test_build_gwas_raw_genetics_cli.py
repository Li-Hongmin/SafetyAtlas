import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd


def test_build_gwas_raw_genetics_cli_writes_existing_raw_schema(tmp_path: Path) -> None:
    associations_tsv = tmp_path / "associations.tsv"
    associations_tsv.write_text(
        "DATE ADDED TO CATALOG\tPUBMEDID\tMAPPED GENE(S)\tDISEASE/TRAIT\tMAPPED_TRAIT\tMAPPED_TRAIT_URI\tP-VALUE\tPVALUE_MLOG\tOR or BETA\tSTUDY ACCESSION\n"
        "2020-09-21\t32888493\tACE, PCSK9\theart disease\tcardiac arrhythmia\thttp://www.ebi.ac.uk/efo/EFO_0004269\t1E-9\t9\t1.1\tGCST90002322\n"
    )
    associations_zip = tmp_path / "gwas_catalog_v1.0.2-associations_e115_r2026-06-01_full.zip"
    with zipfile.ZipFile(associations_zip, "w") as zip_file:
        zip_file.write(associations_tsv, arcname="gwas_catalog-associations.tsv")

    target_edges = tmp_path / "target_edges.csv"
    pd.DataFrame(
        [
            {"active_ingredient": "drug-a", "target_gene": "ACE", "target_weight": 1.0},
            {"active_ingredient": "drug-b", "target_gene": "GENE2", "target_weight": 1.0},
        ]
    ).to_csv(target_edges, index=False)
    output = tmp_path / "raw_genetics_evidence.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_gwas_raw_genetics.py",
            "--associations",
            str(associations_zip),
            "--target-edges",
            str(target_edges),
            "--source-snapshot-date",
            "2026-06-01",
            "--output-raw-genetics",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["raw_genetics_rows"] == 1
    assert summary["target_gene_count"] == 2
    assert summary["source_snapshot_date"] == "2026-06-01"

    frame = pd.read_csv(output)
    assert list(frame.columns) == [
        "target_gene",
        "phenotype",
        "ontology_id",
        "association_score",
        "p_value",
        "evidence_type",
        "source_name",
        "source_snapshot_date",
        "evidence_available_date",
        "pubmed_id",
        "study_accession",
        "effect_direction",
    ]
    assert frame.loc[0, "target_gene"] == "ACE"
    assert frame.loc[0, "association_score"] == 0.18
