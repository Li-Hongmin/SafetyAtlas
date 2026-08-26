# SafetyAtlas

SafetyAtlas is a temporally resolved benchmark for evaluating whether integrated evidence helps
rank subsequent FDA safety-related labeling changes (SrLCs) beyond prior label history.

The benchmark currently covers cardiac, hepatic, and renal safety domains. Its endpoint is a dated
**regulatory safety knowledge update**. It is not toxicity ground truth, a causal model, an
incidence estimator, or a clinical/regulatory decision aid. Spontaneous-report features are used
only as ranking inputs.

## What this first public release contains

- benchmark, feature, baseline-model, and evaluation code under `src/safetyatlas/`;
- command-line analysis scripts under `scripts/`;
- the cardio/hepato/renal configuration and temporal-split definitions;
- tests for endpoint normalization, eligibility, temporal construction, features, and evaluation;
- figure-generating R code and figure source tables.

Analysis-ready feature/outcome matrices and raw source snapshots are not included in this initial
code release. Some upstream resources have source-specific redistribution requirements.
The repository therefore separates reusable code from data distribution. See
[`data_manifest/DOWNLOAD.md`](data_manifest/DOWNLOAD.md) for source-by-source download and build
commands, and [`data_manifest/README.md`](data_manifest/README.md) for redistribution boundaries.

## Environment

Python 3.11 or newer and [uv](https://docs.astral.sh/uv/) are recommended.

```bash
uv sync --extra dev
uv run pytest -q
```

The full analysis requires locally prepared source/analysis tables and is intentionally
not presented here as a one-command public reproduction until the pinned public data archive is
released.

## Analysis design

An analysis row combines an ingredient string, safety domain, label section, index year, and a
one- to three-year forecast horizon. Dated inputs are restricted to observations before the index
year. Only outcome windows complete by 31 December 2025 are retained. Static target and expression
annotations were retrieved in 2026 and were not reconstructed for every historical index year.

## License and data terms

Code in this repository is released under the MIT License. The license does not override the terms
of FDA, ChEMBL, Human Protein Atlas, NHGRI-EBI GWAS Catalog, or other upstream data providers.

## Citation

Citation metadata is provided in [`CITATION.cff`](CITATION.cff). Please cite the software repository
when using the released code.
