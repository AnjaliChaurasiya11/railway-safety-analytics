-- Executive KPI pack
SELECT COUNT(*) AS fiscal_year_cause_cells, SUM(accident_count) AS reported_incidents,
       COUNT(DISTINCT fy_start) AS fiscal_years
FROM fact_accident_counts;

-- Trend and YoY: year zero and missing prior year remain undefined instead of false zero.
SELECT * FROM v_annual_kpis ORDER BY fy_start;

-- Reported national cause mix; not causal inference or incident-level risk.
SELECT * FROM v_cause_mix ORDER BY reported_incidents DESC,cause_key;

-- Driver decomposition for latest fiscal-year difference.
SELECT * FROM v_latest_cause_change ORDER BY change_count DESC,cause_key;

-- Evidence and benchmark reconciliation
SELECT * FROM v_source_lineage ORDER BY source_status;
SELECT * FROM v_benchmark_reconciliation ORDER BY fy_start;

-- Rolling three-year reporting average, anchored to exactly three observed years.
WITH a AS (
  SELECT fy_start,fiscal_year,reported_incidents,
    COUNT(*) OVER(ORDER BY fy_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS n,
    AVG(reported_incidents*1.0) OVER(ORDER BY fy_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS rolling_avg
  FROM v_annual_kpis
)
SELECT fiscal_year,reported_incidents,CASE WHEN n=3 THEN ROUND(rolling_avg,2) END AS rolling_3yr_avg
FROM a ORDER BY fy_start;
