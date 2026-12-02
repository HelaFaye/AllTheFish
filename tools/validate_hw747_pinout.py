#!/usr/bin/env python3
"""Validate the ESP32-S3 SuperMini HW-747 V0.0.2 pin inventory.

This checks the recorded physical inventory and mirrored underside views.
It does not validate electrical limits, board routing, or the BAT jumper.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINOUT = ROOT / "hardware" / "boards" / "hw-747-v0.0.2" / "pinout.json"

EXPECTED_OUTER_LEFT = [43, 44, 1, 2, 3, 4, 5, 6, 7]
EXPECTED_OUTER_RIGHT_GPIO = [13, 12, 11, 10, 9, 8]
EXPECTED_UNDERSIDE_LEFT = [34, 33, 21, 18, 17, 16, 15, 14]
EXPECTED_UNDERSIDE_MIDDLE = [38, 37, 36, 35]
EXPECTED_UNDERSIDE_RIGHT = [48, 47, 46, 45, 42, 41, 40, 39]
EXPECTED_EXPOSED = {
    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 21,
    33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48,
}


def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    try:
        data = json.loads(PINOUT.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot load {PINOUT}: {exc}")

    board = data["board"]
    if board["pcb_marking"] != "HW-747" or board["pcb_revision"] != "V0.0.2":
        fail("board identity does not match HW-747 V0.0.2")
    if board["soc"] != "ESP32-S3FH4R2":
        fail("SoC does not match ESP32-S3FH4R2")
    memory = board["integrated_memory"]
    if memory["flash"]["capacity_mb"] != 4 or memory["psram"]["capacity_mb"] != 2:
        fail("integrated memory must be recorded as 4 MB flash + 2 MB PSRAM")

    outer = data["views"]["outer_castellated"]
    if outer["orientation"] != "component_side_top_view_usb_c_at_top":
        fail("outer-header viewing orientation is not explicit/correct")
    left = [pin["gpio"] for pin in outer["left_top_to_bottom"]]
    if left != EXPECTED_OUTER_LEFT:
        fail(f"outer left column mismatch: {left}")
    right = outer["right_top_to_bottom"]
    right_gpio = [pin["gpio"] for pin in right if "gpio" in pin]
    if right_gpio != EXPECTED_OUTER_RIGHT_GPIO:
        fail(f"outer right GPIO order mismatch: {right_gpio}")
    if len(outer["left_top_to_bottom"]) + len(right) != 18:
        fail("outer castellated inventory must contain 18 pads")

    underside = data["views"]["underside_solder_pads"]
    if underside["orientation"] != "back_view_usb_c_at_top":
        fail("underside back-view orientation is not explicit/correct")
    cols = underside["columns_left_to_right"]
    if cols["left_inner_top_to_bottom"] != EXPECTED_UNDERSIDE_LEFT:
        fail("underside left column mismatch")
    if cols["middle_top_to_bottom"] != EXPECTED_UNDERSIDE_MIDDLE:
        fail("underside middle column mismatch")
    if cols["right_inner_top_to_bottom"] != EXPECTED_UNDERSIDE_RIGHT:
        fail("underside right column mismatch")

    through = underside["alternate_orientation"]
    if through["mirror_horizontal"] is not True:
        fail("through-board view must explicitly state horizontal mirroring")
    through_cols = through["columns_left_to_right"]
    if through_cols["left_inner_top_to_bottom"] != EXPECTED_UNDERSIDE_RIGHT:
        fail("through-board left column must mirror the back-view right column")
    if through_cols["middle_top_to_bottom"] != EXPECTED_UNDERSIDE_MIDDLE:
        fail("through-board middle column must stay in the center")
    if through_cols["right_inner_top_to_bottom"] != EXPECTED_UNDERSIDE_LEFT:
        fail("through-board right column must mirror the back-view left column")

    outer_gpio = left + right_gpio
    underside_gpio = (
        cols["left_inner_top_to_bottom"]
        + cols["middle_top_to_bottom"]
        + cols["right_inner_top_to_bottom"]
    )
    all_gpio = outer_gpio + underside_gpio
    if len(all_gpio) != 35:
        fail(f"expected 35 exposed GPIO pads, got {len(all_gpio)}")
    if len(set(all_gpio)) != len(all_gpio):
        fail("duplicate GPIO found in physical pad inventory")
    if set(all_gpio) != EXPECTED_EXPOSED:
        missing = sorted(EXPECTED_EXPOSED - set(all_gpio))
        extra = sorted(set(all_gpio) - EXPECTED_EXPOSED)
        fail(f"exposed GPIO set mismatch; missing={missing}, extra={extra}")

    if data["electrical_constraints"]["strapping_gpios"] != [0, 3, 45, 46]:
        fail("strapping GPIO list changed unexpectedly")
    if data["board_connections"]["onboard_ws2812_gpio"] != 48:
        fail("onboard WS2812 pin must remain GPIO48 in this board profile")
    if data["board_connections"]["battery"]["positive_pad"] != "B+":
        fail("battery positive pad must be B+")
    if data["board_connections"]["battery"]["negative_pad"] != "B-":
        fail("battery negative pad must be B-")

    print("PASS: HW-747 V0.0.2 pin inventory")
    print("PASS: 18 outer castellated pads (15 GPIO + 3 power/ground)")
    print("PASS: 20 underside GPIO pads")
    print("PASS: 35 unique exposed GPIOs")
    print("PASS: underside view and through-board mirror mapping")
    print("NOTE: BAT/charge-current jumper and power limits still require hardware verification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
