"""Regression checks for the derived openEMS EXI-net study (study/exi-si).

The values are simulation results for one board revision; when the daughterboard changes
the study is stale and these checks skip until it is solved again (study/exi-si/README.md).
"""
import hashlib
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD = HERE.parent / "AllTheFish_SP2_Daughterboard.kicad_pcb"
STUDY = HERE.parent / "study" / "exi-si"
RESULT = STUDY / "exi-si.json"
LINES = STUDY / "pinsim-lines.json"
DB_NETS = HERE / "daughterboard-nets.json"
MB_NETS = HERE / "nets.json"
EXI = ("SP2_INT", "SP2_CLK", "SP2_GC_OUT", "SP2_GC_IN", "SP2_CS")


class ExiSiStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = json.loads(RESULT.read_text(encoding="utf-8"))
        cls.red = cls.res["reduced"]
        cls.board_sha = hashlib.sha256(BOARD.read_bytes()).hexdigest()

    def _current(self):
        if self.res["inputs"]["sha256"] != self.board_sha:
            self.skipTest("study/exi-si is stale: solved for daughterboard sha256 %s, board is "
                          "now %s; solve again (study/exi-si/README.md)"
                          % (self.res["inputs"]["sha256"][:12], self.board_sha[:12]))

    def test_solved_nets_are_the_exi_nets_between_j1_and_j2(self):
        nets = json.loads(DB_NETS.read_text(encoding="utf-8"))
        self.assertEqual(sorted(self.res["inputs"]["nets"]), sorted(EXI))
        for net, pads in self.res["inputs"]["nets"].items():
            self.assertEqual(sorted(pads), sorted(nets[net]), net)

    def test_lines_are_physically_plausible(self):
        self._current()
        for net in EXI:
            line = self.red[net]["line"]
            self.assertTrue(40 < line["z0_ohm"] < 150, (net, line["z0_ohm"]))
            self.assertTrue(100e-12 < line["td_s"] < 400e-12, (net, line["td_s"]))
            # A ~3 cm net with good ports loses well under 1.5 dB at 200 MHz; the
            # discarded first solve (bad ports) showed -4 to -15 dB here.
            self.assertGreater(self.red[net]["s21_db"]["2e+08"], -1.5, net)

    def test_near_end_coupling_is_reciprocal(self):
        self._current()
        for a in EXI:
            for b in EXI:
                if a < b:
                    x = self.red[a]["coupling_db"][b]["near"]["2e+08"]
                    y = self.red[b]["coupling_db"][a]["near"]["2e+08"]
                    self.assertLess(abs(x - y), 1.0, (a, b, x, y))

    def test_pinsim_lines_match_reduction_and_mainboard_pins(self):
        self._current()
        lines = json.loads(LINES.read_text(encoding="utf-8"))["pins"]
        mb = json.loads(MB_NETS.read_text(encoding="utf-8"))
        seen = set()
        for pin, vals in lines.items():
            net = [n for n in EXI if pin in mb[n]]
            self.assertEqual(len(net), 1, pin)
            seen.add(net[0])
            line = self.red[net[0]]["line"]
            self.assertAlmostEqual(vals["delay_s"], line["td_s"], delta=1e-15)
            self.assertAlmostEqual(vals["c_trace"], line["c_f"], delta=1e-16)
        self.assertEqual(seen, set(EXI))


if __name__ == "__main__":
    unittest.main()
