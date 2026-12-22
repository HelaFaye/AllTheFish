"""Regression checks for the preliminary mainboard placement study."""
import json
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD = HERE.parent / "AllTheFish_SP2_Mainboard.kicad_pcb"
SCHEMATIC = HERE / "AllTheFish_SP2.kicad_sch"
NETS = HERE / "nets.json"

PRO_OUTER_EDGE = {
    ((74.064286, 54.67), (95.564286, 54.67)),
    ((95.564286, 54.67), (102.1, 61.97)),
    ((102.1, 61.97), (102.1, 79.78)),
    ((102.1, 79.78), (110.564286, 79.78)),
    ((110.564286, 79.78), (110.564286, 101.0)),
    ((110.564286, 101.0), (74.064286, 101.0)),
    ((74.064286, 101.0), (74.064286, 54.67)),
}


def top_level_blocks(text, head):
    out = []
    for m in re.finditer(r"\n\t\(%s\s" % re.escape(head), text):
        start = i = m.start() + 2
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


class MainboardPlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = BOARD.read_text(encoding="utf-8")
        cls.footprints = {}
        for block in top_level_blocks(cls.text, "footprint"):
            lib = re.match(r'\(footprint "([^"]+)"', block).group(1)
            ref = re.search(r'\(property "Reference" "([^"]+)"', block).group(1)
            at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block)
            pos = (float(at.group(1)), float(at.group(2)), float(at.group(3) or 0))
            nets = set(re.findall(r'\(net (?:\d+ )?"([^"]+)"\)', block))
            cls.footprints[ref] = (lib, pos, nets)
        sch = SCHEMATIC.read_text(encoding="utf-8")
        cls.schematic = {}
        for m in re.finditer(r'\n  \(symbol \(lib_id "[^"]+"\)(.*?)\n  \)', sch, re.S):
            ref = re.search(r'\(property "Reference" "([^"]+)"', m.group(1))
            fp = re.search(r'\(property "Footprint" "([^"]*)"', m.group(1))
            if ref and not ref.group(1).startswith("#"):
                cls.schematic[ref.group(1)] = fp.group(1) if fp else ""

    def test_every_schematic_part_is_placed_with_its_footprint(self):
        self.assertEqual(set(self.footprints), set(self.schematic))
        for ref, (lib, _pos, _nets) in self.footprints.items():
            self.assertEqual(lib, self.schematic[ref], ref)

    def test_connector_and_microsd_follow_pro_outer_placements(self):
        self.assertEqual(self.footprints["J1"][1], (89.064, 65.0, 0.0))
        self.assertEqual(self.footprints["J2"][1], (106.55, 90.05, 90.0))

    def test_outline_is_the_pro_outer_board(self):
        segs = set()
        for block in top_level_blocks(self.text, "gr_line"):
            if '"Edge.Cuts"' in block:
                s = re.search(r"\(start ([-\d.]+) ([-\d.]+)\)", block)
                e = re.search(r"\(end ([-\d.]+) ([-\d.]+)\)", block)
                segs.add(((float(s.group(1)), float(s.group(2))), (float(e.group(1)), float(e.group(2)))))
        self.assertEqual(segs, PRO_OUTER_EDGE)

    def test_stackup_and_preliminary_label(self):
        self.assertIn('"In1.Cu"', self.text)
        self.assertIn('"In2.Cu"', self.text)
        self.assertRegex(self.text, r"\(general\s*\(thickness 2\)")
        self.assertIn("PRELIMINARY PLACEMENT STUDY - NOT FOR FABRICATION", self.text)
        self.assertNotRegex(self.text, r"\n\t\((segment|via|arc) ")
        self.assertIn('(4 "In1.Cu" power)', self.text)
        self.assertIn('(6 "In2.Cu" power)', self.text)

    def test_inner_planes_are_gnd_and_3v3(self):
        zones = {}
        for block in top_level_blocks(self.text, "zone"):
            name = re.search(r'\(name "([^"]+)"\)', block)
            if name and name.group(1).startswith("PLANE_"):
                zones[name.group(1)] = block
        self.assertEqual(set(zones), {"PLANE_GND", "PLANE_P3V3"})
        self.assertRegex(zones["PLANE_GND"], r'\(net_name "GND"\)')
        self.assertIn('(layer "In1.Cu")', zones["PLANE_GND"])
        self.assertRegex(zones["PLANE_P3V3"], r'\(net_name "\+3V3"\)')
        self.assertIn('(layer "In2.Cu")', zones["PLANE_P3V3"])
        for block in zones.values():
            self.assertIn("filled_polygon", block)

    def test_pad_nets_match_netlist_contract(self):
        nets = json.loads(NETS.read_text(encoding="utf-8"))
        placed = set().union(*(n for _l, _p, n in self.footprints.values()))
        self.assertEqual(set(nets) - placed, set())


    def test_project_carries_the_provisional_clearance(self):
        project = json.loads(BOARD.with_suffix(".kicad_pro").read_text(encoding="utf-8"))
        default = [c for c in project["net_settings"]["classes"] if c["name"] == "Default"][0]
        self.assertAlmostEqual(default["clearance"], 0.15, places=6)

    def test_antenna_sits_in_a_6p5_mm_no_ground_corner_with_feed_inward(self):
        zone = [b for b in top_level_blocks(self.text, "zone") if "ANTENNA_NO_GROUND_6P5MM" in b]
        self.assertEqual(len(zone), 1)
        z = zone[0]
        for rule in ("(vias not_allowed)", "(copperpour not_allowed)"):
            self.assertIn(rule, z)
        # The antenna feed must be able to cross into the corner.
        self.assertIn("(tracks allowed)", z)
        pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", z)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.assertAlmostEqual(max(xs) - min(xs), 6.5, places=6)
        self.assertAlmostEqual(max(ys) - min(ys), 6.5, places=6)
        self.assertAlmostEqual(min(xs), 74.064286, places=6)  # left board edge
        self.assertAlmostEqual(max(ys), 101.0, places=6)  # bottom board edge
        x, y, rot = self.footprints["AE1"][1]
        self.assertTrue(min(xs) < x < max(xs) and min(ys) < y < max(ys))
        # Johanson footprint pad 1 (feed) is at local x = -1.45; at 270 deg it points to -y.
        self.assertEqual(rot % 360, 270.0)
        rf_parts = ["C11", "L2", "C12", "C18", "L4", "D2"]
        for ref in rf_parts:
            self.assertLess(self.footprints[ref][1][1], min(ys), ref)

    def test_only_the_microsd_sits_under_the_pro_cover_envelope(self):
        # The SD2SP2 Pro 2.0 printed cover (SD2SP2 Cover.stl, 11.55 x 21.20 x 17.10 mm) sits on top
        # of the microSD slot and takes the clearance above it (owner, 2026-12-22). Registration
        # inferred: flush with the +x board edge and spanning the lower section (y 79.78-101.0).
        x0, y0, x1, y1 = 110.564286 - 11.552, 79.78, 110.564286, 101.0
        import math
        for block in top_level_blocks(self.text, "footprint"):
            ref = re.search(r'\(property "Reference" "([^"]+)"', block).group(1)
            if ref == "J2":
                continue
            at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block)
            fx, fy, rot = float(at.group(1)), float(at.group(2)), math.radians(float(at.group(3) or 0))
            for px, py in re.findall(r'\(pad "[^"]*" \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)', block):
                px, py = float(px), float(py)
                bx = fx + px * math.cos(rot) + py * math.sin(rot)
                by = fy - px * math.sin(rot) + py * math.cos(rot)
                self.assertFalse(x0 <= bx <= x1 and y0 <= by <= y1, msg=(ref, round(bx, 3), round(by, 3)))

    def test_parts_under_the_daughterboard_edge_sit_in_notches(self):
        # Derived in hardware/sp2-board/assembly/README.md: under the provisional mating transform the
        # daughterboard stands on mainboard x 85.45-86.65, y 58.09-94.59, its top edge (daughterboard
        # y 101.0) resting on the board, and daughterboard x maps to mainboard y = x - 15.9703.
        # A mainboard part may reach into the strip x 85.2-86.9, y 57.8-94.9 only inside a top-edge
        # notch whose depth covers the part's maximum height plus 0.2 mm.
        import math
        strip = (85.2, 57.8, 86.9, 94.9)
        clearance = 0.2
        # Assumed maximum heights (mm): KiCad 0201 model 0.30 mm + 10 %; J1 lands, copper + solder.
        max_height = {"C_0201_0603Metric": 0.33, "J1_LANDS": 0.10}
        dtext = (HERE.parent / "AllTheFish_SP2_Daughterboard.kicad_pcb").read_text(encoding="utf-8")
        notches = []
        for block in top_level_blocks(dtext, "gr_line"):
            if '"Edge.Cuts"' not in block:
                continue
            (sx, sy), (ex, ey) = [(float(x), float(y)) for x, y in re.findall(r"\((?:start|end) ([-\d.]+) ([-\d.]+)\)", block)]
            if abs(sy - ey) < 1e-9 and 101.0 + 1e-6 < sy < 103.0:
                lo, hi = sorted((sx, ex))
                notches.append((lo - 15.9703, hi - 15.9703, sy - 101.0))
        self.assertGreaterEqual(len(notches), 2, notches)
        zones = [b for b in top_level_blocks(self.text, "zone") if "DAUGHTERBOARD_EDGE_STRIP" in b]
        self.assertTrue(zones)
        for z in zones:
            self.assertIn("(footprints not_allowed)", z)
            self.assertIn("(pads not_allowed)", z)

        def to_board(fx, fy, rot, pts):
            return ([fx + px * math.cos(rot) + py * math.sin(rot) for px, py in pts],
                    [fy - px * math.sin(rot) + py * math.cos(rot) for px, py in pts])

        def in_strip(xs, ys):
            return min(xs) < strip[2] and max(xs) > strip[0] and min(ys) < strip[3] and max(ys) > strip[1]

        def check(ref, key, ys, xs):
            ok = [n for n in notches if n[0] <= min(ys) and max(ys) <= n[1]]
            self.assertTrue(ok, msg=(ref, "in strip outside any notch", round(min(ys), 2), round(max(ys), 2)))
            self.assertIn(key, max_height, ref)
            self.assertGreaterEqual(ok[0][2] + 1e-9, max_height[key] + clearance, (ref, ok[0]))

        under = []
        for block in top_level_blocks(self.text, "footprint"):
            ref = re.search(r'\(property "Reference" "([^"]+)"', block).group(1)
            lib = re.match(r'\(footprint "([^"]+)"', block).group(1).split(":")[-1]
            at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block)
            fx, fy, rot = float(at.group(1)), float(at.group(2)), math.radians(float(at.group(3) or 0))
            if ref == "J1":
                # The socket body stands beside the daughterboard; only its lands lie under the edge.
                for px, py, w, h in re.findall(r'\(pad "[^"]*" smd \w+\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s*\(size ([-\d.]+) ([-\d.]+)\)', block):
                    px, py, w, h = map(float, (px, py, w, h))
                    xs, ys = to_board(fx, fy, rot, [(px - w / 2, py - h / 2), (px + w / 2, py + h / 2)])
                    if in_strip(xs, ys):
                        check(ref, "J1_LANDS", ys, xs)
                        under.append(ref)
                continue
            pts = []
            for shape in re.findall(r"\(fp_(?:line|rect|poly|circle)\s(.*?)\(layer \"F\.CrtYd\"\)", block, re.S):
                pts += [(float(a), float(b)) for a, b in re.findall(r"\((?:start|end|xy|center) ([-\d.]+) ([-\d.]+)\)", shape)]
            self.assertTrue(pts, ref)
            xs, ys = to_board(fx, fy, rot, pts)
            if in_strip(xs, ys):
                check(ref, lib, ys, xs)
                under.append(ref)
        self.assertEqual(sorted(set(under)), ["C13", "J1"])

if __name__ == "__main__":
    unittest.main()
