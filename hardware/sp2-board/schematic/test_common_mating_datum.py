"""Regression checks for the provisional common SP2 mating-datum study."""
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "study" / "common-mating-datum.json"
INTERFACE = HERE / "split-board-interface.json"


class CommonMatingDatumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(STUDY.read_text(encoding="utf-8"))
        cls.interface = json.loads(INTERFACE.read_text(encoding="utf-8"))

    def test_sources_are_pinned_and_stock_female_model_is_not_vendor_native(self):
        src = self.data["source_revisions"]
        self.assertEqual(src["pro_donor"]["commit"], "ea0657616986a5dfb90fe1a38fafc9c63941c21b")
        self.assertEqual(src["female_stock_step"]["commit"], "b8b3cfdfad88ba66f21002b3de51dc6f7d55ba5a")
        self.assertIn("not Samtec-native CAD", src["female_stock_step"]["description"])
        self.assertEqual(
            self.data["male_header"]["part_number"],
            "10129382-908002BLF",
        )
        self.assertEqual(
            self.data["female_socket"]["part_number"],
            "SSW-104-22-F-D-VS-K-TR",
        )

    def test_amphenol_post_tip_grid_is_a_2p54_mm_eight_position_matrix(self):
        grid = self.data["male_header"]["transformed_post_tip_grid"]
        self.assertEqual(grid["x_column_centres_board_mm"], [77.160286, 79.700286, 82.240286, 84.780286])
        self.assertEqual(grid["y_tip_plane_board_mm"], 103.81)
        self.assertEqual(grid["z_row_centres_board_mm"], [1.145, 3.685])
        self.assertEqual(len(grid["tip_centres_xyz_board_mm"]), 8)
        xs = sorted({p[0] for p in grid["tip_centres_xyz_board_mm"]})
        zs = sorted({p[2] for p in grid["tip_centres_xyz_board_mm"]})
        self.assertEqual(xs, [77.160286, 79.700286, 82.240286, 84.780286])
        self.assertEqual(zs, [1.145, 3.685])
        self.assertEqual(grid["grid_pitch_mm"], [2.54, 2.54])

    def test_female_aperture_grid_is_distinct_from_donor_solder_land_grid(self):
        female = self.data["female_socket"]
        aperture = female["mating_aperture_grid"]
        lands = female["donor_smt_land_grid"]
        self.assertEqual(aperture["pitch_mm"], [2.54, 2.54])
        self.assertEqual(lands["row_spacing_mm"], 5.04)
        self.assertEqual(lands["pad_size_mm"], [3, 1])
        self.assertEqual(len(aperture["centres_in_model_frame_mm"]), 8)
        self.assertEqual(
            [p["pin"] for p in aperture["centres_in_model_frame_mm"]],
            list(range(1, 9)),
        )
        self.assertEqual(
            aperture["centres_in_model_frame_mm"][0]["xyz"],
            [1.27, -3.81, 7.3],
        )

    def test_two_possible_male_pin_row_polarities_remain_explicit(self):
        male = self.data["male_header"]
        self.assertEqual(
            male["pin_number_to_z_row"],
            "UNRESOLVED_FROM_REVIEWED_STEP_TO_FOOTPRINT_CORRELATION",
        )
        candidates = {x["id"]: x for x in male["row_polarity_candidates"]}
        self.assertEqual(set(candidates), {"odd_pins_positive_z", "odd_pins_negative_z"})
        a = candidates["odd_pins_positive_z"]
        b = candidates["odd_pins_negative_z"]
        self.assertEqual(a["pins_1_3_5_7_z_mm"], 3.685)
        self.assertEqual(a["pins_2_4_6_8_z_mm"], 1.145)
        self.assertEqual(b["pins_1_3_5_7_z_mm"], 1.145)
        self.assertEqual(b["pins_2_4_6_8_z_mm"], 3.685)

    def test_model_height_difference_blocks_freezing_a_board_standoff(self):
        h = self.data["female_socket"]["housing_height_comparison"]
        self.assertEqual(h["generic_kicad_step_z_envelope_mm"], 7.3)
        self.assertEqual(h["samtec_series_print_figure_1_body_dimension_mm"], 8.51)
        self.assertEqual(h["delta_mm"], 1.21)
        self.assertIn("different datum endpoints", h["note"])

    def test_no_mainboard_footprint_or_final_placement_is_claimed(self):
        placement = self.data["mainboard_footprint_placement"]
        self.assertEqual(placement["status"], "NOT_ASSIGNED")
        self.assertFalse(placement["footprint_placed"])
        self.assertIsNone(placement["origin_mm"])
        self.assertIsNone(placement["rotation_deg"])
        self.assertEqual(
            self.interface["connector_reference_pair"]["mainboard_female"]["footprint_placed_on_mainboard_pcb"],
            False,
        )
        self.assertEqual(
            self.interface["common_mating_datum"]["status"],
            "PROVISIONAL_GRID_DERIVED_MAINBOARD_PLACEMENT_UNASSIGNED",
        )


if __name__ == "__main__":
    unittest.main()
