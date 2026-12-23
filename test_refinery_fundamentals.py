import unittest
import io
import json
import zipfile
import tempfile
from pathlib import Path
from datetime import date
from decimal import Decimal
from refinery_fundamentals import grid,value,assemble,SERIES,summary,NAMES,parse_bulk,bulk_records,build
class FundamentalsTests(unittest.TestCase):
    def test_grid(self):
        dates=grid();self.assertEqual(len(dates),522)
        self.assertEqual(dates[0],date(2016,1,1))
        self.assertEqual(dates[-1],date(2025,12,26))
        self.assertTrue(all(d.weekday()==4 for d in dates))
    def test_value(self):
        self.assertEqual(value("101.1","W_NA_YUP_R30_PER"),Decimal("101.1"))
        self.assertEqual(value("40,000","WDISTP31"),Decimal("40000"))
        self.assertIsNone(value("W","WDISTP31"))
        for raw in ("NaN","-5","junk"):
            with self.assertRaises(ValueError):value(raw,"WDISTP31")
    def test_no_imputation(self):
        days=grid();rec={k:{days[0]:Decimal(10),days[1]:None,days[2]:Decimal(12),days[3]:Decimal(15)} for k in SERIES}
        rows=assemble(rec)
        self.assertEqual(rows[1]["utilization_pct_status"],"reported_missing")
        self.assertEqual(rows[4]["utilization_pct_status"],"not_returned")
        self.assertIsNone(rows[2]["utilization_pct_change_1w"])
        self.assertEqual(rows[3]["utilization_pct_change_1w"],3)
        self.assertEqual(summary(rows)["utilization_pct"]["observed_weeks"],3)
    def fixture(self,code):
        return {"series_id":"PET."+code+".W","f":"W","name":NAMES[code].removeprefix("Weekly ")+", Weekly",
            "units":SERIES[code][1],"source":"U.S. Energy Information Administration (EIA)",
            "copyright":"None","updated":"2026-12-18","data":[["20160101",10],["20160108",None],["20160115",12]]}
    def test_bulk_identity(self):
        code="WCRRIP32";d=self.fixture(code)
        self.assertEqual(parse_bulk(json.dumps(d).encode(),code)[date(2016,1,1)],10)
        for key,val in (("units","Barrels"),("f","M"),("name","Other"),("copyright","Vendor"),("source","Private vendor"),("series_id","PET.OTHER.W")):
            with self.assertRaises(ValueError):parse_bulk(json.dumps({**d,key:val}).encode(),code)
        with self.assertRaises(ValueError):parse_bulk(json.dumps({**d,"data":[["20160101",1],["20160101",2]]}).encode(),code)
    def test_archive_selection_and_replay(self):
        rows=[self.fixture(k) for k in SERIES]
        raw=io.BytesIO()
        with zipfile.ZipFile(raw,"w") as z:z.writestr("PET.txt","\n".join(json.dumps(x) for x in rows+[{"series_id":"PET.OTHER.W","copyright":"Vendor"},{"category_id":1}])+"\n")
        raw.seek(0);selected=bulk_records(raw)
        self.assertEqual(set(selected),set(SERIES))
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"live";b=Path(tmp)/"replay"
            build(a,getter=lambda:(selected,"synthetic-test-fingerprint"))
            build(b,archive=a/"raw")
            self.assertEqual((a/"weekly_fundamentals.csv").read_bytes(),(b/"weekly_fundamentals.csv").read_bytes())
            self.assertEqual(len(list((a/"raw").iterdir())),4)
if __name__=="__main__":unittest.main()
