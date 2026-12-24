"""Regression tests for the Amphenol J2 STEP-to-pad registration check."""
import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location(
    "validate_j2_step_registration", HERE / "validate_j2_step_registration.py"
)
validator = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(validator)


class J2StepRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.native_tips = [
            (3.86, -1.27, -4.705),
            (3.86, -3.81, -4.705),
            (3.86, -6.35, -4.705),
            (3.86, -8.89, -4.705),
            (6.4, -1.27, -4.705),
            (6.4, -3.81, -4.705),
            (6.4, -6.35, -4.705),
            (6.4, -8.89, -4.705),
        ]
        self.expected = [
            (77.160286, -116.25), (77.160286, -113.71),
            (79.700286, -116.25), (79.700286, -113.71),
            (82.240286, -116.25), (82.240286, -113.71),
            (84.780286, -116.25), (84.780286, -113.71),
        ]

    def test_vendor_bent_tail_tip_plane_has_eight_unique_centres(self):
        entities = [
            f"#{index}=CARTESIAN_POINT('',({x},{y},{z}));"
            for index, (x, y, z) in enumerate(self.native_tips, start=1)
        ]
        self.assertEqual(
            set(validator.source_tail_tip_centres("\n".join(entities))),
            set(self.native_tips),
        )

    def test_corrected_transform_registers_all_eight_tail_centres(self):
        # Expected KiCad STEP assembly frame for the corrected model offset.
        origin = (86.050286, -109.85, 3.61)
        axis_z = (0.0, 0.0, 1.0)
        axis_x = (0.0, -1.0, 0.0)
        transformed = [
            validator.transform_point(point, origin, axis_z, axis_x)
            for point in self.native_tips
        ]
        maximum_error, matches = validator.compare_grids(
            [(point[0], point[1]) for point in transformed],
            self.expected,
        )
        self.assertEqual(len(matches), 8)
        self.assertLess(maximum_error, 1e-6)

    def test_previous_transform_fails_by_762_mm(self):
        # Prevent regression to the old (6.4, -1.27, 2.415) model offset.
        origin = (78.430286, -109.85, 3.61)
        axis_z = (0.0, 0.0, 1.0)
        axis_x = (0.0, -1.0, 0.0)
        transformed = [
            validator.transform_point(point, origin, axis_z, axis_x)
            for point in self.native_tips
        ]
        maximum_error, matches = validator.compare_grids(
            [(point[0], point[1]) for point in transformed],
            self.expected,
        )
        self.assertEqual(len(matches), 8)
        self.assertAlmostEqual(maximum_error, 7.62, places=6)
        self.assertGreater(maximum_error, 0.02)

    def test_step_axis_parser_reads_right_handed_placement(self):
        step = """
        #1=CARTESIAN_POINT('',(86.050286,-109.85,3.61));
        #2=DIRECTION('',(0,0,1));
        #3=DIRECTION('',(0,-1,0));
        #4=AXIS2_PLACEMENT_3D('',#1,#2,#3);
        """
        placements = validator.parse_axis_placements(step)
        self.assertEqual(len(placements), 1)
        _, origin, axis_z, axis_x = placements[0]
        self.assertEqual(origin, (86.050286, -109.85, 3.61))
        self.assertEqual(axis_z, (0.0, 0.0, 1.0))
        self.assertEqual(axis_x, (0.0, -1.0, 0.0))


if __name__ == "__main__":
    unittest.main()
