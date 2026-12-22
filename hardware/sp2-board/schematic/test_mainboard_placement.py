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

    def test_pad_nets_match_netlist_contract(self):
        nets = json.loads(NETS.read_text(encoding="utf-8"))
        placed = set().union(*(n for _l, _p, n in self.footprints.values()))
        self.assertEqual(set(nets) - placed, set())


    def test_project_carries_the_provisional_clearance(self):
        project = json.loads(BOARD.with_suffix(".kicad_pro").read_text(encoding="utf-8"))
        default = [c for c in project["net_settings"]["classes"] if c["name"] == "Default"][0]
        self.assertAlmostEqual(default["clearance"], 0.15, places=6)

if __name__ == "__main__":
    unittest.main()
