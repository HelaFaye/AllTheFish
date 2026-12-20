"""Regression tests for the source-derived passive daughterboard reference study."""
import json
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "study" / "daughterboard-reference-layout.json"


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


if __name__ == "__main__":
    unittest.main()
