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


    def _rects(self, layer):
        text = FOOTPRINT.read_text(encoding="utf-8")
        pts = re.findall(r'\(fp_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\)\n\s+\(stroke [^\n]*\(layer "%s"\)' % re.escape(layer), text)
        return [tuple(float(v) for v in p) for p in pts]

    def test_housing_envelope_is_registered_to_the_lands(self):
        H = self.dims["housing_mm"]
        lab, der = H["labelled"], H["derived"]
        self.assertAlmostEqual(der["body_x"][1] - der["body_x"][0], lab["body_width"], places=6)
        self.assertAlmostEqual(der["overall_x_incl_tabs"][1] - der["overall_x_incl_tabs"][0], lab["overall_width_incl_side_tabs"], delta=0.01)
        self.assertAlmostEqual(der["body_y"][1] - der["body_y"][0], lab["body_depth"], places=6)
        self.assertAlmostEqual(-der["body_y"][0], lab["body_top_to_peg_line"], places=6)
        # Contact tips (0.60 mm beyond the body top) must land on the signal pads.
        tip = der["body_y"][0] - lab["contact_tip_beyond_body_top"]
        self.assertAlmostEqual(tip, der["contact_tip_y"], places=6)
        signal = [p for p in self.smd if p[0] == "1"][0]
        self.assertLess(signal[3] - signal[5] / 2, tip)
        self.assertGreater(signal[3] + signal[5] / 2, tip)
        card_centre = (der["card_x"][0] + der["card_x"][1]) / 2
        self.assertAlmostEqual(card_centre, -lab["card_centre_left_of_connector_centre"], places=6)
        self.assertAlmostEqual(der["card_x"][1] - der["card_x"][0], lab["card_width"], places=6)
        self.assertAlmostEqual(der["card_push_y_max"] - der["body_y"][1], lab["card_protrusion_push_ref"], places=6)
        self.assertAlmostEqual(der["card_latched_y_max"] - der["body_y"][1], lab["card_protrusion_latched_ref"], places=6)

    def test_courtyard_encloses_lands_holes_and_housing(self):
        lines = self._rects("F.CrtYd")
        self.assertEqual(len(lines), 4)
        xs = [v for l in lines for v in (l[0], l[2])]
        ys = [v for l in lines for v in (l[1], l[3])]
        box = (min(xs), min(ys), max(xs), max(ys))
        self.assertEqual(list(box[::2]), self.dims["courtyard_mm"]["x"])
        self.assertEqual([box[1], box[3]], self.dims["courtyard_mm"]["y"])
        der = self.dims["housing_mm"]["derived"]
        items = [(p[2] - p[4] / 2, p[3] - p[5] / 2, p[2] + p[4] / 2, p[3] + p[5] / 2) for p in self.pads]
        items.append((der["overall_x_incl_tabs"][0], der["body_y"][0], der["overall_x_incl_tabs"][1], der["body_y"][1]))
        for x0, y0, x1, y1 in items:
            self.assertGreaterEqual(x0 - box[0], 0.25 - 1e-9)
            self.assertGreaterEqual(box[2] - x1, 0.25 - 1e-9)
            self.assertGreaterEqual(y0 - box[1], 0.25 - 1e-9)
            self.assertGreaterEqual(box[3] - y1, 0.25 - 1e-9)
        # Fab layer carries the body and the card eject envelope.
        self.assertGreaterEqual(len(self._rects("F.Fab")), 8)

    def test_vendor_step_terminals_lie_inside_lands(self):
        cross = self.dims["vendor_step_crosscheck"]
        self.assertEqual(len(cross["step_sha256"]), 64)
        feet = cross["terminal_feet_footprint_mm"]
        self.assertEqual(len(feet), 13)
        for foot in feet:
            lands = [p for p in self.smd if p[0] == foot["pad"]]
            inside = [
                p for p in lands
                if p[2] - p[4] / 2 <= foot["x"][0] and foot["x"][1] <= p[2] + p[4] / 2
                and p[3] - p[5] / 2 <= foot["y"][0] and foot["y"][1] <= p[3] + p[5] / 2
            ]
            self.assertEqual(len(inside), 1, msg=foot)
        for n in range(1, 10):
            foot = [f for f in feet if f["pad"] == str(n)][0]
            land = [p for p in self.smd if p[0] == str(n)][0]
            self.assertAlmostEqual((foot["x"][0] + foot["x"][1]) / 2, land[2], places=6)
        holes = sorted((h[2], h[3]) for h in self.holes)
        pegs = sorted((p["x"] - 7.47, p["z"] + 4.0) for p in cross["measured"]["pegs_model_mm"])
        for (hx, hy), (px, py) in zip(holes, pegs):
            self.assertAlmostEqual(hx, px, places=6)
            self.assertAlmostEqual(hy, py, places=6)
        h = cross["measured"]["height_above_board_mm"]
        lab = self.dims["housing_mm"]["labelled"]
        self.assertTrue(lab["height_min"] <= h <= lab["height_max"])

    def test_vendor_model_is_committed_linked_and_credited(self):
        import hashlib
        cross = self.dims["vendor_step_crosscheck"]
        model = BOARD / "AllTheFish_SP2.3dshapes" / "Same_Sky_MSD-4-A.step"
        self.assertEqual(hashlib.sha256(model.read_bytes()).hexdigest(), cross["step_sha256"])
        note = (BOARD / "AllTheFish_SP2.3dshapes" / "Same_Sky_MSD-4-A.LICENSE.md").read_text(encoding="utf-8")
        self.assertIn(cross["step_sha256"], note)
        self.assertIn("https://www.sameskydevices.com/cad-model-terms", note)
        self.assertIn("© Same Sky", note)
        text = FOOTPRINT.read_text(encoding="utf-8")
        self.assertIn('(model "${KIPRJMOD}/AllTheFish_SP2.3dshapes/Same_Sky_MSD-4-A.step"', text)
        t = cross["kicad_model_transform"]
        self.assertIn("(offset (xyz %g %g %g))" % tuple(t["offset_xyz_mm"]), text)
        self.assertIn("(rotate (xyz %g %g %g))" % tuple(t["rotate_xyz_deg"]), text)

if __name__ == "__main__":
    unittest.main()
