# Analysis method and reporting controls

## Review sequence
1. Inspect source schema and establish grain before joining. Normalize packed multiline worksheet cells into explicit rows.
2. Standardize fiscal year and broad cause values. Validate nonnegative integers, unique year-cause keys and expected year/cause coverage. Retain zero-valued cells.
3. Reconcile the worksheet with its reference PDF; preserve input SHA-256 fingerprints and row/page lineage. Recover a cell only if it is present in the PDF. Reject conflicting values and missing authoritative cells rather than imputing.
4. Treat the enriched workbook and legacy export as diagnostic evidence only. Identifiers and artificial contextual labels do not make them independent incident-level records. No zone or event-level inference.
5. Load reusable dimensions and fact table; reconcile annual and cause sums to the fact sum. Compare available national anchor years with a published benchmark without silently replacing supplied observations.
6. Produce SQL marts, dashboard, Power BI data extracts and audit. Review the exception log and share only an approved version.

## Recommended release gate

| Control | Requirement |
|---|---|
| Grain | Unique (FY, cause) |
| Coverage | Full expected FY × cause grid |
| Count integrity | Nonnegative integers |
| Reconciliation | Agreeing keys or documented PDF recovery; no conflicting values |
| Sum checks | Annual mart total = cause mart total = fact sum |
| Benchmark | Discrepancies explicitly flagged; historical accuracy not certified until reviewed |
| Privacy | Public build uses authorized national aggregates; unvalidated enriched/legacy files remain local |

## Stakeholder interpretation
Treat historical cause labels as reported classifications, not proven causal mechanisms. Examine changes in exposure, reporting definitions and operational context before attributing the trend to safety interventions. Obtain event-level severity and verified geo/asset detail for deeper investigation. Obtain train-km or comparable exposure records before computing risk rates. The benchmark comparison uses the Indian Railways Year Book 2023–24 (p. 52, consequential train accidents) as a reference for its published anchor years.
