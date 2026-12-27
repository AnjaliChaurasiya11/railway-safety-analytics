"""Generate a Power BI Project (PBIP) with an embedded import snapshot.
Public visual JSON schemas are validated separately; Power BI Desktop must
open and refresh the project before it is treated as a certified report.
"""
import argparse,base64,csv,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE="https://developer.microsoft.com/json-schemas/fabric/"
REPORT=BASE+"item/report/definition/"
def write(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
SPEC={
 "dim_fiscal_year":{"fy_start":"int64","fiscal_year":"string"},
 "dim_cause":{"cause_key":"string","cause_label":"string"},
 "fact_accident_counts":{"fy_start":"int64","cause_key":"string","accident_count":"int64","source_status":"string","workbook_row":"int64","pdf_page":"int64"},
 "benchmark_totals":{"fy_start":"int64","benchmark_count":"int64","benchmark_source":"string"},
}
KEYS={"fy_start","cause_key","workbook_row","pdf_page","benchmark_source"}
def measures():
    text="\n".join(x for x in (ROOT/"measures.dax").read_text().splitlines() if not x.startswith("//"))
    sections=re.split(r"\n\s*\n",text.strip())
    out=[]
    for s in sections:
        name,expr=s.split("=",1);name=name.strip();expr=expr.strip()
        fmt="0.0%;-0.0%;0.0%" if name.endswith("%") else "0" if name=="Latest Selected FY" else "#,0;-#,0;0"
        out.append({"name":name,"expression":expr.splitlines(),"formatString":fmt})
    return out
def model_table(name,folder):
    f=folder/(name+".csv")
    with f.open(newline="",encoding="utf-8") as h:
        header=next(csv.reader(h))
        if header!=list(SPEC[name]):raise ValueError(f"Invalid columns for {name}")
    b64=base64.b64encode(f.read_bytes()).decode()
    columns=[]
    for col,typ in SPEC[name].items():
        c={"name":col,"dataType":typ,"sourceColumn":col,"summarizeBy":"sum" if col in ("accident_count","benchmark_count") else "none"}
        if col in KEYS:c["isHidden"]=True
        if col=="fiscal_year":c["sortByColumn"]="fy_start"
        columns.append(c)
    types=", ".join('{"'+col+'", '+("Int64.Type" if typ=="int64" else "type text")+'}' for col,typ in SPEC[name].items())
    # The snapshot is portable across devices, and the refreshable CSV recipe
    # is supplied separately for ongoing source updates.
    expr=["let",f'    Source = Csv.Document(Binary.FromText("{b64}", BinaryEncoding.Base64), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
          '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
          f'    Typed = Table.TransformColumnTypes(Headers, {{{types}}}, "en-US")',"in","    Typed"]
    t={"name":name,"columns":columns,"partitions":[{"name":name,"mode":"import","source":{"type":"m","expression":expr}}]}
    if name=="fact_accident_counts":t["measures"]=measures()
    return t
def col(table,name):
    return {"field":{"Column":{"Expression":{"SourceRef":{"Entity":table}},"Property":name}},"queryRef":f"{table}.{name}","nativeQueryRef":name,"active":True}
def measure(name):
    return {"field":{"Measure":{"Expression":{"SourceRef":{"Entity":"fact_accident_counts"}},"Property":name}},"queryRef":f"fact_accident_counts.{name}","nativeQueryRef":name}
def visual(page,name,kind,x,y,w,h,roles,z=0):
    v={"$schema":REPORT+"visualContainer/2.7.0/schema.json","name":name,
       "position":{"x":x,"y":y,"z":z,"width":w,"height":h,"tabOrder":z},
       "visual":{"visualType":kind,"query":{"queryState":{key:{"projections":value} for key,value in roles.items()}},"drillFilterOtherVisuals":True}}
    write(page/"visuals"/name/"visual.json",v)
def make(data,output,mode):
    output.mkdir(parents=True,exist_ok=True)
    name="RailwaySafety"
    write(output/(name+".pbip"),{"version":"1.0","artifacts":[{"report":{"path":name+".Report"}}],"settings":{"enableAutoRecovery":True}})
    sm=output/(name+".SemanticModel")
    write(sm/"definition.pbism",{"$schema":BASE+"item/semanticModel/definitionProperties/1.0.0/schema.json","version":"1.0","settings":{}})
    rels=[]
    for i, (f,t,c) in enumerate([("fact_accident_counts","dim_fiscal_year","fy_start"),("fact_accident_counts","dim_cause","cause_key"),("benchmark_totals","dim_fiscal_year","fy_start")]):
        rels.append({"name":f"rail_relationship_{i}","fromTable":f,"fromColumn":c,"toTable":t,"toColumn":c,"fromCardinality":"many","toCardinality":"one","crossFilteringBehavior":"oneDirection"})
    write(sm/"model.bim",{"name":name,"compatibilityLevel":1601,"model":{"culture":"en-US","defaultPowerBIDataSourceVersion":"powerBI_V3","tables":[model_table(t,data) for t in SPEC],"relationships":rels,"annotations":[{"name":"PBI_QueryOrder","value":json.dumps(list(SPEC))}]}})
    report=output/(name+".Report")
    write(report/"definition.pbir",{"$schema":BASE+"item/report/definitionProperties/2.0.0/schema.json","version":"4.0","datasetReference":{"byPath":{"path":"../"+name+".SemanticModel"}}})
    definition=report/"definition"
    write(definition/"report.json",{"$schema":REPORT+"report/1.0.0/schema.json","layoutOptimization":"None","themeCollection":{"baseTheme":{"name":"CY24SU06","reportVersionAtImport":"5.55","type":"SharedResources"}}})
    write(definition/"version.json",{"$schema":REPORT+"versionMetadata/1.0.0/schema.json","version":"1.0.0"})
    ids=["rail_overview","rail_cause_analysis","rail_data_quality"]
    write(definition/"pages"/"pages.json",{"$schema":REPORT+"pagesMetadata/1.0.0/schema.json","pageOrder":ids,"activePageName":ids[0]})
    for id,label in zip(ids,["Safety overview","Cause contribution","Data reconciliation"]):
        page=definition/"pages"/id
        title=("SYNTHETIC DEMO - " if mode=="demo" else "PRIVATE - " if mode=="private" else "HISTORICAL - ")+label
        write(page/"page.json",{"$schema":REPORT+"page/1.4.0/schema.json","name":id,"displayName":title,"displayOption":"FitToPage","width":1280,"height":800})
    overview=definition/"pages"/ids[0]
    Y=col("dim_fiscal_year","fiscal_year");C=col("dim_cause","cause_label");M=measure("Reported Incidents")
    # Native standard visuals; content is editable after opening in Desktop.
    visual(overview,"year_slicer","slicer",20,20,325,100,{"Values":[Y]},1)
    visual(overview,"cause_slicer","slicer",365,20,895,100,{"Values":[C]},2)
    for i,m in enumerate(["Reported Incidents","Latest FY Incidents","YoY %","Fact Cells"]):
        visual(overview,"kpi_"+str(i),"card",20+i*315,140,295,105,{"Values":[measure(m)]},3+i)
    visual(overview,"incident_trend","lineChart",20,265,800,300,{"Category":[Y],"Y":[M]},7)
    visual(overview,"cause_mix","clusteredBarChart",840,265,420,300,{"Category":[C],"Y":[M]},8)
    visual(overview,"annual_table","tableEx",20,580,1240,200,{"Values":[Y,M,measure("Previous FY Incidents"),measure("YoY Count Change"),measure("YoY %")]},9)
    cause=definition/"pages"/ids[1]
    visual(cause,"years","slicer",20,20,580,100,{"Values":[Y]},1)
    visual(cause,"contribution","clusteredBarChart",20,140,650,630,{"Category":[C],"Y":[M]},2)
    visual(cause,"cause_table","tableEx",690,140,570,630,{"Values":[C,M,measure("Cause Share %"),measure("YoY Count Change")]},3)
    quality=definition/"pages"/ids[2]
    visual(quality,"cells","card",20,20,610,100,{"Values":[measure("Fact Cells")]},1)
    visual(quality,"recoveries","card",650,20,610,100,{"Values":[measure("PDF-only Recovered Cells")]},2)
    visual(quality,"benchmark","tableEx",20,145,1240,635,{"Values":[Y,M,measure("Published Benchmark"),measure("Benchmark Difference")]},3)
    (output/"OPEN_IN_POWER_BI.txt").write_text("Open RailwaySafety.pbip in current Power BI Desktop on Windows. Refresh the embedded snapshot. Check all pages and compare against audit.json; this environment cannot run Desktop. The optional folder-based Power Query refresh recipe is in powerbi/queries.pq. Snapshot contains "+("fictional data only." if mode=="demo" else "private supplied-source aggregates; do not publish without authorization." if mode=="private" else "authorized historical reported aggregates, not incident records.")+"\n",encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--mode",choices=["demo","private","historical"],required=True)
    a=p.parse_args()
    with (a.data/"fact_accident_counts.csv").open(newline="") as f: status={r["source_status"] for r in csv.DictReader(f)}
    if a.mode=="demo" and status!={"synthetic_demo"}:p.error("Refusing to put non-synthetic facts in a demo Power BI project")
    if a.mode!="demo" and (not status or not status <= {"workbook_pdf_match","pdf_only"}):p.error("Historical and private snapshots require reconciled source data")
    make(a.data,a.out,a.mode)
