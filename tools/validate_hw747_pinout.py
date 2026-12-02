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
EXPECTED_OUTER_LEFT_LABELS = ["TX", "RX", "1", "2", "3", "4", "5", "6", "7"]
EXPECTED_OUTER_RIGHT_GPIO = [13, 12, 11, 10, 9, 8]
EXPECTED_OUTER_RIGHT_LABELS = ["5V", "GND", "3V3", "13", "12", "11", "10", "9", "8"]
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

    try:
        board = data["board"]
        outer = data["views"]["outer_castellated"]
        underside = data["views"]["underside_solder_pads"]
        electrical = data["electrical_constraints"]
        connections = data["board_connections"]
        battery = connections["battery"]
    except KeyError as exc:
        fail(f"missing required inventory field: {exc}")

    if board["pcb_marking"] != "HW-747" or board["pcb_revision"] != "V0.0.2":
        fail("board identity does not match HW-747 V0.0.2")
    if board["soc"] != "ESP32-S3FH4R2":
        fail("SoC does not match ESP32-S3FH4R2")
    memory = board["integrated_memory"]
    if memory["flash"]["capacity_mb"] != 4 or memory["psram"]["capacity_mb"] != 2:
        fail("integrated memory must be recorded as 4 MB flash + 2 MB PSRAM")

    if outer["orientation"] != "component_side_top_view_usb_c_at_top":
        fail("outer-header viewing orientation is not explicit/correct")
    left_pads = outer["left_top_to_bottom"]
    right_pads = outer["right_top_to_bottom"]
    left = [pin["gpio"] for pin in left_pads]
    right_labels = [pin["label"] for pin in right_pads]
    right_gpio = [pin["gpio"] for pin in right_pads if "gpio" in pin]
    left_labels = [pin["label"] for pin in left_pads]
    if left != EXPECTED_OUTER_LEFT or left_labels != EXPECTED_OUTER_LEFT_LABELS:
        fail(f"outer left column mismatch: labels={left_labels}, GPIOs={left}")
    if right_labels != EXPECTED_OUTER_RIGHT_LABELS:
        fail(f"outer right pad order mismatch: {right_labels}")
    if right_gpio != EXPECTED_OUTER_RIGHT_GPIO:
        fail(f"outer right GPIO order mismatch: {right_gpio}")
    if [pin.get("kind") for pin in right_pads[:3]] != ["power", "ground", "power"]:
        fail("outer right power/ground pad classification mismatch")
    if len(left_pads) + len(right_pads) != 18:
        fail("outer castellated inventory must contain 18 pads")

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
    if through["orientation"] != "component_side_top_down_through_board_usb_c_at_top":
        fail("alternate viewing orientation is not explicit/correct")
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
    if len(underside_gpio) != 20:
        fail(f"expected 20 underside GPIO pads, got {len(underside_gpio)}")
    all_gpio = outer_gpio + underside_gpio
    if len(all_gpio) != 35:
        fail(f"expected 35 exposed GPIO pads, got {len(all_gpio)}")
    if len(set(all_gpio)) != len(all_gpio):
        fail("duplicate GPIO found in physical pad inventory")
    if set(all_gpio) != EXPECTED_EXPOSED:
        missing = sorted(EXPECTED_EXPOSED - set(all_gpio))
        extra = sorted(set(all_gpio) - EXPECTED_EXPOSED)
        fail(f"exposed GPIO set mismatch; missing={missing}, extra={extra}")

    if electrical["strapping_gpios"] != [0, 3, 45, 46]:
        fail("strapping GPIO list changed unexpectedly")
    if electrical.get("gpio46_capability") != "input/output":
        fail("GPIO46 must be recorded as input/output-capable; it remains a reset strapping pin")
    if electrical["native_usb_gpios"] != [19, 20]:
        fail("native USB GPIOs must remain 19/20")
    if connections["onboard_ws2812_gpio"] != 48:
        fail("onboard WS2812 pin must remain GPIO48 in this board profile")
    logic = connections["logic"]
    uart_tx = logic["uart0_tx"]
    if logic["gpio_logic_voltage"] != "3.3V" or logic["gpio_5v_tolerant"] is not False:
        fail("ESP32-S3 GPIO logic must be recorded as 3.3V and not 5V tolerant")
    if uart_tx["gpio"] != 43 or uart_tx["logic_voltage"] != "3.3V CMOS" or uart_tx["is_5v_logic"] is not False:
        fail("TX/GPIO43 must be recorded as 3.3V CMOS, not 5V logic")
    if logic["uart0_rx"]["gpio"] != 44 or logic["uart0_rx"]["is_5v_tolerant"] is not False:
        fail("RX/GPIO44 must be recorded as a non-5V-tolerant 3.3V input")
    if battery["positive_pad"] != "B+" or battery["negative_pad"] != "B-":
        fail("battery terminal pad names must remain B+ and B-")
    if "possible charge-current selection jumper" not in battery["top_side_bat_marking"]:
        fail("ambiguous BAT marking must remain documented as a jumper pending meter verification")

    print("PASS: HW-747 V0.0.2 pin inventory")
    print("PASS: 18 outer castellated pads in the stated order")
    print("PASS: 20 underside GPIO pads in the stated order")
    print("PASS: 35 unique exposed GPIOs")
    print("PASS: underside view and through-board mirror mapping")
    print("PASS: boot, USB, WS2812 and battery-pad metadata")
    print("PASS: GPIO46 input/output capability with reset-strap caution")
    print("NOTE: BAT/charge-current jumper and power limits still require hardware verification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
