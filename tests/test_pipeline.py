import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
import pandas as pd
from rail_safety.ingest import *
from rail_safety.pipeline import demo_data,build
from rail_safety.warehouse import model,create_warehouse
class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.fact,self.audit=demo_data()
    def test_fiscal_boundary(self):
        self.assertEqual(fiscal_year("1999-00"),1999)
        with self.assertRaises(DataIntegrityError): fiscal_year("1999-01")
    def test_alias(self):
        self.assertEqual(cause_key(" under Investigation   "),"investigation")
        self.assertEqual(cause_key("Could not be Established / None Held Responsible"),"unestablished")
    def test_bad_count(self):
        for x in [-1,1.2,"not-a-count",None]:
            with self.subTest(x=x),self.assertRaises(DataIntegrityError): count(x)
        self.assertEqual(count(0),0)
    def test_packed_workbook(self):
        data=pd.DataFrame([{"fiscal_year":"2019-20\n2019-20","state":"All India All India","cause":"Failure of Equipment\nIncidental","value":"3\n0","units":"value in absolute number value in absolute number"}])
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"mock.xlsx"
            # Tests exercise the actual parser with an Excel test fixture in-memory.
            from unittest.mock import patch
            with patch("rail_safety.ingest.pd.read_excel",return_value=data): p=parse_workbook(path)
            self.assertEqual(p.packed_rows,1)
            self.assertEqual(p.records.accident_count.tolist(),[3,0])
            data.loc[0,"value"]="3"
            with patch("rail_safety.ingest.pd.read_excel",return_value=data):
                with self.assertRaises(DataIntegrityError):parse_workbook(path)
    def test_conflict_rejected(self):
        x=self.fact[["fy_start","cause_key","accident_count"]].copy()
        w=x.assign(workbook_row=2);p=x.assign(pdf_page=1)
        p.loc[0,"accident_count"]+=1
        with self.assertRaises(DataIntegrityError):reconcile(Parsed(w,len(w)),Parsed(p,len(p)))
    def test_pdf_missing_cell_recovered(self):
        x=self.fact[["fy_start","cause_key","accident_count"]].copy()
        w=x.iloc[1:].assign(workbook_row=2);p=x.assign(pdf_page=1)
        r=reconcile(Parsed(w,len(w)),Parsed(p,len(p)))
        self.assertEqual(int(r.source_status.eq("pdf_only").sum()),1)
        self.assertEqual(int(r.accident_count.sum()),int(x.accident_count.sum()))
    def test_duplicate_rejected(self):
        bad=pd.concat([self.fact,self.fact.iloc[:1]],ignore_index=True)
        with self.assertRaises(DataIntegrityError):validate_fact(bad)
    def test_incomplete_grid_rejected(self):
        with self.assertRaises(DataIntegrityError):validate_fact(self.fact.iloc[1:])
    def test_missing_year_rejected(self):
        with self.assertRaises(DataIntegrityError):validate_fact(self.fact[self.fact.fy_start!=2083])
    def test_source_grain_contract(self):
        self.assertEqual(len(self.fact),80)
        self.assertEqual(set(self.fact.source_status),{"synthetic_demo"})
    def test_sql_agrees_with_python_and_yoy(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);a=build(self.fact,self.audit,p)
            f=int(self.fact.accident_count.sum())
            self.assertEqual(a["reporting_summary"]["reported_incidents"],f)
            self.assertEqual(a["reporting_summary"]["annual_mart_total"],f)
            self.assertEqual(a["reporting_summary"]["cause_mart_total"],f)
            with sqlite3.connect(p/"rail_safety.sqlite") as db:
                r=db.execute("SELECT previous_year,yoy_pct FROM v_annual_kpis ORDER BY fy_start LIMIT 1").fetchone()
                self.assertEqual(r,(None,None))
                d=db.execute("SELECT SUM(change_count) FROM v_latest_cause_change").fetchone()[0]
                y=db.execute("SELECT yoy_count_change FROM v_annual_kpis ORDER BY fy_start DESC LIMIT 1").fetchone()[0]
                self.assertEqual(d,y)
            self.assertTrue((p/"dashboard.html").exists())
    def test_no_zero_denominator_growth(self):
        f=self.fact.copy();f.loc[f.fy_start==2081,"accident_count"]=0
        with tempfile.TemporaryDirectory() as td:
            q=create_warehouse(Path(td)/"test.sqlite",model(f,pd.DataFrame(columns=["fy_start","benchmark_count","benchmark_source"])))
            self.assertTrue(pd.isna(q["v_annual_kpis"].loc[q["v_annual_kpis"].fy_start==2082,"yoy_pct"].iloc[0]))
    def test_sql_integrity_constraints(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/"rail_safety.sqlite";build(self.fact,self.audit,td)
            with sqlite3.connect(path) as db:
                db.execute("PRAGMA foreign_keys=ON")
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO fact_accident_counts VALUES(2081,'equipment',-1,'synthetic_demo',NULL,NULL)")
if __name__=="__main__":unittest.main()
