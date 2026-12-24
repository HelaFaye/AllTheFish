#!/usr/bin/env python3
"""Compare the pinned EXI fixture's GPIO macros with the generated SP2 netlist.

The GPIO numbers are derived from the ESP32-S3 symbol in gen_schematic.py and the
connector/net table. Only the semantic mapping between fixture macro names and SP2 nets
is stated here (PIN_IN is the console's GC_OUT path, PIN_OUT is GC_IN).
"""
import argparse
import importlib.util
import json
from pathlib import Path

from fixture_contract import FixtureContract


ROOT = Path(__file__).resolve().parents[2]
SCHEMATIC = ROOT / "hardware" / "sp2-board" / "schematic"
MACRO_TO_NET = {
    "PIN_CS": "SP2_CS",
    "PIN_SCLK": "SP2_CLK",
    "PIN_IN": "SP2_GC_OUT",
    "PIN_OUT": "SP2_GC_IN",
    "PIN_INT": "SP2_INT",
}


def load_generator():
    path = SCHEMATIC / "gen_schematic.py"
    spec = importlib.util.spec_from_file_location("allthefish_gen_schematic", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import schematic generator: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate(fixture_path):
    contract = FixtureContract.from_path(fixture_path)
    generator = load_generator()
    nets = json.loads((SCHEMATIC / "nets.json").read_text(encoding="utf-8"))
    interface = json.loads(
        (SCHEMATIC / "split-board-interface.json").read_text(encoding="utf-8")
    )
    parts = {part["ref"]: part for part in generator.parts()}
    if "U1" not in parts:
        raise AssertionError("schematic generator has no ESP32-S3 U1 component")
    u1_nets = parts["U1"]["pins"]
    connector_rows = {row["net"]: row for row in interface["connector_map"]}

    results = []
    for macro, net in MACRO_TO_NET.items():
        if macro not in contract.defines:
            raise AssertionError(f"pinned fixture is missing {macro}")
        row = connector_rows.get(net)
        if row is None or "mcu" not in row:
            raise AssertionError(f"interface contract has no MCU mapping for {net}")
        mcu = row["mcu"]
        pin = str(mcu["pin"])
        gpio_name, _ = generator.ESP_PINS[int(pin)]
        if mcu.get("ref") != "U1" or u1_nets.get(pin) != net:
            raise AssertionError(f"schematic generator does not connect U1.{pin} to {net}")
        if gpio_name != mcu.get("gpio"):
            raise AssertionError(
                f"interface metadata says {mcu.get('gpio')} for U1.{pin}, "
                f"but the ESP32-S3 symbol says {gpio_name}"
            )
        if f"U1.{pin}" not in nets.get(net, []):
            raise AssertionError(f"nets.json does not connect U1.{pin} to {net}")
        contact = int(row["contact"])
        if f"J1.{contact}" not in nets.get(net, []):
            raise AssertionError(f"nets.json does not connect J1.{contact} to {net}")

        expected_gpio = int(gpio_name.removeprefix("GPIO"))
        actual_gpio = contract.defines[macro]
        if actual_gpio != expected_gpio:
            raise AssertionError(
                f"{macro}={actual_gpio} but {net} routes through U1.{pin} "
                f"({gpio_name}, J1 contact {contact})"
            )
        results.append(
            f"{macro}=GPIO{actual_gpio} -> {net} (U1.{pin}, J1.{contact})"
        )
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", required=True, help="main.c from the exact pinned qemu_esp32 fixture")
    args = parser.parse_args()
    for result in validate(args.fixture):
        print("PASS: " + result)
    print("PASS: all five pinned fixture GPIOs match the generated SP2 netlist and connector map")


if __name__ == "__main__":
    main()
