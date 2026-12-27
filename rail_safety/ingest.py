"""Parse and reconcile the project's supplied workbooks and tabular PDF.

Grain: one fiscal year x broad reported cause, not an accident event.
The PDF and XLSX are separately extracted copies of the same source table,
so agreement checks extraction fidelity, not independent truth.
"""
from __future__ import annotations
import hashlib
import re
from pathlib import Path
from dataclasses import dataclass
import pandas as pd

CAUSES = {
    "combination": "Combination of factors",
    "unestablished": "Could not be established / none held responsible",
    "equipment": "Failure of equipment",
    "other_staff": "Failure of other than railway staff",
    "rail_staff": "Failure of railway staff",
    "incidental": "Incidental",
    "sabotage": "Sabotage",
    "investigation": "Under investigation",
}
ALIASES = {
    "combination of factors": "combination",
    "could not be established/none held responsible": "unestablished",
    "failure of equipment": "equipment",
    "failure of other than railway staff": "other_staff",
    "failure of railway staff": "rail_staff",
    "incidental": "incidental",
    "sabotage": "sabotage",
    "under investigation": "investigation",
}
CAUSE_PATTERN = re.compile("|".join(re.escape(x) for x in sorted(ALIASES, key=len, reverse=True)), re.I)
FY_PATTERN = re.compile(r"\b(\d{4})-(\d{2})\b")
PDF_LINE = re.compile(r"^\s*(\d{4}-\d{2})\s+All India\s+(.+?)\s+(\d+)\s+value in absolute number\s*$", re.I | re.M)

class DataIntegrityError(ValueError):
    pass

def clean_text(v):
    return re.sub(r"\s+", " ", str(v).strip())

def cols(df):
    out = df.copy()
    out.columns = [re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_") for c in out.columns]
    if len(set(out.columns)) != len(out.columns):
        raise DataIntegrityError("Header normalization produced duplicate names.")
    return out

def require(df, names):
    missing = set(names) - set(df.columns)
    if missing:
        raise DataIntegrityError(f"Missing required fields: {sorted(missing)}")

def fiscal_year(value):
    m = FY_PATTERN.fullmatch(str(value).strip())
    if not m:
        raise DataIntegrityError(f"Invalid fiscal-year label: {value}")
    y, end = map(int, m.groups())
    if (y + 1) % 100 != end:
        raise DataIntegrityError(f"Inconsistent fiscal-year label: {value}")
    return y

def fy_label(y):
    return f"{y}-{(y+1)%100:02}"

def cause_key(value):
    text = re.sub(r"\s*/\s*", "/", clean_text(value).lower())
    if text not in ALIASES:
        raise DataIntegrityError(f"Unrecognized cause label: {value!r}")
    return ALIASES[text]

def count(value):
    try:
        f = float(value)
        if not f.is_integer() or f < 0:
            raise ValueError
        return int(f)
    except (ValueError, TypeError, OverflowError):
        raise DataIntegrityError(f"Expected a nonnegative integer count, got {value!r}") from None

def unique_key(df, field="source"):
    duplicates = df.duplicated(["fy_start", "cause_key"], keep=False)
    if duplicates.any():
        raise DataIntegrityError(f"{field}: duplicate fiscal-year/cause keys ({int(duplicates.sum())} rows).")

def sha256(path):
    h=hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()

@dataclass
class Parsed:
    records: pd.DataFrame
    physical_rows: int
    packed_rows: int = 0

def parse_workbook(path):
    """Expand packed extraction rows with explicit cardinality checks."""
    raw = cols(pd.read_excel(path, dtype=object))
    require(raw, ["fiscal_year","state","cause","value","units"])
    records = []
    packed = 0
    for i, r in raw.iterrows():
        row = i + 2
        ys = str(r.fiscal_year).split()
        vs = str(r.value).split()
        cause_text=clean_text(r.cause)
        ms = CAUSE_PATTERN.findall(cause_text)
        residual = CAUSE_PATTERN.sub("", cause_text).strip()
        states = len(re.findall(r"All India", clean_text(r.state), re.I))
        units = len(re.findall(r"value in absolute number", clean_text(r.units), re.I))
        if residual or len(ys) != len(vs) or len(ys) != len(ms) or states != len(ys) or units != len(ys) or not ys:
            raise DataIntegrityError(f"Workbook row {row}: cannot align dates, causes, values, scope and units.")
        if len(ys) > 1:
            packed += 1
        for y,c,v in zip(ys,ms,vs):
            records.append({"fy_start":fiscal_year(y),"cause_key":cause_key(c),"accident_count":count(v),"workbook_row":row})
    df = pd.DataFrame(records)
    unique_key(df,"workbook")
    return Parsed(df, len(raw), packed)

def parse_pdf(path):
    from pypdf import PdfReader
    records=[]
    for i,page in enumerate(PdfReader(path).pages,1):
        text=page.extract_text(extraction_mode="layout") or ""
        raw_lines = [line for line in text.splitlines() if re.match(r"^\s*\d{4}-\d{2}\s+All India\b",line,re.I)]
        matches = list(PDF_LINE.finditer(text))
        if len(matches)!=len(raw_lines):
            raise DataIntegrityError(f"PDF page {i}: ambiguous or unparsed data rows.")
        for m in matches:
            y,c,v=m.groups()
            records.append({"fy_start":fiscal_year(y),"cause_key":cause_key(c),"accident_count":count(v),"pdf_page":i})
    if not records:
        raise DataIntegrityError("No recognized table records in PDF; use its tabular text edition, not a scan.")
    df=pd.DataFrame(records)
    unique_key(df,"PDF")
    return Parsed(df,len(records))

def reconcile(workbook, pdf):
    """Require agreement on every overlapping key; recover only traceable omissions."""
    j = workbook.records.merge(pdf.records, on=["fy_start","cause_key"], how="outer", suffixes=("_xlsx","_pdf"), indicator=True, validate="one_to_one")
    match=j["_merge"].eq("both")
    conflict=match & j.accident_count_xlsx.ne(j.accident_count_pdf)
    if conflict.any():
        raise DataIntegrityError(f"Reconciliation has {int(conflict.sum())} conflicting counts; resolve manually.")
    if j["_merge"].eq("left_only").any():
        raise DataIntegrityError("Workbook contains records absent from reference PDF; investigate before certifying.")
    j["accident_count"]=j.accident_count_pdf.astype(int)
    j["source_status"]=j["_merge"].map({"both":"workbook_pdf_match","right_only":"pdf_only","left_only":"unresolved"}).astype(str)
    j["workbook_row"]=j.workbook_row.astype("Int64")
    j["pdf_page"]=j.pdf_page.astype("Int64")
    fact=j[["fy_start","cause_key","accident_count","source_status","workbook_row","pdf_page"]].sort_values(["fy_start","cause_key"]).reset_index(drop=True)
    validate_fact(fact)
    return fact

def validate_fact(fact):
    require(fact,["fy_start","cause_key","accident_count","source_status"])
    if fact.empty or fact[["fy_start","cause_key","accident_count"]].isna().any().any():
        raise DataIntegrityError("Fact must contain valid, non-null counts and keys.")
    unique_key(fact,"curated fact")
    if set(fact.cause_key) != set(CAUSES):
        raise DataIntegrityError("Expected the eight defined broad cause categories.")
    years=sorted(set(fact.fy_start))
    if years != list(range(years[0],years[-1]+1)):
        raise DataIntegrityError("Missing fiscal-year coverage; no zero filling permitted.")
    if len(fact)!=len(years)*len(CAUSES):
        raise DataIntegrityError("Incomplete fiscal-year/cause coverage; no zero filling permitted.")
    if any(count(v)!=v for v in fact.accident_count):
        raise DataIntegrityError("Non-integer or negative count.")
    if not set(fact.source_status) <= {"workbook_pdf_match","pdf_only","synthetic_demo"}:
        raise DataIntegrityError("Unknown lineage status.")

def audit_enriched(path, fact):
    """Evidence about grain only; do not use context dimensions to allocate national totals."""
    d=cols(pd.read_excel(path,dtype=object))
    require(d,["fiscal_year","cause","value","accident_id","zone"])
    e=pd.DataFrame({"fy_start":d.fiscal_year.map(fiscal_year),"cause_key":d.cause.map(cause_key),"enriched_value":d.value.map(count)})
    unique_key(e,"enriched workbook")
    j=e.merge(fact[["fy_start","cause_key","accident_count"]],on=["fy_start","cause_key"],how="outer",indicator=True,validate="one_to_one")
    both=j["_merge"].eq("both")
    return {
        "rows":len(d), "unique_identifiers":int(d.accident_id.nunique()), "year_cause_unique":len(e),
        "fiscal_years":int(e.fy_start.nunique()),"zone_labels":int(d.zone.nunique()),
        "zero_count_rows":int(e.enriched_value.eq(0).sum()), "overlap":int(both.sum()),
        "overlap_equal_values":int((both & j.enriched_value.eq(j.accident_count)).sum()),
        "only_enriched":int(j["_merge"].eq("left_only").sum()),
        "only_national":int(j["_merge"].eq("right_only").sum()),
        "interpretation":"One row per year and cause matches national aggregate counts; identifiers and contextual labels are not verified accident-level records. Excluded from safety KPIs.",
    }

def audit_legacy(path):
    d=cols(pd.read_csv(path))
    require(d,["accident_id","fiscal_year","value"])
    return {"rows":len(d),"unique_ids":int(d.accident_id.nunique()),
            "duplicate_identifier_rows":len(d)-int(d.accident_id.nunique()),
            "multi_year_strings":int(d.fiscal_year.astype(str).str.contains(r"\n",regex=True).sum()),
            "interpretation":"Legacy concatenated export mixes national and enriched grains; excluded from reported metrics."}
