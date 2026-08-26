# SafetyLabelBench Protocol

## Benchmark Name

**SafetyLabelBench**

Purpose: a time-stamped benchmark for anticipating safety-related drug label changes.

## Prediction Unit

```text
u = (active_ingredient, safety_domain, label_section, index_year)
```

Label:

```text
y = 1 if a new domain-specific safety-related label change occurs within k years after index_year
y = 0 otherwise, conditional on observable label history
```

Recommended horizons: `k = 1, 2, 3`.

Positive endpoint rows must retain the observed label-change record that triggered the label. That
record must match the prediction unit's active ingredient, safety domain, and label section; its
change year must fall in `index_year + 1` through `index_year + k`, and it must carry source
snapshot provenance.

## Temporal Split

Initial split:

- Training outcomes: 2016-2021.
- Validation outcomes: 2022-2023.
- Test outcomes: 2024-2026.

For each index year, evidence must be truncated to information available before the index date.

## Negative Controls

Negative examples should be drugs and domains with observable label history and no new
domain-specific label change within the horizon. Do not silently include drugs with missing label
history as negatives.

Recommended controls:

- Within-therapeutic-class comparisons.
- Indication-matched negative controls.
- Drug age and market exposure proxies.
- Label length and historical label-change count.
- Active ingredient family split for leakage stress-testing.

## Metrics

Primary:

- Time-dependent AUROC.
- Average precision.
- Precision at top K.
- Number needed to review.
- Calibration curve and calibration slope.
- Median lead time before observed label change.

Secondary:

- Decision curve analysis.
- Per-domain recall at fixed review budget.
- Section-specific precision, especially for high-salience sections such as Boxed Warning and
  Warnings and Precautions.

## Leakage Audit

Required checks:

- No post-index label text in features.
- No post-index literature snippets in evidence cards.
- No FAERS records after index date in weak-signal features.
- No future SrLC-derived normalized term in pre-index features.
- Drug family split to test whether the model memorizes class-level label evolution.
- Compare against a label-history-only model to detect endpoint autocorrelation.

## Minimal Baselines

- Label-history-only.
- Therapeutic-class-only.
- Target-only.
- Bulk tissue expression.
- Cell-type exposure.
- Genetics-only.
- FAERS-only weak signal.
- Mechanism-evidence model without label-history features.
- Full-evidence model with label-history and mechanism features.
- Label-derived proxy sensitivity baseline using therapeutic class, broad indication, label-age proxy, and
  label-length proxy.
- Label-history, mechanism-evidence, and full-evidence variants with the same label-derived proxy
  features added.

The therapeutic-class-only baseline is enabled when prepared features include `therapeutic_class`
from an optional confounder seed table. The model one-hot encodes the class labels; deterministic
categorical code columns are retained only for audit/export convenience, not as evidence of causal
confounding control.
In the current pilot, therapeutic class and broad indication are openFDA-label-derived proxies with
partial active-ingredient coverage. Drug age is a label-age proxy rather than true market age, and
label length is a current-label text-size proxy. These fields support sensitivity and stratified
audits, not an adjusted causal estimate.
Adjusted variants are interpreted as model-comparison sensitivity analyses. A positive adjusted
delta would motivate stronger confounding analyses; a weak or negative adjusted delta is evidence
that the pilot mechanism contribution is not yet robust to the current confounder proxies.
