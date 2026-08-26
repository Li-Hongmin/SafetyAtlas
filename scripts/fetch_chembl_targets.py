#!/usr/bin/env python3
"""Fetch ChEMBL mechanism target edges for SafetyAtlas seed features."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from safetyatlas.mechanism.chembl import ChEMBLClient  # noqa: E402
from safetyatlas.mechanism.chembl import target_edges_to_frame  # noqa: E402
from safetyatlas.regulatory.label_changes import normalize_active_ingredient_name  # noqa: E402


_LIVE_SESSION = requests.Session()
_LIVE_SESSION.headers.update({"User-Agent": "SafetyAtlas pilot ingestion/0.1"})
_LIVE_SESSION.mount(
    "https://",
    HTTPAdapter(
        max_retries=Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
    ),
)


def parse_ingredients(value: str | None, outcomes_path: Path | None) -> list[str]:
    """Read active ingredients from a comma list or outcomes.csv."""
    ingredients: set[str] = set()
    if value:
        ingredients.update(
            normalize_active_ingredient_name(item)
            for item in value.split(",")
            if item.strip()
        )
    if outcomes_path is not None:
        outcomes = pd.read_csv(outcomes_path)
        ingredients.update(
            normalize_active_ingredient_name(str(item))
            for item in outcomes["active_ingredient"].dropna().unique()
        )
    return sorted(ingredients)


def cached_transport(cache_dir: Path):
    """Return a transport that serves JSON payloads from a URL-keyed cache directory."""

    def transport(url: str) -> str:
        for path in cache_paths(cache_dir, url):
            if path_exists(path):
                return path.read_text(encoding="utf-8")
        return cache_paths(cache_dir, url)[0].read_text(encoding="utf-8")

    return transport


def caching_transport(cache_dir: Path, fallback_transport):
    """Return a transport that reads cached JSON and writes missing fallback responses."""
    cache_dir.mkdir(parents=True, exist_ok=True)

    def transport(url: str) -> str:
        paths = cache_paths(cache_dir, url)
        for path in paths:
            if path_exists(path):
                return path.read_text(encoding="utf-8")
        path = paths[0]
        payload = fallback_transport(url)
        path.write_text(payload, encoding="utf-8")
        return payload

    return transport


def mock_transport(mock_payloads: list[list[str]] | None):
    """Return a URL-keyed mock transport for deterministic CLI tests."""
    payload_by_url = {url: payload for url, payload in mock_payloads or []}

    def transport(url: str) -> str:
        try:
            return payload_by_url[url]
        except KeyError as error:
            raise KeyError(f"no mock JSON payload for URL: {url}") from error

    return transport


def live_transport(url: str) -> str:
    """Fetch a ChEMBL JSON URL using the same lightweight user agent as the package client."""
    response = _LIVE_SESSION.get(url, timeout=30)
    response.raise_for_status()
    return response.text


def cache_key(url: str) -> str:
    """Make a short stable URL cache key."""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def legacy_cache_key(url: str) -> str:
    """Make the legacy URL cache key used by earlier tests and caches."""
    return url.replace("/", "_").replace("?", "_").replace("&", "_").replace(":", "_")


def cache_paths(cache_dir: Path, url: str) -> list[Path]:
    """Return preferred and legacy cache paths for a ChEMBL URL."""
    return [
        cache_dir / f"{cache_key(url)}.json",
        cache_dir / f"{legacy_cache_key(url)}.json",
    ]


def path_exists(path: Path) -> bool:
    """Return whether a cache path exists, ignoring invalid legacy path lengths."""
    try:
        return path.exists()
    except OSError:
        return False


def build_transport(
    *,
    read_cache_dir: Path | None,
    write_cache_dir: Path | None,
    mock_payloads: list[list[str]] | None,
):
    """Build the ChEMBL JSON transport requested by CLI options."""
    if read_cache_dir is not None and write_cache_dir is not None:
        raise SystemExit("use only one of --json-cache-dir or --write-json-cache-dir")
    if read_cache_dir is not None:
        return cached_transport(read_cache_dir)

    fallback = mock_transport(mock_payloads) if mock_payloads else live_transport
    if write_cache_dir is not None:
        return caching_transport(write_cache_dir, fallback)
    if mock_payloads:
        return fallback
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--active-ingredients")
    parser.add_argument("--outcomes", type=Path)
    parser.add_argument("--json-cache-dir", type=Path)
    parser.add_argument("--write-json-cache-dir", type=Path)
    parser.add_argument("--mock-json-payload", action="append", nargs=2, metavar=("URL", "JSON"))
    parser.add_argument("--progress-every", type=int, default=0)
    parser.add_argument("--source-snapshot-date")
    parser.add_argument("--output-target-edges", type=Path, required=True)
    args = parser.parse_args()

    ingredients = parse_ingredients(args.active_ingredients, args.outcomes)
    if not ingredients:
        raise SystemExit("provide --active-ingredients or --outcomes with active_ingredient column")

    transport = build_transport(
        read_cache_dir=args.json_cache_dir,
        write_cache_dir=args.write_json_cache_dir,
        mock_payloads=args.mock_json_payload,
    )
    client = ChEMBLClient(
        transport=transport,
        source_snapshot_date=args.source_snapshot_date,
    )
    edges = []
    for index, ingredient in enumerate(ingredients, start=1):
        edges.extend(client.fetch_target_edges(ingredient))
        if args.progress_every and index % args.progress_every == 0:
            print(
                json.dumps(
                    {
                        "processed_active_ingredients": index,
                        "total_active_ingredients": len(ingredients),
                        "target_edges": len(edges),
                    },
                    sort_keys=True,
                ),
                file=sys.stderr,
            )

    frame = target_edges_to_frame(edges).drop_duplicates()
    args.output_target_edges.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output_target_edges, index=False)
    print(
        json.dumps(
            {
                "active_ingredients": len(ingredients),
                "target_edges": len(frame),
                "output_target_edges": str(args.output_target_edges),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
