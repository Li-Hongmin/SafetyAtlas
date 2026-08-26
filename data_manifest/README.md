# Data source and redistribution boundary

SafetyAtlas uses FDA SrLC, Drugs@FDA, openFDA, ChEMBL, Human Protein Atlas, and NHGRI-EBI GWAS
Catalog resources. This initial public repository does not redistribute the raw snapshots or the
large analysis-ready feature and outcome matrices.

The manuscript analysis used the 29 July 2026 Drugs@FDA snapshot. Its local source manifest is
included as `drugs_at_fda_2026-07-29.json`. Label-history and pharmacovigilance observations are
restricted to pre-index dates. Target, bulk-tissue, and cell-type annotations are static resources
retrieved in 2026. Genetics is time-filtered where an evidence year is available.

ChEMBL mechanism records in the manuscript analysis were retrieved from the live service on nearby
dates in June and July 2026. They are not represented as a single independently redistributable,
version-locked raw snapshot. A later data release should rebuild this layer against one pinned
ChEMBL release rather than present the mixed live responses as a clean historical snapshot.

Users rebuilding source data must review and comply with each provider's current terms and citation
requirements.

