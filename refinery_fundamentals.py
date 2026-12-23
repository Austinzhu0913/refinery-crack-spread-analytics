"""EIA PADD 3 weekly refinery fundamentals, 2016–2025; descriptive only."""
import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, localcontext
import hashlib
import io
import zipfile
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory, TemporaryFile
from urllib.parse import urlsplit
from urllib.request import Request,urlopen

SERIES={
 "W_NA_YUP_R30_PER":("utilization_pct","Percent"),
 "WCRRIP32":("crude_input_kbpd","Thousand Barrels per Day"),
 "WGTSTP31":("gasoline_stocks_kbbl","Thousand Barrels"),
 "WDISTP31":("distillate_stocks_kbbl","Thousand Barrels"),
}
START=date(2016,1,1);END=date(2025,12,31)
LIMIT=8_000_000
def require(ok,msg):
    if not ok:raise ValueError(msg)
def url(code):
    require(code in SERIES,"Unsupported series")
    return f"https://www.eia.gov/dnav/pet/hist_xls/{code}w.xls"
def fetch(code):
    with urlopen(Request(url(code),headers={"User-Agent":"IndependentResearchPortfolio/1.0"}),timeout=40) as r:
        u=urlsplit(r.geturl());require(u.scheme=="https" and u.hostname=="www.eia.gov","Unexpected source host")
        data=r.read(LIMIT+1)
    require(len(data)<=LIMIT,"Source too large")
    return data

BULK_URL="https://api.eia.gov/bulk/PET.zip"
MAX_ZIP=250_000_000
MAX_UNPACKED=2_000_000_000
MAX_LINE=16_000_000
NAMES={
 "W_NA_YUP_R30_PER":"Weekly Gulf Coast (PADD 3) Percent Utilization of Refinery Operable Capacity",
 "WCRRIP32":"Weekly Gulf Coast (PADD 3) Refiner Net Input of Crude Oil",
 "WGTSTP31":"Weekly Gulf Coast (PADD 3) Ending Stocks of Total Gasoline",
 "WDISTP31":"Weekly Gulf Coast (PADD 3) Ending Stocks of Distillate Fuel Oil",
}
def bulk_records(file):
    """Select only government survey series; do not extract or redistribute the ZIP."""
    selected={}
    with zipfile.ZipFile(file) as z:
        members=z.infolist()
        require(len(members)==1 and members[0].filename=="PET.txt","Unexpected bulk archive structure")
        require(members[0].file_size<=MAX_UNPACKED,"Bulk archive too large")
        with z.open(members[0]) as src:
            while True:
                line=src.readline(MAX_LINE+1)
                if not line:break
                require(len(line)<=MAX_LINE,"Oversize JSONL record")
                obj=json.loads(line)
                sid=obj.get("series_id","")
                if sid.startswith("PET.") and sid.endswith(".W"):
                    code=sid[4:-2]
                    if code in SERIES:
                        require(code not in selected,"Duplicate series")
                        selected[code]=line
    require(set(selected)==set(SERIES),"Missing requested series")
    return selected

def fetch_bulk():
    # Official public bulk distribution, no API key; one bounded download.
    with TemporaryFile() as tmp:
        h=hashlib.sha256();size=0
        with urlopen(Request(BULK_URL,headers={"User-Agent":"IndependentResearchPortfolio/1.0"}),timeout=90) as r:
            u=urlsplit(r.geturl())
            require(u.scheme=="https" and u.hostname in ("api.eia.gov","www.eia.gov"),"Unexpected bulk host")
            while True:
                block=r.read(1024*1024)
                if not block:break
                size+=len(block);require(size<=MAX_ZIP,"Bulk download exceeds cap")
                h.update(block);tmp.write(block)
        tmp.seek(0)
        return bulk_records(tmp),h.hexdigest()

def parse_bulk(raw,code,start=START,end=END):
    obj=json.loads(raw,parse_float=Decimal)
    require(obj.get("series_id")=="PET."+code+".W" and obj.get("f")=="W","Series identity/frequency mismatch")
    require(str(obj.get("name","")).casefold().startswith(NAMES[code].casefold()),"Series name mismatch")
    require(str(obj.get("units","")).casefold()==SERIES[code][1].casefold(),"Unit mismatch")
    require(not obj.get("copyright") or str(obj["copyright"]).strip().casefold() in ("none","public domain"),"Copyright field requires review")
    require(str(obj.get("source","")).casefold().find("energy information administration")>=0,"Source requires review")
    records={}
    for d,v in obj["data"]:
        dt=datetime.strptime(d,"%Y%m%d").date()
        if not start<=dt<=end:continue
        require(dt.weekday()==4 and dt not in records,"Duplicate or unexpected week")
        records[dt]=value(v,code)
    require(bool(records),"Empty requested period")
    return records

def grid(start=START,end=END):
    require(start<=end,"Invalid dates")
    first=start+timedelta(days=(4-start.weekday())%7)
    return [first+timedelta(days=7*i) for i in range(max(0,(end-first).days//7+1))]

def value(raw,code):
    if raw is None or str(raw).strip() in ("","-","--","NA","W"):return None
    try:v=Decimal(str(raw).replace(",","").strip())
    except InvalidOperation as exc:raise ValueError("Unexpected source value") from exc
    require(v.is_finite() and v>=0,"Invalid value")
    # Capacity utilization can legitimately exceed 100%.
    if code=="W_NA_YUP_R30_PER":require(v<=200,"Implausible utilization")
    return v

def parse(raw,code,start=START,end=END):
    import xlrd
    require(raw.startswith(bytes.fromhex("D0CF11E0A1B11AE1")),"Expected XLS workbook")
    book=xlrd.open_workbook(file_contents=raw,on_demand=True)
    try:
        sheet=book.sheet_by_name("Data 1")
        # Identify the source-key column from workbook metadata, never by position alone.
        matches=[(i,j) for i in range(min(5,sheet.nrows)) for j in range(sheet.ncols)
                 if str(sheet.cell_value(i,j)).strip().upper()==code.upper()]
        require(len(matches)==1,"Expected exactly one source-key match")
        header,col=matches[0]
        require(col>0,"Invalid source-key column")
        records={}
        for i in range(header+1,sheet.nrows):
            cell=sheet.cell(i,0)
            if cell.ctype!=xlrd.XL_CELL_DATE:
                if not str(cell.value).strip() or i<=header+2:continue
                raise ValueError("Unexpected date cell")
            dt=xlrd.xldate.xldate_as_datetime(cell.value,book.datemode).date()
            if not start<=dt<=end:continue
            require(dt.weekday()==4 and dt not in records,"Unexpected or duplicate week ending")
            records[dt]=value(sheet.cell_value(i,col),code)
        require(bool(records),"Empty requested period")
        return records
    finally:book.release_resources()

def assemble(records):
    rows=[]
    for d in grid():
        row={"week_ending":d.isoformat()}
        for code,(name,unit) in SERIES.items():
            r=records[code]
            row[name]=r.get(d)
            row[name+"_status"]="observed" if r.get(d) is not None else "reported_missing" if d in r else "not_returned"
        rows.append(row)
    # One-week changes only with two observed adjacent weeks, no imputation.
    for i,row in enumerate(rows):
        for name in ("utilization_pct","crude_input_kbpd","gasoline_stocks_kbbl","distillate_stocks_kbbl"):
            prev=rows[i-1][name] if i else None
            row[name+"_change_1w"]=row[name]-prev if row[name] is not None and prev is not None else None
    return rows

def summary(rows):
    out={}
    for code,(name,unit) in SERIES.items():
        obs=[r for r in rows if r[name] is not None]
        require(bool(obs),"No observations")
        year={}
        for y in range(2016,2026):
            v=[r[name] for r in obs if r["week_ending"].startswith(str(y))]
            year[str(y)]={"observed_weeks":len(v),"mean":round(float(sum(v)/len(v)),3) if v else None}
        lo=min(obs,key=lambda r:r[name]);hi=max(obs,key=lambda r:r[name])
        out[name]={"unit":unit,"observed_weeks":len(obs),"missing_weeks":len(rows)-len(obs),
                   "min":{"week":lo["week_ending"],"value":float(lo[name])},
                   "max":{"week":hi["week_ending"],"value":float(hi[name])},"annual":year}
    return out

def build(output,archive=None,getter=fetch_bulk):
    out=Path(output);require(not out.exists(),"Output exists")
    out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as d:
        root=Path(d)/"snapshot";root.mkdir();(root/"raw").mkdir()
        records={};sources={}
        if archive:
            selected={code:(Path(archive)/(code+".jsonl")).read_bytes() for code in SERIES}
            bulk_sha=None
        else:
            selected,bulk_sha=getter()
        for code,(name,unit) in SERIES.items():
            raw=selected[code]
            require(len(raw)<=LIMIT,"Selected source too large")
            records[code]=parse_bulk(raw,code)
            (root/"raw"/(code+".jsonl")).write_bytes(raw)
            obj=json.loads(raw)
            sources[code]={"url":BULK_URL,"series_id":obj["series_id"],"name":obj["name"],"updated":obj.get("updated"),"sha256":hashlib.sha256(raw).hexdigest(),"unit":unit,"source":obj.get("source"),"copyright":obj.get("copyright")}
        rows=assemble(records);report={"source":"U.S. Energy Information Administration, Weekly Petroleum Status Report",
            "region":"Gulf Coast (PADD 3)","retrieved_utc":datetime.now(timezone.utc).isoformat() if not archive else None,
            "snapshot_mode":"live" if not archive else "local_archive",
            "bulk_zip_sha256":bulk_sha,"source_files":sources,"expected_weeks":len(rows),"complete_weeks":sum(all(r[name] is not None for name,_ in SERIES.values()) for r in rows),
            "metrics":summary(rows),"limitations":"Weekly EIA survey estimates, historical revised vintage, not a point-in-time release archive. Week ending is not publication date. Annual means are unweighted means of observed weekly estimates, not official annual aggregates. Changes are descriptive, not returns. No third-party spot quotes, observed crack spread, forecasts or trading backtest."}
        with (root/"weekly_fundamentals.csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        # Read the written panel back; check dates, values, explicit missing statuses and changes.
        with (root/"weekly_fundamentals.csv").open(newline="",encoding="utf-8") as f:
            actual=list(csv.DictReader(f))
        require(actual==[{k:"" if v is None else str(v) for k,v in r.items()} for r in rows],"CSV reconciliation failed")
        (root/"quality.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        root.rename(out)
    print(json.dumps(report,indent=2,allow_nan=False))
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",default="outputs/fundamentals")
    p.add_argument("--archive",help="Directory containing four original selected JSONL records")
    a=p.parse_args();build(a.output,a.archive)
