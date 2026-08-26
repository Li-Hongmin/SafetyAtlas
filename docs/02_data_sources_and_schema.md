# Data Sources and Working Schema

## Principle

Every evidence table needs provenance and time. A feature may only be used for an index year if it
was available before that year or can be justified as a time-invariant biological measurement.

## Regulatory Label-Change Layer

Primary sources:

- FDA Drug Safety-related Labeling Changes.
- openFDA drug labels.
- Drugs@FDA label and approval history.

Core fields:

- `active_ingredient`
- `application_number`
- `product_name`
- `label_section`
- `change_date`
- `changed_text`
- `source_url`
- `source_snapshot_date`
- `normalized_event`
- `safety_domain`
- `meddra_code`
- `curation_status`

Endpoint wording:

Use **regulatory safety knowledge update** in analysis and manuscript text unless quoting source
language.

## Drug-Target Layer

Public-first sources:

- ChEMBL.
- Open Targets Platform.
- DrugCentral.
- DGIdb.
- BindingDB.
- KEGG Drug where licensing permits.

Optional source:

- DrugBank, only if license allows the intended analysis and release mode.

Core fields:

- `active_ingredient`
- `target_gene`
- `target_id`
- `interaction_type`
- `mechanism_of_action`
- `binding_value`
- `binding_unit`
- `evidence_source`
- `resolved_query`
- `resolution_strategy`
- `source_snapshot_date`
- `target_weight`

`resolved_query` and `resolution_strategy` record how an FDA active-ingredient string was resolved
against ChEMBL, for example direct name match, split combination component, or salt-stripped parent
fallback. These fields are provenance for mechanism lookup, not evidence that the resolved parent is
clinically interchangeable with the labeled ingredient.

## Bulk Tissue Exposure Baseline

Candidate sources:

- Human Protein Atlas consensus tissue RNA, based on HPA and GTEx tissue transcriptomics.
- GTEx or other bulk tissue expression matrices with pinned release/version metadata.

Working score:

```text
E_bulk(d,o) = sum_t target_weight(d,t) * expression(t,o) * specificity(t,o)
```

Core fields:

- `target_gene`
- `tissue`
- `organ`
- `safety_domain`
- `expression_value`
- `specificity_value`
- `atlas_name`
- `atlas_version`
- `donor_context`
- `source_snapshot_date`

## Cell-Type Exposure Layer

Candidate sources:

- Human Cell Atlas.
- Tabula Sapiens.
- CELLxGENE-hosted public atlases.
- Human Protein Atlas single-cell type RNA, as an initial public baseline seed for
  cardio/hepato/renal cell-type exposure.

Working score:

```text
E(d,c) = sum_t target_weight(d,t) * expression(t,c) * specificity(t,c)
```

Core fields:

- `target_gene`
- `cell_type`
- `organ`
- `safety_domain`
- `expression_value`
- `specificity_value`
- `atlas_name`
- `atlas_version`
- `donor_context`
- `source_snapshot_date`

Pilot HPA baseline:

- Input expression: `rna_single_cell_type.tsv.zip`, with HPA gene symbol, cell type, and nCPM.
- Input cell-type metadata: `rna_single_cell_type_cell_types.tsv.zip`.
- SafetyAtlas maps only conservative cardio/hepato/renal cell types into this pilot layer.
- `specificity_value` is computed as gene-cell nCPM divided by that gene's maximum nCPM across
  the HPA cell-type expression table.
- `features.csv` keeps both raw summed exposure (`cell_type_exposure_score`) and normalized
  summaries (`cell_type_exposure_mean_per_target`, `cell_type_exposure_mean_per_cell_type`,
  `cell_type_exposure_max_score`, and `cell_type_exposed_target_count`) so model comparisons can
  distinguish target-rich-drug effects from cell-type-specific exposure patterns.
- This seed is cell-type-resolved expression evidence, not proof of an on-target safety mechanism.

## Human Genetics Layer

Candidate sources:

- GWAS Catalog.
- Open Targets Genetics.
- ClinVar.
- OMIM.
- PheWAS resources where access permits.
- Mouse knockout phenotype only as weaker auxiliary evidence.

Pilot GWAS Catalog seed:

- Input: NHGRI-EBI GWAS Catalog associations v1.0.2 full download
  (`/gwas/api/search/downloads/associations/v1.0.2?split=false`), release `r2026-06-01`.
- `scripts/build_gwas_raw_genetics.py` reads the official TSV/ZIP, filters rows to target genes
  observed in `target_edges.csv`, keeps genome-wide significant rows by default
  (`P-VALUE <= 5e-8`), and writes `raw_genetics_evidence.csv`.
- The raw output preserves `DATE ADDED TO CATALOG`, `PUBMEDID`, and `STUDY ACCESSION` as provenance
  for later temporal auditing.
- `genetics.csv` records `first_evidence_available_year` and `last_evidence_available_year` after
  aggregation to one target-domain row.
- `features.csv` uses genetics rows only when `last_evidence_available_year < index_year`. This is a
  conservative time-aware rule: it prevents aggregated max-score leakage from future GWAS
  associations, but it may undercount weaker older support that existed before later associations
  were added.

Core fields:

- `target_gene`
- `phenotype`
- `ontology_id`
- `safety_domain`
- `evidence_type`
- `association_score`
- `p_value`
- `effect_direction`
- `source_snapshot_date`
- `evidence_available_date`
- `first_evidence_available_year`
- `last_evidence_available_year`
- `pubmed_id`
- `study_accession`

`association_score` is a bounded support score derived from GWAS significance
(`min(max(PVALUE_MLOG, 0), 50) / 50`, or `-log10(P-VALUE)` when `PVALUE_MLOG` is unavailable).
It is a mechanism-evidence feature, not a genetic causal effect size.

## Weak Pharmacovigilance Layer

FAERS/AEMS-like spontaneous reports are weak signals. They must not become labels.

Pilot source:

- openFDA drug adverse-event API (`drug/event`), queried as year-bounded count aggregations over
  `patient.drug.openfda.substance_name.exact` and MedDRA preferred-term-like
  `patient.reaction.reactionmeddrapt.exact` values.

Core fields:

- `active_ingredient`
- `event_term`
- `safety_domain`
- `calendar_quarter`
- `signal_year`
- `report_count`
- `background_count`
- `disproportionality_score`
- `shrinkage_score`
- `signal_score`
- `minimum_count_passed`
- `evidence_source`
- `source_snapshot_date`

Required caveat:

The openFDA-derived pilot score is count-derived reporting enrichment in spontaneous reports. It is
not causality, incidence, or verified medical risk.
