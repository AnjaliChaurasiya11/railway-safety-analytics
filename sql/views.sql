-- SQL JOINs, CTEs, window functions, guarded denominators and distinct grains.
CREATE VIEW IF NOT EXISTS v_annual_kpis AS
WITH annual AS (
    SELECT fy.fy_start, fy.fiscal_year, SUM(f.accident_count) AS reported_incidents
    FROM dim_fiscal_year fy JOIN fact_accident_counts f ON f.fy_start=fy.fy_start
    GROUP BY fy.fy_start,fy.fiscal_year
), lagged AS (
    SELECT *, LAG(reported_incidents) OVER (ORDER BY fy_start) AS previous_year,
        LAG(fy_start) OVER (ORDER BY fy_start) AS previous_fy
    FROM annual
)
SELECT fy_start,fiscal_year,reported_incidents,
       CASE WHEN previous_fy=fy_start-1 THEN previous_year END AS previous_year,
       CASE WHEN previous_fy=fy_start-1 THEN reported_incidents-previous_year END AS yoy_count_change,
       CASE WHEN previous_fy=fy_start-1 THEN ROUND(100.0*(reported_incidents-previous_year)/NULLIF(previous_year,0),2) END AS yoy_pct
FROM lagged;

CREATE VIEW IF NOT EXISTS v_cause_mix AS
WITH totals AS (
    SELECT c.cause_key, c.cause_label, SUM(f.accident_count) AS reported_incidents
    FROM dim_cause c JOIN fact_accident_counts f ON f.cause_key=c.cause_key
    GROUP BY c.cause_key,c.cause_label
), ranked AS (
    SELECT *, SUM(reported_incidents) OVER () AS all_incidents,
       SUM(reported_incidents) OVER (ORDER BY reported_incidents DESC,cause_key ROWS UNBOUNDED PRECEDING) AS cumulative_incidents
    FROM totals
)
SELECT cause_key,cause_label,reported_incidents,
       ROUND(100.0*reported_incidents/NULLIF(all_incidents,0),2) AS share_pct,
       ROUND(100.0*cumulative_incidents/NULLIF(all_incidents,0),2) AS cumulative_share_pct
FROM ranked;

CREATE VIEW IF NOT EXISTS v_latest_cause_change AS
WITH latest AS (SELECT MAX(fy_start) AS y FROM fact_accident_counts),
grouped AS (
    SELECT c.cause_key,c.cause_label,
        SUM(CASE WHEN f.fy_start=latest.y THEN f.accident_count ELSE 0 END) AS latest_count,
        SUM(CASE WHEN f.fy_start=latest.y-1 THEN f.accident_count ELSE 0 END) AS previous_count,
        SUM(CASE WHEN f.fy_start=latest.y-1 THEN 1 ELSE 0 END) AS previous_rows
    FROM fact_accident_counts f JOIN dim_cause c ON f.cause_key=c.cause_key CROSS JOIN latest
    WHERE f.fy_start IN (latest.y,latest.y-1)
    GROUP BY c.cause_key,c.cause_label
)
SELECT cause_key,cause_label,latest_count,
       CASE WHEN previous_rows>0 THEN previous_count END AS previous_count,
       CASE WHEN previous_rows>0 THEN latest_count-previous_count END AS change_count
FROM grouped;

CREATE VIEW IF NOT EXISTS v_benchmark_reconciliation AS
SELECT a.fy_start,a.fiscal_year,a.reported_incidents,b.benchmark_count,
       a.reported_incidents-b.benchmark_count AS discrepancy,
       CASE WHEN a.reported_incidents=b.benchmark_count THEN 'MATCH' ELSE 'REVIEW SCOPE' END AS status,
       b.benchmark_source
FROM v_annual_kpis a JOIN benchmark_totals b ON a.fy_start=b.fy_start;

CREATE VIEW IF NOT EXISTS v_source_lineage AS
SELECT source_status,COUNT(*) AS fact_rows,SUM(accident_count) AS reported_incidents
FROM fact_accident_counts GROUP BY source_status;
