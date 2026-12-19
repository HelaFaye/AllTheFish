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


class SchematicDesignRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {part["ref"]: part for part in GENERATOR.parts()}
        cls.net_table = json.loads((HERE / "nets.json").read_text(encoding="utf-8"))
        cls.schematic = (HERE / "AllTheFish_SP2.kicad_sch").read_text(encoding="utf-8")

    def test_net_table_matches_generator(self):
        expected = {}
        for part in GENERATOR.parts():
            for pin, net in part["pins"].items():
                if net:
                    expected.setdefault(net, []).append(f'{part["ref"]}.{pin}')
        expected = {net: sorted(pins) for net, pins in sorted(expected.items())}
        self.assertEqual(self.net_table, expected)

    def test_tps22917_ct_capacitor_is_referenced_to_vin(self):
        switch = self.parts["U2"]
        timing_cap = self.parts["C2"]
        self.assertEqual(switch["pins"]["1"], "SP2_3V3")  # VIN
        self.assertEqual(switch["pins"]["4"], "SW_CT")    # CT
        self.assertEqual(timing_cap["pins"]["1"], "SW_CT")
        self.assertEqual(timing_cap["pins"]["2"], "SP2_3V3")
        self.assertNotIn("C2.2", self.net_table.get("GND", []))
        self.assertIn("C2.2", self.net_table["SP2_3V3"])

    def test_generated_schematic_labels_match_ct_capacitor_mapping(self):
        marker = '(property "Reference" "C2"'
        start = self.schematic.index(marker)
        end = self.schematic.find("\\n  (symbol ", start)
        section = self.schematic[start:] if end < 0 else self.schematic[start:end]
        labels = re.findall(r'\\(label "([^"]+)"', section)
        self.assertEqual(labels[:2], ["SW_CT", "SP2_3V3"])


if __name__ == "__main__":
    unittest.main()
