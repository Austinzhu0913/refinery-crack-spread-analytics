import json
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from refinery_fundamentals import DEFAULT,DATES,parse,analyze,build

class FundamentalsTests(unittest.TestCase):
    def test_source_and_anchors(self):
        d,v=parse(DEFAULT.read_bytes())
        self.assertEqual(len(DATES),52)
        self.assertEqual(DATES[0],"2025-01-03")
        self.assertEqual(DATES[-1],"2025-12-26")
        self.assertEqual(v["utilization_pct"][0],Decimal("95.7"))
        self.assertEqual(v["crude_input_kbpd"][3],Decimal("7868"))
        self.assertEqual(v["gasoline_stocks_kbbl"][-1],Decimal("91029"))
        self.assertEqual(v["distillate_stocks_kbbl"][-1],Decimal("49685"))
    def test_bad_source_metadata(self):
        d=json.loads(DEFAULT.read_bytes())
        d["series"]["WCRRIP32"]["unit"]="Barrels"
        with self.assertRaises(ValueError):parse(json.dumps(d).encode())
    def test_bad_grid_and_values(self):
        d=json.loads(DEFAULT.read_bytes())
        d["series"]["WCRRIP32"]["observations"].pop()
        with self.assertRaises(ValueError):parse(json.dumps(d).encode())
        for value in ("NaN","-3","junk","1.5"):
            d=json.loads(DEFAULT.read_bytes())
            d["series"]["WCRRIP32"]["observations"][0][1]=value
            with self.assertRaises(ValueError):parse(json.dumps(d).encode())
    def test_metrics_and_changes(self):
        rows,r=analyze(DEFAULT.read_bytes())
        self.assertEqual((r["weeks"],r["observations"]),(52,208))
        self.assertEqual(r["metrics"]["utilization_pct"]["mean"],"92.346")
        self.assertEqual(r["metrics"]["crude_input_kbpd"]["mean"],"8977.885")
        self.assertEqual(r["metrics"]["gasoline_stocks_kbbl"]["mean"],"83865.500")
        self.assertEqual(r["metrics"]["distillate_stocks_kbbl"]["mean"],"43210.981")
        self.assertIsNone(rows[0]["utilization_pct_change_1w"])
        self.assertIsNone(rows[3]["utilization_pct_change_4w"])
        self.assertEqual(rows[4]["utilization_pct_change_4w"],Decimal("-14.7"))
        for m in r["metrics"].values():
            self.assertEqual(sum(x["weeks"] for x in m["quarters"].values()),52)
    def test_deterministic_replay(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            build(a);build(b)
            for f in a.iterdir():self.assertEqual(f.read_bytes(),(b/f.name).read_bytes())
            with self.assertRaises(ValueError):build(a)
if __name__=="__main__":unittest.main()
