from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest


SCRIPT = Path(__file__).parents[1] / "scripts/verify_r3_reproduction.py"
SPEC = importlib.util.spec_from_file_location("verify_r3_reproduction", SCRIPT)
assert SPEC and SPEC.loader
verify = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value) + "\n", encoding="utf-8")


def test_inputs_verify_size_and_sha256(tmp_path: Path) -> None:
    root = tmp_path / "bundle"
    reference = root / "reference_outputs"
    input_path = root / "data/prepared.csv"
    input_path.parent.mkdir(parents=True)
    input_path.write_bytes(b"ingredient,label\nA,1\n")
    write_json(
        reference / "input_manifest.json",
        {
            "files": [
                {
                    "path": "data/prepared.csv",
                    "size": input_path.stat().st_size,
                    "sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
                }
            ]
        },
    )

    assert verify.verify_inputs(root, reference) == []
    input_path.write_bytes(b"changed")
    assert "size mismatch" in verify.verify_inputs(root, reference)[0]


def test_recursive_comparison_is_strict_except_for_float_tolerance_and_time() -> None:
    expected = {"n": 7, "score": 0.5, "name": "full", "elapsed_seconds": 1.0}
    actual = {"n": 7, "score": 0.5 + 5e-13, "name": "full", "elapsed_seconds": 99.0}

    assert verify._compare_values(
        actual,
        expected,
        location="manifest",
        ignored_keys=verify.REPRODUCTION_TIME_FIELDS,
    ) == []
    actual["n"] = 7.0
    assert "expected integer" in verify._compare_values(
        actual,
        expected,
        location="manifest",
        ignored_keys=verify.REPRODUCTION_TIME_FIELDS,
    )[0]


def test_metrics_key_rows_and_manuscript_outputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    metrics = tmp_path / "metrics.csv"
    metrics.write_text(
        "model_variant,split,n,auroc\n"
        "label_history,test,12,0.55\n"
        "full_evidence,test,12,0.65\n"
        "full_evidence,validation,10,0.64\n",
        encoding="utf-8",
    )
    rows = verify._read_key_metrics(metrics, ("label_history", "full_evidence"))
    assert rows[("full_evidence", "test")]["auroc"] == pytest.approx(0.65)

    manuscript = tmp_path / "manuscript/jbhi_r3"
    for relative in verify.MANUSCRIPT_FILES:
        path = manuscript / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"artifact")
    main_pdf = manuscript / "safetyatlas_jbhi_framework.pdf"
    supplement_pdf = manuscript / "safetyatlas_jbhi_supplementary_appendix.pdf"
    main_pdf.write_bytes(b"pdf")
    supplement_pdf.write_bytes(b"pdf")
    monkeypatch.setattr(
        verify,
        "_pdf_page_count",
        lambda path: 13 if path == main_pdf else 5,
    )

    assert verify.verify_manuscript(tmp_path) == []
