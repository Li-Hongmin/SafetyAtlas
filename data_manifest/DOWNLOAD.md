# Downloading the source data

This guide separates direct file downloads from API-derived data. Run commands from the repository
root. Raw files are intentionally ignored by Git.

```bash
uv sync --extra dev
mkdir -p data/raw data/interim
```

The dates below describe the manuscript analysis. Downloading a live resource later can produce a
different dataset. Record the actual download time and SHA-256 checksum for every file.

## 1. Drugs@FDA approval cohort

The analysis used the FDA archive retrieved on **2026-07-29**. The exact archive checksum and URL
are in [`drugs_at_fda_2026-07-29.json`](drugs_at_fda_2026-07-29.json).

```bash
mkdir -p data/raw/drugs_at_fda_2026-07-29 data/interim/drugs_at_fda_2026-07-29
curl -L 'https://www.fda.gov/media/89850/download?attachment' \
  -o data/raw/drugs_at_fda_2026-07-29/drugs_at_fda.zip
shasum -a 256 data/raw/drugs_at_fda_2026-07-29/drugs_at_fda.zip
unzip data/raw/drugs_at_fda_2026-07-29/drugs_at_fda.zip \
  -d data/raw/drugs_at_fda_2026-07-29

uv run python scripts/build_drugs_at_fda_cohort.py \
  --products data/raw/drugs_at_fda_2026-07-29/Products.txt \
  --applications data/raw/drugs_at_fda_2026-07-29/Applications.txt \
  --submissions data/raw/drugs_at_fda_2026-07-29/Submissions.txt \
  --snapshot-date 2026-07-29 \
  --index-years 2016,2017,2018,2019,2020,2021,2022,2023,2024,2025 \
  --output-approvals data/interim/drugs_at_fda_2026-07-29/ingredient_approvals.csv \
  --output-eligibility data/interim/drugs_at_fda_2026-07-29/ingredient_index_year_eligibility.csv
```

If FDA changes the archive contents at the same URL, the checksum will differ. Such a download is a
new source version and should not be described as the manuscript snapshot.

## 2. FDA safety-related labeling changes (SrLC)

The repository queries the FDA SrLC date-search interface and downloads the linked detail CSVs.
For the benchmark endpoint, stop at **2025-12-31**.

Start with a small smoke test:

```bash
uv run python scripts/run_srlc_range_ingestion.py \
  --start-date 2024-05-01 \
  --end-date 2024-05-04 \
  --snapshot-date "$(date +%F)" \
  --sections WP,AR,USP \
  --window-days 2 \
  --output-dir data/interim/srlc_smoke
```

Then run the complete endpoint range serially:

```bash
uv run python scripts/run_srlc_range_ingestion.py \
  --start-date 2016-01-01 \
  --end-date 2025-12-31 \
  --snapshot-date "$(date +%F)" \
  --sections BW,C,WP,AR,DI,USP \
  --window-days 30 \
  --output-dir data/interim/srlc_2016_2025
```

The generated search manifests preserve the FDA detail URLs. SrLCs are regulatory information
updates, not toxicity ground truth.

## 3. ChEMBL drug-target mechanisms

`fetch_chembl_targets.py` queries the ChEMBL REST API and writes each JSON response to a local
cache. First supply the ingredient cohort produced above:

```bash
mkdir -p data/raw/chembl_json data/interim/chembl
uv run python scripts/fetch_chembl_targets.py \
  --outcomes data/interim/drugs_at_fda_2026-07-29/ingredient_approvals.csv \
  --write-json-cache-dir data/raw/chembl_json \
  --source-snapshot-date "$(date +%F)" \
  --progress-every 100 \
  --output-target-edges data/interim/chembl/target_edges.csv
```

The manuscript used live ChEMBL responses collected on nearby dates in June and July 2026. That
mixed retrieval is not a single pinned release. A fresh run is therefore a reconstruction using the
current API, not a byte-identical reproduction of the manuscript target layer. Preserve the JSON
cache and its checksums.

## 4. Human Protein Atlas expression

Download both expression tables and the cell-type metadata table:

```bash
mkdir -p data/raw/hpa data/interim/hpa
curl -L 'https://www.proteinatlas.org/download/tsv/rna_tissue_consensus.tsv.zip' \
  -o data/raw/hpa/rna_tissue_consensus.tsv.zip
curl -L 'https://www.proteinatlas.org/download/tsv/rna_single_cell_type.tsv.zip' \
  -o data/raw/hpa/rna_single_cell_type.tsv.zip
curl -L 'https://www.proteinatlas.org/download/tsv/rna_single_cell_type_cell_types.tsv.zip' \
  -o data/raw/hpa/rna_single_cell_type_cell_types.tsv.zip
shasum -a 256 data/raw/hpa/*.zip
```

The builders can read the ZIP files directly:

```bash
uv run python scripts/build_hpa_tissue_expression_seed.py \
  --hpa-tissue-expression data/raw/hpa/rna_tissue_consensus.tsv.zip \
  --target-edges data/interim/chembl/target_edges.csv \
  --source-snapshot-date "$(date +%F)" \
  --output-tissue-expression data/interim/hpa/tissue_expression.csv

uv run python scripts/build_hpa_cell_expression_seed.py \
  --hpa-expression data/raw/hpa/rna_single_cell_type.tsv.zip \
  --hpa-cell-types data/raw/hpa/rna_single_cell_type_cell_types.tsv.zip \
  --target-edges data/interim/chembl/target_edges.csv \
  --source-snapshot-date "$(date +%F)" \
  --output-cell-expression data/interim/hpa/cell_expression.csv
```

These annotations are static 2026 biological context; they are not reconstructed for every index
year.

## 5. NHGRI-EBI GWAS Catalog

The analysis used the associations v1.0.2 full download, release dated **2026-06-01**:

```bash
mkdir -p data/raw/gwas data/interim/gwas
curl -L 'https://www.ebi.ac.uk/gwas/api/search/downloads/associations/v1.0.2?split=false' \
  -o data/raw/gwas/gwas_catalog_associations_v1.0.2.zip
shasum -a 256 data/raw/gwas/gwas_catalog_associations_v1.0.2.zip

uv run python scripts/build_gwas_raw_genetics.py \
  --associations data/raw/gwas/gwas_catalog_associations_v1.0.2.zip \
  --target-edges data/interim/chembl/target_edges.csv \
  --source-snapshot-date 2026-06-01 \
  --output-raw-genetics data/interim/gwas/raw_genetics_evidence.csv
```

Genetic evidence is filtered by evidence year where a year is present. It is mechanistic support,
not proof of a drug adverse effect.

## 6. openFDA/FAERS-derived weak signals

This step queries year-bounded counts from `https://api.fda.gov/drug/event.json`. It can take a long
time for a large ingredient cohort, so cache responses and test a small ingredient file first.

```bash
mkdir -p data/raw/openfda_event_cache data/interim/openfda
uv run python scripts/fetch_openfda_weak_signals.py \
  --active-ingredients data/interim/drugs_at_fda_2026-07-29/ingredient_approvals.csv \
  --active-ingredient-column active_ingredient \
  --start-year 2016 \
  --end-year 2025 \
  --cache-dir data/raw/openfda_event_cache \
  --request-sleep-seconds 0.25 \
  --source-snapshot-date "$(date +%F)" \
  --output-raw-weak-signals data/interim/openfda/raw_weak_signals.csv \
  --output-weak-signals data/interim/openfda/weak_signals.csv
```

The resulting variables are reporting-enrichment features. They do not estimate incidence and do
not establish causality.

## 7. Record checksums

After downloading, create a local manifest before running feature construction:

```bash
find data/raw -type f -print0 | sort -z | xargs -0 shasum -a 256 \
  > data/raw/SHA256SUMS
```

Do not commit raw source data unless the provider's redistribution terms have been checked. Commit
only the URLs, versions, retrieval dates, schemas, and checksums needed to identify the inputs.
