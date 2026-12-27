# Data contract and KPI dictionary

Grain: one national FY × broad reported cause category. The fact table's composite primary key is `(fy_start,cause_key)`; counts are nonnegative integers. Fiscal-year labels describe fiscal years, not calendar years or event dates.

| Table | Field | Meaning |
|---|---|---|
| dim_fiscal_year | fy_start | Four-digit start year; primary key |
| dim_fiscal_year | fiscal_year | FY display label, sorted by start year |
| dim_cause | cause_key | Stable short category identifier, primary key |
| dim_cause | cause_label | Source category display label |
| fact_accident_counts | fy_start, cause_key | Dimension keys; together unique |
| fact_accident_counts | accident_count | Reported aggregate incident count |
| fact_accident_counts | source_status | Workbook + PDF reconciled, PDF-only recovered, or synthetic demo |
| fact_accident_counts | workbook_row, pdf_page | Source location where available; null otherwise |
| benchmark_totals | fy_start | Fiscal year key |
| benchmark_totals | benchmark_count | Independent published national annual total; sparse anchor years |
| benchmark_totals | benchmark_source | Reference URL, not evidence of category-level validity |

## Definitions and edge cases

- Reported incidents = sum of accident_count over selected fiscal years and causes. Do not count fact rows as accidents.
- Fact cells = count of distinct year-cause rows. Completeness = actual cells / expected cells.
- Latest FY incidents = selected cause count in highest selected fiscal year.
- Prior FY incidents = corresponding selected cause count in the immediately preceding fiscal year, even if outside the filter window.
- YoY count change = latest minus prior; YoY percent = change / prior × 100. Missing prior or zero denominator must not imply zero percent change.
- Cause share = category count / all-category count for the same period in the SQL and DAX views. In HTML, the cause mix uses the currently selected causes; the denominator is explicitly labelled in the report.
- Cumulative share = ordered running sum / all-category total.
- Benchmark difference = supplied national annual count minus published national annual total, only on years with a benchmark. Never compare a selected cause to a national total.
- Source statuses are extraction lineage, not independent validation of historical accuracy.
