from __future__ import annotations
import json,sys,random,shutil
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
from .ingest import (CAUSES,parse_workbook,parse_pdf,reconcile,validate_fact,audit_enriched,audit_legacy,sha256,fy_label)
from .warehouse import model,create_warehouse,load_postgres
ROOT=Path(__file__).resolve().parents[1]
BENCHMARK_URL="https://rb.indianrailways.gov.in/public/ourOrganization/public/pdf/IR%20Year%20Book%202023-24-English_f937bf20_1762054799339.pdf#page=54"
# Published Year Book 2023-24, p52 (graph and 5-year table); scope may differ.
BENCHMARKS={2000:473,2005:234,2010:141,2015:107,2019:55,2020:22,2021:35}
def benchmark_table(years, demo=False):
    rows=[] if demo else [{"fy_start":y,"benchmark_count":n,"benchmark_source":BENCHMARK_URL} for y,n in BENCHMARKS.items() if y in years]
    return pd.DataFrame(rows,columns=["fy_start","benchmark_count","benchmark_source"])
def source(name,path,rows):
    return {"role":name,"file":Path(path).name,"sha256":sha256(path),"physical_records":rows}
def private_data(workbook,pdf,enriched=None,legacy=None):
    w,p = parse_workbook(workbook),parse_pdf(pdf)
    f=reconcile(w,p)
    audit={"mode":"supplied_source","source_scope":"All India, consequential train accidents as reported by the supplied tables",
           "workbook_physical_rows":w.physical_rows,"workbook_packed_rows":w.packed_rows,
           "workbook_normalized_rows":len(w.records),"pdf_rows":len(p.records),
           "matching_cells":int(f.source_status.eq("workbook_pdf_match").sum()),
           "recovered_pdf_only":int(f.source_status.eq("pdf_only").sum()),
           "conflict_count":0,"expected_cells":int(f.fy_start.nunique())*len(CAUSES),
           "actual_cells":len(f),"source_files":[source("aggregate workbook",workbook,w.physical_rows),source("reference PDF",pdf,p.physical_rows)],
           "interpretation":"Counts are national aggregate reported counts, not verified individual case records. The two formats are copies, so matching values validate extraction, not independent accuracy."}
    if enriched:
        audit["enriched"]=audit_enriched(enriched,f)
        audit["source_files"].append(source("enriched audit only",enriched,audit["enriched"]["rows"]))
    if legacy:
        audit["legacy"]=audit_legacy(legacy)
        audit["source_files"].append(source("legacy audit only",legacy,audit["legacy"]["rows"]))
    return f,audit
def demo_data():
    # Completely fictional numbers and alternate fiscal years; non-derived from real source.
    rng=random.Random(734)
    # Deliberately distinct synthetic base values, trend and late rebound.
    rows=[]
    for i,y in enumerate(range(2081,2091)):
        for j,k in enumerate(CAUSES):
            n=max(0,int((18+9*j)*(1-0.055*i)+rng.randint(-7,7)+(10 if i==9 else 0)))
            rows.append(dict(fy_start=y,cause_key=k,accident_count=n,source_status="synthetic_demo",workbook_row=None,pdf_page=None))
    f=pd.DataFrame(rows);validate_fact(f)
    audit={"mode":"synthetic_demo","source_scope":"Fictional demo records. Not historical railway statistics.",
           "expected_cells":len(f),"actual_cells":len(f),"conflict_count":None,"matching_cells":None,"recovered_pdf_only":None,"source_files":[],
           "interpretation":"Synthetic example used only to demonstrate the pipeline and dashboard. No real-world inference or benchmark comparison."}
    return f,audit
def json_records(df):
    return json.loads(df.to_json(orient="records"))
def render_dashboard(path,payload):
    text=(ROOT/"rail_safety"/"dashboard.html").read_text()
    # JSON is inert; escape '<' to prevent closing an inline script on untrusted data.
    data=json.dumps(payload,ensure_ascii=True,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    path.write_text(text.replace("__RAIL_DATA__",data),encoding="utf-8")
    assets=path.parent/"assets";assets.mkdir(exist_ok=True)
    for image in (ROOT/"rail_safety"/"assets").glob("*.webp"):
        shutil.copyfile(image,assets/image.name)
def build(fact,audit,out,dsn=None):
    validate_fact(fact)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if audit["mode"] != "synthetic_demo":
        # Keep all non-public results in an explicit private build directory.
        if "demo" in out.name.lower(): raise ValueError("Do not write real data to a demo output directory.")
    tables=model(fact,benchmark_table(set(fact.fy_start),demo=audit["mode"]=="synthetic_demo"))
    bio=out/"powerbi_data";bio.mkdir(exist_ok=True)
    for name,d in tables.items():d.to_csv(bio/f"{name}.csv",index=False)
    views=create_warehouse(out/"rail_safety.sqlite",tables)
    marts=out/"reports";marts.mkdir(exist_ok=True)
    for name,d in views.items():d.to_csv(marts/f"{name}.csv",index=False)
    annual=views["v_annual_kpis"].sort_values("fy_start")
    mix=views["v_cause_mix"].sort_values("reported_incidents",ascending=False)
    chk=views["v_benchmark_reconciliation"].sort_values("fy_start")
    total=int(fact.accident_count.sum())
    if int(annual.reported_incidents.sum())!=total or int(mix.reported_incidents.sum())!=total:
        raise RuntimeError("Cross-view totals do not reconcile.")
    audit["reporting_summary"]={"fiscal_years":int(fact.fy_start.nunique()),"cause_categories":int(fact.cause_key.nunique()),"fact_cells":len(fact),
        "reported_incidents":total,"annual_mart_total":int(annual.reported_incidents.sum()),"cause_mart_total":int(mix.reported_incidents.sum()),
        "benchmark_anchors":len(chk),"benchmark_matches":int(chk.status.eq("MATCH").sum()),"benchmark_reviews":int(chk.status.eq("REVIEW SCOPE").sum())}
    audit["generated_utc"]=datetime.now(timezone.utc).isoformat(timespec="seconds")
    (out/"audit.json").write_text(json.dumps(audit,indent=2,allow_nan=False),encoding="utf-8")
    payload={"audit":audit,"fact":json_records(fact[["fy_start","cause_key","accident_count"]]),"causes":CAUSES,
             "benchmarks":json_records(chk),"annual":json_records(annual)}
    render_dashboard(out/"dashboard.html",payload)
    if dsn:load_postgres(dsn,tables)
    return audit
