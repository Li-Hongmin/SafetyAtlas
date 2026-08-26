import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from safetyatlas.pharmacovigilance.openfda_event import (
    build_event_count_url,
    build_event_total_url,
    cache_key_for_url,
)


def test_fetch_openfda_weak_signals_cli_uses_cached_count_responses(tmp_path: Path) -> None:
    active_ingredients_path = tmp_path / "active_ingredients.csv"
    terms_path = tmp_path / "terms.csv"
    cache_dir = tmp_path / "openfda_cache"
    raw_output = tmp_path / "raw_weak_signals.csv"
    weak_output = tmp_path / "weak_signals.csv"
    cache_dir.mkdir()

    pd.DataFrame([{"active_ingredient": "ibuprofen"}]).to_csv(
        active_ingredients_path, index=False
    )
    pd.DataFrame(
        [{"safety_domain": "renal", "event_term": "ACUTE KIDNEY INJURY"}]
    ).to_csv(terms_path, index=False)
    _write_cached_json(
        cache_dir,
        build_event_count_url(2024, limit=500),
        {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 0}},
            "results": [{"term": "IBUPROFEN", "count": 100}],
        },
    )
    _write_cached_json(
        cache_dir,
        build_event_total_url(2024),
        {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 10000}},
            "results": [{}],
        },
    )
    _write_cached_json(
        cache_dir,
        build_event_count_url(2024, event_term="ACUTE KIDNEY INJURY", limit=500),
        {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 0}},
            "results": [{"term": "IBUPROFEN", "count": 20}],
        },
    )
    _write_cached_json(
        cache_dir,
        build_event_total_url(2024, event_term="ACUTE KIDNEY INJURY"),
        {
            "meta": {"last_updated": "2026-06-01", "results": {"total": 200}},
            "results": [{}],
        },
    )

    result = subprocess.run(
        [
            sys.executable,
            "scripts/fetch_openfda_weak_signals.py",
            "--active-ingredients",
            str(active_ingredients_path),
            "--term-csv",
            str(terms_path),
            "--start-year",
            "2024",
            "--end-year",
            "2024",
            "--cache-dir",
            str(cache_dir),
            "--offline",
            "--output-raw-weak-signals",
            str(raw_output),
            "--output-weak-signals",
            str(weak_output),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    summary = json.loads(result.stdout)
    assert summary["raw_weak_signal_rows"] == 1
    assert summary["weak_signal_rows"] == 1
    raw = pd.read_csv(raw_output)
    weak = pd.read_csv(weak_output)
    assert raw.loc[0, "disproportionality_score"] == 10.0
    assert weak.loc[0, "signal_score"] == 10.0
    assert weak.loc[0, "evidence_source"] == "openfda_drug_event"


def _write_cached_json(cache_dir: Path, url: str, payload: dict) -> None:
    (cache_dir / cache_key_for_url(url)).write_text(json.dumps(payload), encoding="utf-8")
