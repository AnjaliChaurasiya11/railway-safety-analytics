from pathlib import Path
import sqlite3
import pandas as pd
from .ingest import CAUSES,fy_label
ROOT=Path(__file__).resolve().parents[1]
TABLES=["dim_fiscal_year","dim_cause","fact_accident_counts","benchmark_totals"]
VIEWS=["v_annual_kpis","v_cause_mix","v_latest_cause_change","v_benchmark_reconciliation","v_source_lineage"]
def model(fact, benchmark):
    return {
        "dim_fiscal_year":pd.DataFrame([{"fy_start":y,"fiscal_year":fy_label(y)} for y in sorted(fact.fy_start.unique())]),
        "dim_cause":pd.DataFrame([{"cause_key":k,"cause_label":v} for k,v in CAUSES.items()]),
        "fact_accident_counts":fact,
        "benchmark_totals":benchmark,
    }
def python_rows(df):
    return [tuple(None if pd.isna(v) else v.item() if hasattr(v,"item") else v for v in row) for row in df.itertuples(index=False,name=None)]
def create_warehouse(db_path, tables):
    db_path=Path(db_path)
    if db_path.exists(): db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript((ROOT/"sql/schema.sql").read_text())
        for table in TABLES:
            d=tables[table]
            names=",".join(d.columns)
            placeholders=",".join(["?"]*len(d.columns))
            conn.executemany(f"INSERT INTO {table} ({names}) VALUES ({placeholders})",python_rows(d))
        conn.executescript((ROOT/"sql/views.sql").read_text())
        if conn.execute("PRAGMA foreign_key_check").fetchall(): raise ValueError("Foreign-key check failed.")
        return {v: pd.read_sql_query(f"SELECT * FROM {v}",conn) for v in VIEWS}
def load_postgres(dsn, tables):
    """Load a dedicated schema transactionally. Assumes explicit invocation."""
    import psycopg
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS rail_safety")
            cur.execute("SET LOCAL search_path TO rail_safety")
            cur.execute((ROOT/"sql/schema.sql").read_text())
            cur.execute("TRUNCATE fact_accident_counts,benchmark_totals,dim_fiscal_year,dim_cause")
            for name in TABLES:
                d=tables[name]
                cur.executemany(f"INSERT INTO {name} ({','.join(d.columns)}) VALUES ({','.join(['%s']*len(d.columns))})",python_rows(d))
            # PostgreSQL supports CREATE OR REPLACE VIEW, not CREATE VIEW IF NOT EXISTS.
            cur.execute((ROOT/"sql/views.sql").read_text().replace("CREATE VIEW IF NOT EXISTS","CREATE OR REPLACE VIEW"))
            cur.execute("SELECT SUM(accident_count) FROM fact_accident_counts")
            expected=int(tables["fact_accident_counts"].accident_count.sum())
            if cur.fetchone()[0]!=expected: raise RuntimeError("PostgreSQL count reconciliation failed.")
