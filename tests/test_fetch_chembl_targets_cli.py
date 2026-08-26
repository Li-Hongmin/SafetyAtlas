import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

from safetyatlas.mechanism.chembl import (
    build_mechanism_url,
    build_molecule_search_url,
    build_target_url,
)


def test_fetch_chembl_targets_cli_writes_target_edges_from_cached_json(tmp_path: Path) -> None:
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    _write_cache(
        cache_dir,
        build_molecule_search_url("aspirin"),
        {
            "molecules": [
                {
                    "molecule_chembl_id": "CHEMBL25",
                    "pref_name": "ASPIRIN",
                }
            ]
        },
    )
    _write_cache(
        cache_dir,
        build_mechanism_url("CHEMBL25"),
        {
            "mechanisms": [
                {
                    "molecule_chembl_id": "CHEMBL25",
                    "target_chembl_id": "CHEMBL2094253",
                    "mechanism_of_action": "Cyclooxygenase inhibitor",
                    "action_type": "INHIBITOR",
                    "direct_interaction": 1,
                    "molecular_mechanism": 1,
                }
            ]
        },
    )
    _write_cache(
        cache_dir,
        build_target_url("CHEMBL2094253"),
        {
            "organism": "Homo sapiens",
            "target_components": [
                {
                    "target_component_synonyms": [
                        {"component_synonym": "PTGS2", "syn_type": "GENE_SYMBOL"}
                    ]
                }
            ],
        },
    )
    output_path = tmp_path / "target_edges.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/fetch_chembl_targets.py",
            "--active-ingredients",
            "aspirin",
            "--json-cache-dir",
            str(cache_dir),
            "--source-snapshot-date",
            "2026-06-12",
            "--output-target-edges",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    frame = pd.read_csv(output_path)
    assert len(frame) == 1
    assert frame.loc[0, "active_ingredient"] == "aspirin"
    assert frame.loc[0, "target_gene"] == "PTGS2"
    assert frame.loc[0, "evidence_source"] == "chembl_mechanism"
    assert frame.loc[0, "source_snapshot_date"] == "2026-06-12"


def test_fetch_chembl_targets_cli_can_write_and_reuse_json_cache(tmp_path: Path) -> None:
    write_cache_dir = tmp_path / "write_cache"
    output_path = tmp_path / "target_edges.csv"
    replay_path = tmp_path / "target_edges_replay.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/fetch_chembl_targets.py",
            "--active-ingredients",
            "aspirin",
            "--mock-json-payload",
            build_molecule_search_url("aspirin"),
            json.dumps(
                {
                    "molecules": [
                        {
                            "molecule_chembl_id": "CHEMBL25",
                            "pref_name": "ASPIRIN",
                        }
                    ]
                }
            ),
            "--mock-json-payload",
            build_mechanism_url("CHEMBL25"),
            json.dumps(
                {
                    "mechanisms": [
                        {
                            "molecule_chembl_id": "CHEMBL25",
                            "target_chembl_id": "CHEMBL2094253",
                            "mechanism_of_action": "Cyclooxygenase inhibitor",
                            "action_type": "INHIBITOR",
                            "direct_interaction": 1,
                            "molecular_mechanism": 1,
                        }
                    ]
                }
            ),
            "--mock-json-payload",
            build_target_url("CHEMBL2094253"),
            json.dumps(
                {
                    "organism": "Homo sapiens",
                    "target_components": [
                        {
                            "target_component_synonyms": [
                                {"component_synonym": "PTGS2", "syn_type": "GENE_SYMBOL"}
                            ]
                        }
                    ],
                }
            ),
            "--write-json-cache-dir",
            str(write_cache_dir),
            "--source-snapshot-date",
            "2026-06-13",
            "--output-target-edges",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert len(list(write_cache_dir.glob("*.json"))) == 3

    replay = subprocess.run(
        [
            sys.executable,
            "scripts/fetch_chembl_targets.py",
            "--active-ingredients",
            "aspirin",
            "--json-cache-dir",
            str(write_cache_dir),
            "--output-target-edges",
            str(replay_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert replay.returncode == 0
    original = pd.read_csv(output_path).drop(columns=["source_snapshot_date"])
    replayed = pd.read_csv(replay_path).drop(columns=["source_snapshot_date"])
    pd.testing.assert_frame_equal(original, replayed)


def test_fetch_chembl_targets_cli_uses_short_cache_names_for_long_urls(tmp_path: Path) -> None:
    write_cache_dir = tmp_path / "write_cache"
    output_path = tmp_path / "target_edges.csv"
    long_ingredient = ("long synthetic ingredient name " * 10).strip()

    result = subprocess.run(
        [
            sys.executable,
            "scripts/fetch_chembl_targets.py",
            "--active-ingredients",
            long_ingredient,
            "--mock-json-payload",
            build_molecule_search_url(long_ingredient),
            json.dumps({"molecules": []}),
            "--write-json-cache-dir",
            str(write_cache_dir),
            "--output-target-edges",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    cache_files = list(write_cache_dir.glob("*.json"))
    assert len(cache_files) == 1
    assert len(cache_files[0].name) < 80


def test_fetch_chembl_targets_cli_records_resolution_provenance_for_parent_fallback(
    tmp_path: Path,
) -> None:
    write_cache_dir = tmp_path / "write_cache"
    output_path = tmp_path / "target_edges.csv"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/fetch_chembl_targets.py",
            "--active-ingredients",
            "sunitinib malate",
            "--mock-json-payload",
            build_molecule_search_url("sunitinib malate"),
            json.dumps({"molecules": []}),
            "--mock-json-payload",
            build_molecule_search_url("sunitinib"),
            json.dumps(
                {
                    "molecules": [
                        {
                            "molecule_chembl_id": "CHEMBL535",
                            "pref_name": "SUNITINIB",
                        }
                    ]
                }
            ),
            "--mock-json-payload",
            build_mechanism_url("CHEMBL535"),
            json.dumps(
                {
                    "mechanisms": [
                        {
                            "molecule_chembl_id": "CHEMBL535",
                            "target_chembl_id": "CHEMBL203",
                            "mechanism_of_action": "Tyrosine kinase inhibitor",
                            "action_type": "INHIBITOR",
                            "direct_interaction": 1,
                            "molecular_mechanism": 1,
                        }
                    ]
                }
            ),
            "--mock-json-payload",
            build_target_url("CHEMBL203"),
            json.dumps(
                {
                    "organism": "Homo sapiens",
                    "target_components": [
                        {
                            "target_component_synonyms": [
                                {"component_synonym": "FLT3", "syn_type": "GENE_SYMBOL"}
                            ]
                        }
                    ],
                }
            ),
            "--write-json-cache-dir",
            str(write_cache_dir),
            "--source-snapshot-date",
            "2026-06-13",
            "--output-target-edges",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    frame = pd.read_csv(output_path)
    assert len(frame) == 1
    assert frame.loc[0, "active_ingredient"] == "sunitinib malate"
    assert frame.loc[0, "target_gene"] == "FLT3"
    assert frame.loc[0, "resolved_query"] == "sunitinib"
    assert frame.loc[0, "resolution_strategy"] == "parent"


def test_chembl_target_edges_feed_pilot_feature_builder(tmp_path: Path) -> None:
    outcomes = tmp_path / "outcomes.csv"
    target_edges = tmp_path / "target_edges.csv"
    features = tmp_path / "features.csv"
    pd.DataFrame(
        [
            {
                "active_ingredient": "aspirin",
                "safety_domain": "cardiac",
                "label_section": "warnings_and_precautions",
                "index_year": 2023,
                "horizon_years": 2,
            }
        ]
    ).to_csv(outcomes, index=False)
    pd.DataFrame(
        [
            {
                "active_ingredient": "aspirin",
                "target_gene": "PTGS1",
                "target_weight": 1.0,
                "evidence_source": "chembl_mechanism",
            },
            {
                "active_ingredient": "aspirin",
                "target_gene": "PTGS2",
                "target_weight": 1.0,
                "evidence_source": "chembl_mechanism",
            },
        ]
    ).to_csv(target_edges, index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/build_pilot_features.py",
            "--outcomes",
            str(outcomes),
            "--target-edges",
            str(target_edges),
            "--output-features",
            str(features),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    frame = pd.read_csv(features)
    assert frame.loc[0, "target_count"] == 2
    assert frame.loc[0, "target_evidence_count"] == 2


def _write_cache(cache_dir: Path, url: str, payload: dict) -> None:
    safe_name = url.replace("/", "_").replace("?", "_").replace("&", "_").replace(":", "_")
    (cache_dir / f"{safe_name}.json").write_text(json.dumps(payload), encoding="utf-8")
