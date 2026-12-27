// Power Query refreshable imports. In Power BI Desktop:
// 1. Manage Parameters -> New parameter: DataFolder (text), pointing to powerbi_data (no trailing separator needed).
// 2. Blank query named LoadCsv; paste the function below.
// 3. Create four blank queries with the names in comments and their respective expressions.

// LoadCsv
(fileName as text, columnTypes as list) as table =>
let
    Source = Csv.Document(File.Contents(DataFolder & "\" & fileName),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Headers, columnTypes, "en-US")
in
    Typed

// dim_fiscal_year
// = LoadCsv("dim_fiscal_year.csv", {{"fy_start", Int64.Type}, {"fiscal_year", type text}})

// dim_cause
// = LoadCsv("dim_cause.csv", {{"cause_key", type text}, {"cause_label", type text}})

// fact_accident_counts
// = LoadCsv("fact_accident_counts.csv", {{"fy_start", Int64.Type}, {"cause_key", type text}, {"accident_count", Int64.Type}, {"source_status", type text}, {"workbook_row", Int64.Type}, {"pdf_page", Int64.Type}})

// benchmark_totals
// = LoadCsv("benchmark_totals.csv", {{"fy_start", Int64.Type}, {"benchmark_count", Int64.Type}, {"benchmark_source", type text}})
