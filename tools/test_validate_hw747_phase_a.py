"""Regression tests for the HW-747 Phase A record validator."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from validate_hw747_phase_a import DEFAULT_RECORD, PINOUT, validate_record


class PhaseARecordValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.template = json.loads(DEFAULT_RECORD.read_text(encoding="utf-8"))
        cls.pinout = json.loads(PINOUT.read_text(encoding="utf-8"))

    def test_template_matches_all_38_canonical_pads(self) -> None:
        self.assertEqual(validate_record(copy.deepcopy(self.template), self.pinout), [])
        self.assertEqual(len(self.template["pad_inventory"]), 38)
        self.assertEqual(
            sum(pad["inventory_gpio"] is not None for pad in self.template["pad_inventory"]),
            35,
        )

    def test_missing_pad_is_rejected(self) -> None:
        record = copy.deepcopy(self.template)
        record["pad_inventory"].pop()
        self.assertTrue(any("missing canonical pads" in error for error in validate_record(record, self.pinout)))

    def test_duplicate_pad_is_rejected(self) -> None:
        record = copy.deepcopy(self.template)
        record["pad_inventory"][-1]["pad_id"] = record["pad_inventory"][0]["pad_id"]
        self.assertTrue(any("duplicate" in error for error in validate_record(record, self.pinout)))

    def test_changed_inventory_identity_is_rejected(self) -> None:
        record = copy.deepcopy(self.template)
        record["pad_inventory"][0]["inventory_gpio"] = 99
        self.assertTrue(any("inventory_gpio must match" in error for error in validate_record(record, self.pinout)))

    def test_measured_pad_requires_a_continuity_record(self) -> None:
        record = copy.deepcopy(self.template)
        record["pad_inventory"][0]["status"] = "measured"
        self.assertTrue(any("measured status requires" in error for error in validate_record(record, self.pinout)))


    def test_instrument_serial_and_calibration_status_are_required(self) -> None:
        record = copy.deepcopy(self.template)
        record["instruments"] = [{
            "id":"DMM1","type":"multimeter","manufacturer":"Example","model":"DMM",
            "calibration_status":"unknown"
        }]
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("serial_number is required" in error for error in errors))


    def test_invalid_metadata_types_are_rejected_without_crashing(self) -> None:
        record = copy.deepcopy(self.template)
        record["instruments"] = [{
            "id":"DMM1","type":"multimeter","manufacturer":"Example","model":"DMM",
            "serial_number":"EXAMPLE-001","calibration_status":[]
        }]
        record["test_conditions"] = [{
            "id":"UNPOWERED","board_power_state":[],
            "description":"Board unpowered and disconnected"
        }]
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("invalid calibration_status" in error for error in errors))
        self.assertTrue(any("invalid board_power_state" in error for error in errors))

    def test_not_accessible_is_not_a_measured_continuity_result(self) -> None:
        record = copy.deepcopy(self.template)
        record["instruments"] = [{
            "id":"DMM1","type":"multimeter","manufacturer":"Example","model":"DMM",
            "serial_number":"EXAMPLE-001","calibration_status":"unknown"
        }]
        record["test_conditions"] = [{
            "id":"UNPOWERED","board_power_state":"unpowered_disconnected",
            "description":"USB, external supply and battery disconnected"
        }]
        record["pad_inventory"][0]["status"] = "measured"
        record["pad_inventory"][0]["continuity_checks"] = [{
            "outcome":"not_accessible","reason":"The SoC endpoint is not accessible"
        }]
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("cannot contain only not_accessible" in error for error in errors))

    def test_measured_continuity_requires_traceable_provenance(self) -> None:
        record = copy.deepcopy(self.template)
        record["instruments"] = [{
            "id":"DMM1","type":"multimeter","manufacturer":"Example","model":"DMM",
            "serial_number":"EXAMPLE-001","calibration_status":"unknown"
        }]
        record["test_conditions"] = [{
            "id":"UNPOWERED","board_power_state":"unpowered_disconnected",
            "description":"USB, external supply and battery disconnected; board discharged",
            "ambient_temperature_c":23.0
        }]
        record["pad_inventory"][0]["status"] = "measured"
        record["pad_inventory"][0]["continuity_checks"] = [{
            "outcome":"continuity",
            "expected_relationship":"direct continuity to the identified U1.3 net",
            "basis":"source/board inspection reference to be cited in the completed unit record",
            "probe_points":["outer-left-01 exposed copper","identified component pin U1.3"],
            "raw_reading":"0.4 ohm",
            "resistance_ohms":0.4,
            "instrument_ref":"DMM1",
            "condition_ref":"UNPOWERED",
            "measured_utc":"2026-12-02T20:00:00Z",
            "evidence_refs":["evidence/unit-001/continuity/pad-outer-left-01.jpg"]
        }]
        self.assertEqual(validate_record(record, self.pinout), [])
        record["pad_inventory"][0]["continuity_checks"][0]["instrument_ref"] = "UNKNOWN"
        self.assertTrue(any("instrument_ref does not resolve" in error for error in validate_record(record, self.pinout)))


if __name__ == "__main__":
    unittest.main()
