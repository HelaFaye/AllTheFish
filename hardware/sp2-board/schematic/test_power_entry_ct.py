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
        # (470 + 40.5) uF x 1.2 = 612.6 uF (C4 removed 2026-12-22); x 2300/22000 mV/us
        self.assertAlmostEqual(self.report["cl_max_uf"], 612.6, places=1)
        self.assertAlmostEqual(self.rows[22000]["inrush_max_ma"], 64.0, places=1)
        # 2.2 nF would draw several times the provisional budget.
        self.assertGreater(self.rows[2200]["inrush_max_ma"], 600)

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

    def test_holdup_bank_figures(self):
        bank = self.report["holdup_bank"]
        self.assertEqual(self.cfg["recommendation"]["ct_pf"], 22000)
        self.assertAlmostEqual(bank["capacitance_nominal_uf"], 1980.0)
        self.assertAlmostEqual(bank["charge_peak_ma"], 100.0)
        self.assertAlmostEqual(bank["charge_tau_ms_nominal"], 65.3, places=1)
        # Console draw at power-up: bank charge peak plus the bracketed switch inrush.
        self.assertAlmostEqual(bank["power_up_console_peak_ma_bound"], 164.0, places=1)
        self.assertAlmostEqual(bank["hold_time_for_deficit_ms"]["300"]["min_c_ms"], 1.32, places=2)

    def test_bank_matches_daughterboard_net_table(self):
        nets = json.loads((HERE / "daughterboard-nets.json").read_text(encoding="utf-8"))
        bank_caps = sorted(p.split(".")[0] for p in nets["SP2_BANK"] if p.startswith("C"))
        self.assertEqual(bank_caps, sorted(self.cfg["holdup_bank"]["capacitors_nominal_uf"]))
        self.assertIn("R101.2", nets["SP2_BANK"])
        self.assertIn("U102.1", nets["SP2_BANK"])

    def test_ct_below_datasheet_range_is_rejected(self):
        cfg = json.loads(json.dumps(self.cfg))
        cfg["candidate_ct_pf"] = [47]
        with self.assertRaises(ValueError):
            power_entry_ct.evaluate(cfg)


if __name__ == "__main__":
    unittest.main()
