from __future__ import annotations
import argparse,json,os
from .pipeline import private_data,demo_data,build
from .ingest import DataIntegrityError
def main():
    p=argparse.ArgumentParser(description="Build the railway safety BI reporting model.")
    p.add_argument("--mode",choices=["demo","source"],default="demo")
    p.add_argument("--workbook");p.add_argument("--pdf");p.add_argument("--enriched");p.add_argument("--legacy")
    p.add_argument("--out",required=True)
    p.add_argument("--public-source",action="store_true",help="Label source outputs as approved for public reporting; use only with permission.")
    p.add_argument("--postgres",action="store_true",help="Load dedicated rail_safety schema. Replaces its four model tables.")
    a=p.parse_args()
    if a.public_source and a.mode!="source":p.error("--public-source requires --mode source")
    if a.mode=="source" and not (a.workbook and a.pdf):p.error("source mode requires --workbook and --pdf")
    if a.mode=="demo" and any([a.workbook,a.pdf,a.enriched,a.legacy]):p.error("source inputs require --mode source")
    dsn=os.getenv("RAIL_POSTGRES_DSN") if a.postgres else None
    if a.postgres and not dsn:p.error("Set RAIL_POSTGRES_DSN before --postgres")
    try:
        fact,audit=private_data(a.workbook,a.pdf,a.enriched,a.legacy) if a.mode=="source" else demo_data()
        if a.public_source:audit["publication_scope"]="authorized_historical"
        audit=build(fact,audit,a.out,dsn)
    except DataIntegrityError as e: p.exit(2,f"DATA QUALITY GATE FAILED: {e}\n")
    print(json.dumps({"mode":audit["mode"],**audit["reporting_summary"]},indent=2))
if __name__=="__main__": main()
