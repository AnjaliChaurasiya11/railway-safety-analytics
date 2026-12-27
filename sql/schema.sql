-- Portable SQL used by SQLite validation and the PostgreSQL adapter.
-- One fact row is a national fiscal-year x broad-cause count.
CREATE TABLE IF NOT EXISTS dim_fiscal_year (
    fy_start INTEGER PRIMARY KEY,
    fiscal_year VARCHAR(7) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS dim_cause (
    cause_key VARCHAR(30) PRIMARY KEY,
    cause_label VARCHAR(120) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS fact_accident_counts (
    fy_start INTEGER NOT NULL REFERENCES dim_fiscal_year(fy_start),
    cause_key VARCHAR(30) NOT NULL REFERENCES dim_cause(cause_key),
    accident_count INTEGER NOT NULL CHECK (accident_count >= 0),
    source_status VARCHAR(25) NOT NULL CHECK (source_status IN ('workbook_pdf_match','pdf_only','synthetic_demo')),
    workbook_row INTEGER,
    pdf_page INTEGER,
    PRIMARY KEY (fy_start, cause_key)
);
CREATE TABLE IF NOT EXISTS benchmark_totals (
    fy_start INTEGER PRIMARY KEY REFERENCES dim_fiscal_year(fy_start),
    benchmark_count INTEGER NOT NULL CHECK (benchmark_count >= 0),
    benchmark_source VARCHAR(300) NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fact_cause ON fact_accident_counts(cause_key,fy_start);
