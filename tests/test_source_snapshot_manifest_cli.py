import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_export_source_snapshots_writes_reproducible_manifest(tmp_path: Path) -> None:
    output_path = tmp_path / "source_snapshots.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/export_source_snapshots.py",
            "--config",
            "configs/pilot_cardio_hepato_renal.yaml",
            "--output-source-snapshots",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    payload = json.loads(result.stdout)
    assert payload["source_snapshot_rows"] > 0
    assert payload["output_source_snapshots"] == str(output_path)

    manifest = pd.read_csv(output_path)
    assert {
        "source_name",
        "source_url",
        "local_path",
        "snapshot_date",
        "license_note",
        "allowed_use",
        "time_invariant_biology",
        "provenance_caveat",
    }.issubset(manifest.columns)

    by_source = manifest.set_index("source_name")
    assert by_source.loc["fda_srlc", "snapshot_date"] == "2026-06-12"
    assert by_source.loc["fda_srlc", "allowed_use"] == "public_research"
    assert bool(by_source.loc["tabula_sapiens", "time_invariant_biology"]) is True
    assert pd.isna(by_source.loc["tabula_sapiens", "snapshot_date"])
    assert manifest["provenance_caveat"].str.contains("not a license grant").all()
