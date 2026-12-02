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


    def test_continuity_measurement_requires_unpowered_condition(self) -> None:
        record = copy.deepcopy(self.template)
        record["instruments"] = [{
            "id":"DMM1","type":"multimeter","manufacturer":"Example","model":"DMM",
            "serial_number":"EXAMPLE-001","calibration_status":"unknown"
        }]
        record["test_conditions"] = [{
            "id":"POWERED","board_power_state":"usb_powered",
            "description":"Connected to USB"
        }]
        record["pad_inventory"][0]["status"] = "measured"
        record["pad_inventory"][0]["continuity_checks"] = [{
            "outcome":"continuity",
            "expected_relationship":"direct continuity to a known ground plane",
            "basis":"copper reference documented in the unit evidence",
            "probe_points":["outer-left-01 copper","known ground test point"],
            "raw_reading":"0.2 ohm",
            "resistance_ohms":0.2,
            "instrument_ref":"DMM1",
            "condition_ref":"POWERED",
            "measured_utc":"2026-12-02T20:00:00Z",
            "evidence_refs":["evidence/unit-001/pad.jpg"]
        }]
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("requires an unpowered_disconnected condition" in error for error in errors))

    def test_photo_hash_is_required_for_original(self) -> None:
        record = copy.deepcopy(self.template)
        record["photo_evidence"][0]["original_path"] = "evidence/unit-001/front.jpg"
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("requires a 64-character SHA-256" in error for error in errors))

    def test_rail_complete_requires_all_three_domains(self) -> None:
        record = copy.deepcopy(self.template)
        record["rail_measurements"]["status"] = "complete"
        self.assertTrue(any("requires entries for 5V, 3V3 and battery_domain" in error for error in validate_record(record, self.pinout)))

    def test_measured_reset_strap_requires_observation(self) -> None:
        record = copy.deepcopy(self.template)
        record["reset_straps"][0]["status"] = "measured"
        self.assertTrue(any("GPIO0: measured status requires" in error for error in validate_record(record, self.pinout)))

    def test_identified_charger_requires_authoritative_datasheet_fields(self) -> None:
        record = copy.deepcopy(self.template)
        record["charger_ic"]["status"] = "identified"
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("identified charger_ic requires exact_part_number" in error for error in errors))
        self.assertTrue(any("manufacturer datasheet URL" in error for error in errors))

    def test_mapped_power_tree_requires_verified_paths_and_diagram(self) -> None:
        record = copy.deepcopy(self.template)
        record["power_tree"]["status"] = "mapped"
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("requires a safe relative diagram_path" in error for error in errors))
        self.assertTrue(any("requires components and paths" in error for error in errors))


    def test_continuity_requires_evidence_reference(self) -> None:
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
            "outcome":"continuity",
            "expected_relationship":"direct continuity to the identified ground plane",
            "basis":"board trace observation documented in the unit evidence",
            "probe_points":["outer-left-01 copper","identified ground test point"],
            "raw_reading":"0.2 ohm",
            "resistance_ohms":0.2,
            "instrument_ref":"DMM1",
            "condition_ref":"UNPOWERED",
            "measured_utc":"2026-12-02T20:00:00Z",
            "evidence_refs":[]
        }]
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("at least one evidence reference" in error for error in errors))

    def test_malformed_required_domains_do_not_crash(self) -> None:
        record = copy.deepcopy(self.template)
        record["rail_measurements"]["required_domains"] = [[]]
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("required_domains must be exactly" in error for error in errors))

    def test_invalid_boot_button_state_is_rejected(self) -> None:
        record = copy.deepcopy(self.template)
        record["reset_straps"][0]["status"] = "measured"
        record["reset_straps"][0]["observations"] = [{
            "reset_event":"power_on_reset","boot_button_state":[],
            "voltage_raw":"0.1 V","voltage_v":0.1,"logic_level":"low",
            "probe_configuration":"10x passive probe",
            "probe_loading_note":"high impedance",
            "instrument_ref":"SCOPE1","condition_ref":"USB_BOOT",
            "measured_utc":"2026-12-02T20:00:00Z",
            "evidence_refs":["evidence/unit-001/gpio0.csv"]
        }]
        record["instruments"] = [{
            "id":"SCOPE1","type":"oscilloscope","manufacturer":"Example","model":"Scope",
            "serial_number":"SCOPE-001","calibration_status":"unknown"
        }]
        record["test_conditions"] = [{
            "id":"USB_BOOT","board_power_state":"usb_powered","description":"USB powered reset"
        }]
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("boot_button_state is invalid" in error for error in errors))

    def test_blank_record_cannot_claim_physical_qualification(self) -> None:
        record = copy.deepcopy(self.template)
        record["physical_qualification_status"] = "QUALIFIED"
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("QUALIFIED requires record_status=reviewed" in error for error in errors))
        self.assertTrue(any("QUALIFIED requires measured GPIO0/3/45/46" in error for error in errors))

    def test_reviewed_record_requires_operator_identity(self) -> None:
        record = copy.deepcopy(self.template)
        record["record_status"] = "reviewed"
        record["review"] = {
            "reviewer": "Independent Reviewer",
            "reviewed_utc": "2026-12-02T21:00:00Z",
            "disposition": "approved",
            "comments": []
        }
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("requires a named operator" in error for error in errors))

    def test_operator_cannot_self_approve_phase_a_record(self) -> None:
        record = copy.deepcopy(self.template)
        record["operator"] = "Engineer A"
        record["record_status"] = "reviewed"
        record["review"] = {
            "reviewer": " engineer a ",
            "reviewed_utc": "2026-12-02T21:00:00Z",
            "disposition": "approved",
            "comments": []
        }
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("reviewer must be different from operator" in error for error in errors))


    def test_absolute_and_parent_traversal_evidence_paths_are_rejected(self) -> None:
        record = copy.deepcopy(self.template)
        record["photo_evidence"][0]["original_path"] = "../outside/front.jpg"
        record["photo_evidence"][0]["sha256"] = "a" * 64
        errors = validate_record(record, self.pinout)
        self.assertTrue(any("safe relative path" in error for error in errors))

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
