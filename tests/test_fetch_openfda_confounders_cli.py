import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from safetyatlas.regulatory.openfda import build_label_query_url
from safetyatlas.regulatory.openfda_confounders import cache_key_for_url


def test_fetch_openfda_confounders_cli_writes_reproducible_confounder_seed(
    tmp_path: Path,
) -> None:
    active_ingredients = tmp_path / "active_ingredients.csv"
    label_changes = tmp_path / "label_changes.csv"
    cache_dir = tmp_path / "cache"
    output = tmp_path / "confounders.csv"

    pd.DataFrame([{"active_ingredient": "ibuprofen"}]).to_csv(active_ingredients, index=False)
    pd.DataFrame(
        [{"active_ingredient": "ibuprofen", "change_date": "2019-06-01"}]
    ).to_csv(label_changes, index=False)
    url = build_label_query_url("ibuprofen", limit=2)
    cache_dir.mkdir()
    (cache_dir / cache_key_for_url(url)).write_text(
        json.dumps(
            {
                "meta": {"last_updated": "2026-06-11"},
                "results": [
                    {
                        "effective_time": "20220101",
                        "openfda": {
                            "pharm_class_epc": ["Nonsteroidal Anti-inflammatory Drug [EPC]"]
                        },
                        "indications_and_usage": ["For temporary relief of minor aches and pain."],
                        "warnings": ["Stomach bleeding warning."],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "scripts/fetch_openfda_confounders.py",
            "--active-ingredients",
            str(active_ingredients),
            "--label-changes",
            str(label_changes),
            "--cache-dir",
            str(cache_dir),
            "--offline",
            "--limit",
            "2",
            "--as-of-year",
            "2026",
            "--output-confounders",
            str(output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stderr
    frame = pd.read_csv(output)
    assert list(frame["active_ingredient"]) == ["ibuprofen"]
    assert frame.loc[0, "therapeutic_class"] == "Nonsteroidal Anti-inflammatory Drug [EPC]"
    assert frame.loc[0, "indication"] == "pain_inflammation"
    assert frame.loc[0, "drug_age_years"] == 7
    assert frame.loc[0, "label_length_chars"] > 0
    assert frame.loc[0, "active_ingredient_family"] == "ibuprofen"
