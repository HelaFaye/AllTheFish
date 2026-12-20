"""Regression tests for the source-derived passive daughterboard reference study."""
import json
import math
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "study" / "daughterboard-reference-layout.json"
BOARD = HERE.parent / "AllTheFish_SP2_Daughterboard.kicad_pcb"


class DaughterboardReferenceLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(STUDY.read_text(encoding="utf-8"))
        cls.geometry = cls.data["shared_reference_geometry"]

    def test_reference_is_pinned_and_not_a_v13_qualification(self):
        self.assertEqual(
            self.data["source"]["commit"],
            "ea0657616986a5dfb90fe1a38fafc9c63941c21b",
        )
        self.assertIn("not a V1.3 qualification", self.data["status"])
        self.assertTrue(
            any("commercial SD2SP TF V1.3" in item for item in self.data["limits"])
        )

    def test_owner_approved_pro_working_stackup_is_encoded(self):
        working = self.data["working_assumptions"]
        self.assertEqual(working["inner_board_thickness_mm"], 1.2)
        self.assertEqual(working["outer_horizontal_board_thickness_mm"], 2.0)
        self.assertEqual(working["inner_board_finish"], "ENIG minimum")
        self.assertIn("1.6 mm", working["source_conflict"])

    def test_two_footprint_passive_insert_geometry_is_recorded(self):
        self.assertEqual(self.geometry["footprint_count"], 2)
        self.assertEqual(len(self.geometry["footprints"]), 2)
        self.assertEqual(
            self.geometry["outline_bbox_mm"]["width"], 36.5
        )
        self.assertEqual(
            self.geometry["outline_bbox_mm"]["height"], 19.0
        )
        self.assertEqual(self.geometry["routing"]["copper_segments"], 40)
        self.assertEqual(self.geometry["routing"]["ground_stitch_vias"], 19)
        self.assertEqual(self.geometry["routing"]["signal_vias"], 0)

    def test_relative_footprint_transform_is_source_backed_and_provisional(self):
        relative = self.geometry['relative_placement']
        self.assertEqual(relative['edge_finger_origin_mm'], [98.064286, 115.9])
        self.assertEqual(relative['header_origin_mm'], [77.160286, 116.25])
        self.assertEqual(relative['header_origin_relative_to_edge_finger_origin_mm'], [-20.904, 0.35])
        self.assertAlmostEqual(relative['origin_to_origin_distance_mm'], 20.90693, places=5)
        self.assertIn('not a physical clearance', relative['note'])
    def test_pro_outer_j2_female_connector_source_and_land_semantics(self):
        pair = json.loads(
            (HERE / "split-board-interface.json").read_text(encoding="utf-8")
        )["connector_reference_pair"]
        female = pair["mainboard_female"]
        source = female["footprint_source"]
        outer = pair["pro_2_0_outer_j2_embedded_footprint"]

        self.assertEqual(female["part_number"], "SSW-104-22-F-D-VS-K-TR")
        self.assertEqual(female["distributor_part_number"], "C5160819")
        self.assertTrue(female["part_selected_from_pro_bom"])
        self.assertTrue(female["footprint_assigned_to_schematic"])
        self.assertFalse(female["footprint_placed_on_mainboard_pcb"])
        self.assertEqual(
            female["footprint_id"],
            "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD",
        )
        self.assertEqual(
            source["board_path"],
            "SD2SP2-Pro 2.0/Kicad/Outer/Gamecube_SD2SP2PRO.kicad_pcb",
        )
        self.assertEqual(source["bom_path"], "README.md")
        self.assertEqual(source["bom_designator"], "J2")
        self.assertEqual(source["board_placement_mm"], [89.064, 65])
        self.assertEqual(source["board_placement_rotation_deg"], 0)
        self.assertEqual(source["pad_size_mm"], [3, 1])
        self.assertEqual(source["pad_pitch_along_row_mm"], 2.54)
        self.assertEqual(source["solder_land_row_spacing_mm"], 5.04)
        self.assertEqual(source["samtec_recommended_land_pattern"]["pad_row_spacing_center_to_center_mm"], 6.10)
        self.assertEqual(source["samtec_recommended_land_pattern"]["pad_size_mm"], [2.54, 1.27])
        self.assertEqual(source["land_pattern_comparison"]["row_spacing_delta_mm"], -1.06)
        self.assertEqual(source["land_pattern_comparison"]["disposition"], "KNOWN_MANUFACTURER_LAND_PATTERN_MISMATCH")
        self.assertEqual(source["mating_aperture_grid_pitch_mm"], [2.54, 2.54])
        self.assertIn("not the female socket", source["pad_row_spacing_semantics"])
        self.assertIn("not exact Samtec vendor geometry", female["native_3d_model"]["source_status"])
        self.assertEqual(source["model_path"], outer["model_path"])
        self.assertEqual(outer["part_number"], female["part_number"])
        self.assertEqual(outer["pad_centres"], source["pad_centres"])
        self.assertEqual(len(source["pad_centres"]), 8)

    def test_pro_2_0_outer_j2_reference_preserves_donor_footprint_and_separate_datums(self):
        female = self.data["pro_2_0_outer_connector_reference"]
        self.assertEqual(female["reference"], "J2")
        self.assertEqual(female["part_number"], "SSW-104-22-F-D-VS-K-TR")
        self.assertEqual(female["distributor_part_number"], "LCSC C5160819")
        self.assertEqual(
            female["board_path"],
            "SD2SP2-Pro 2.0/Kicad/Outer/Gamecube_SD2SP2PRO.kicad_pcb",
        )
        self.assertEqual(female["board_origin_mm"], [89.064, 65])
        self.assertEqual(female["board_rotation_deg"], 0)
        self.assertEqual(
            female["footprint_id"],
            "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD",
        )
        self.assertEqual(female["mating_grid"]["pitch_mm"], [2.54, 2.54])
        lands = female["embedded_smt_solder_lands"]
        self.assertEqual(lands["pad_size_mm"], [3, 1])
        self.assertEqual(lands["pad_pitch_along_row_mm"], 2.54)
        self.assertEqual(lands["row_spacing_mm"], 5.04)
        self.assertEqual(female["samtec_recommended_land_pattern"]["pad_row_spacing_center_to_center_mm"], 6.10)
        self.assertEqual(female["samtec_recommended_land_pattern"]["pad_size_mm"], [2.54, 1.27])
        self.assertEqual(female["land_pattern_comparison"]["row_spacing_delta_mm"], -1.06)
        self.assertIn("not the female socket", lands["row_spacing_semantics"])
        self.assertEqual(len(lands["pad_centres"]), 8)
        self.assertEqual(female["drawing_reference"]["polarization_location"], "Sheet 3, Figure 3")
        self.assertEqual(female["drawing_reference"]["locking_lead_option"], "Sheet 2, Figure 4")
        self.assertIn("Generic KiCad VRML", female["model_status"])
        self.assertTrue(any("known samtec ssw-dvs copper mismatch" in item.lower() for item in self.data["limits"]))

    def test_all_eight_contact_paths_are_same_numbered(self):
        paths = self.geometry["pin_paths"]
        self.assertEqual(len(paths), 8)
        for index, path in enumerate(paths, start=1):
            with self.subTest(contact=index):
                self.assertEqual(path["contact"], index)
                self.assertEqual(path["header_pin"], index)

    def test_contact_2_and_contact_8_remain_distinct_on_insert_board(self):
        paths = {item["contact"]: item for item in self.geometry["pin_paths"]}
        self.assertEqual(paths[2]["public_net"], "/GND")
        self.assertEqual(paths[8]["public_net"], "Net-(J1-Pad8)")
        self.assertEqual(paths[2]["daughterboard_local_net"], "SP2_GND_CONTACT_2")
        self.assertEqual(paths[8]["daughterboard_local_net"], "SP2_GND_CONTACT_8")
        self.assertNotEqual(
            paths[2]["daughterboard_local_net"],
            paths[8]["daughterboard_local_net"],
        )
        self.assertEqual(paths[2]["mainboard_net"], "GND")
        self.assertEqual(paths[8]["mainboard_net"], "GND")

    def test_stackup_and_face_assignment_conflicts_are_explicit(self):
        self.assertEqual(self.geometry["board_thickness_metadata_mm"], 1.6)
        self.assertEqual(
            self.geometry["readme_recommended_inner_board_thickness_mm"], 1.2
        )
        self.assertEqual(
            self.geometry["footprints"][0]["odd_contact_layer"], "B.Cu"
        )
        self.assertEqual(
            self.geometry["footprints"][0]["even_contact_layer"], "F.Cu"
        )
        self.assertEqual(
            self.data["variants"]["first_generation"]["edge_cuts_primitive_count"], 30
        )
        self.assertEqual(
            self.data["variants"]["pro_2"]["edge_cuts_primitive_count"], 38
        )


    def test_preliminary_daughterboard_pcb_uses_donor_header_and_preserves_net_contract(self):
        board = BOARD.read_text(encoding="utf-8")
        self.assertIn('(thickness 1.2)', board)
        self.assertIn('(copper_finish "ENIG")', board)
        self.assertIn("PRELIMINARY - NOT FOR FABRICATION", board)
        self.assertIn("Copyright (c) 2019 citrus300psi", board)
        self.assertEqual(board.count("(segment"), 40)
        self.assertEqual(len(re.findall(r'\(via\s+\(at ', board)), 19)
        hs = board.index('(footprint "AllTheFish_SP2:Amphenol_EconoStik_10129382_908002BLF"')
        es = board.index('(footprint "AllTheFish_SP2:SP2_EdgeFinger_Pro2"')
        header, edge = board[hs:es], board[es:board.index('(gr_arc', es)]
        self.assertIn('(property "Reference" "J2"', header)
        self.assertIn('(property "Value" "Amphenol EconoStik 10129382-908002BLF"', header)
        self.assertEqual(header.count("(drill 1.02)"), 8)
        self.assertIn('(property "Reference" "J1"', edge)
        self.assertIn('(net 8 "SP2_GND_CONTACT_2")', edge)
        self.assertIn('(net 7 "SP2_GND_CONTACT_8")', edge)
        self.assertNotIn('Net-(J1-Pad', board)
        self.assertNotIn('KICAD6_3DMODEL_DIR', board)

        def pad_net_map(footprint_block):
            pairs = re.findall(
                r'\(pad "([1-8])"[\s\S]*?\(net \d+ "([^"]+)"\)',
                footprint_block,
            )
            return {int(pin): net for pin, net in pairs}

        self.assertEqual(pad_net_map(edge), pad_net_map(header))


    def test_contact_2_ground_pad_uses_rotated_two_spoke_thermal_relief(self):
        library = (HERE.parent / "AllTheFish_SP2.pretty" /
                   "Amphenol_EconoStik_10129382_908002BLF.kicad_mod").read_text(
                       encoding="utf-8"
                   )
        embedded = BOARD.read_text(encoding="utf-8")

        def pad_block(source, number, next_number):
            start = source.index(f'(pad "{number}"')
            end = source.index(f'(pad "{next_number}"', start)
            return source[start:end]

        # A 45-degree pad-local rotation places the four candidate spokes between
        # the adjacent connector pin axes. KiCad's exact-head DRC must confirm that
        # at least two of those spokes actually clear the neighboring copper.
        for source in (library, embedded):
            with self.subTest(source="project" if source is library else "embedded"):
                pad2 = pad_block(source, 2, 3)
                self.assertIn('(size 1.7 1.7)', pad2)
                self.assertIn('(drill 1.02)', pad2)
                self.assertIn('(thermal_bridge_angle 22.5)', pad2)

        self.assertIn('(net 8 "SP2_GND_CONTACT_2")', pad_block(embedded, 2, 3))
        self.assertRegex(embedded, r'\(pad "8"[\s\S]*?\(net 7 "SP2_GND_CONTACT_8"\)')

    def test_j2_mating_datum_matches_embedded_header_placement(self):
        contract = json.loads(
            (HERE / "split-board-interface.json").read_text(encoding="utf-8")
        )
        datum = contract["daughterboard_mating_datum"]
        board = BOARD.read_text(encoding="utf-8")
        start = board.index(
            '(footprint "AllTheFish_SP2:Amphenol_EconoStik_10129382_908002BLF"'
        )
        end = board.index('\n\t(footprint ', start + 1)
        j2 = board[start:end]
        origin = re.search(r'\(at ([\d.]+) ([\d.]+) ([\d.]+)\)', j2)
        self.assertIsNotNone(origin)
        ox, oy, rotation = map(float, origin.groups())
        self.assertEqual(rotation, 90.0)
        pads = re.findall(
            r'\(pad "([1-8])" [^\n]*\n\s*\(at ([\d.]+) ([\d.]+) ([\d.]+)\)',
            j2,
        )
        self.assertEqual(len(pads), 8)
        recorded = {item["pin"]: item for item in datum["pin_centres"]}
        self.assertEqual(set(recorded), set(range(1, 9)))
        for pin_text, lx_text, ly_text, _pad_rotation in pads:
            pin = int(pin_text)
            lx, ly = float(lx_text), float(ly_text)
            angle = math.radians(rotation)
            # KiCad PCB Y increases downward; for this +90-degree placement:
            gx = ox + lx * math.cos(angle) + ly * math.sin(angle)
            gy = oy - lx * math.sin(angle) + ly * math.cos(angle)
            expected = recorded[pin]["board_xy_mm"]
            self.assertAlmostEqual(gx, expected[0], places=5)
            self.assertAlmostEqual(gy, expected[1], places=5)
            match = re.search(
                rf'\(pad "{pin}"[\s\S]*?\(net \d+ "([^"]+)"\)', j2
            )
            self.assertIsNotNone(match)
            self.assertEqual(recorded[pin]["net"], match.group(1))
        self.assertEqual(datum["header_pad_matrix"]["pitch_between_columns_mm"], 2.54)
        self.assertEqual(datum["header_pad_matrix"]["pitch_between_rows_mm"], 2.54)

if __name__ == "__main__":
    unittest.main()
