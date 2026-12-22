"""Regression checks for the TPS22917 CT (C2) analytical screen."""
import importlib.util
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "study"
CONFIG = STUDY / "power-entry-ct.json"
NETS = HERE / "nets.json"

_spec = importlib.util.spec_from_file_location("power_entry_ct", STUDY / "power_entry_ct.py")
power_entry_ct = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(power_entry_ct)


class PowerEntryCtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        cls.report = power_entry_ct.evaluate(cls.cfg)
        cls.rows = {row["ct_pf"]: row for row in cls.report["rows"]}

    def test_capacitor_list_matches_schematic_rails(self):
        nets = json.loads(NETS.read_text(encoding="utf-8"))
        caps_on_rail = sorted(p.split(".")[0] for p in nets["+3V3"] if p.startswith("C"))
        modelled = sorted(self.cfg["circuit"]["vout_capacitors_nominal_uf"]["+3V3"])
        self.assertEqual(caps_on_rail, modelled)
        self.assertEqual(sorted(nets["SW_CT"]), ["C2.1", "U2.4"])

    def test_inrush_falls_as_ct_rises(self):
        values = [self.rows[ct]["inrush_max_ma"] for ct in sorted(self.rows)]
        self.assertEqual(values, sorted(values, reverse=True))
        # (2 x 470 + 40.5) uF x 1.2 = 1176.6 uF; x 2300/47000 mV/us
        self.assertAlmostEqual(self.report["cl_max_uf"], 1176.6, places=1)
        self.assertAlmostEqual(self.rows[47000]["inrush_max_ma"], 57.6, places=1)
        # The old 2.2 nF value would now draw well over an amp.
        self.assertGreater(self.rows[2200]["inrush_max_ma"], 1000)

    def test_large_ct_releases_reset_before_rail_is_stable(self):
        self.assertFalse(self.rows[100000]["reset_timing_ok"])
        self.assertLess(self.rows[100000]["chip_pu"]["vdd_at_release_v"], power_entry_ct.VDD_STABLE_V)

    def test_recommended_ct_passes_both_bounds(self):
        rec = self.rows[self.cfg["recommendation"]["ct_pf"]]
        self.assertTrue(rec["inrush_within_budget"])
        self.assertTrue(rec["reset_timing_ok"])
        self.assertGreaterEqual(rec["reset_release_margin_us"], 1000)
        self.assertTrue(self.report["recommendation_passes"])
        self.assertEqual(self.cfg["recommendation"]["status"], "PROVISIONAL_PENDING_MEASURED_SP2_SOURCE_LIMIT")

    def test_ct_below_datasheet_range_is_rejected(self):
        cfg = json.loads(json.dumps(self.cfg))
        cfg["candidate_ct_pf"] = [47]
        with self.assertRaises(ValueError):
            power_entry_ct.evaluate(cfg)


if __name__ == "__main__":
    unittest.main()
