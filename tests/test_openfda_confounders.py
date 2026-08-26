import pandas as pd
from urllib.error import HTTPError

from safetyatlas.regulatory.openfda_confounders import (
    OpenFDAConfounderClient,
    build_confounder_rows,
    classify_indication,
    parse_label_confounder_snapshot,
)


def test_parse_label_confounder_snapshot_extracts_classes_indications_and_label_length() -> None:
    payload = {
        "meta": {"last_updated": "2026-06-11", "results": {"total": 1}},
        "results": [
            {
                "effective_time": "20240520",
                "openfda": {
                    "pharm_class_epc": ["Nonsteroidal Anti-inflammatory Drug [EPC]"],
                    "pharm_class_moa": ["Cyclooxygenase Inhibitors [MoA]"],
                },
                "indications_and_usage": ["For relief of pain and inflammation."],
                "warnings": ["Cardiovascular thrombotic events warning."],
                "adverse_reactions": ["Nausea and abdominal pain."],
            }
        ],
    }

    snapshot = parse_label_confounder_snapshot(payload)

    assert snapshot.last_updated == "2026-06-11"
    assert snapshot.records[0].effective_year == 2024
    assert snapshot.records[0].therapeutic_classes == [
        "Nonsteroidal Anti-inflammatory Drug [EPC]",
        "Cyclooxygenase Inhibitors [MoA]",
    ]
    assert snapshot.records[0].indications_text == "For relief of pain and inflammation."
    assert snapshot.records[0].label_length_chars > len("For relief of pain")


def test_classify_indication_maps_label_text_to_broad_research_proxy() -> None:
    assert classify_indication("for treatment of hypertension and heart failure") == "cardiovascular"
    assert classify_indication("for major depressive disorder and seizure prophylaxis") == (
        "neuropsychiatric"
    )
    assert classify_indication("") == "unmapped_indication"


def test_build_confounder_rows_prefers_openfda_classes_and_label_age_proxy() -> None:
    snapshots = {
        "ibuprofen": parse_label_confounder_snapshot(
            {
                "meta": {"last_updated": "2026-06-11"},
                "results": [
                    {
                        "effective_time": "20200101",
                        "openfda": {
                            "pharm_class_epc": ["Nonsteroidal Anti-inflammatory Drug [EPC]"]
                        },
                        "indications_and_usage": ["For temporary relief of minor aches and pain."],
                        "warnings": ["Cardiovascular warning."],
                    },
                    {
                        "effective_time": "20240520",
                        "openfda": {"pharm_class_moa": ["Cyclooxygenase Inhibitors [MoA]"]},
                        "indications_and_usage": ["For fever reduction."],
                    },
                ],
            }
        ),
        "missing": parse_label_confounder_snapshot(
            {"meta": {"last_updated": "2026-06-11"}, "results": []}
        ),
    }
    label_changes = pd.DataFrame(
        [
            {
                "active_ingredient": "ibuprofen",
                "change_date": "2018-03-01",
            }
        ]
    )

    rows = build_confounder_rows(
        active_ingredients=["Ibuprofen", "missing"],
        snapshots=snapshots,
        label_changes=label_changes,
        as_of_year=2026,
    )

    assert list(rows["active_ingredient"]) == ["ibuprofen"]
    row = rows.iloc[0]
    assert row["therapeutic_class"] == "Nonsteroidal Anti-inflammatory Drug [EPC]"
    assert row["indication"] == "pain_inflammation"
    assert row["drug_age_years"] == 8
    assert row["label_length_chars"] > 0
    assert row["active_ingredient_family"] == "ibuprofen"
    assert row["drug_age_proxy_source"] == "first_srlc_change_year"
    assert row["source_snapshot_date"] == "2026-06-11"


def test_openfda_confounder_client_treats_bad_label_queries_as_empty_snapshots() -> None:
    def transport(_url: str) -> str:
        raise HTTPError(_url, 400, "Bad Request", hdrs=None, fp=None)

    client = OpenFDAConfounderClient(transport=transport)

    snapshot = client.fetch_by_substance("bad query term")

    assert snapshot.records == []
    assert snapshot.total == 0
