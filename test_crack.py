import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd
from pandas.testing import assert_frame_equal
from crack import cents_gallon_to_barrel, gross_margin, generate_scenario, SCENARIOS, DISTILLATE_HEAVY


class CrackTests(unittest.TestCase):
    def test_units(self):
        self.assertAlmostEqual(cents_gallon_to_barrel(100), 42)
        self.assertAlmostEqual(cents_gallon_to_barrel(240), 100.8)

    def test_standard_and_alternative(self):
        self.assertAlmostEqual(gross_margin(75, 92.4, 100.8), 20.2)
        self.assertAlmostEqual(gross_margin(75, 92.4, 100.8, DISTILLATE_HEAVY), 23.0)
        self.assertAlmostEqual(gross_margin(115, 134.4, 210), 44.6)
        self.assertAlmostEqual(gross_margin(115, 134.4, 210, DISTILLATE_HEAVY), 69.8)

    def test_flat_margin(self):
        self.assertAlmostEqual(gross_margin(80, 80, 80), 0)

    def test_negative_margin(self):
        self.assertLess(gross_margin(100, 90, 90), 0)

    def test_invalid_inputs(self):
        for x in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                cents_gallon_to_barrel(x)
            with self.assertRaises(ValueError):
                gross_margin(x, 100, 100)
        for w in ((0, 0), (-1, 2), (math.nan, 1), (1,)):
            with self.assertRaises(ValueError):
                gross_margin(80, 100, 100, w)
        for d in (0, -1, 1.5, True):
            with self.assertRaises(ValueError):
                generate_scenario("baseline", d)
        with self.assertRaises(ValueError):
            generate_scenario("unknown")

    def test_endpoints_and_paths(self):
        for mode, (c, d, g) in SCENARIOS.items():
            df = generate_scenario(mode)
            self.assertEqual(len(df), 250)
            self.assertTrue(np.isfinite(df.to_numpy()).all())
            self.assertTrue((df.iloc[:, :3] > 0).all().all())
            self.assertAlmostEqual(df.iloc[-1].standard_321, gross_margin(c, g*.42, d*.42))
            self.assertAlmostEqual(df.iloc[-1].distillate_heavy, gross_margin(c, g*.42, d*.42, DISTILLATE_HEAVY))
            np.testing.assert_allclose(df.standard_321 - df.distillate_heavy, (df.RBOB_bbl - df.ULSD_bbl)/3)

    def test_reproducibility(self):
        assert_frame_equal(generate_scenario("baseline"), generate_scenario("baseline"))
        self.assertFalse(generate_scenario("baseline", seed=1).equals(generate_scenario("baseline", seed=2)))
        self.assertEqual(len(generate_scenario("baseline", 1)), 1)

    def test_cli_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(Path(__file__).with_name("crack.py")), "--mode", "both", "--days", "12", "--output", tmp], check=True)
            for mode in SCENARIOS:
                p = Path(tmp)
                df = pd.read_csv(p / f"{mode}.csv")
                self.assertEqual(len(df), 12)
                self.assertEqual(list(df.columns), ["scenario_day", "Brent_bbl", "ULSD_bbl", "RBOB_bbl", "standard_321", "distillate_heavy"])
                self.assertTrue((p / f"crack_spread_{mode}.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main()
