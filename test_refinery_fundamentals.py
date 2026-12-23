import unittest
from datetime import date
from decimal import Decimal
from refinery_fundamentals import grid,value,assemble,SERIES,summary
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
if __name__=="__main__":unittest.main()
