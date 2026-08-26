import json
import subprocess
import sys
from pathlib import Path

import pandas as pd


def test_write_latex_tables_generates_claim_bounded_tables(tmp_path: Path) -> None:
    report_tables = tmp_path / "report_tables"
    report_tables.mkdir()
    output_tex = tmp_path / "manuscript" / "tables.tex"

    pd.DataFrame(
        [
            {
                "split": "validation",
                "prediction_unit_count": 1200,
                "positive_count": 80,
                "active_ingredient_count": 90,
                "min_index_year": 2022,
                "max_index_year": 2023,
                "horizon_year_count": 3,
            },
            {
                "split": "test",
                "prediction_unit_count": 1000,
                "positive_count": 90,
                "active_ingredient_count": 88,
                "min_index_year": 2024,
                "max_index_year": 2026,
                "horizon_year_count": 3,
            },
        ]
    ).to_csv(report_tables / "benchmark_split_balance.csv", index=False)
    pd.DataFrame(
        [
            {
                "evidence_layer": "regulatory_label_changes",
                "row_count": 300,
                "active_ingredient_count": 100,
                "target_gene_count": 0,
            },
            {
                "evidence_layer": "cell_type_exposure",
                "row_count": 500,
                "active_ingredient_count": 80,
                "target_gene_count": 70,
            },
            {
                "evidence_layer": "weak_pharmacovigilance",
                "row_count": 700,
                "active_ingredient_count": 50,
                "target_gene_count": 0,
            },
        ]
    ).to_csv(report_tables / "evidence_layer_counts.csv", index=False)
    pd.DataFrame(
        [
            {
                "model_variant": "label_history",
                "split": "test",
                "time_dependent_auroc": 0.6,
                "average_precision": 0.2,
            },
            {
                "model_variant": "target",
                "split": "test",
                "time_dependent_auroc": 0.55,
                "average_precision": 0.18,
            },
            {
                "model_variant": "full_evidence",
                "split": "test",
                "time_dependent_auroc": 0.67,
                "average_precision": 0.31,
            },
            {
                "model_variant": "full_evidence_normalized",
                "split": "test",
                "time_dependent_auroc": 0.68,
                "average_precision": 0.32,
            },
            {
                "model_variant": "label_history_adjusted",
                "split": "test",
                "time_dependent_auroc": 0.62,
                "average_precision": 0.26,
            },
            {
                "model_variant": "full_evidence_adjusted",
                "split": "test",
                "time_dependent_auroc": 0.63,
                "average_precision": 0.24,
            },
        ]
    ).to_csv(report_tables / "model_comparison.csv", index=False)
    pd.DataFrame(
        [
            {
                "split": "test",
                "model_variant": "full_evidence_adjusted",
                "average_precision": 0.24,
                "time_dependent_auroc": 0.63,
                "ap_delta_vs_label_history_adjusted": -0.02,
                "auroc_delta_vs_label_history_adjusted": 0.01,
            }
        ]
    ).to_csv(report_tables / "baseline_comparison_audit.csv", index=False)

    result = subprocess.run(
        [
            sys.executable,
            "scripts/write_latex_tables.py",
            "--report-tables-dir",
            str(report_tables),
            "--output-tex",
            str(output_tex),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    stdout = json.loads(result.stdout)
    assert stdout["output_tex"] == str(output_tex)
    assert stdout["table_count"] == 4
    assert stdout["report_bytes"] > 1000

    content = output_tex.read_text(encoding="utf-8")
    assert r"\label{tab:benchmark-splits}" in content
    assert r"\label{tab:evidence-layers}" in content
    assert r"\label{tab:model-comparison}" in content
    assert r"\label{tab:adjusted-sensitivity}" in content
    assert "Test & 1,000 & 90 & 88 & 2024--2026 & 3 years" in content
    assert "Cell-type exposure & 500 & 80 & 70" in content
    assert "Full evidence & 0.6700 & 0.3100 & +0.1100 & +0.0700" in content
    assert "Full evidence adjusted & 0.6300 & 0.2400 & -0.0200 & +0.0100" in content
    assert "regulatory safety knowledge updates rather than complete toxicity truth" in content
    assert "not causal adjusted estimates" in content
    assert "not proof of model superiority" in content
