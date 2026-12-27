"""Check project structure, model/visual references and the embedded data snapshot."""
import argparse,base64,csv,json,re
from pathlib import Path

def load(p): return json.loads(p.read_text(encoding="utf-8"))
def validate(root,data):
    name="RailwaySafety"
    p=load(root/f"{name}.pbip")
    report=root/p["artifacts"][0]["report"]["path"]
    model=(report/load(report/"definition.pbir")["datasetReference"]["byPath"]["path"]).resolve()
    tables={t["name"]:t for t in load(model/"model.bim")["model"]["tables"]}
    columns={n:{c["name"] for c in t["columns"]} for n,t in tables.items()}
    ms={n:{m["name"] for m in t.get("measures",[])} for n,t in tables.items()}
    for n,t in tables.items():
        expr="\n".join(t["partitions"][0]["source"]["expression"])
        encoded=re.search(r'Binary.FromText\("([^"]+)"',expr).group(1)
        assert base64.b64decode(encoded)==(data/(n+".csv")).read_bytes(),n
        with (data/(n+".csv")).open(encoding="utf-8") as f:
            assert set(next(csv.reader(f)))==columns[n],n
    for r in load(model/"model.bim")["model"]["relationships"]:
        assert r["fromColumn"] in columns[r["fromTable"]]
        assert r["toColumn"] in columns[r["toTable"]]
    page_root=report/"definition/pages"
    pages=load(page_root/"pages.json")
    assert pages["activePageName"] in pages["pageOrder"]
    count=0
    for page in pages["pageOrder"]:
        assert load(page_root/page/"page.json")["name"]==page
        for f in (page_root/page/"visuals").glob("*/visual.json"):
            x=load(f)
            assert x["name"]==f.parent.name
            for role in x["visual"]["query"]["queryState"].values():
                for projection in role["projections"]:
                    for k,v in projection["field"].items():
                        table=v["Expression"]["SourceRef"]["Entity"]
                        assert v["Property"] in (columns if k=="Column" else ms)[table],f
            count+=1
    print(f"PASS: {len(tables)} tables, {sum(map(len,ms.values()))} measures, {len(pages['pageOrder'])} pages, {count} visuals; references and exact CSV snapshots verified.")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--project",type=Path,required=True)
    p.add_argument("--data",type=Path,required=True)
    a=p.parse_args()
    validate(a.project,a.data)
