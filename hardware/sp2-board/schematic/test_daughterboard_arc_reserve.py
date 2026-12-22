"""Regression checks for the provisional SP2-bay arc reserve on the daughterboard top edge."""
import math
import re
import unittest
from pathlib import Path

BOARD = Path(__file__).resolve().parents[1] / "AllTheFish_SP2_Daughterboard.kicad_pcb"
RESERVE = (75.564286, 101.5, 87.564286, 103.0)  # x0, y0, x1, y1 (mm)
NUM = r"[-+]?\d+(?:\.\d+)?"


def blocks(text, head):
    out = []
    for m in re.finditer(r"\n\t\(%s\s" % re.escape(head), text):
        i = start = m.start() + 2
        depth = 0
        while True:
            c = text[i]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        out.append(text[start:i + 1])
    return out


def xy(block, key):
    m = re.search(r"\(%s (%s) (%s)\)" % (key, NUM, NUM), block)
    return float(m.group(1)), float(m.group(2))


def segment_hits_box(a, b, half_width, box):
    x0, y0, x1, y1 = box
    for k in range(201):
        t = k / 200
        px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        dx = max(x0 - px, 0, px - x1)
        dy = max(y0 - py, 0, py - y1)
        if math.hypot(dx, dy) < half_width:
            return True
    return False


class DaughterboardArcReserveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BOARD.read_text(encoding="utf-8")
        cls.vias = [(xy(b, "at"), float(re.search(r"\(size (%s)\)" % NUM, b).group(1))) for b in blocks(cls.text, "via")]
        names = dict(re.findall(r'\n\t\(net (\d+) "([^"]*)"\)', cls.text))
        cls.segments = []
        for b in blocks(cls.text, "segment"):
            ref = re.search(r'\(net (\d+)(?: "([^"]*)")?\)', b)
            net = ref.group(2) or names[ref.group(1)]
            cls.segments.append((xy(b, "start"), xy(b, "end"), float(re.search(r"\(width (%s)\)" % NUM, b).group(1)), net))

    def test_reserve_rule_area_is_present_and_forbids_copper_and_parts(self):
        zone = [b for b in blocks(self.text, "zone") if "SP2_BAY_ARC_RESERVE_PROVISIONAL" in b]
        self.assertEqual(len(zone), 1)
        z = zone[0]
        for rule in ("tracks", "vias", "pads", "copperpour", "footprints"):
            self.assertIn("(%s not_allowed)" % rule, z)
        pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy (%s) (%s)\)" % (NUM, NUM), z)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.assertEqual((min(xs), min(ys), max(xs), max(ys)), RESERVE)
        # 2.0 mm from the original top edge line (y = 101.0), above J2.
        self.assertAlmostEqual(RESERVE[3] - 101.0, 2.0, places=6)

    def test_no_track_or_via_enters_the_reserve(self):
        for (x, y), size in self.vias:
            hit = segment_hits_box((x, y), (x, y), size / 2, RESERVE)
            self.assertFalse(hit, msg=(x, y))
        for a, b, width, net in self.segments:
            self.assertFalse(segment_hits_box(a, b, width / 2, RESERVE), msg=(a, b, net))

    def test_pro_routing_deviation_is_the_documented_one(self):
        # 2026-12-22 power path: the C101/C102 feed was rebuilt with the input ideal diode U101 and the
        # hold-up bank (R101, C103-C108, U102): 70 segments and 21 vias. Three Pro ground-stitching vias that
        # collided with it were removed; four small GND vias and one SP2_BANK via were added.
        self.assertEqual(len(self.segments), 70)
        self.assertEqual(len(self.vias), 21)
        positions = {p for p, _s in self.vias}
        for removed in ((102.02, 110.391), (102.02, 117.6), (108.4, 117.5), (103.0, 111.6)):
            self.assertFalse(any(math.dist(removed, p) < 0.01 for p in positions), removed)
        for added in ((97.6, 111.0), (102.65, 111.1), (104.55, 115.0), (108.7, 113.9), (107.487, 112.7)):
            self.assertTrue(any(math.dist(added, p) < 0.01 for p in positions), added)
        for moved_from in ((76.5, 102.7), (82.88, 102.7), (89.2, 103.5995)):
            self.assertNotIn(moved_from, positions)
        for moved_to in ((75.0, 104.0), (88.6, 102.2), (90.6, 102.2)):
            self.assertIn(moved_to, positions)

    def test_power_path_parts_sit_outside_the_reserve(self):
        # 2026-12-22: C101/C102 moved to B.Cu beside the input ideal diode; the hold-up bank is on F.Cu.
        expected = {
            "C101": ("B.Cu", 101.2, 106.3), "C102": ("B.Cu", 101.2, 104.1),
            "U101": ("B.Cu", 100.5, 111.1), "U102": ("B.Cu", 106.6, 115.0), "R101": ("B.Cu", 106.5, 118.6),
        }
        for i, (x, y) in enumerate(((102.5, 103.5), (107.7, 103.5), (102.5, 106.9), (107.7, 106.9), (102.5, 110.3), (107.7, 110.3))):
            expected["C%d" % (103 + i)] = ("F.Cu", x, y)
        for ref, (layer, x, y) in expected.items():
            fp = [b for b in blocks(self.text, "footprint") if '"Reference" "%s"' % ref in b]
            self.assertEqual(len(fp), 1, ref)
            self.assertIn('(layer "%s")' % layer, fp[0].split("(property", 1)[0], ref)
            at = re.search(r"\n\t\t\(at (%s) (%s)(?: %s)?\)" % (NUM, NUM, NUM), fp[0])
            self.assertAlmostEqual(float(at.group(1)), x, places=3, msg=ref)
            self.assertAlmostEqual(float(at.group(2)), y, places=3, msg=ref)
            # nothing of the power path inside the arc reserve (x 75.56-87.56, y 101.5-103.0)
            self.assertFalse(75.56 <= x <= 87.56 and 101.5 <= y <= 103.0, ref)

    def test_rerouted_3v3_keeps_roughly_the_pro_length(self):
        new = [((98.064286, 109.164286), (92.4, 103.5)), ((92.4, 103.5), (84.2, 103.5)), ((84.2, 103.5), (83.0, 104.7))]
        present = {(a, b) for a, b, _w, net in self.segments if net == "SP2_3V3"}
        for seg in new:
            self.assertIn(seg, present)
        length = sum(math.dist(a, b) for a, b in new)
        pro_length = math.dist((98.064286, 109.164286), (91.4, 102.5)) + 6.2 + math.dist((85.2, 102.5), (83.1, 104.6))
        self.assertAlmostEqual(pro_length, 18.59, places=2)
        self.assertLess(abs(length - pro_length) / pro_length, 0.10)


if __name__ == "__main__":
    unittest.main()
