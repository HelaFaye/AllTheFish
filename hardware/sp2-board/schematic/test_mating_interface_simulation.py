"""Regression tests for the analytical Samtec/Amphenol mating-interface screen."""
import importlib.util
import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY_DIR = HERE.parent / "study"
SPEC = STUDY_DIR / "mating-interface-tolerance.json"
SCRIPT = STUDY_DIR / "simulate_mating_interface.py"

spec = importlib.util.spec_from_file_location("simulate_mating_interface", SCRIPT)
sim = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(sim)


class MatingInterfaceSimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = json.loads(SPEC.read_text(encoding="utf-8"))
        cls.report = sim.build_report(SPEC)

    def test_selected_pair_and_owner_baseline_are_unchanged(self):
        self.assertEqual(self.spec["selected_pair"]["female"]["part_number"], "SSW-104-22-F-D-VS-K-TR")
        self.assertEqual(self.spec["selected_pair"]["male"]["part_number"], "10129382-908002BLF")
        self.assertEqual(self.spec["acceptance_boundaries"]["mating_depth"], "CONDITIONAL_ONLY_PENDING_COMMON_DATUM_RECONCILIATION")

    def test_post_size_interval_is_converted_correctly_but_fit_is_unknown(self):
        result = self.report["calculated_intervals"]
        self.assertEqual(result["amphenol_post_square_width_mm"], [0.6096, 0.6604])
        self.assertAlmostEqual(result["samtec_nominal_square_post_mm"], 0.635, places=9)
        self.assertEqual(result["amphenol_post_true_position_diameter_mm"]["diameter"], 0.51)
        self.assertTrue(result["post_size_fit"].startswith("UNKNOWN_"))

    def test_conditional_insertion_depth_window_and_datum_gap_boundary(self):
        result = self.report["calculated_intervals"]
        self.assertEqual(result["amphenol_mating_length_mm"], [5.64, 6.04])
        self.assertEqual(result["samtec_ssw_insertion_depth_mm"], [3.683, 6.35])
        self.assertEqual(result["conditional_datum_gap_interval_mm"], [0.0, 1.957])
        by_gap = {item["datum_gap_g_mm"]: item for item in self.report["datum_gap_scenarios"]}
        self.assertTrue(by_gap[0.0]["interval_inside_samtec_window"])
        self.assertTrue(by_gap[1.957]["interval_inside_samtec_window"])
        self.assertFalse(by_gap[2.0]["interval_inside_samtec_window"])

    def test_alignment_data_scope_is_not_overstated_for_surface_mount_variant(self):
        result = self.report["alignment_and_retention"]
        self.assertEqual(
            result["samtec_alignment_pSS_scope"],
            "PSS_REV_B_SCOPE_DEFAULTS_TO_THROUGH_HOLE_MATED_CONFIGURATION_UNLESS_OTHERWISE_NOTED",
        )
        self.assertEqual(
            result["samtec_alignment_use_classification"],
            "GENERAL_FAMILY_CONTEXT_ONLY_NOT_SSW_SMT_ACCEPTANCE",
        )
        self.assertIn("selected SSW surface-mount variant is not confirmed", result["samtec_alignment_condition"])

    def test_float_condition_is_recorded_without_inferring_an_ssw_smt_requirement(self):
        result = self.report["alignment_and_retention"]
        self.assertEqual(result["samtec_initial_alignment_allowance_mm_each_axis"], 0.67)
        self.assertEqual(result["samtec_final_alignment_allowance_mm_each_axis"], 0.08)
        self.assertFalse(result["current_interface_float_provided"])
        self.assertEqual(result["alignment_disposition"], "NOT_DEMONSTRATED_FOR_CURRENT_FIXED_BOARD_CONCEPT")

    def test_candidate_grid_transform_is_numerically_coincident_only(self):
        result = self.report["grid_transform_check"]
        self.assertEqual(result["point_count"], 8)
        self.assertTrue(result["numerical_grid_alignment"])
        self.assertLessEqual(result["maximum_radial_grid_residual_mm"], 1e-6)
        self.assertLessEqual(result["maximum_axial_separation_error_mm"], 1e-6)
        self.assertAlmostEqual(result["nominal_axial_plane_separation_mm"], 5.84, places=6)
        self.assertFalse(result["mainboard_footprint_placed"])
        self.assertEqual(result["physical_pin_row_orientation"], "NOT_CONFIRMED")

    def test_no_cycle_life_or_retention_claim_is_made(self):
        result = self.report["alignment_and_retention"]
        self.assertEqual(result["retention_disposition"], "OPEN_INDEPENDENT_SUPPORT_REQUIRED")
        self.assertTrue(result["cycle_life_disposition"].startswith("NOT_ESTABLISHED"))

    def test_surface_mount_catalog_scope_and_variant_cycle_life_are_preserved(self):
        result = self.report["alignment_and_retention"]["samtec_surface_mount_catalog"]
        self.assertEqual(result["application_scope"], "SSW_SURFACE_MOUNT_SOCKET_CATALOG")
        self.assertEqual(result["insertion_depth_interval_mm"], [3.683, 6.35])
        self.assertEqual(result["maximum_smt_lead_coplanarity_mm"], 0.10)
        self.assertEqual(result["published_cycles"], 100)
        self.assertEqual(result["cycles_gold_thickness_microinch"], 10)
        self.assertEqual(result["selected_variant_cycle_life"], "NOT_ESTABLISHED_BY_10_MICROINCH_RATING")
        self.assertIn("NOT_DOCUMENTED", result["cross_vendor_mating"])

    def test_exact_mpn_finish_and_generic_cad_provenance_are_separate(self):
        provenance = self.report["part_specific_provenance"]
        self.assertEqual(provenance["selected_mating_contact_finish_thickness_microinch"], 3)
        self.assertIn("DigiKey distributor listing", provenance["selected_mating_contact_finish_thickness_source"])
        self.assertEqual(provenance["selected_variant_cycle_life"], "NOT_ESTABLISHED_BY_10_MICROINCH_RATING")
        cad = provenance["public_cad_record"]
        self.assertEqual(cad["reported_model_origin"], "KIcad_OFFICIAL_GENERIC_FOOTPRINT_MODEL")
        self.assertEqual(cad["package_fit_validation"], "SKIPPED")
        self.assertFalse(cad["exact_mpn_vendor_step_available"])

    def test_angular_alignment_is_not_promoted_to_ssw_smt_acceptance(self):
        result = self.report["alignment_and_retention"]
        self.assertEqual(result["samtec_angular_alignment_sections"], ["4.2.1", "4.2.2"])
        self.assertEqual(
            result["samtec_angular_alignment_use_classification"],
            "GENERAL_FAMILY_CONTEXT_ONLY_NOT_SSW_SMT_ACCEPTANCE",
        )

    def test_component_retention_values_are_not_mating_pair_or_board_retention(self):
        result = self.report["alignment_and_retention"]
        specs = result["connector_component_retention"]
        samtec = specs["samtec_female_contact"]
        amphenol = specs["amphenol_male_pin"]
        self.assertEqual(samtec["property"], "CONTACT_PUSHOUT")
        self.assertEqual(samtec["minimum_lbf"], 1.5)
        self.assertEqual(samtec["source"], "Samtec SSW series print, sheet 1, note 10")
        self.assertEqual(samtec["direction"], "NOT_SPECIFIED_IN_REVIEWED_DRAWING")
        self.assertEqual(amphenol["property"], "PIN_TO_HOUSING_RETENTION_BEFORE_REFLOW")
        self.assertEqual(amphenol["minimum_lbf"], 2.0)
        self.assertEqual(amphenol["minimum_kg"], 0.9)
        self.assertEqual(amphenol["assembly_state"], "BEFORE_REFLOW")
        self.assertEqual(specs["amphenol_product_feature"], "NO_CONNECTOR_RETENTION_FEATURE")
        self.assertEqual(result["mating_pair_withdrawal_force"], "NOT_PUBLISHED_IN_REVIEWED_SOURCES")
        self.assertEqual(result["board_level_retention_rating"], "NOT_PUBLISHED_IN_REVIEWED_SOURCES")
        self.assertEqual(result["retention_disposition"], "OPEN_INDEPENDENT_SUPPORT_REQUIRED")

    def test_generic_standoff_guidance_does_not_close_orthogonal_retention(self):
        result = self.report["alignment_and_retention"]["mechanical_support"]
        self.assertEqual(result["samtec_pss_section"], "4.8")
        self.assertEqual(result["orthogonal_assembly_applicability"], "NOT_ESTABLISHED")
        self.assertFalse(result["independent_retention_designed"])
        self.assertEqual(result["current_strategy"], "NONE_DEFINED")


if __name__ == "__main__":
    unittest.main()
