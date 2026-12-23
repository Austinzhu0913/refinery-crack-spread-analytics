"""Reproducible, manually transcribed EIA PADD 3 weekly 2025 fundamentals."""
import argparse
import csv
from datetime import date,timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent
DEFAULT=ROOT/"data/eia_padd3_2025.json"
SERIES={
"W_NA_YUP_R30_PER":("utilization_pct","Percent","Weekly Gulf Coast (PADD 3) Percent Utilization of Refinery Operable Capacity (Percent)"),
"WCRRIP32":("crude_input_kbpd","Thousand Barrels per Day","Weekly Gulf Coast (PADD 3) Refiner Net Input of Crude Oil (Thousand Barrels per Day)"),
"WGTSTP31":("gasoline_stocks_kbbl","Thousand Barrels","Weekly Gulf Coast (PADD 3) Ending Stocks of Total Gasoline (Thousand Barrels)"),
"WDISTP31":("distillate_stocks_kbbl","Thousand Barrels","Weekly Gulf Coast (PADD 3) Ending Stocks of Distillate Fuel Oil (Thousand Barrels)"),
}
START=date(2025,1,3)
DATES=[(START+timedelta(weeks=i)).isoformat() for i in range(52)]

def require(ok,msg):
    if not ok:raise ValueError(msg)

def mean(v):
    return str((sum(v)/len(v)).quantize(Decimal("0.001")))

def parse(raw):
    d=json.loads(raw)
    require(d["publisher"]=="U.S. Energy Information Administration" and d["region"]=="Gulf Coast (PADD 3)","Publisher/region mismatch")
    require(d["source_release_date"]=="2026-12-16" and d["accessed_date"]=="2026-12-23","Snapshot vintage mismatch")
    require(d["capture_method"].startswith("Manual transcription"),"Capture method mismatch")
    require(set(d["series"])==set(SERIES),"Series coverage mismatch")
    values={}
    for code,(name,unit,title) in SERIES.items():
        s=d["series"][code]
        require(s["name"]==title and s["unit"]==unit and s["source_url"]==f"https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s={code}","Source metadata mismatch")
        require([v[0] for v in s["observations"]]==DATES,"Missing, duplicate or out-of-order weekly date")
        a=[]
        for _,v in s["observations"]:
            require(isinstance(v,str),"Expected exact source text value")
            try:x=Decimal(v)
            except InvalidOperation as e:raise ValueError("Invalid source value") from e
            require(x.is_finite() and x>=0,"Invalid nonfinite or negative value")
            if code=="W_NA_YUP_R30_PER":require(x<=200 and x==x.quantize(Decimal("0.1")),"Invalid utilization value")
            else:require(x==x.to_integral_value(),"Unexpected fractional thousand-barrel source value")
            a.append(x)
        values[name]=a
    return d,values

def analyze(raw):
    d,values=parse(raw)
    rows=[];metrics={}
    for i,day in enumerate(DATES):
        r={"week_ending":day}
        for name,a in values.items():
            r[name]=a[i]
            r[name+"_change_1w"]=a[i]-a[i-1] if i else None
            r[name+"_change_4w"]=a[i]-a[i-4] if i>=4 else None
        rows.append(r)
    for code,(name,unit,title) in SERIES.items():
        a=values[name]
        changes=[a[i]-a[i-1] for i in range(1,len(a))]
        low=min(range(len(a)),key=lambda i:a[i])
        high=max(range(len(a)),key=lambda i:a[i])
        drop=min(range(1,len(a)),key=lambda i:a[i]-a[i-1])
        rise=max(range(1,len(a)),key=lambda i:a[i]-a[i-1])
        quarters={}
        for q in range(1,5):
            obs=[x for day,x in zip(DATES,a) if (int(day[5:7])-1)//3+1==q]
            quarters[str(q)]={"weeks":len(obs),"mean":mean(obs)}
        metrics[name]={"series_id":code,"unit":unit,"observed_weeks":len(a),"mean":mean(a),
          "min":{"week":DATES[low],"value":str(a[low])},"max":{"week":DATES[high],"value":str(a[high])},
          "first":str(a[0]),"last":str(a[-1]),"first_to_last_change":str(a[-1]-a[0]),
          "largest_weekly_decrease":{"week":DATES[drop],"change":str(a[drop]-a[drop-1])},
          "largest_weekly_increase":{"week":DATES[rise],"change":str(a[rise]-a[rise-1])},"quarters":quarters}
        require(sum(changes)==a[-1]-a[0],"Change reconciliation failed")
    report={"publisher":d["publisher"],"region":d["region"],"source_release_date":d["source_release_date"],
          "accessed_date":d["accessed_date"],"capture_method":d["capture_method"],"source_sha256":hashlib.sha256(raw).hexdigest(),
          "weeks":len(rows),"observations":len(rows)*len(values),"metrics":metrics,
          "limitations":"One calendar year; no multi-year seasonality estimate, point-in-time vintage or financial price series. Unweighted means of weekly values are not official annual aggregates. Inventory changes are not consumption or trade flows. No trading signal, forecast or crack-spread backtest. Source table values transcribed, not independently downloaded raw workbooks."}
    return rows,report

def brief(report):
    lines=["# Gulf Coast refinery fundamentals: 2025 snapshot",
       "Independent descriptive research | 23 December 2026","",
       "Source: U.S. Energy Information Administration (16 December 2026 release displayed on the historical tables, accessed 23 December 2026). The 2025 weekly values were manually transcribed into the versioned source snapshot after the XLS and bulk downloads failed with HTTP 403. No raw HTML file is represented as saved. The four government survey series contain 52 common week-ending dates and 208 observations. No missing weeks or imputation within this pilot.","",
       "| Series | Unit | Mean | Minimum (week) | Maximum (week) |",
       "|---|---|---:|---|---|"]
    for name,m in report["metrics"].items():
        lines.append(f"| {name} | {m['unit']} | {m['mean']} | {m['min']['value']} ({m['min']['week']}) | {m['max']['value']} ({m['max']['week']}) |")
    lines+=["","## Quarterly descriptive means","",
        "| Quarter | Utilization (%) | Crude inputs (kb/d) | Gasoline stocks (kbbl) | Distillate stocks (kbbl) |",
        "|---|---:|---:|---:|---:|"]
    for q in range(1,5):
        lines.append("| Q"+str(q)+" | "+" | ".join(m["quarters"][str(q)]["mean"] for m in report["metrics"].values())+" |")
    lines+=["","The quarterly numbers describe a single observed year, not a seasonal baseline. Weekly changes are differences in levels (percentage points for utilization), not returns. The first-to-last change compares 3 January with 26 December 2025, not a full calendar-year change measured from 2024 year-end.","",
        "## Provenance and limitations",report["limitations"],"",
        "Source snapshot SHA-256: `"+report["source_sha256"]+"`. Reproduce with `python refinery_fundamentals.py`.",""]
    for code,(_,_,title) in SERIES.items():
        lines.append(f"- [{title}](https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s={code})")
    lines+=["- [EIA copyright and reuse policy](https://www.eia.gov/about/copyrights_reuse.php). No institutional endorsement.",""]
    return "\n".join(lines)

def build(output,snapshot=DEFAULT):
    out=Path(output);require(not out.exists(),"Output exists")
    rows,report=analyze(Path(snapshot).read_bytes())
    out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        root=Path(tmp)/"snapshot";root.mkdir()
        with (root/"weekly_fundamentals.csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        with (root/"weekly_fundamentals.csv").open(newline="",encoding="utf-8") as f:
            require(list(csv.DictReader(f))==[{k:"" if v is None else str(v) for k,v in r.items()} for r in rows],"CSV reconciliation failed")
        (root/"eia_padd3_2025.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        (root/"eia_padd3_2025.md").write_text(brief(report),encoding="utf-8")
        root.rename(out)
    print(json.dumps(report,indent=2,allow_nan=False))
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",default="outputs/fundamentals")
    p.add_argument("--snapshot",default=str(DEFAULT))
    a=p.parse_args();build(a.output,a.snapshot)
