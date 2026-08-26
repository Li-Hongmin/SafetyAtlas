"""Generate manuscript-facing LaTeX result tables from pilot report tables."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


TABLE_COUNT = 4

MODEL_ORDER = [
    "therapeutic_class",
    "label_history",
    "target",
    "bulk_tissue",
    "cell_type",
    "cell_type_normalized",
    "genetics",
    "weak_signal",
    "mechanism_evidence",
    "full_evidence",
    "full_evidence_normalized",
]

ADJUSTED_MODEL_ORDER = [
    "label_history_adjusted",
    "mechanism_evidence_adjusted",
    "full_evidence_adjusted",
    "full_evidence_normalized_adjusted",
]

DISPLAY_NAMES = {
    "regulatory_label_changes": "Regulatory label changes",
    "drug_target_edges": "Drug-target edges",
    "bulk_tissue_exposure": "Bulk tissue exposure",
    "cell_type_exposure": "Cell-type exposure",
    "human_genetics": "Human genetics",
    "weak_pharmacovigilance": "Weak pharmacovigilance",
    "therapeutic_class": "Therapeutic class",
    "label_history": "Label history",
    "target": "Target only",
    "bulk_tissue": "Bulk tissue",
    "cell_type": "Cell type",
    "cell_type_normalized": "Cell type normalized",
    "genetics": "Genetics",
    "weak_signal": "Weak signal",
    "mechanism_evidence": "Mechanism evidence",
    "full_evidence": "Full evidence",
    "full_evidence_normalized": "Full evidence normalized",
    "label_history_adjusted": "Label history adjusted",
    "mechanism_evidence_adjusted": "Mechanism evidence adjusted",
    "full_evidence_adjusted": "Full evidence adjusted",
    "full_evidence_normalized_adjusted": "Full evidence norm. adjusted",
}


def write_latex_tables(report_tables_dir: Path, output_tex_path: Path) -> str:
    """Write manuscript LaTeX tables from a pilot `report_tables` directory."""
    report_tables_dir = Path(report_tables_dir)
    output_tex_path = Path(output_tex_path)

    split_balance = pd.read_csv(report_tables_dir / "benchmark_split_balance.csv")
    evidence_layers = pd.read_csv(report_tables_dir / "evidence_layer_counts.csv")
    model_comparison = pd.read_csv(report_tables_dir / "model_comparison.csv")
    baseline_audit = pd.read_csv(report_tables_dir / "baseline_comparison_audit.csv")

    content = "\n\n".join(
        [
            _benchmark_split_table(split_balance),
            _evidence_layer_table(evidence_layers),
            _model_comparison_table(model_comparison),
            _adjusted_sensitivity_table(model_comparison, baseline_audit),
        ]
    )
    content = f"{content}\n"

    output_tex_path.parent.mkdir(parents=True, exist_ok=True)
    output_tex_path.write_text(content, encoding="utf-8")
    return content


def _benchmark_split_table(split_balance: pd.DataFrame) -> str:
    rows = []
    for split in ["validation", "test"]:
        match = split_balance[split_balance["split"] == split]
        if match.empty:
            continue
        record = match.iloc[0]
        rows.append(
            " & ".join(
                [
                    _title(record["split"]),
                    _fmt_int(record["prediction_unit_count"]),
                    _fmt_int(record["positive_count"]),
                    _fmt_int(record["active_ingredient_count"]),
                    f"{int(record['min_index_year'])}--{int(record['max_index_year'])}",
                    f"{int(record['horizon_year_count'])} years",
                ]
            )
            + r" \\"
        )

    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            r"\small",
            r"\caption{Temporal benchmark splits for the cardio-hepato-renal SafetyLabelBench pilot. Positive",
            r"outcomes are future FDA safety-related labeling changes, interpreted as",
            r"regulatory safety knowledge updates rather than complete toxicity truth.}",
            r"\label{tab:benchmark-splits}",
            r"\begin{tabular}{lrrrrr}",
            r"\toprule",
            r"Split & Prediction units & Future changes & Active ingredients & Index years & Future horizon \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def _evidence_layer_table(evidence_layers: pd.DataFrame) -> str:
    rows = []
    for layer in [
        "regulatory_label_changes",
        "drug_target_edges",
        "bulk_tissue_exposure",
        "cell_type_exposure",
        "human_genetics",
        "weak_pharmacovigilance",
    ]:
        match = evidence_layers[evidence_layers["evidence_layer"] == layer]
        if match.empty:
            continue
        record = match.iloc[0]
        rows.append(
            " & ".join(
                [
                    DISPLAY_NAMES[layer],
                    _fmt_int(record["row_count"]),
                    _fmt_int(record["active_ingredient_count"]),
                    _fmt_int(record["target_gene_count"]),
                ]
            )
            + r" \\"
        )

    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            r"\small",
            r"\caption{Evidence-layer coverage in the pilot evidence graph. Counts describe available",
            r"pre-index evidence layers and should not be interpreted as clinical incidence, causality or complete",
            r"mechanism coverage.}",
            r"\label{tab:evidence-layers}",
            r"\begin{tabular}{lrrr}",
            r"\toprule",
            r"Evidence layer & Rows & Active ingredients & Target genes \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def _model_comparison_table(model_comparison: pd.DataFrame) -> str:
    test_rows = model_comparison[model_comparison["split"] == "test"].set_index("model_variant")
    if "label_history" not in test_rows.index:
        raise ValueError("model_comparison.csv must include test label_history")
    label_history = test_rows.loc["label_history"]

    rows = []
    for variant in MODEL_ORDER:
        if variant not in test_rows.index:
            continue
        record = test_rows.loc[variant]
        ap_delta = record["average_precision"] - label_history["average_precision"]
        auroc_delta = record["time_dependent_auroc"] - label_history["time_dependent_auroc"]
        rows.append(
            " & ".join(
                [
                    DISPLAY_NAMES[variant],
                    _fmt_metric(record["time_dependent_auroc"], metric="auroc"),
                    _fmt_metric(record["average_precision"], metric="ap"),
                    _fmt_delta(ap_delta),
                    _fmt_delta(auroc_delta),
                ]
            )
            + r" \\"
        )

    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            r"\small",
            r"\caption{Baseline benchmark sanity metrics on the test split. Deltas are provided to",
            r"help users verify benchmark loading and evaluation; they are not proof of model superiority,",
            r"clinical utility, causality or adequate bias control.}",
            r"\label{tab:model-comparison}",
            r"\begin{tabular}{lrrrr}",
            r"\toprule",
            r"Model variant & AUROC & AP & AP delta & AUROC delta \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def _adjusted_sensitivity_table(
    model_comparison: pd.DataFrame,
    baseline_audit: pd.DataFrame,
) -> str:
    test_rows = model_comparison[model_comparison["split"] == "test"].set_index("model_variant")
    if "label_history_adjusted" not in test_rows.index:
        raise ValueError("model_comparison.csv must include test label_history_adjusted")

    audit_rows = baseline_audit[baseline_audit["split"] == "test"].set_index("model_variant")
    baseline = test_rows.loc["label_history_adjusted"]

    rows = []
    for variant in ADJUSTED_MODEL_ORDER:
        if variant not in test_rows.index:
            continue
        record = test_rows.loc[variant]
        if variant == "label_history_adjusted":
            ap_delta = 0.0
            auroc_delta = 0.0
        elif variant in audit_rows.index:
            ap_delta = audit_rows.loc[variant]["ap_delta_vs_label_history_adjusted"]
            auroc_delta = audit_rows.loc[variant]["auroc_delta_vs_label_history_adjusted"]
        else:
            ap_delta = record["average_precision"] - baseline["average_precision"]
            auroc_delta = record["time_dependent_auroc"] - baseline["time_dependent_auroc"]
        rows.append(
            " & ".join(
                [
                    DISPLAY_NAMES[variant],
                    _fmt_metric(record["time_dependent_auroc"], metric="auroc"),
                    _fmt_metric(record["average_precision"], metric="ap"),
                    _fmt_delta(ap_delta),
                    _fmt_delta(auroc_delta),
                ]
            )
            + r" \\"
        )

    return "\n".join(
        [
            r"\begin{table}[t]",
            r"\centering",
            r"\scriptsize",
            r"\caption{Label-derived proxy sensitivity sanity metrics on the test split. Proxy-adjusted variants use",
            r"available label-derived proxies and are sensitivity analyses, not causal adjusted estimates.}",
            r"\label{tab:adjusted-sensitivity}",
            r"\begin{tabular}{lrrrr}",
            r"\toprule",
            r"Model variant & AUROC & AP & AP delta & AUROC delta \\",
            r"\midrule",
            *rows,
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ]
    )


def _fmt_int(value: object) -> str:
    return f"{int(value):,}"


def _fmt_metric(value: object, *, metric: str) -> str:
    numeric = float(value)
    if metric == "ap" and abs(numeric) < 0.1:
        return f"{numeric:.5f}"
    return f"{numeric:.4f}"


def _fmt_delta(value: object) -> str:
    numeric = float(value)
    if numeric == 0:
        return "0"
    decimals = 5 if abs(numeric) < 0.01 else 4
    return f"{numeric:+.{decimals}f}"


def _title(value: object) -> str:
    return str(value).replace("_", " ").title()
