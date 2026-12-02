#!/usr/bin/env python3
"""Validate the HW-747 Phase A physical-evidence record structure.

This validates inventory identity and provenance fields only. It does not
interpret readings, establish electrical safety, or qualify physical hardware.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PINOUT = ROOT / "hardware/boards/hw-747-v0.0.2/pinout.json"
DEFAULT_RECORD = (
    ROOT / "hardware/qualification/hw-747-v0.0.2/phase-a/"
    "phase-a-record.template.json"
)
PAD_STATUSES = {"not_tested", "measured", "unresolved"}
CHECK_OUTCOMES = {"continuity", "open", "ambiguous", "not_accessible"}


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
        rows.append(
            {
                "pad_id": pad_id,
                "view": view,
                "position": position,
                "inventory_label": label,
                "inventory_gpio": gpio,
                "inventory_kind": kind,
            }
        )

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


def _is_utc_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _validate_continuity_check(
    check: dict[str, Any],
    instrument_ids: set[str],
    condition_ids: set[str],
    context: str,
) -> list[str]:
    errors: list[str] = []
    outcome = check.get("outcome")
    if outcome not in CHECK_OUTCOMES:
        errors.append(f"{context}: invalid outcome {outcome!r}")
        return errors
    if outcome == "not_accessible":
        if not isinstance(check.get("reason"), str) or not check["reason"].strip():
            errors.append(f"{context}: not_accessible requires a reason")
        return errors

    points = check.get("probe_points")
    if (
        not isinstance(points, list)
        or len(points) != 2
        or any(not isinstance(point, str) or not point.strip() for point in points)
    ):
        errors.append(f"{context}: two named physical probe_points are required")
    if check.get("instrument_ref") not in instrument_ids:
        errors.append(f"{context}: instrument_ref does not resolve to instruments[].id")
    if check.get("condition_ref") not in condition_ids:
        errors.append(f"{context}: condition_ref does not resolve to test_conditions[].id")
    if not isinstance(check.get("raw_reading"), str) or not check["raw_reading"].strip():
        errors.append(f"{context}: raw_reading must preserve the instrument display")
    if not _is_utc_timestamp(check.get("measured_utc")):
        errors.append(f"{context}: measured_utc must be ISO-8601 with a timezone")
    resistance = check.get("resistance_ohms")
    if resistance is not None and (
        isinstance(resistance, bool)
        or not isinstance(resistance, (int, float))
        or not math.isfinite(float(resistance))
        or resistance < 0
    ):
        errors.append(f"{context}: resistance_ohms must be a non-negative number or null")
    refs = check.get("evidence_refs", [])
    if not isinstance(refs, list) or any(not isinstance(ref, str) for ref in refs):
        errors.append(f"{context}: evidence_refs must be an array of relative path strings")
    return errors


def validate_record(record: dict[str, Any], pinout: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if record.get("record_schema_version") != 1:
        errors.append("record_schema_version must be 1")
    board = record.get("board", {})
    if board.get("profile") != "HW-747 V0.0.2 / ESP32-S3FH4R2":
        errors.append("board.profile does not match the HW-747 V0.0.2 profile")
    source = record.get("source_inventory", {})
    if source.get("path") != "hardware/boards/hw-747-v0.0.2/pinout.json":
        errors.append("source_inventory.path must reference the canonical pinout.json")

    expected = expected_pad_inventory(pinout)
    actual = record.get("pad_inventory")
    if not isinstance(actual, list):
        return errors + ["pad_inventory must be an array"]
    actual_ids = [pad.get("pad_id") if isinstance(pad, dict) else None for pad in actual]
    if len(actual_ids) != len(set(actual_ids)):
        errors.append("pad_inventory contains duplicate or invalid pad_id values")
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

    instruments = record.get("instruments", [])
    conditions = record.get("test_conditions", [])
    if not isinstance(instruments, list) or not isinstance(conditions, list):
        errors.append("instruments and test_conditions must be arrays")
        instruments, conditions = [], []
    instrument_ids = {
        item.get("id") for item in instruments
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    condition_ids = {
        item.get("id") for item in conditions
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }

    for pad_id, expected_pad in expected_by_id.items():
        pad = actual_by_id.get(pad_id)
        if pad is None:
            continue
        for field, expected_value in expected_pad.items():
            if pad.get(field) != expected_value:
                errors.append(
                    f"{pad_id}: {field} must match canonical inventory "
                    f"({expected_value!r})"
                )
        status = pad.get("status")
        if status not in PAD_STATUSES:
            errors.append(f"{pad_id}: status must be one of {sorted(PAD_STATUSES)}")
        checks = pad.get("continuity_checks", [])
        if not isinstance(checks, list):
            errors.append(f"{pad_id}: continuity_checks must be an array")
            continue
        if status == "measured" and not checks:
            errors.append(f"{pad_id}: measured status requires at least one continuity check")
        if status == "not_tested" and checks:
            errors.append(f"{pad_id}: not_tested status cannot contain recorded checks")
        if status == "unresolved" and not (
            isinstance(pad.get("reason"), str) and pad["reason"].strip()
        ):
            errors.append(f"{pad_id}: unresolved status requires a reason")
        for index, check in enumerate(checks):
            if not isinstance(check, dict):
                errors.append(f"{pad_id}: continuity check {index} must be an object")
                continue
            errors.extend(
                _validate_continuity_check(
                    check, instrument_ids, condition_ids, f"{pad_id} check {index}"
                )
            )

    straps = record.get("reset_straps", [])
    if not isinstance(straps, list) or [item.get("gpio") for item in straps if isinstance(item, dict)] != [0, 3, 45, 46]:
        errors.append("reset_straps must cover GPIO0, GPIO3, GPIO45 and GPIO46 in order")

    bat = record.get("bat_marking", {})
    if bat.get("status") not in PAD_STATUSES:
        errors.append("bat_marking.status is invalid")
    if bat.get("no_bridging_authorized") is not True:
        errors.append("bat_marking.no_bridging_authorized must remain true")
    if bat.get("status") == "unresolved" and not (
        isinstance(bat.get("reason"), str) and bat["reason"].strip()
    ):
        errors.append("unresolved BAT marking requires a reason")
    bat_checks = bat.get("continuity_checks", [])
    if not isinstance(bat_checks, list):
        errors.append("bat_marking.continuity_checks must be an array")
    else:
        if bat.get("status") == "measured" and not bat_checks:
            errors.append("measured BAT marking requires continuity checks")
        for index, check in enumerate(bat_checks):
            if isinstance(check, dict):
                errors.extend(
                    _validate_continuity_check(
                        check, instrument_ids, condition_ids, f"BAT check {index}"
                    )
                )
            else:
                errors.append(f"BAT check {index} must be an object")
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
