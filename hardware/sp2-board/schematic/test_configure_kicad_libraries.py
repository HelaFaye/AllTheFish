"""Tests for deterministic KiCad stock/project library table generation."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from configure_kicad_libraries import configure_tables


class ConfigureKiCadLibrariesTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.symbols = self.root / "symbols"
        self.footprints = self.root / "footprints"
        self.workspace = self.root / "workspace"
        self.config = self.root / "config"
        self.schematic = self.root / "AllTheFish_SP2.kicad_sch"
        self.symbols.mkdir()
        self.footprints.mkdir()
        self.workspace.mkdir()
        (self.symbols / "Device.kicad_sym").write_text("(kicad_symbol_lib)", encoding="utf-8")
        (self.footprints / "Capacitor_SMD.pretty").mkdir()
        project_symbol = self.workspace / "hardware/sp2-board/schematic/AllTheFish_SP2.kicad_sym"
        project_symbol.parent.mkdir(parents=True)
        project_symbol.write_text("(kicad_symbol_lib)", encoding="utf-8")
        (self.workspace / "hardware/sp2-board/AllTheFish_SP2.pretty").mkdir()
        self.schematic.write_text(
            '(kicad_sch (lib_id "Device:R") '
            '(lib_id "AllTheFish_SP2:ESP32-S3FH4R2") '
            '(property "Footprint" "Capacitor_SMD:C_0603" (at 0 0 0)) '
            '(property "Footprint" "AllTheFish_SP2:SP2_EdgeFinger" (at 0 0 0)) '
            '(property "Footprint" "" (at 0 0 0)))',
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_generates_complete_stock_and_project_tables(self):
        counts = configure_tables(self.symbols, self.footprints, self.config,
                                  self.workspace, self.schematic)
        sym_table = (self.config / "sym-lib-table").read_text(encoding="utf-8")
        fp_table = (self.config / "fp-lib-table").read_text(encoding="utf-8")
        self.assertIn('(name "Device")', sym_table)
        self.assertIn('(name "AllTheFish_SP2")', sym_table)
        self.assertIn('(name "Capacitor_SMD")', fp_table)
        self.assertIn('(name "AllTheFish_SP2")', fp_table)
        self.assertIn(str((self.symbols / "Device.kicad_sym").resolve()), sym_table)
        self.assertEqual(counts["referenced_symbols"], 2)
        self.assertEqual(counts["referenced_footprints"], 2)

    def test_preflight_unions_references_from_multiple_schematics(self):
        second = self.root / "daughterboard.kicad_sch"
        (self.symbols / "Connector_Generic.kicad_sym").write_text(
            "(kicad_symbol_lib)", encoding="utf-8"
        )
        (self.footprints / "Connector_PinSocket_2.54mm.pretty").mkdir()
        second.write_text(
            '(kicad_sch (lib_id "Connector_Generic:Conn_02x04_Odd_Even") '
            '(property "Footprint" "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical" (at 0 0 0)))',
            encoding="utf-8",
        )
        counts = configure_tables(
            self.symbols, self.footprints, self.config, self.workspace,
            [self.schematic, second],
        )
        self.assertEqual(counts["referenced_symbols"], 3)
        self.assertEqual(counts["referenced_footprints"], 3)
        self.assertIn('(name "Connector_Generic")',
                      (self.config / "sym-lib-table").read_text(encoding="utf-8"))
        self.assertIn('(name "Connector_PinSocket_2.54mm")',
                      (self.config / "fp-lib-table").read_text(encoding="utf-8"))

    def test_missing_referenced_stock_library_fails_before_writing_tables(self):
        # Keep another stock library so discovery succeeds and the targeted
        # missing-nickname preflight is what this case exercises.
        (self.symbols / "Connector.kicad_sym").write_text(
            "(kicad_symbol_lib)", encoding="utf-8"
        )
        (self.symbols / "Device.kicad_sym").unlink()
        with self.assertRaisesRegex(ValueError, "symbol nicknames: Device"):
            configure_tables(self.symbols, self.footprints, self.config,
                              self.workspace, self.schematic)
        self.assertFalse((self.config / "sym-lib-table").exists())

    def test_missing_project_footprint_library_fails_preflight(self):
        (self.workspace / "hardware/sp2-board/AllTheFish_SP2.pretty").rmdir()
        with self.assertRaisesRegex(ValueError, "Project footprint library is missing"):
            configure_tables(self.symbols, self.footprints, self.config,
                              self.workspace, self.schematic)


if __name__ == "__main__":
    unittest.main()
