#!/usr/bin/env python3
"""Regression tests for the generated SP2 schematic's intended electrical connections.

These tests need only Python's standard library. They do not replace KiCad ERC/DRC or a
physical review; they protect the net-table generator against known wiring regressions.
"""
import importlib.util
import json
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("gen_schematic", HERE / "gen_schematic.py")
GENERATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GENERATOR)
STUDY_SPEC = importlib.util.spec_from_file_location(
    "placement_study", HERE.parent / "study" / "placement_study.py"
)
PLACEMENT_STUDY = importlib.util.module_from_spec(STUDY_SPEC)
STUDY_SPEC.loader.exec_module(PLACEMENT_STUDY)


class SchematicDesignRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {part["ref"]: part for part in GENERATOR.parts()}
        cls.net_table = json.loads((HERE / "nets.json").read_text(encoding="utf-8"))
        cls.interface = json.loads((HERE / "split-board-interface.json").read_text(encoding="utf-8"))
        cls.schematic = (HERE / "AllTheFish_SP2.kicad_sch").read_text(encoding="utf-8")
        cls.daughterboard_nets = json.loads(
            (HERE / "daughterboard-nets.json").read_text(encoding="utf-8")
        )
        cls.daughterboard_schematic = (
            HERE / "AllTheFish_SP2_Daughterboard.kicad_sch"
        ).read_text(encoding="utf-8")

    def test_net_table_matches_generator(self):
        expected = {}
        for part in GENERATOR.parts():
            for pin, net in part["pins"].items():
                if net and not part["ref"].startswith("#FLG"):
                    expected.setdefault(net, []).append(f'{part["ref"]}.{pin}')
        expected = {net: sorted(pins) for net, pins in sorted(expected.items())}
        self.assertEqual(self.net_table, expected)

    def test_split_board_interface_contacts_match_current_schematic(self):
        for row in self.interface["connector_map"]:
            with self.subTest(pin=row["pin"]):
                self.assertEqual(row["pin"], row["contact"])
                self.assertIn(f'J1.{row["contact"]}', self.net_table[row["net"]])
                if row.get("mcu"):
                    self.assertIn(
                        f'{row["mcu"]["ref"]}.{row["mcu"]["pin"]}',
                        self.net_table[row["net"]],
                    )

    def test_connector_gender_is_fixed_in_generator_and_schematic_contract(self):
        mainboard = self.parts["J1"]
        daughterboard = {part["ref"]: part for part in GENERATOR.daughterboard_parts()}
        self.assertIn("female", mainboard["value"].lower())
        self.assertIn("male", daughterboard["J2"]["value"].lower())
        self.assertEqual(self.interface["schematic_artifacts"]["mainboard"]["connector_gender"], "female")
        self.assertEqual(self.interface["schematic_artifacts"]["daughterboard"]["header_gender"], "male")
        self.assertIn('(property "Value" "female 2x4 receptacle (TBD)"', self.schematic)
        self.assertIn('(property "Value" "Amphenol EconoStik 10129382-908002BLF (male right-angle 2x4)"', self.daughterboard_schematic)

    def test_candidate_connector_pair_geometry_is_provisional_and_not_assigned(self):
        candidate = self.interface["connector_candidate_pair"]
        self.assertEqual(
            candidate["status"],
            "leading_dimensional_candidate_only_not_selected_or_approved",
        )

        female = candidate["mainboard_female"]
        self.assertEqual(female["manufacturer"], "E-tec Interconnect")
        self.assertEqual(female["part_number"], "BS2-008-R390-55")
        self.assertIn("side-entry", female["configuration"])
        self.assertEqual(female["mating_pitch_mm"], 2.54)
        self.assertEqual(female["mating_row_spacing_mm"], 2.54)
        self.assertEqual(female["accepted_square_male_pin_reference_mm"], 0.64)
        self.assertIsNone(female["accepted_square_male_pin_tolerance_mm"])
        self.assertIn("does not publish", female["acceptance_tolerance_note"])
        self.assertEqual(female["board_land_pattern"]["pad_pitch_along_row_mm"], 2.54)
        self.assertEqual(female["board_land_pattern"]["pad_row_spacing_mm"], 13.0)
        self.assertEqual(female["dual_row_height_above_pcb_mm"], 6.1)
        self.assertFalse(female["footprint_assigned"])
        self.assertFalse(female["physical_part_selected"])

        male = candidate["daughterboard_male"]
        self.assertEqual(male["part_number"], "10129382-908002BLF")
        self.assertEqual(male["mating_pitch_mm"], 2.54)
        self.assertEqual(male["mating_row_spacing_mm"], 2.54)
        self.assertEqual(male["post_cross_section_nominal_mm"], [0.64, 0.64])
        self.assertEqual(male["post_dimension_drawing_inch"], [0.025, 0.001])
        self.assertAlmostEqual(male["post_tolerance_mm"], 0.03)
        self.assertEqual(male["post_dimension_drawing_metric_mm"], [0.64, 0.03])
        self.assertEqual(male["post_cross_section_metric_callout_mm"], [0.61, 0.67])
        self.assertAlmostEqual(male["post_tolerance_from_inch_callout_mm"], 0.0254)
        self.assertEqual(male["post_cross_section_from_inch_callout_mm"], [0.6096, 0.6604])
        self.assertTrue(male["footprint_assigned"])
        self.assertEqual(male["footprint_id"], "AllTheFish_SP2:Amphenol_EconoStik_10129382_908002BLF")
        self.assertTrue(male["preliminary_design_part"])
        self.assertFalse(male["physical_part_selected"])
        self.assertEqual(male["recommended_hole_diameter_mm"], 1.02)
        self.assertEqual(male["recommended_hole_diameter_tolerance_mm"], 0.08)

        rejected = {row["part_number"]: row for row in candidate["rejected_orientation_candidates"]}
        self.assertIn("top-entry", rejected["SSW-104-22-F-D-VS-K-TR"]["reason"])
        self.assertIn("top-facing", rejected["SSW-104-22-F-D-RA"]["reason"])

        old_outer = candidate["pro_2_0_outer_j2_embedded_footprint"]
        self.assertEqual(old_outer["pad_row_spacing_mm"], 5.04)
        self.assertFalse(self.interface["schematic_artifacts"]["mainboard"]["footprint"])
        self.assertEqual(self.interface["schematic_artifacts"]["daughterboard"]["header_footprint"], "AllTheFish_SP2:Amphenol_EconoStik_10129382_908002BLF")
        self.assertEqual(self.interface["schematic_artifacts"]["daughterboard"]["header_part_number"], "10129382-908002BLF")
        self.assertEqual(self.interface["schematic_artifacts"]["daughterboard"]["pcb"], "hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb")

    def test_side_entry_candidate_placement_screen_preserves_both_orientations(self):
        screen = self.interface["connector_candidate_pair"]["reference_placement_screen"]
        self.assertEqual(screen["source"]["pcb"], "SD2SP2-Pro 2.0/Kicad/Outer/Gamecube_SD2SP2PRO.kicad_pcb")
        self.assertEqual(screen["source"]["j2_origin_mm"], [89.064, 65.0])
        orientations = {row["id"]: row for row in screen["orientations"]}

        along_x = orientations["row_axis_x"]
        self.assertAlmostEqual(along_x["pad_envelope_mm"]["xmin"], 82.054)
        self.assertAlmostEqual(along_x["pad_envelope_mm"]["xmax"], 96.074)
        self.assertAlmostEqual(along_x["u1_courtyard_overlap_mm"]["x"], 0.4332, places=3)
        self.assertAlmostEqual(along_x["u1_courtyard_overlap_mm"]["y"], 3.4, places=3)

        along_y = orientations["row_axis_y"]
        self.assertAlmostEqual(along_y["pad_envelope_mm"]["xmin"], 83.804)
        self.assertAlmostEqual(along_y["pad_envelope_mm"]["xmax"], 94.324)
        self.assertAlmostEqual(along_y["u1_courtyard_clearance_x_mm"], 1.3168, places=3)
        self.assertAlmostEqual(along_y["straight_upper_edge_clearance_mm"], 3.82, places=3)
        self.assertIn("assembly study", along_y["disposition"])
        self.assertFalse(self.interface["schematic_artifacts"]["mainboard"]["footprint"])

    def test_wurth_right_angle_socket_is_side_entry_alternative_not_qualified(self):
        alternatives = self.interface["alternative_side_entry_candidates"]
        wurth = next(row for row in alternatives if row["part_number"] == "610108249221")
        self.assertEqual(
            wurth["status"],
            "parallel_side_entry_candidate_not_selected_or_approved",
        )
        self.assertEqual(wurth["positions"], 8)
        self.assertEqual(wurth["mounting"], "SMT")
        self.assertIn("side-entry", wurth["contact_entry"])
        self.assertEqual(wurth["contact_pitch_mm"], 2.54)
        self.assertEqual(wurth["mounting_hole_diameter_mm"], 1.4)
        self.assertEqual(wurth["overall_length_mm"], 10.66)
        self.assertEqual(wurth["housing_height_mm"], 8.5)
        self.assertTrue(wurth["cad_available"]["step"])
        self.assertTrue(wurth["cad_available"]["iges"])
        self.assertIsNone(wurth["accepted_square_male_pin_reference_mm"])
        self.assertIsNone(wurth["accepted_square_male_pin_tolerance_mm"])
        self.assertIn("not a published", wurth["profile_dimension_note"])
        self.assertFalse(wurth["footprint_assigned"])
        self.assertFalse(wurth["physical_part_selected"])
        self.assertFalse(self.interface["schematic_artifacts"]["mainboard"]["footprint"])

    def test_harwin_m20_side_entry_socket_is_first_evaluation_candidate_only(self):
        harwin = self.interface["preferred_side_entry_evaluation_candidate"]
        self.assertEqual(harwin["manufacturer"], "Harwin")
        self.assertEqual(harwin["part_number"], "M20-7920442R")
        self.assertEqual(
            harwin["status"],
            "best_documented_form_factor_candidate_for_evaluation_only_not_selected_or_approved",
        )
        self.assertIn("Side Entry", harwin["entry_style"])
        self.assertEqual(harwin["configuration"], "4+4 position (8 contact), double-row, right-angle/horizontal, SMT female receptacle")
        self.assertEqual(harwin["mating_pin_size_reference_mm"], [0.64, 0.64])
        self.assertIsNone(harwin["accepted_male_pin_tolerance_mm"])
        self.assertEqual(harwin["contact_pitch_mm"], 2.54)
        self.assertEqual(harwin["mating_row_spacing_mm"], 2.54)
        land = harwin["recommended_pcb_land_pattern"]
        self.assertEqual(land["pad_row_spacing_mm"], 5.50)
        self.assertEqual(land["pad_pitch_along_row_mm"], 2.54)
        self.assertEqual(land["typical_pad_size_mm"], [2.0, 1.0])
        self.assertEqual(harwin["dimensions_mm"]["height_above_pcb"], 5.0)
        self.assertEqual(harwin["mechanical"]["insertion_force_max_n_per_contact"], 1.96)
        self.assertEqual(harwin["mechanical"]["withdrawal_force_min_n_per_contact"], 0.29)
        self.assertEqual(harwin["mechanical"]["durability_mating_operations"], 300)
        self.assertIn("not the mated-pair", harwin["mechanical"]["contact_retention_note"])
        self.assertFalse(harwin["footprint_assigned"])
        self.assertFalse(harwin["physical_part_selected"])
        self.assertFalse(self.interface["schematic_artifacts"]["mainboard"]["footprint"])

    def test_mainboard_uses_abstract_receptacle_not_edge_finger(self):
        receptacle = self.parts["J1"]
        self.assertEqual(
            receptacle["lib_id"], "AllTheFish_SP2:SP2_2x4_LogicalConnector"
        )
        self.assertEqual(receptacle["fp"], "")
        self.assertIn(
            '(lib_id "AllTheFish_SP2:SP2_2x4_LogicalConnector")', self.schematic
        )
        self.assertNotIn(
            '(lib_id "AllTheFish_SP2:SP2_EdgeFinger")', self.schematic
        )

    def test_daughterboard_passes_all_eight_contacts_to_same_numbered_header_pins(self):
        expected = {}
        for row in self.interface["connector_map"]:
            daughterboard_net = row.get("daughterboard_net", row["net"])
            expected.setdefault(daughterboard_net, []).extend(
                [f'J1.{row["contact"]}', f'J2.{row["pin"]}']
            )
        expected = {net: sorted(pins) for net, pins in sorted(expected.items())}
        self.assertEqual(self.daughterboard_nets, expected)
        self.assertIn(
            '(lib_id "AllTheFish_SP2:SP2_EdgeFinger")',
            self.daughterboard_schematic,
        )
        self.assertIn(
            '(lib_id "AllTheFish_SP2:SP2_2x4_LogicalConnector")',
            self.daughterboard_schematic,
        )
        self.assertEqual(len(self.interface["connector_map"]), 8)

    def test_daughterboard_preserves_ground_contacts_as_separate_pass_throughs(self):
        rows = {row["pin"]: row for row in self.interface["connector_map"]}
        daughter_parts = {part["ref"]: part for part in GENERATOR.daughterboard_parts()}
        self.assertEqual(rows[2]["net"], "GND")
        self.assertEqual(rows[8]["net"], "GND")
        self.assertEqual(rows[2]["daughterboard_net"], "SP2_GND_CONTACT_2")
        self.assertEqual(rows[8]["daughterboard_net"], "SP2_GND_CONTACT_8")
        self.assertNotEqual(rows[2]["daughterboard_net"], rows[8]["daughterboard_net"])
        self.assertEqual(self.daughterboard_nets["SP2_GND_CONTACT_2"], ["J1.2", "J2.2"])
        self.assertEqual(self.daughterboard_nets["SP2_GND_CONTACT_8"], ["J1.8", "J2.8"])
        self.assertEqual(len(self.daughterboard_nets), 8)
        for row in self.interface["connector_map"]:
            local_net = row["daughterboard_net"]
            self.assertEqual(daughter_parts["J1"]["pins"][str(row["contact"])], local_net)
            self.assertEqual(daughter_parts["J2"]["pins"][str(row["pin"])], local_net)
    def test_split_board_power_path_matches_current_schematic(self):
        switch = self.parts["U2"]
        self.assertEqual(switch["pins"]["1"], "SP2_3V3")  # VIN
        self.assertEqual(switch["pins"]["3"], "SP2_3V3")  # ON enabled from VIN
        self.assertEqual(switch["pins"]["4"], "SW_CT")    # CT
        self.assertEqual(switch["pins"]["5"], "")         # QOD intentionally disabled
        self.assertEqual(switch["pins"]["6"], "+3V3")     # VOUT
        self.assertEqual(self.parts["C2"]["pins"], {"1": "SW_CT", "2": "SP2_3V3"})

    def test_tps22917_ct_capacitor_is_referenced_to_vin(self):
        switch = self.parts["U2"]
        timing_cap = self.parts["C2"]
        self.assertEqual(switch["pins"]["1"], "SP2_3V3")  # VIN
        self.assertEqual(switch["pins"]["4"], "SW_CT")    # CT
        self.assertEqual(timing_cap["pins"]["1"], "SW_CT")
        self.assertEqual(timing_cap["pins"]["2"], "SP2_3V3")
        self.assertNotIn("C2.2", self.net_table.get("GND", []))
        self.assertIn("C2.2", self.net_table["SP2_3V3"])

    def test_erc_power_flags_mark_external_and_conditioned_supply_nets(self):
        flags = {
            "#FLG01": "SP2_3V3",  # external source at SP2 contact 1
            "#FLG02": "VDD3P3",   # filtered ESP32 supply after L1
            "#FLG03": "GND",      # common power return
        }
        for ref, net in flags.items():
            with self.subTest(ref=ref):
                self.assertEqual(self.parts[ref]["lib_id"], "AllTheFish_SP2:PWR_FLAG")
                self.assertEqual(self.parts[ref]["pins"], {"1": net})
                # PWR_FLAG is schematic-only (on_board=no): KiCad ERC sees it, but the
                # exported board netlist correctly contains only physical/on-board pins.
                self.assertNotIn(f"{ref}.1", self.net_table[net])
                self.assertIn(f'(property "Reference" "{ref}"', self.schematic)
        self.assertIn('(symbol (lib_id "AllTheFish_SP2:PWR_FLAG")', self.schematic)
        self.assertIn('(in_bom no) (on_board no)', self.schematic)

    def test_power_entry_placement_accounts_for_all_0402_parts(self):
        group = next(
            row for row in PLACEMENT_STUDY.GROUPS
            if row[0].startswith("Power entry:")
        )
        courtyard_counts = dict(group[5])
        # D1 TVS, C1 input bypass and C2 CT timing capacitor are all 0402.
        self.assertEqual(courtyard_counts.get("0402"), 3)

    def test_generated_schematic_labels_match_ct_capacitor_mapping(self):
        self.assertIn('(label "SW_CT" (at 88.90 113.03 0)', self.schematic)
        self.assertIn('(label "SP2_3V3" (at 88.90 120.65 0)', self.schematic)
        self.assertNotIn('(label "GND" (at 88.90 120.65 0)', self.schematic)


    def test_harwin_evaluation_land_pattern_is_exactly_unassigned_and_drawn(self):
        harwin = self.interface["preferred_side_entry_evaluation_candidate"]
        self.assertFalse(harwin["footprint_assigned"])
        self.assertFalse(harwin["physical_part_selected"])
        self.assertFalse(harwin["evaluation_footprint_assigned"])
        self.assertEqual(
            harwin["evaluation_footprint"]["library_id"],
            "AllTheFish_SP2:Harwin_M20-7920442R_LAND_PATTERN_ONLY",
        )
        self.assertEqual(harwin["evaluation_footprint"]["row_separation_mm"], 5.5)
        self.assertEqual(harwin["evaluation_footprint"]["row_pitch_mm"], 2.54)
        self.assertEqual(harwin["evaluation_footprint"]["pad_size_typical_mm"], [1.0, 2.0])
        self.assertIsNone(harwin["evaluation_footprint"]["accepted_male_post_tolerance_mm"])
        self.assertFalse(self.interface["schematic_artifacts"]["mainboard"]["footprint"])
        footprint_path = (
            HERE.parent.parent / "AllTheFish_SP2.pretty"
            / "Harwin_M20-7920442R_LAND_PATTERN_ONLY.kicad_mod"
        )
        footprint = footprint_path.read_text(encoding="utf-8")
        pads = re.findall(
            r'\(pad "([AB][1-4])" smd rect\s+\(at (-?[\d.]+) (-?[\d.]+)\)\s+\(size 1 2\)',
            footprint,
        )
        self.assertEqual(len(pads), 8)
        self.assertEqual({float(x) for _, x, _ in pads}, {-3.81, -1.27, 1.27, 3.81})
        self.assertEqual({float(y) for _, _, y in pads}, {-2.75, 2.75})
        self.assertIn("LAND PATTERN ONLY", footprint)
        self.assertNotIn("(model ", footprint)
        self.assertNotIn("F.CrtYd", footprint)

if __name__ == "__main__":
    unittest.main()
