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

    def test_pro_2_0_bom_source_of_truth_and_part_reuse_crosswalk(self):
        audit = self.interface["component_reuse_audit"]
        self.assertEqual(
            audit["source_of_truth"]["authority"],
            "Pinned README.md section SD2SP2 PRO 2.0 BOM",
        )
        self.assertEqual(
            audit["source_of_truth"]["commit"],
            "ea0657616986a5dfb90fe1a38fafc9c63941c21b",
        )
        parts = audit["parts"]
        self.assertEqual(parts["outer_c1"]["mpn"], "GRM158R61A226ME15D")
        self.assertEqual(parts["outer_c1"]["lcsc_bom"], "C3845593")
        self.assertEqual(parts["outer_c1"]["embedded_pcb_lcsc"], "C1525")
        self.assertIn("100nF", parts["outer_c1"]["embedded_lcsc_actual_mapping"])
        self.assertEqual(parts["outer_j2"]["mpn"], "SSW-104-22-F-D-VS-K-TR")
        self.assertEqual(parts["outer_j3"]["mpn"], "MSD-4-A")
        self.assertIn("SOFNG TF-015", parts["outer_j3"]["embedded_lcsc_actual_mapping"])
        self.assertEqual(parts["outer_u1"]["mpn_primary"], "TI SN74AHC1G32 (DigiKey 296-1093-1-ND; LCSC C7470)")
        self.assertEqual(parts["outer_u1"]["mpn_alternate"], "Nexperia 74AHC1G32 (DigiKey 1727-3067-1-ND; LCSC C12488)")
        self.assertEqual(parts["inner_j1"]["mpn"], "10129382-908002BLF")
        self.assertIn("same-function", audit["preference"])

    def test_same_sky_microsd_exact_pro_bom_symbol_and_switch_semantics(self):
        card = self.parts["J2"]
        self.assertEqual(card["lib_id"], "AllTheFish_SP2:SameSky_MSD-4-A")
        self.assertEqual(card["value"], "Same Sky MSD-4-A")
        self.assertEqual(card["fp"], "AllTheFish_SP2:SameSky_MSD-4-A")
        self.assertEqual(card["pins"]["1"], "SD_D2")
        self.assertEqual(card["pins"]["2"], "SD_D3")
        self.assertEqual(card["pins"]["3"], "SD_CMD")
        self.assertEqual(card["pins"]["4"], "+3V3")
        self.assertEqual(card["pins"]["5"], "SD_CLK")
        self.assertEqual(card["pins"]["6"], "GND")
        self.assertEqual(card["pins"]["7"], "SD_D0")
        self.assertEqual(card["pins"]["8"], "SD_D1")
        self.assertEqual(card["pins"]["9"], "SD_CD_SW")
        self.assertEqual(card["pins"]["10"], "GND")
        self.assertEqual(self.net_table["SD_CD_SW"], ["J2.9"])
        self.assertIn("J2.10", self.net_table["GND"])
        self.assertIn('(symbol "AllTheFish_SP2:SameSky_MSD-4-A"', self.schematic)
        self.assertIn('(property "Value" "Same Sky MSD-4-A"', self.schematic)
        self.assertIn('(property "Footprint" "AllTheFish_SP2:SameSky_MSD-4-A"', self.schematic)
        self.assertIn('(global_label "SD_CD_SW" (shape passive) (at 350.52 190.50 0)', self.schematic)
        self.assertNotIn('(wire (pts (xy 350.52 190.50) (xy 353.06 190.50))', self.schematic)
        self.assertIn('(number "9"', self.schematic)
        self.assertIn('(number "10"', self.schematic)
        arch = self.interface["micro_sd_architecture"]
        self.assertEqual(arch["part_number"], "MSD-4-A")
        self.assertEqual(arch["dedicated_card_detect_switch"]["net"], "SD_CD_SW")
        self.assertEqual(arch["dedicated_card_detect_switch"]["mcu_gpio"], "UNASSIGNED")
        self.assertEqual(arch["footprint_status"], "UNASSIGNED_PENDING_DIMENSION_CHECKED_MANUFACTURER_LAND_PATTERN")

    def test_same_sky_project_symbol_generator_emits_separate_pin_expressions(self):
        library, _ = GENERATOR.project_symbols()
        start = library.index('(symbol "SameSky_MSD-4-A_1_1"')
        end = library.index('(symbol "PWR_FLAG"', start)
        same_sky = library[start:end]
        self.assertEqual(same_sky.count("(pin "), 10)
        self.assertEqual(same_sky.count("\n      (pin "), 10)
        self.assertNotIn(r"\n", same_sky)
    def test_connector_gender_is_fixed_in_generator_and_schematic_contract(self):
        mainboard = self.parts["J1"]
        daughterboard = {part["ref"]: part for part in GENERATOR.daughterboard_parts()}
        self.assertIn("female", mainboard["value"].lower())
        self.assertIn("male", daughterboard["J2"]["value"].lower())
        self.assertEqual(self.interface["schematic_artifacts"]["mainboard"]["connector_gender"], "female")
        self.assertEqual(self.interface["schematic_artifacts"]["daughterboard"]["header_gender"], "male")
        self.assertIn('(property "Value" "Samtec SSW-104-22-F-D-VS-K-TR (female 2x4)"', self.schematic)
        self.assertIn('(property "Value" "Amphenol EconoStik 10129382-908002BLF (male right-angle 2x4)"', self.daughterboard_schematic)





    def test_pro_bom_connector_pair_reuses_existing_source_footprints(self):
        pair = self.interface["connector_reference_pair"]
        self.assertEqual(pair["status"], "owner_selected_exact_pro_bom_pair_not_physically_qualified")
        source = pair["source"]
        self.assertEqual(source["repository"], "silverstee1/SD2SP2-Pro")
        self.assertEqual(source["commit"], "ea0657616986a5dfb90fe1a38fafc9c63941c21b")
        self.assertEqual(
            pair["mainboard_female"]["part_number"],
            "SSW-104-22-F-D-VS-K-TR",
        )
        self.assertEqual(
            pair["daughterboard_male"]["part_number"],
            "10129382-908002BLF",
        )
        female = pair["mainboard_female"]
        self.assertEqual(female["entry_orientation"], "Top-entry / mating axis normal to the horizontal mainboard plane")
        self.assertIn("sheet 1 Figure 1", female["pin_numbering"])
        self.assertIn("lower-row/rightmost", female["pin_numbering"])
        self.assertIn("upper-row/rightmost", female["pin_numbering"])
        self.assertIn("Sheet 2 Figure 4", female["pin_numbering"])
        self.assertIn("no -XX code", female["pin_numbering"])
        self.assertIn("Kapton pad option (sheet 3 Figure 6), not a mechanical key", female["pin_numbering"])
        self.assertEqual(female["contact_grid_pitch_mm"], [2.54, 2.54])
        self.assertTrue(female["part_selected_from_pro_bom"])
        self.assertTrue(female["footprint_assigned_to_schematic"])
        self.assertFalse(female["footprint_placed_on_mainboard_pcb"])
        self.assertEqual(
            female["footprint_id"],
            "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD",
        )
        source_fp = female["footprint_source"]
        self.assertEqual(source_fp["library_id"], female["footprint_id"])
        self.assertEqual(source_fp["bom_designator"], "J2")
        self.assertEqual(source_fp["pad_row_spacing_mm"], 5.04)
        self.assertEqual(source_fp["pad_row_spacing_semantics"], "Centre-to-centre spacing of the two SMT solder-land rows in the embedded Pro J2 footprint; this is not the female socket's mating-aperture row pitch.")
        self.assertEqual(source_fp["mating_aperture_grid_pitch_mm"], [2.54, 2.54])
        self.assertEqual(source_fp["solder_land_row_spacing_mm"], 5.04)
        self.assertIn("OWNER-DIRECTED PRO 2.0 DONOR LAND PATTERN RETAINED AS-IS", source_fp["smt_land_pattern_review"])
        self.assertEqual(source_fp["model_path"], "${KICAD6_3DMODEL_DIR}/Connector_PinSocket_2.54mm.3dshapes/PinSocket_2x04_P2.54mm_Vertical_SMD.wrl")
        self.assertEqual(source_fp["pad_centres"], [[1, 2.52, -3.81], [2, -2.52, -3.81], [3, 2.52, -1.27], [4, -2.52, -1.27], [5, 2.52, 1.27], [6, -2.52, 1.27], [7, 2.52, 3.81], [8, -2.52, 3.81]])
        self.assertNotIn("land_pattern", female)
        self.assertEqual(source_fp["pad_pitch_along_row_mm"], 2.54)
        self.assertEqual(source_fp["pad_size_mm"], [3.0, 1.0])
        recommended = source_fp["samtec_recommended_land_pattern"]
        self.assertEqual(recommended["pad_row_spacing_center_to_center_mm"], 6.10)
        self.assertEqual(recommended["pad_size_mm"], [2.54, 1.27])
        self.assertEqual(recommended["outer_edge_to_outer_edge_mm"], 8.64)
        self.assertEqual(recommended["centerline_to_inner_pad_edge_mm"], 1.78)
        comparison = source_fp["land_pattern_comparison"]
        self.assertEqual(comparison["row_spacing_delta_mm"], -1.06)
        self.assertEqual(comparison["disposition"], "KNOWN_MANUFACTURER_LAND_PATTERN_VARIANCE_OWNER_DIRECTED_DONOR_GEOMETRY_RETAINED")
        self.assertIn("no samtec written-acceptance request", source_fp["smt_land_pattern_review"].lower())
        self.assertIn("not supplier approval", source_fp["smt_land_pattern_review"].lower())
        self.assertIn("ordinary fabricator DFM/solderability", source_fp["smt_land_pattern_review"])
        self.assertNotIn("do not fabricate", source_fp["smt_land_pattern_review"].lower())
        self.assertEqual(len(source_fp["pad_centres"]), 8)
        self.assertEqual(source_fp["model"], "KiCad generic VRML; not an exact Samtec vendor solid")
        self.assertEqual(self.interface["schematic_artifacts"]["mainboard"]["footprint"], female["footprint_id"])
        self.assertEqual(self.parts["J1"]["fp"], female["footprint_id"])
        self.assertIn(
            '(property "Footprint" "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD"',
            self.schematic,
        )
        custom_fp = (
            HERE.parent / "AllTheFish_SP2.pretty"
            / "Samtec_SSW-104-22-F-D-VS-K-TR.kicad_mod"
        )
        self.assertFalse(custom_fp.exists(), "Do not substitute a custom footprint for the Pro BOM footprint.")


    def test_mainboard_uses_abstract_receptacle_not_edge_finger(self):
        receptacle = self.parts["J1"]
        self.assertEqual(
            receptacle["lib_id"], "AllTheFish_SP2:SP2_2x4_LogicalConnector"
        )
        self.assertEqual(receptacle["fp"], "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD")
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
            contact_net = row.get("daughterboard_contact_net", daughterboard_net)
            expected.setdefault(contact_net, []).append(f'J1.{row["contact"]}')
            expected.setdefault(daughterboard_net, []).append(f'J2.{row["pin"]}')
        # 2026-12-22: bulk capacitors C101/C102 between SP2_3V3 and SP2_GND_CONTACT_2.
        expected["SP2_3V3"].extend(["C101.1", "C102.1"])
        expected["SP2_GND_CONTACT_2"].extend(["C101.2", "C102.2"])
        # 2026-12-22: input ideal diode U101 and hold-up bank (R101, C103-C108, ideal diode U102).
        expected["SP2_3V3_RAW"].append("U101.1")
        expected["SP2_3V3"].extend(["U101.3", "U101.6", "U102.3", "U102.6", "R101.1"])
        bank = [f"C{i}" for i in range(103, 109)]
        expected["SP2_BANK"] = [f"{c}.1" for c in bank] + ["R101.2", "U102.1"]
        expected["SP2_GND_CONTACT_2"].extend(["U101.2", "U101.5", "U102.2", "U102.5"] + [f"{c}.2" for c in bank])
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
        # Contact 2 also returns the C101/C102 bulk capacitors and the 2026-12-22 power-path parts
        # (U101/U102 GND and ST, hold-up capacitors C103-C108); contact 8 stays a lone pass-through.
        bank = [f"C{i}.2" for i in range(103, 109)]
        self.assertEqual(self.daughterboard_nets["SP2_GND_CONTACT_2"],
                         sorted(["C101.2", "C102.2", "J1.2", "J2.2", "U101.2", "U101.5", "U102.2", "U102.5"] + bank))
        self.assertEqual(self.daughterboard_nets["SP2_GND_CONTACT_8"], ["J1.8", "J2.8"])
        self.assertEqual(len(self.daughterboard_nets), 10)
        for row in self.interface["connector_map"]:
            local_net = row["daughterboard_net"]
            contact_net = row.get("daughterboard_contact_net", local_net)
            self.assertEqual(daughter_parts["J1"]["pins"][str(row["contact"])], contact_net)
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



if __name__ == "__main__":
    unittest.main()
