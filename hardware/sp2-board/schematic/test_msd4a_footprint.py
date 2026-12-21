"""Regression checks for the Same Sky MSD-4-A land pattern transcribed from its datasheet."""
import itertools
import json
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD = HERE.parent
DIMS = BOARD / "study" / "msd-4-a-land-pattern.json"
FOOTPRINT = BOARD / "AllTheFish_SP2.pretty" / "SameSky_MSD-4-A.kicad_mod"
SYMBOLS = HERE / "AllTheFish_SP2.kicad_sym"

PAD_RE = re.compile(
    r'\(pad "([^"]*)" (smd|np_thru_hole) (rect|circle) \(at ([-\d.]+) ([-\d.]+)\) \(size ([\d.]+) ([\d.]+)\)'
)


class Msd4aFootprintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dims = json.loads(DIMS.read_text(encoding="utf-8"))
        cls.L = cls.dims["labelled_dimensions_mm"]
        cls.pads = [
            (m[0], m[1], float(m[3]), float(m[4]), float(m[5]), float(m[6]))
            for m in PAD_RE.findall(FOOTPRINT.read_text(encoding="utf-8"))
        ]
        cls.smd = [p for p in cls.pads if p[1] == "smd"]
        cls.holes = [p for p in cls.pads if p[1] == "np_thru_hole"]

    def test_source_is_pinned(self):
        src = self.dims["source"]
        self.assertIn("rev 1.02", src["document"])
        self.assertEqual(len(src["sha256"]), 64)

    def test_footprint_matches_derived_lands(self):
        expected = sorted((d["pad"], d["x"], d["y"], d["w"], d["h"]) for d in self.dims["derived_lands_mm"])
        actual = sorted((p[0], p[2], p[3], p[4], p[5]) for p in self.smd)
        self.assertEqual(actual, expected)
        self.assertEqual(sorted((h[2], h[3]) for h in self.holes),
                         sorted((d["x"], d["y"]) for d in self.dims["derived_npth_mm"]))

    def test_lands_reproduce_labelled_dimensions(self):
        by = {}
        for p in self.smd:
            by.setdefault(p[0], []).append(p)
        signal = {n: by[str(n)][0] for n in range(1, 10)}
        L = self.L
        for n in range(1, 8):
            self.assertAlmostEqual(signal[n][2] - signal[n + 1][2], L["signal_pitch"], places=6)
        self.assertAlmostEqual(signal[1][2] - signal[9][2], L["cd_to_pin1_span"], places=6)
        self.assertAlmostEqual(-signal[9][2], L["cd_centre_to_centreline"], places=6)
        self.assertAlmostEqual(-(signal[1][3] + signal[1][5] / 2), L["signal_pad_bottom_to_hole_line"], places=6)
        gnd = sorted(by["10"], key=lambda p: (p[3], p[2]))
        self.assertEqual(len(gnd), 4)
        upper_left, upper_right, lower_left, lower_right = gnd[0], gnd[1], gnd[2], gnd[3]
        if upper_left[2] > upper_right[2]:
            upper_left, upper_right = upper_right, upper_left
        self.assertAlmostEqual(signal[9][2] - (upper_left[2] + upper_left[4] / 2), L["ul_gnd_edge_to_cd_centre"], places=6)
        self.assertAlmostEqual(-(upper_left[3] + upper_left[5] / 2), L["ul_gnd_bottom_to_hole_line"], places=6)
        self.assertAlmostEqual(-(upper_right[3] + upper_right[5] / 2), L["ur_gnd_bottom_to_hole_line"], places=6)
        holes = sorted(h[2] for h in self.holes)
        self.assertAlmostEqual(holes[1] - holes[0], L["hole_spacing"], places=6)
        self.assertAlmostEqual(-holes[0], L["left_hole_to_centreline"], places=6)
        self.assertAlmostEqual((upper_right[2] - upper_right[4] / 2) - holes[1], L["right_hole_to_ur_gnd_left_edge"], places=6)
        inner = (lower_right[2] - lower_right[4] / 2) - (lower_left[2] + lower_left[4] / 2)
        self.assertAlmostEqual(inner, L["lower_gnd_inner_edge_span"], places=6)
        self.assertAlmostEqual(lower_left[3] + lower_left[5] / 2, L["lower_gnd_bottom_below_hole_line"], places=6)

    def test_lands_do_not_overlap(self):
        for a, b in itertools.combinations(self.smd, 2):
            gap_x = abs(a[2] - b[2]) - (a[4] + b[4]) / 2
            gap_y = abs(a[3] - b[3]) - (a[5] + b[5]) / 2
            self.assertGreater(max(gap_x, gap_y), 0.2, msg=(a, b))

    def test_pad_numbers_match_symbol_pins(self):
        text = SYMBOLS.read_text(encoding="utf-8")
        start = text.index('(symbol "SameSky_MSD-4-A"')
        end = text.index('\n  (symbol "', start + 1) if '\n  (symbol "' in text[start + 1:] else len(text)
        pins = set(re.findall(r'\(number "(\d+)"', text[start:end]))
        self.assertEqual(pins, {p[0] for p in self.smd})
        self.assertEqual(pins, {str(n) for n in range(1, 11)})


if __name__ == "__main__":
    unittest.main()
