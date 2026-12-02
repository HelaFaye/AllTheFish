#!/usr/bin/env python3
"""Validate HW-747 Phase A evidence-record structure and provenance.

This is a record-integrity gate only. It cannot confirm physical measurements,
interpret electrical correctness, establish safe limits, or qualify hardware.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime
from pathlib import PurePosixPath, Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PINOUT = ROOT / "hardware/boards/hw-747-v0.0.2/pinout.json"
DEFAULT_RECORD = (
    ROOT / "hardware/qualification/hw-747-v0.0.2/phase-a/"
    "phase-a-record.template.json"
)

PAD_STATUSES = {"not_tested", "measured", "unresolved"}
CHECK_OUTCOMES = {"continuity", "open", "ambiguous", "not_accessible"}
RECORD_STATUSES = {"not_started", "in_progress", "ready_for_review", "reviewed"}
PHYSICAL_STATUSES = {"NOT_QUALIFIED", "QUALIFICATION_IN_PROGRESS", "QUALIFIED"}
POWER_STATES = {
    "unpowered_disconnected", "usb_powered", "battery_powered",
    "bench_supply_powered", "other",
}
INSTRUMENT_CALIBRATION = {
    "in_calibration", "out_of_calibration", "not_calibrated", "unknown", "not_applicable",
}
PHOTO_KINDS = {"front", "back", "bat_marking_closeup", "charger_ic_closeup"}
RAIL_DOMAINS = {"5V", "3V3", "battery_domain"}
LOGIC_LEVELS = {"low", "high", "transitioning", "unknown"}
BOOT_BUTTON_STATES = {"pressed", "released", "unknown", "not_applicable"}
CHECK_ASSESSMENTS = {"matches_expectation", "deviates_from_expectation", "inconclusive"}
STRAP_STATUSES = PAD_STATUSES
HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _finite_number(value: Any, *, minimum: float | None = None) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    if not math.isfinite(float(value)):
        return False
    return minimum is None or value >= minimum


def _is_timestamp(value: Any) -> bool:
    if not _text(value):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _relative_path(value: Any) -> bool:
    if not _text(value) or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts


def _validate_refs(value: Any, context: str, *, require_one: bool = False) -> list[str]:
    errors: list[str] = []
    if not isinstance(value, list):
        return [f"{context}: evidence_refs must be an array"]
    if require_one and not value:
        errors.append(f"{context}: at least one evidence reference is required")
    for index, ref in enumerate(value):
        if not _relative_path(ref):
            errors.append(f"{context}: evidence_refs[{index}] must be a safe relative path")
    return errors


def expected_pad_inventory(pinout: dict[str, Any]) -> list[dict[str, Any]]:
    """Build the canonical 38 physical pad positions from pinout.json."""
    rows: list[dict[str, Any]] = []

    def add(
        pad_id: str,
        view: str,
        position: str,
        label: str,
        gpio: int | None,
        kind: str,
    ) -> None:
        rows.append({
            "pad_id": pad_id,
            "view": view,
            "position": position,
            "inventory_label": label,
            "inventory_gpio": gpio,
            "inventory_kind": kind,
        })

    outer = pinout["views"]["outer_castellated"]
    for side, key in (
        ("left", "left_top_to_bottom"),
        ("right", "right_top_to_bottom"),
    ):
        for index, item in enumerate(outer[key], start=1):
            gpio = item.get("gpio")
            add(
                f"outer-{side}-{index:02d}",
                "component_side_usb_c_at_top",
                f"{key}[{index}]",
                str(item["label"]),
                gpio,
                item.get("kind", "gpio" if gpio is not None else "unknown"),
            )

    underside = pinout["views"]["underside_solder_pads"]
    for key, values in underside["columns_left_to_right"].items():
        column = key.removesuffix("_top_to_bottom")
        for index, gpio in enumerate(values, start=1):
            add(
                f"underside-{column}-{index:02d}",
                "back_view_usb_c_at_top",
                f"{key}[{index}]",
                f"GPIO{gpio}",
                gpio,
                "gpio",
            )
    return rows


def _validate_continuity_check(
    check: dict[str, Any],
    instrument_ids: set[str],
    condition_states: dict[str, str],
    context: str,
) -> list[str]:
    errors: list[str] = []
    outcome = check.get("outcome")
    if not isinstance(outcome, str) or outcome not in CHECK_OUTCOMES:
        return [f"{context}: invalid outcome {outcome!r}"]

    if outcome == "not_accessible":
        if not _text(check.get("reason")):
            errors.append(f"{context}: not_accessible requires a reason")
        return errors

    if not _text(check.get("expected_relationship")):
        errors.append(f"{context}: expected_relationship must state the expected connection/open condition")
    if not _text(check.get("basis")):
        errors.append(f"{context}: basis must identify the source or physical observation for the expectation")

    points = check.get("probe_points")
    if (
        not isinstance(points, list)
        or len(points) != 2
        or any(not _text(point) for point in points)
        or (isinstance(points, list) and len(points) == 2 and points[0] == points[1])
    ):
        errors.append(f"{context}: two distinct named physical probe_points are required")

    instrument_ref = check.get("instrument_ref")
    if not isinstance(instrument_ref, str) or instrument_ref not in instrument_ids:
        errors.append(f"{context}: instrument_ref does not resolve to instruments[].id")

    condition_ref = check.get("condition_ref")
    if not isinstance(condition_ref, str) or condition_ref not in condition_states:
        errors.append(f"{context}: condition_ref does not resolve to test_conditions[].id")
    elif condition_states[condition_ref] != "unpowered_disconnected":
        errors.append(f"{context}: resistance/continuity testing requires an unpowered_disconnected condition")

    if not _text(check.get("raw_reading")):
        errors.append(f"{context}: raw_reading must preserve the instrument display")
    if not _is_timestamp(check.get("measured_utc")):
        errors.append(f"{context}: measured_utc must be ISO-8601 with a timezone")

    resistance = check.get("resistance_ohms")
    if resistance is not None and not _finite_number(resistance, minimum=0):
        errors.append(f"{context}: resistance_ohms must be a finite non-negative number or null")
    errors.extend(_validate_refs(check.get("evidence_refs", []), context, require_one=True))
    assessment = check.get("assessment")
    if assessment is not None and (
        not isinstance(assessment, str) or assessment not in CHECK_ASSESSMENTS
    ):
        errors.append(f"{context}: assessment is invalid")
    if outcome == "ambiguous" and assessment == "matches_expectation":
        errors.append(f"{context}: ambiguous outcome cannot be assessed as matching expectation")
    return errors


def _validate_instruments_and_conditions(
    record: dict[str, Any],
) -> tuple[list[str], set[str], dict[str, str]]:
    errors: list[str] = []
    instruments = record.get("instruments", [])
    conditions = record.get("test_conditions", [])
    if not isinstance(instruments, list):
        errors.append("instruments must be an array")
        instruments = []
    if not isinstance(conditions, list):
        errors.append("test_conditions must be an array")
        conditions = []

    instrument_ids: set[str] = set()
    for index, instrument in enumerate(instruments):
        if not isinstance(instrument, dict):
            errors.append(f"instruments[{index}] must be an object")
            continue
        instrument_id = instrument.get("id")
        if not _text(instrument_id):
            errors.append(f"instruments[{index}].id must be a non-empty string")
            continue
        if instrument_id in instrument_ids:
            errors.append(f"duplicate instrument id: {instrument_id}")
        instrument_ids.add(instrument_id)
        for field in ("type", "manufacturer", "model", "serial_number"):
            if not _text(instrument.get(field)):
                errors.append(f"instrument {instrument_id}: {field} is required")
        calibration_status = instrument.get("calibration_status")
        if not isinstance(calibration_status, str) or calibration_status not in INSTRUMENT_CALIBRATION:
            errors.append(f"instrument {instrument_id}: invalid calibration_status")
        due = instrument.get("calibration_due_utc")
        if due is not None and not _is_timestamp(due):
            errors.append(f"instrument {instrument_id}: calibration_due_utc must include a timezone")

    condition_states: dict[str, str] = {}
    for index, condition in enumerate(conditions):
        if not isinstance(condition, dict):
            errors.append(f"test_conditions[{index}] must be an object")
            continue
        condition_id = condition.get("id")
        if not _text(condition_id):
            errors.append(f"test_conditions[{index}].id must be a non-empty string")
            continue
        if condition_id in condition_states:
            errors.append(f"duplicate test condition id: {condition_id}")
        state = condition.get("board_power_state")
        if not isinstance(state, str) or state not in POWER_STATES:
            errors.append(f"test condition {condition_id}: invalid board_power_state")
        else:
            condition_states[condition_id] = state
        if not _text(condition.get("description")):
            errors.append(f"test condition {condition_id}: description is required")
        ambient = condition.get("ambient_temperature_c")
        if ambient is not None and not _finite_number(ambient):
            errors.append(f"test condition {condition_id}: ambient_temperature_c must be finite or null")
    return errors, instrument_ids, condition_states


def _validate_photo_evidence(record: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    photos = record.get("photo_evidence")
    if not isinstance(photos, list):
        return ["photo_evidence must be an array"]
    kinds: set[str] = set()
    for index, photo in enumerate(photos):
        if not isinstance(photo, dict):
            errors.append(f"photo_evidence[{index}] must be an object")
            continue
        kind = photo.get("kind")
        if not isinstance(kind, str) or kind not in PHOTO_KINDS:
            errors.append(f"photo_evidence[{index}]: invalid photo kind")
        elif kind in kinds:
            errors.append(f"photo_evidence contains duplicate kind: {kind}")
        else:
            kinds.add(kind)
        if not _text(photo.get("orientation")):
            errors.append(f"photo_evidence[{index}]: orientation is required")
        original = photo.get("original_path")
        annotated = photo.get("annotated_path")
        digest = photo.get("sha256")
        if original is not None and not _relative_path(original):
            errors.append(f"photo_evidence[{index}]: original_path must be a safe relative path")
        if annotated is not None and not _relative_path(annotated):
            errors.append(f"photo_evidence[{index}]: annotated_path must be a safe relative path")
        if annotated is not None and original is None:
            errors.append(f"photo_evidence[{index}]: annotated_path requires an original_path")
        if original is not None and (not isinstance(digest, str) or not HEX64.fullmatch(digest)):
            errors.append(f"photo_evidence[{index}]: original photo requires a 64-character SHA-256")
        if original is None and digest is not None:
            errors.append(f"photo_evidence[{index}]: sha256 cannot exist without original_path")
    missing = PHOTO_KINDS - kinds
    if missing:
        errors.append(f"photo_evidence is missing required kinds: {', '.join(sorted(missing))}")
    return errors


def _validate_charger(charger: Any, photo_paths: set[str]) -> list[str]:
    if not isinstance(charger, dict):
        return ["charger_ic must be an object"]
    errors: list[str] = []
    status = charger.get("status")
    if not isinstance(status, str) or status not in {"not_identified", "identified", "unresolved"}:
        errors.append("charger_ic.status is invalid")
    if status == "identified":
        for field in ("raw_top_marking", "manufacturer", "exact_part_number", "datasheet_revision"):
            if not _text(charger.get(field)):
                errors.append(f"identified charger_ic requires {field}")
        url = charger.get("datasheet_url")
        if not isinstance(url, str) or not url.startswith(("https://", "http://")):
            errors.append("identified charger_ic requires an HTTP(S) manufacturer datasheet URL")
        photo_ref = charger.get("marking_photo_ref")
        if not isinstance(photo_ref, str) or photo_ref not in photo_paths:
            errors.append("identified charger_ic marking_photo_ref must reference a recorded photo")
    if status == "unresolved" and not _text(charger.get("reason")):
        errors.append("unresolved charger_ic requires a reason")
    observations = charger.get("programming_network_observations", [])
    if not isinstance(observations, list) or any(not _text(item) for item in observations):
        errors.append("charger_ic.programming_network_observations must be an array of non-empty observations")
    return errors


def _validate_power_tree(tree: Any) -> list[str]:
    if not isinstance(tree, dict):
        return ["power_tree must be an object"]
    errors: list[str] = []
    status = tree.get("status")
    if not isinstance(status, str) or status not in {"not_mapped", "partial", "mapped"}:
        errors.append("power_tree.status is invalid")
    components = tree.get("components", [])
    paths = tree.get("paths", [])
    if not isinstance(components, list):
        errors.append("power_tree.components must be an array")
        components = []
    if not isinstance(paths, list):
        errors.append("power_tree.paths must be an array")
        paths = []
    component_ids: set[str] = set()
    for index, component in enumerate(components):
        if not isinstance(component, dict):
            errors.append(f"power_tree.components[{index}] must be an object")
            continue
        component_id = component.get("id")
        if not _text(component_id):
            errors.append(f"power_tree.components[{index}].id is required")
            continue
        if component_id in component_ids:
            errors.append(f"duplicate power-tree component id: {component_id}")
        component_ids.add(component_id)
        if not _text(component.get("role")):
            errors.append(f"power-tree component {component_id}: role is required")
        if not _text(component.get("observed_marking")):
            errors.append(f"power-tree component {component_id}: observed_marking is required")
        refs = component.get("evidence_refs", [])
        errors.extend(_validate_refs(refs, f"power-tree component {component_id}"))

    path_states: list[str] = []
    for index, path in enumerate(paths):
        if not isinstance(path, dict):
            errors.append(f"power_tree.paths[{index}] must be an object")
            continue
        for field in ("source", "load", "relationship"):
            if not _text(path.get(field)):
                errors.append(f"power_tree.paths[{index}].{field} is required")
        path_status = path.get("status")
        if not isinstance(path_status, str) or path_status not in {"verified", "unverified", "contradicted"}:
            errors.append(f"power_tree.paths[{index}].status is invalid")
        else:
            path_states.append(path_status)
        errors.extend(_validate_refs(path.get("evidence_refs", []), f"power_tree.paths[{index}]"))

    if status == "partial" and not (components or paths):
        errors.append("partial power_tree requires at least one component or path observation")
    if status == "mapped":
        if not _relative_path(tree.get("diagram_path")):
            errors.append("mapped power_tree requires a safe relative diagram_path")
        if not components or not paths:
            errors.append("mapped power_tree requires components and paths")
        if path_states and any(state != "verified" for state in path_states):
            errors.append("mapped power_tree cannot contain unverified or contradicted paths")
    return errors


def _validate_rail_measurements(
    rails: Any,
    instrument_ids: set[str],
    condition_states: dict[str, str],
) -> list[str]:
    if not isinstance(rails, dict):
        return ["rail_measurements must be an object"]
    errors: list[str] = []
    status = rails.get("status")
    if not isinstance(status, str) or status not in {"not_started", "in_progress", "complete"}:
        errors.append("rail_measurements.status is invalid")
    required = rails.get("required_domains")
    if (
        not isinstance(required, list)
        or any(not isinstance(domain, str) for domain in required)
        or set(required) != RAIL_DOMAINS
    ):
        errors.append("rail_measurements.required_domains must be exactly 5V, 3V3 and battery_domain")
    entries = rails.get("entries", [])
    if not isinstance(entries, list):
        return errors + ["rail_measurements.entries must be an array"]
    entry_ids: set[str] = set()
    measured_domains: set[str] = set()
    for index, entry in enumerate(entries):
        context = f"rail_measurements.entries[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{context} must be an object")
            continue
        entry_id = entry.get("entry_id")
        if not _text(entry_id):
            errors.append(f"{context}.entry_id is required")
        elif entry_id in entry_ids:
            errors.append(f"duplicate rail measurement entry_id: {entry_id}")
        else:
            entry_ids.add(entry_id)
        domain = entry.get("domain")
        if not isinstance(domain, str) or domain not in RAIL_DOMAINS:
            errors.append(f"{context}.domain is invalid")
        else:
            measured_domains.add(domain)
        for field in ("source_description", "load_description", "voltage_raw", "current_raw", "temperature_location"):
            if not _text(entry.get(field)):
                errors.append(f"{context}.{field} is required")
        for field in ("voltage_v", "current_ma", "temperature_c", "duration_s"):
            if not _finite_number(entry.get(field), minimum=0):
                errors.append(f"{context}.{field} must be a finite non-negative number")
        source_limit = entry.get("source_current_limit_ma")
        if source_limit is not None and not _finite_number(source_limit, minimum=0):
            errors.append(f"{context}.source_current_limit_ma must be finite/non-negative or null")
        if not _is_timestamp(entry.get("measured_utc")):
            errors.append(f"{context}.measured_utc must include a timezone")
        instrument_ref = entry.get("instrument_ref")
        if not isinstance(instrument_ref, str) or instrument_ref not in instrument_ids:
            errors.append(f"{context}.instrument_ref does not resolve to instruments[].id")
        condition_ref = entry.get("condition_ref")
        if not isinstance(condition_ref, str) or condition_ref not in condition_states:
            errors.append(f"{context}.condition_ref does not resolve to test_conditions[].id")
        elif condition_states[condition_ref] == "unpowered_disconnected":
            errors.append(f"{context}: rail measurements require a powered test condition")
        errors.extend(_validate_refs(entry.get("evidence_refs", []), context, require_one=True))
    if status == "not_started" and entries:
        errors.append("not_started rail_measurements cannot contain entries")
    if status == "complete" and not RAIL_DOMAINS.issubset(measured_domains):
        errors.append("complete rail_measurements requires entries for 5V, 3V3 and battery_domain")
    return errors


def _validate_reset_straps(
    straps: Any,
    instrument_ids: set[str],
    condition_states: dict[str, str],
) -> list[str]:
    if not isinstance(straps, list):
        return ["reset_straps must be an array"]
    errors: list[str] = []
    found = [item.get("gpio") for item in straps if isinstance(item, dict)]
    if found != [0, 3, 45, 46]:
        errors.append("reset_straps must cover GPIO0, GPIO3, GPIO45 and GPIO46 in order")
    for index, strap in enumerate(straps):
        if not isinstance(strap, dict):
            errors.append(f"reset_straps[{index}] must be an object")
            continue
        gpio = strap.get("gpio")
        status = strap.get("status")
        if not isinstance(status, str) or status not in STRAP_STATUSES:
            errors.append(f"reset_straps[{index}] has invalid status")
        observations = strap.get("observations", [])
        if not isinstance(observations, list):
            errors.append(f"reset_straps[{index}].observations must be an array")
            continue
        if status == "measured" and not observations:
            errors.append(f"GPIO{gpio}: measured status requires at least one observation")
        if status == "not_tested" and observations:
            errors.append(f"GPIO{gpio}: not_tested cannot contain observations")
        if status == "unresolved" and not _text(strap.get("reason")):
            errors.append(f"GPIO{gpio}: unresolved status requires a reason")
        for obs_index, observation in enumerate(observations):
            context = f"GPIO{gpio} observation {obs_index}"
            if not isinstance(observation, dict):
                errors.append(f"{context} must be an object")
                continue
            for field in ("reset_event", "voltage_raw", "probe_configuration", "probe_loading_note"):
                if not _text(observation.get(field)):
                    errors.append(f"{context}.{field} is required")
            boot_state = observation.get("boot_button_state")
            if not isinstance(boot_state, str) or boot_state not in BOOT_BUTTON_STATES:
                errors.append(f"{context}.boot_button_state is invalid")
            if not _finite_number(observation.get("voltage_v")):
                errors.append(f"{context}.voltage_v must be a finite number")
            logic_level = observation.get("logic_level")
            if not isinstance(logic_level, str) or logic_level not in LOGIC_LEVELS:
                errors.append(f"{context}.logic_level is invalid")
            if not _is_timestamp(observation.get("measured_utc")):
                errors.append(f"{context}.measured_utc must include a timezone")
            instrument_ref = observation.get("instrument_ref")
            if not isinstance(instrument_ref, str) or instrument_ref not in instrument_ids:
                errors.append(f"{context}.instrument_ref does not resolve to instruments[].id")
            condition_ref = observation.get("condition_ref")
            if not isinstance(condition_ref, str) or condition_ref not in condition_states:
                errors.append(f"{context}.condition_ref does not resolve to test_conditions[].id")
            elif condition_states[condition_ref] == "unpowered_disconnected":
                errors.append(f"{context}: reset-strap observation requires a powered/reset condition")
            errors.extend(_validate_refs(observation.get("evidence_refs", []), context, require_one=True))
    return errors


def validate_record(record: dict[str, Any], pinout: dict[str, Any]) -> list[str]:
    if not isinstance(record, dict):
        return ["record root must be an object"]
    if not isinstance(pinout, dict):
        return ["pinout root must be an object"]
    errors: list[str] = []

    if record.get("record_schema_version") != 2:
        errors.append("record_schema_version must be 2")
    record_status = record.get("record_status")
    if not isinstance(record_status, str) or record_status not in RECORD_STATUSES:
        errors.append("record_status is invalid")
    physical_status = record.get("physical_qualification_status")
    if not isinstance(physical_status, str) or physical_status not in PHYSICAL_STATUSES:
        errors.append("physical_qualification_status is invalid")
    if record.get("created_utc") is not None and not _is_timestamp(record.get("created_utc")):
        errors.append("created_utc must be ISO-8601 with a timezone or null")

    board = record.get("board", {})
    if not isinstance(board, dict) or board.get("profile") != "HW-747 V0.0.2 / ESP32-S3FH4R2":
        errors.append("board.profile does not match the HW-747 V0.0.2 profile")
    if not isinstance(board, dict):
        board = {}
    source = record.get("source_inventory", {})
    if not isinstance(source, dict):
        errors.append("source_inventory must be an object")
        source = {}
    if source.get("path") != "hardware/boards/hw-747-v0.0.2/pinout.json":
        errors.append("source_inventory.path must reference the canonical pinout.json")
    if not isinstance(source.get("git_blob_sha"), str) or not HEX40.fullmatch(source["git_blob_sha"]):
        errors.append("source_inventory.git_blob_sha must be a 40-character Git blob SHA")

    errors.extend(_validate_photo_evidence(record))
    photo_paths: set[str] = set()
    for photo in record.get("photo_evidence", []) if isinstance(record.get("photo_evidence"), list) else []:
        if isinstance(photo, dict):
            for key in ("original_path", "annotated_path"):
                if isinstance(photo.get(key), str):
                    photo_paths.add(photo[key])

    meta_errors, instrument_ids, condition_states = _validate_instruments_and_conditions(record)
    errors.extend(meta_errors)

    try:
        expected = expected_pad_inventory(pinout)
    except (KeyError, TypeError, ValueError) as exc:
        return errors + [f"cannot derive canonical pad inventory: {exc}"]
    actual = record.get("pad_inventory")
    if not isinstance(actual, list):
        return errors + ["pad_inventory must be an array"]
    actual_ids = [pad.get("pad_id") if isinstance(pad, dict) else None for pad in actual]
    valid_actual_ids = [pad_id for pad_id in actual_ids if _text(pad_id)]
    if len(valid_actual_ids) != len(actual_ids):
        errors.append("pad_inventory contains a missing or invalid pad_id")
    if len(valid_actual_ids) != len(set(valid_actual_ids)):
        errors.append("pad_inventory contains duplicate pad_id values")
    expected_by_id = {pad["pad_id"]: pad for pad in expected}
    actual_by_id = {
        pad["pad_id"]: pad
        for pad in actual
        if isinstance(pad, dict) and isinstance(pad.get("pad_id"), str)
    }
    missing = sorted(set(expected_by_id) - set(actual_by_id))
    extra = sorted(set(actual_by_id) - set(expected_by_id))
    if missing:
        errors.append(f"pad_inventory is missing canonical pads: {', '.join(missing)}")
    if extra:
        errors.append(f"pad_inventory has unknown pads: {', '.join(extra)}")

    for pad_id, expected_pad in expected_by_id.items():
        pad = actual_by_id.get(pad_id)
        if pad is None:
            continue
        for field, expected_value in expected_pad.items():
            if pad.get(field) != expected_value:
                errors.append(f"{pad_id}: {field} must match canonical inventory ({expected_value!r})")
        status = pad.get("status")
        if not isinstance(status, str) or status not in PAD_STATUSES:
            errors.append(f"{pad_id}: status must be one of {sorted(PAD_STATUSES)}")
        checks = pad.get("continuity_checks", [])
        if not isinstance(checks, list):
            errors.append(f"{pad_id}: continuity_checks must be an array")
            continue
        if status == "measured" and not checks:
            errors.append(f"{pad_id}: measured status requires at least one continuity check")
        if status == "measured" and checks and all(
            isinstance(check, dict) and check.get("outcome") == "not_accessible"
            for check in checks
        ):
            errors.append(f"{pad_id}: measured status cannot contain only not_accessible checks")
        if status == "not_tested" and checks:
            errors.append(f"{pad_id}: not_tested status cannot contain recorded checks")
        if status == "unresolved" and not _text(pad.get("reason")):
            errors.append(f"{pad_id}: unresolved status requires a reason")
        for index, check in enumerate(checks):
            if not isinstance(check, dict):
                errors.append(f"{pad_id}: continuity check {index} must be an object")
                continue
            errors.extend(_validate_continuity_check(
                check, instrument_ids, condition_states, f"{pad_id} check {index}"
            ))

    bat = record.get("bat_marking", {})
    if not isinstance(bat, dict):
        errors.append("bat_marking must be an object")
        bat = {}
    bat_status = bat.get("status")
    if not isinstance(bat_status, str) or bat_status not in PAD_STATUSES:
        errors.append("bat_marking.status is invalid")
    if bat.get("no_bridging_authorized") is not True:
        errors.append("bat_marking.no_bridging_authorized must remain true")
    if bat_status == "unresolved" and not _text(bat.get("reason")):
        errors.append("unresolved BAT marking requires a reason")
    bat_checks = bat.get("continuity_checks", [])
    if not isinstance(bat_checks, list):
        errors.append("bat_marking.continuity_checks must be an array")
    else:
        if bat_status == "measured" and not bat_checks:
            errors.append("measured BAT marking requires continuity checks")
        if bat_status == "measured" and bat_checks and all(
            isinstance(check, dict) and check.get("outcome") == "not_accessible"
            for check in bat_checks
        ):
            errors.append("measured BAT marking cannot contain only not_accessible checks")
        if bat_status == "not_tested" and bat_checks:
            errors.append("not_tested BAT marking cannot contain continuity checks")
        for index, check in enumerate(bat_checks):
            if isinstance(check, dict):
                errors.extend(_validate_continuity_check(
                    check, instrument_ids, condition_states, f"BAT check {index}"
                ))
            else:
                errors.append(f"BAT check {index} must be an object")
    if bat_status == "measured":
        if not _text(bat.get("observed_marking")) or not _text(bat.get("physical_location")):
            errors.append("measured BAT marking requires observed_marking and physical_location")

    charger = record.get("charger_ic", {})
    errors.extend(_validate_charger(charger, photo_paths))
    power_tree = record.get("power_tree", {})
    errors.extend(_validate_power_tree(power_tree))
    rails = record.get("rail_measurements", {})
    errors.extend(_validate_rail_measurements(rails, instrument_ids, condition_states))
    straps = record.get("reset_straps", [])
    errors.extend(_validate_reset_straps(straps, instrument_ids, condition_states))

    findings = record.get("open_findings", [])
    if not isinstance(findings, list):
        errors.append("open_findings must be an array")
    elif any(not isinstance(item, dict) or not _text(item.get("description")) for item in findings):
        errors.append("open_findings entries must be objects with a description")

    review = record.get("review", {})
    if not isinstance(review, dict):
        errors.append("review must be an object")
        review = {}
    disposition = review.get("disposition")
    if not isinstance(disposition, str) or disposition not in {
        "not_reviewed", "approved", "rejected", "conditional"
    }:
        errors.append("review.disposition is invalid")
    if disposition != "not_reviewed":
        reviewer = review.get("reviewer")
        operator = record.get("operator")
        if not _text(reviewer) or not _is_timestamp(review.get("reviewed_utc")):
            errors.append("reviewed disposition requires reviewer and timezone-qualified reviewed_utc")
        if not _text(operator):
            errors.append("reviewed disposition requires a named operator to establish independent review")
        elif _text(reviewer) and operator.strip().casefold() == reviewer.strip().casefold():
            errors.append("reviewer must be different from operator; self-review is not independent")
    if record_status == "reviewed" and disposition == "not_reviewed":
        errors.append("record_status reviewed requires a non-not_reviewed disposition")

    if physical_status == "QUALIFIED":
        if record_status != "reviewed" or disposition != "approved":
            errors.append("QUALIFIED requires record_status=reviewed and review.disposition=approved")
        if not _text(board.get("unit_id")):
            errors.append("QUALIFIED requires board.unit_id")
        if not {"front", "back"}.issubset({
            photo.get("kind") for photo in record.get("photo_evidence", [])
            if isinstance(photo, dict) and _text(photo.get("original_path")) and
            isinstance(photo.get("sha256"), str) and HEX64.fullmatch(photo["sha256"])
        }):
            errors.append("QUALIFIED requires hashed original front and back photographs")
        if any(pad.get("status") != "measured" for pad in actual_by_id.values()):
            errors.append("QUALIFIED requires every canonical physical pad to be measured")
        for pad_id, pad in actual_by_id.items():
            checks = pad.get("continuity_checks", [])
            valid_checks = [
                check for check in checks
                if isinstance(check, dict) and check.get("outcome") != "not_accessible"
            ] if isinstance(checks, list) else []
            if not valid_checks or any(
                check.get("assessment") != "matches_expectation"
                for check in valid_checks
            ):
                errors.append(
                    f"QUALIFIED requires every measured pad check to be assessed as matching expectation: {pad_id}"
                )
        if bat_status != "measured":
            errors.append("QUALIFIED requires measured BAT marking observations")
        elif not isinstance(bat_checks, list) or not [
            check for check in bat_checks
            if isinstance(check, dict) and check.get("outcome") != "not_accessible"
        ] or any(
            check.get("assessment") != "matches_expectation"
            for check in bat_checks
            if isinstance(check, dict) and check.get("outcome") != "not_accessible"
        ):
            errors.append("QUALIFIED requires BAT continuity checks assessed as matching their stated expectations")
        if not isinstance(charger, dict) or charger.get("status") != "identified":
            errors.append("QUALIFIED requires identified charger IC and datasheet")
        if not isinstance(power_tree, dict) or power_tree.get("status") != "mapped":
            errors.append("QUALIFIED requires a mapped power tree")
        if not isinstance(rails, dict) or rails.get("status") != "complete":
            errors.append("QUALIFIED requires complete 5V/3V3/battery-domain measurements")
        if not isinstance(straps, list) or any(
            not isinstance(item, dict) or item.get("status") != "measured"
            for item in straps
        ):
            errors.append("QUALIFIED requires measured GPIO0/3/45/46 reset straps")
        if isinstance(findings, list) and findings:
            errors.append("QUALIFIED cannot retain open_findings")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, default=DEFAULT_RECORD)
    parser.add_argument("--pinout", type=Path, default=PINOUT)
    args = parser.parse_args()
    try:
        record = json.loads(args.record.read_text(encoding="utf-8"))
        pinout = json.loads(args.pinout.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read record or pinout: {exc}", file=sys.stderr)
        return 1
    errors = validate_record(record, pinout)
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    gpio_count = sum(pad["inventory_gpio"] is not None for pad in record["pad_inventory"])
    print(
        "PASS: Phase A record structure matches 38 canonical physical pads "
        f"({gpio_count} GPIO pads); no physical result is inferred"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
