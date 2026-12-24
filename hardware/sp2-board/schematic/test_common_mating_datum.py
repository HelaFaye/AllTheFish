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

    def test_samtec_manufacturer_numbering_and_optional_polarization_are_scoped(self):
        female = self.data["female_socket"]
        numbering = female["manufacturer_numbering"]
        self.assertEqual(numbering["source"], "Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view)")
        self.assertEqual(numbering["pin_1_location"], "Lower row, rightmost contact column")
        self.assertEqual(numbering["pin_2_location"], "Upper row, rightmost contact column")
        self.assertEqual(numbering["selected_mpn_options"]["K"], "Kapton pad option (series print sheet 3 Figure 6); not a mechanical key")
        self.assertFalse(numbering["optional_polarization_position"]["present_in_selected_mpn"])
        self.assertEqual(numbering["optional_polarization_position"]["code"], "XX")
        self.assertEqual(numbering["model_to_drawing_orientation"], "NOT_ESTABLISHED_FOR_GENERIC_KICAD_STEP")
        self.assertEqual(numbering["mating_pin_correspondence"], "NOT_CONFIRMED_WITH_AMPHENOL_UNSHROUDED_POSTS")

    def test_amphenol_pin_retention_is_not_mating_pair_retention(self):
        male = self.data["male_header"]
        retention = male["retention"]
        self.assertEqual(retention["connector_product_page_feature"], "NO")
        pin_retention = retention["pin_to_housing_retention_before_reflow"]
        self.assertEqual(pin_retention["minimum_lbf"], 2.0)
        self.assertEqual(pin_retention["minimum_kg"], 0.9)
        self.assertEqual(pin_retention["direction"], "Either direction")
        self.assertEqual(pin_retention["assembly_state"], "Before reflow")
        self.assertEqual(pin_retention["source"], "Amphenol 10129382 Rev E, sheet 2, note 5")
        self.assertEqual(
            retention["mating_pair_withdrawal_force"],
            "NOT_PUBLISHED_IN_REVIEWED_SOURCES",
        )
        self.assertEqual(
            retention["board_level_retention_rating"],
            "NOT_PUBLISHED_IN_REVIEWED_SOURCES",
        )
        self.assertIn("not a mating-pair withdrawal force", retention["critical_distinction"])

    def test_samtec_contact_pushout_is_not_mating_pair_retention(self):
        retention = self.data["female_socket"]["retention"]
        contact = retention["contact_pushout"]
        self.assertEqual(contact["minimum_lbf"], 1.5)
        self.assertEqual(contact["source"], "Samtec SSW series print, sheet 1, note 10")
        self.assertEqual(contact["published_text"], "Minimum contact pushout force: 1.5 lbs.")
        self.assertEqual(contact["direction"], "NOT_SPECIFIED_IN_REVIEWED_DRAWING")
        self.assertEqual(contact["test_condition"], "NOT_SPECIFIED_IN_REVIEWED_DRAWING")
        self.assertEqual(
            retention["mating_pair_withdrawal_force"],
            "NOT_PUBLISHED_IN_REVIEWED_SOURCES",
        )
        self.assertEqual(
            retention["board_level_retention_rating"],
            "NOT_PUBLISHED_IN_REVIEWED_SOURCES",
        )
        self.assertIn("not a mating-pair withdrawal-force rating", retention["critical_distinction"])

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

    def test_corrected_amphenol_offset_and_registration_scope_are_current(self):
        male = self.data["male_header"]
        self.assertEqual(male["model_transform"]["offset_xyz_mm"], [6.4, -8.89, 2.415])
        registration = male["board_export_registration"]
        self.assertEqual(registration["registered_points"], 8)
        self.assertEqual(registration["expected_points"], 8)
        self.assertEqual(registration["maximum_xy_residual_mm"], 0.0)
        self.assertEqual(registration["tolerance_mm"], 0.02)
        self.assertEqual(
            registration["pin_indexed_tail_to_pad_mapping"],
            "NOT_ESTABLISHED_BY_THIS_GRID_CHECK",
        )
        self.assertEqual(
            male["pin_number_to_z_row"],
            "STEP_GEOMETRY_CANDIDATE_NOT_PIN_INDEXED_OR_PHYSICALLY_CONFIRMED",
        )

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

    def test_amphenol_step_tail_profiles_derive_odd_even_post_rows(self):
        male = self.data["male_header"]
        self.assertEqual(
            male["pin_number_to_z_row"],
            "STEP_GEOMETRY_CANDIDATE_NOT_PIN_INDEXED_OR_PHYSICALLY_CONFIRMED",
        )
        mapping = male["step_tail_to_mating_post_row_map"]
        self.assertEqual([x["pin"] for x in mapping], list(range(1, 9)))
        for row in mapping:
            self.assertEqual(row["tail_centre_model_mm"][1], row["mating_post_tip_centre_model_mm"][1])
            self.assertEqual(row["mating_post_tip_centre_model_mm"][0], -6.04)
            expected_z = 1.27 if row["pin"] % 2 else -1.27
            self.assertEqual(row["mating_post_tip_centre_model_mm"][2], expected_z)
            expected_board_z = 3.685 if row["pin"] % 2 else 1.145
            self.assertEqual(row["board_z_row_mm"], expected_board_z)
        self.assertEqual(male["row_polarity_candidates"][0]["id"], "odd_pins_positive_z")
        self.assertIn("must be checked against the physical mounted header", male["row_mapping_basis"].lower())

    def test_candidate_female_transform_aligns_grid_but_is_not_a_pcb_placement(self):
        candidate = self.data["provisional_mainboard_footprint_transform"]
        self.assertEqual(candidate["status"], "PROVISIONAL_GRID_AND_MATING_LENGTH_ALIGNMENT_ONLY")
        self.assertEqual(candidate["candidate_origin_common_frame_mm"], [80.970286, 102.35, 2.415])
        self.assertEqual(candidate["candidate_rotation_deg"], 90)
        self.assertAlmostEqual(
            candidate["aperture_plane_common_y_mm"] - candidate["male_post_tip_plane_common_y_mm"],
            5.84,
            places=6,
        )
        self.assertIn("not fit- or fabrication-qualified", candidate["not_a_placement"])

    def test_candidate_female_aperture_grid_overlay_is_unordered_only(self):
        candidate = self.data["provisional_common_mating_datum"]
        female = self.data["female_socket"]["mating_aperture_grid"]
        male = self.data["male_header"]["transformed_post_tip_grid"]
        overlay = candidate["aperture_grid_overlay_check"]

        origin = candidate["candidate_socket_model_origin_board_xyz_mm"]
        aperture_xz = {
            (round(origin[0] + aperture["xyz"][1], 6),
             round(origin[2] + aperture["xyz"][0], 6))
            for aperture in female["centres_in_model_frame_mm"]
        }
        male_xz = {
            (round(point[0], 6), round(point[2], 6))
            for point in male["tip_centres_xyz_board_mm"]
        }
        self.assertEqual(len(aperture_xz), 8)
        self.assertEqual(len(male_xz), 8)
        self.assertEqual(aperture_xz, male_xz)
        self.assertEqual(overlay["status"], "UNORDERED_GRID_COINCIDENCE_ONLY")
        self.assertEqual(overlay["maximum_xz_grid_residual_mm"], 0.0)
        self.assertEqual(overlay["pin_index_mapping"], "NOT_ESTABLISHED")
        self.assertEqual(overlay["physical_row_polarity"], "NOT_CONFIRMED")
        self.assertAlmostEqual(
            overlay["female_aperture_plane_common_y_mm"] -
            overlay["male_post_tip_plane_common_y_mm"],
            overlay["axial_separation_mm"],
            places=6,
        )
        self.assertEqual(overlay["axial_separation_mm"], 5.84)

    def test_model_height_difference_blocks_freezing_a_board_standoff(self):
        h = self.data["female_socket"]["body_envelope_reference_comparison"]
        self.assertEqual(h["generic_kicad_step_z_envelope_mm"], 7.3)
        self.assertEqual(h["samtec_series_print_figure_1_reference_dimension_mm"], 8.51)
        self.assertEqual(h["numeric_difference_mm"], 1.21)
        self.assertEqual(h["samtec_dimension_location"], "VERTICAL_SIDE_PROFILE_REFERENCE_DIMENSION_ON_SHEET_1_FIGURE_1")
        self.assertEqual(h["datum_endpoint_mapping"], "NOT_RECONCILED_TO_GENERIC_KICAD_STEP_Z_ENVELOPE")
        self.assertEqual(h["comparison_status"], "NOT_VALIDATED_AS_EQUIVALENT_DIMENSION")
        self.assertIn("not a qualified housing-height error", h["note"])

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
            "PROVISIONAL_GRID_AND_MATING_LENGTH_ALIGNMENT_ONLY_MAINBOARD_PCB_UNPLACED",
        )


    def test_pro_2_0_board_local_connector_rotations_are_the_default(self):
        defaults = self.data["pro_2_0_board_local_footprint_orientation_defaults"]
        self.assertEqual(
            defaults["source_commit"],
            "ea0657616986a5dfb90fe1a38fafc9c63941c21b",
        )
        female = defaults["mainboard_female"]
        self.assertEqual(female["designator"], "J2")
        self.assertEqual(female["origin_board_local_mm"], [89.064, 65.0])
        self.assertEqual(female["rotation_board_local_deg"], 0)
        self.assertEqual(
            female["footprint_id"],
            "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD",
        )
        self.assertTrue(female["use_as_allthefish_default"])

        male = defaults["daughterboard_male"]
        self.assertEqual(male["designator"], "J1")
        self.assertEqual(male["origin_board_local_mm"], [77.160286, 116.25])
        self.assertEqual(male["rotation_board_local_deg"], 90)
        self.assertEqual(male["allthefish_rotation_board_local_deg"], 90)
        self.assertEqual(self.data["male_header"]["footprint_rotation_deg"], 90)

        placement = self.data["mainboard_footprint_placement"]
        self.assertEqual(placement["pro_donor_default_rotation_deg"], 0)
        self.assertFalse(placement["footprint_placed"])
        self.assertIsNone(placement["rotation_deg"])
        self.assertEqual(
            self.data["provisional_mainboard_footprint_transform"]["candidate_rotation_deg"],
            90,
        )
        self.assertIn("different", defaults["coordinate_frame_warning"].lower())
        self.assertIn("does not resolve", defaults["qualification_boundary"].lower())


    def test_pro_2_0_nets_imply_same_number_mating(self):
        intent = self.data["pro_2_0_pin_indexed_mating_intent"]
        self.assertEqual(intent["source_commit"], "ea0657616986a5dfb90fe1a38fafc9c63941c21b")
        self.assertEqual(intent["status"], "SOURCE_DESIGN_INTENT")
        self.assertIn("not a physical measurement", intent["scope"])

        # Function class carried by each SP2 contact; INT is a no-connect on the Pro outer board.
        contact_class = {1: "supply", 2: "gnd", 3: "int_or_nc", 4: "clk", 5: "do", 6: "di", 7: "cs", 8: "gnd"}
        outer_class = {"/+3.3": "supply", "GND": "gnd", "/CLK": "clk", "/DO": "do", "/DI": "di", "/CS": "cs"}
        female = {}
        for pad in intent["outer_female_J2_pads"]:
            net = pad["net"]
            female[pad["pad"]] = "int_or_nc" if net.startswith("unconnected-") else outer_class[net]
        self.assertEqual(sorted(female), list(range(1, 9)))

        # Inner J1 pad N shares a net only with SP2 edge-finger pad N.
        for pad in intent["inner_male_J1_pads"]:
            self.assertEqual(pad["also_connects_to"], f"P1 SerialPort pad {pad['pad']}")

        # Odd pins share one row on both connectors; pin N sits at column (N - 1) // 2.
        def cell(n):
            return (n - 1) % 2, (n - 1) // 2

        def pin(r, c):
            return 2 * c + r + 1

        consistent = []
        for row_flip in (False, True):
            for col_flip in (False, True):
                mapping = {}
                for n in range(1, 9):
                    r, c = cell(n)
                    mapping[n] = pin(1 - r if row_flip else r, 3 - c if col_flip else c)
                if all(contact_class[m] == female[f] for m, f in mapping.items()):
                    consistent.append(mapping)
        self.assertEqual(consistent, [{n: n for n in range(1, 9)}])
        self.assertEqual(intent["derived_mapping"], "male_pin_N_mates_female_pin_N")

        # Female odd row is the +x column of the Pro outer footprint.
        odd_x = {p["footprint_local_mm"][0] for p in intent["outer_female_J2_pads"] if p["pad"] % 2}
        self.assertEqual(odd_x, {2.52})

        # AllTheFish keeps the same pin-number contract on both boards.
        for entry in self.interface["connector_map"]:
            self.assertEqual(entry["pin"], entry["contact"])

    @staticmethod
    def _male_pad_local(n):
        # Pro inner J1 / AllTheFish daughterboard J2 footprint-local pad centres.
        return (0.0 if n % 2 else 2.54, 2.54 * ((n - 1) // 2))

    def test_step_tail_labels_follow_footprint_pad_numbers(self):
        male = self.data["male_header"]
        off = male["model_transform"]["offset_xyz_mm"]
        self.assertEqual(male["model_transform"]["rotation_xyz_deg"], [0, 0, 180])
        for row in male["step_tail_to_mating_post_row_map"]:
            x, y, _ = row["tail_centre_model_mm"]
            # Rotate 180 deg about Z, add the model-frame offset, then flip model Y-up to footprint Y-down.
            fx, fy = -x + off[0], -(-y + off[1])
            ex, ey = self._male_pad_local(row["pin"])
            self.assertAlmostEqual(fx, ex, places=6, msg=row)
            self.assertAlmostEqual(fy, ey, places=6, msg=row)
        self.assertIn("column-reversed", male["step_tail_pin_label_correction"])

    def test_candidate_female_transform_mates_same_numbered_pins(self):
        transform = self.data["provisional_mainboard_footprint_transform"]
        self.assertEqual(transform["candidate_rotation_deg"], 90)
        axes = transform["mainboard_local_axes_in_common_frame"]
        self.assertEqual((axes["local_x"], axes["local_y"]), ("+common X", "-common Z"))
        ox, _, oz = transform["candidate_origin_common_frame_mm"]
        male_x0 = self.data["male_header"]["footprint_origin_mm"][0]
        check = self.data["pro_2_0_pin_indexed_mating_intent"]["candidate_transform_check"]
        self.assertEqual(check["result"], "CONSISTENT_WITH_SAME_NUMBER_MATING")
        grid = self.data["female_socket"]["mating_aperture_grid"]
        self.assertIn("footprint", grid["coordinate_frame_note"])
        for centre in grid["centres_in_model_frame_mm"]:
            n = centre["pin"]
            fx, fy = centre["xyz"][0], centre["xyz"][1]
            # KiCad 90 deg footprint rotation: (x, y) -> (y, -x); then board +x -> +X, board +y -> -Z.
            bx, by = fy, -fx
            female = (ox + bx, oz - by)
            mx, my = self._male_pad_local(n)
            male = (male_x0 + my, 3.685 if n % 2 else 1.145)
            self.assertAlmostEqual(female[0], male[0], places=6, msg=n)
            self.assertAlmostEqual(female[1], male[1], places=6, msg=n)

if __name__ == "__main__":
    unittest.main()
