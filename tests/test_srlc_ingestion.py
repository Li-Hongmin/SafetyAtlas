from datetime import date

import pandas as pd

from safetyatlas.regulatory.srlc import (
    infer_pilot_safety_domains,
    parse_srlc_detail_csv,
    srlc_details_to_label_changes,
    write_label_changes_csv,
)
from safetyatlas.schemas import LabelSection, SafetyDomain


SAMPLE_SRLC_CSV = '''"Section Title","Title","Description","Appl No","Appl Type","Drug Name","Active Ingredient","Sub No","Sub Type","URL","URL Text"
"Warnings and Precautions","5.1 QT Prolongation","<u>QT prolongation</u> and ventricular arrhythmia were reported.","123456","NDA","EXAMPLECARD","CARDIOTINIB","12","SUPPL","https://example.test/label.pdf","Approved Drug Label"
"Use in Specific Populations","8.6 Renal Impairment","Dose adjustment is recommended in patients with severe renal impairment.","234567","NDA","EXAMPLERENAL","RENALMAB","3","SUPPL","https://example.test/renal.pdf","Approved Drug Label"
"Warnings and Precautions","5.2 Hepatotoxicity","Serious liver injury and hepatic failure have occurred.","345678","BLA","EXAMPLEHEP","HEPATOMAB","7","SUPPL","https://example.test/hepatic.pdf","Approved Drug Label"
'''


def test_parse_srlc_detail_csv_normalizes_fda_download_rows() -> None:
    details = parse_srlc_detail_csv(
        SAMPLE_SRLC_CSV,
        change_date=date(2024, 5, 20),
        source_url="https://www.accessdata.fda.gov/example",
        snapshot_date=date(2026, 6, 12),
    )

    assert len(details) == 3
    first = details[0]
    assert first.label_section == LabelSection.WARNINGS_AND_PRECAUTIONS
    assert first.active_ingredient == "cardiotinib"
    assert first.application_number == "123456"
    assert first.change_date == date(2024, 5, 20)
    assert first.description_text == "QT prolongation and ventricular arrhythmia were reported."


def test_parse_srlc_detail_csv_tolerates_fda_leading_blank_line() -> None:
    details = parse_srlc_detail_csv(
        "\r\n" + SAMPLE_SRLC_CSV,
        change_date=date(2024, 5, 20),
        source_url="https://www.accessdata.fda.gov/example",
        snapshot_date=date(2026, 6, 12),
    )

    assert len(details) == 3
    assert details[0].label_section == LabelSection.WARNINGS_AND_PRECAUTIONS


def test_parse_srlc_detail_csv_skips_unsupported_pci_pi_mg_rows() -> None:
    csv_text = '''"Section Title","Title","Description","Appl No","Appl Type","Drug Name","Active Ingredient","Sub No","Sub Type","URL","URL Text"
"MG/PCI/PI (Medication Guide/Patient Counseling Information/Package Insert)","n/a","Patient counseling text.","123456","NDA","EXAMPLE","INGREDIENT","1","SUPPL","https://example.test/label.pdf","Approved Drug Label"
"Warnings and Precautions","5.1 QT Prolongation","QT prolongation.","123456","NDA","EXAMPLE","INGREDIENT","1","SUPPL","https://example.test/label.pdf","Approved Drug Label"
'''
    details = parse_srlc_detail_csv(
        csv_text,
        change_date=date(2024, 5, 20),
        source_url="https://www.accessdata.fda.gov/example",
        snapshot_date=date(2026, 6, 12),
    )

    assert len(details) == 1
    assert details[0].label_section == LabelSection.WARNINGS_AND_PRECAUTIONS


def test_parse_srlc_detail_csv_skips_rows_without_active_ingredient() -> None:
    csv_text = '''"Section Title","Title","Description","Appl No","Appl Type","Drug Name","Active Ingredient","Sub No","Sub Type","URL","URL Text"
"Warnings and Precautions","5.1 QT Prolongation","QT prolongation.","123456","NDA","EXAMPLE","","1","SUPPL","https://example.test/label.pdf","Approved Drug Label"
"Warnings and Precautions","5.1 QT Prolongation","QT prolongation.","123456","NDA","EXAMPLE","INGREDIENT","1","SUPPL","https://example.test/label.pdf","Approved Drug Label"
'''
    details = parse_srlc_detail_csv(
        csv_text,
        change_date=date(2024, 5, 20),
        source_url="https://www.accessdata.fda.gov/example",
        snapshot_date=date(2026, 6, 12),
    )

    assert len(details) == 1
    assert details[0].active_ingredient == "ingredient"


def test_infer_pilot_safety_domains_maps_cardiac_hepatic_and_renal_text() -> None:
    assert infer_pilot_safety_domains("QT prolongation ventricular arrhythmia") == [
        SafetyDomain.CARDIAC
    ]
    assert infer_pilot_safety_domains("Serious hepatic failure and liver injury") == [
        SafetyDomain.HEPATIC
    ]
    assert infer_pilot_safety_domains("Severe renal impairment and kidney injury") == [
        SafetyDomain.RENAL
    ]


def test_srlc_details_to_label_changes_emits_one_record_per_pilot_domain() -> None:
    details = parse_srlc_detail_csv(
        SAMPLE_SRLC_CSV,
        change_date=date(2024, 5, 20),
        source_url="https://www.accessdata.fda.gov/example",
        snapshot_date=date(2026, 6, 12),
    )

    records = srlc_details_to_label_changes(details)

    assert [record.safety_domain for record in records] == [
        SafetyDomain.CARDIAC,
        SafetyDomain.RENAL,
        SafetyDomain.HEPATIC,
    ]
    assert records[0].source == "fda_srlc"
    assert records[0].source_snapshot_date == date(2026, 6, 12)
    assert records[0].evidence_url == "https://example.test/label.pdf"
    assert records[0].normalized_event == "5.1 qt prolongation"


def test_write_label_changes_csv_round_trips_pilot_records(tmp_path) -> None:
    details = parse_srlc_detail_csv(
        SAMPLE_SRLC_CSV,
        change_date=date(2024, 5, 20),
        source_url="https://www.accessdata.fda.gov/example",
        snapshot_date=date(2026, 6, 12),
    )
    records = srlc_details_to_label_changes(details)
    output_path = tmp_path / "srlc_label_changes.csv"

    write_label_changes_csv(records, output_path)

    frame = pd.read_csv(output_path)
    assert list(frame["safety_domain"]) == ["cardiac", "renal", "hepatic"]
    assert set(frame["source_snapshot_date"]) == {"2026-06-12"}
    assert set(frame["label_section"]) == {
        "warnings_and_precautions",
        "use_in_specific_populations",
    }
