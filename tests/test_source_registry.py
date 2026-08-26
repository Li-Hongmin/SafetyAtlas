from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from safetyatlas.source_registry import SourceSnapshot, load_source_snapshots


def test_load_source_snapshots_from_pilot_config() -> None:
    snapshots = load_source_snapshots(Path("configs/pilot_cardio_hepato_renal.yaml"))
    by_name = {snapshot.name: snapshot for snapshot in snapshots}

    assert by_name["fda_srlc"].snapshot_date == date(2026, 6, 12)
    assert by_name["fda_srlc"].allowed_use == "public_research"
    assert by_name["openfda_drug_event"].allowed_use == "weak_signal_research"
    assert by_name["tabula_sapiens"].time_invariant_biology is True
    assert by_name["tabula_sapiens"].snapshot_date is None
    assert by_name["human_protein_atlas_consensus_tissue"].time_invariant_biology is True
    assert by_name["gwas_catalog"].source_url.endswith(
        "/gwas/api/search/downloads/associations/v1.0.2?split=false"
    )
    assert by_name["gwas_catalog"].snapshot_date == date(2026, 6, 1)


def test_source_snapshot_requires_snapshot_date_for_time_varying_source() -> None:
    with pytest.raises(ValidationError, match="snapshot_date"):
        SourceSnapshot(
            name="fda_srlc",
            source_url="https://www.fda.gov/",
            license_note="public FDA page",
            allowed_use="public_research",
        )


def test_source_snapshot_allows_missing_snapshot_date_for_biological_atlas() -> None:
    snapshot = SourceSnapshot(
        name="tabula_sapiens",
        source_url="https://tabula-sapiens-portal.ds.czbiohub.org/",
        license_note="public atlas metadata; verify data license before redistribution",
        allowed_use="feature_engineering",
        time_invariant_biology=True,
    )

    assert snapshot.snapshot_date is None


def test_source_snapshot_requires_url_or_local_path() -> None:
    with pytest.raises(ValidationError, match="source_url or local_path"):
        SourceSnapshot(
            name="missing_location",
            snapshot_date=date(2026, 6, 12),
            license_note="invalid test source",
            allowed_use="public_research",
        )
