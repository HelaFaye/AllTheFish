#!/usr/bin/env python3
"""Regression checks for the Amphenol J2 STEP model and KiCad alignment."""

import json
import re
import unittest
from pathlib import Path

BOARD_DIR = Path(__file__).resolve().parents[1]
STEP_PATH = BOARD_DIR / "AllTheFish_SP2.3dshapes" / "s10129382-X08002XLF.stp"
FOOTPRINT_PATH = BOARD_DIR / "AllTheFish_SP2.pretty" / "Amphenol_EconoStik_10129382_908002BLF.kicad_mod"
BOARD_PATH = BOARD_DIR / "AllTheFish_SP2_Daughterboard.kicad_pcb"
PROJECT_PATH = BOARD_DIR / "AllTheFish_SP2_Daughterboard.kicad_pro"
MODEL_BLOCK = r'''  (model "${KIPRJMOD}/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp"
    (offset (xyz 6.4 -8.89 2.415))
    (scale (xyz 1 1 1))
    (rotate (xyz 0 0 180))
  )'''

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
POINT_RE = re.compile(
    r"CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*\(\s*(" + NUMBER
    + r")\s*,\s*(" + NUMBER + r")\s*,\s*(" + NUMBER + r")\s*\)\s*\)"
)
PAD_RE = re.compile(
    r'\(pad "(\d+)" [^\n]*\n\s*\(at\s+(' + NUMBER + r")\s+(" + NUMBER + r")"
)


def model_transform(block):
    """Return (path, offset, scale, rotate) from a KiCad model block in any layout."""
    m = re.search(r'\(model "([^"]+)"', block)
    vals = {}
    for key in ("offset", "scale", "rotate"):
        found = re.search(r"\(" + key + r"\s*\(xyz\s+(" + NUMBER + r")\s+(" + NUMBER + r")\s+(" + NUMBER + r")\s*\)", block)
        vals[key] = tuple(float(v) for v in found.groups()) if found else None
    return (m.group(1) if m else None, vals["offset"], vals["scale"], vals["rotate"])


EXPECTED_MODEL = ("${KIPRJMOD}/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp",
                  (6.4, -8.89, 2.415), (1.0, 1.0, 1.0), (0.0, 0.0, 180.0))


def rounded(value):
    return round(float(value), 3)


def extract_balanced_block(source, start):
    """Extract one balanced KiCad S-expression, ignoring quoted parentheses."""
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(source)):
        char = source[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise AssertionError("Unbalanced KiCad S-expression")


class AmphenolJ2StepModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.step = STEP_PATH.read_text(encoding="utf-8")
        cls.footprint = FOOTPRINT_PATH.read_text(encoding="utf-8")
        cls.board = BOARD_PATH.read_text(encoding="utf-8")
        cls.footprint_block = extract_balanced_block(
            cls.footprint,
            cls.footprint.index('(footprint "Amphenol_EconoStik_10129382_908002BLF"'),
        )
        cls.j2_block = extract_balanced_block(
            cls.board,
            cls.board.index('(footprint "AllTheFish_SP2:Amphenol_EconoStik_10129382_908002BLF"'),
        )

    def test_step_is_iso_10303_text_and_uses_millimetres(self):
        self.assertTrue(self.step.startswith("ISO-10303-21;"))
        self.assertTrue(self.step.rstrip().endswith("END-ISO-10303-21;"))
        self.assertIn("FILE_NAME('MSBR-1'", self.step)
        self.assertIn("('FCI')", self.step)
        self.assertIn("SI_UNIT(.MILLI.,.METRE.)", self.step)

    def test_step_contains_the_eight_terminal_end_centres(self):
        points = {tuple(rounded(v) for v in row) for row in POINT_RE.findall(self.step)}
        expected = {
            (x, y, -4.705)
            for x in (3.86, 6.4)
            for y in (-1.27, -3.81, -6.35, -8.89)
        }
        self.assertTrue(expected.issubset(points))

    def test_transform_maps_all_step_tail_centres_to_the_2x4_pad_grid(self):
        # Apply native-model Z=180, model offset, and the parent J2 footprint's
        # 90-degree board rotation. Comparing only the model-local frame to the
        # pad-local frame omits this parent rotation and hides an origin error.
        tips = {
            (rounded(x), rounded(y))
            for x, y, z in POINT_RE.findall(self.step)
            if abs(float(z) + 4.705) < 1e-5
            and min(abs(float(x) - v) for v in (3.86, 6.4)) < 1e-5
            and min(abs(float(y) - v) for v in (-1.27, -3.81, -6.35, -8.89)) < 1e-5
        }
        self.assertEqual(len(tips), 8)

        anchor_line = next(
            line.strip() for line in self.j2_block.splitlines()
            if line.strip().startswith("(at ")
        )
        anchor_parts = anchor_line.strip("()").split()
        self.assertEqual(anchor_parts[3], "90")
        board_x, board_y = float(anchor_parts[1]), float(anchor_parts[2])

        offset_x, offset_y, _offset_z = model_transform(self.j2_block)[1]
        self.assertEqual((offset_x, offset_y), (6.4, -8.89))

        # KiCad STEP frame: X=board_x-offset_y+native_y;
        # STEP Y is the negative of board Y: -board_y+offset_x-native_x.
        transformed = {
            (round(board_x - offset_y + native_y, 3),
             round(-board_y + offset_x - native_x, 3))
            for native_x, native_y in tips
        }
        pads_local = {
            (round(float(match[1]), 3), round(float(match[2]), 3))
            for match in PAD_RE.findall(self.footprint_block)
        }
        self.assertEqual(len(pads_local), 8)
        # Parent footprint +90 maps local pad (x,y) to board (X0+y,Y0-x).
        pads_step = {
            (round(board_x + local_y, 3), round(-board_y + local_x, 3))
            for local_x, local_y in pads_local
        }
        self.assertEqual(transformed, pads_step)


    def test_library_and_embedded_j2_use_identical_model_transform(self):
        # The library file keeps KiCad 7 one-line layout; the board is saved by KiCad 9,
        # which writes each value on its own line. Compare the parsed transform.
        self.assertIn(MODEL_BLOCK, self.footprint_block)
        self.assertEqual(model_transform(self.footprint_block), EXPECTED_MODEL)
        self.assertEqual(model_transform(self.j2_block), EXPECTED_MODEL)
        self.assertIn("(at 77.160286 116.25 90)", self.j2_block)

    def test_step_file_is_in_the_companion_3dshapes_directory(self):
        self.assertTrue(STEP_PATH.is_file())
        self.assertFalse((BOARD_DIR / "s10129382-X08002XLF.stp").exists())

    def test_project_file_anchors_kiprjmod_to_the_board_directory(self):
        project = json.loads(PROJECT_PATH.read_text(encoding="utf-8"))
        self.assertEqual(
            project["meta"]["filename"],
            "AllTheFish_SP2_Daughterboard.kicad_pro",
        )
        self.assertEqual(project["meta"]["version"], 3)


if __name__ == "__main__":
    unittest.main()
