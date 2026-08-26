import importlib.util
from pathlib import Path

import pandas as pd


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "build_drugs_at_fda_cohort.py"
SPEC = importlib.util.spec_from_file_location("build_drugs_at_fda_cohort", SCRIPT_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_build_drugs_at_fda_cohort_uses_approved_original_submission_date() -> None:
    products = pd.DataFrame(
        [
            {"ApplNo": "000001", "ActiveIngredient": "Drug A"},
            {"ApplNo": "000002", "ActiveIngredient": "Drug B"},
        ]
    )
    applications = pd.DataFrame(
        [
            {"ApplNo": "000001", "ApplType": "NDA"},
            {"ApplNo": "000002", "ApplType": "BLA"},
        ]
    )
    submissions = pd.DataFrame(
        [
            {
                "ApplNo": "000001",
                "SubmissionType": "ORIG",
                "SubmissionStatus": "AP",
                "SubmissionStatusDate": "2016-07-01",
            },
            {
                "ApplNo": "000001",
                "SubmissionType": "SUPPL",
                "SubmissionStatus": "AP",
                "SubmissionStatusDate": "2015-01-01",
            },
            {
                "ApplNo": "000002",
                "SubmissionType": "ORIG",
                "SubmissionStatus": "AP",
                "SubmissionStatusDate": "2014-05-01",
            },
        ]
    )

    approvals, eligibility = MODULE.build_drugs_at_fda_cohort(
        products,
        applications,
        submissions,
        snapshot_date="2026-07-29",
        index_years=[2016, 2017],
    )

    assert len(approvals) == 2
    assert set(eligibility.loc[eligibility["index_year"] == 2016, "active_ingredient"]) == {
        "drug b"
    }
    assert set(eligibility.loc[eligibility["index_year"] == 2017, "active_ingredient"]) == {
        "drug a",
        "drug b",
    }
