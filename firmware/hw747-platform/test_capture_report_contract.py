#!/usr/bin/env python3
"""Guard the opt-in SPI capture firmware's result-reporting boundary."""

from __future__ import annotations

from pathlib import Path
import unittest


SOURCE = (
    Path(__file__).resolve().parent
    / "main"
    / "spi_capture_experiment.c"
)


class CaptureReportContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.source = SOURCE.read_text(encoding="utf-8")

    def test_result_is_explicitly_vector_only(self) -> None:
        self.assertIn(
            "SPI_CAPTURE_RESULT_SCOPE: fixed_buffer_vector_match_only;",
            self.source,
        )
        self.assertIn(
            "trans_len_may_saturate_at_descriptor_capacity",
            self.source,
        )

    def test_wire_length_requires_analyzer(self) -> None:
        self.assertIn(
            "SPI_CAPTURE_WIRE_LENGTH: LOGIC_ANALYZER_REQUIRED",
            self.source,
        )

    def test_result_vocabulary_is_not_a_generic_experiment_pass(self) -> None:
        self.assertIn("SPI_CAPTURE_VECTOR_RESULT: %s", self.source)
        self.assertNotIn("SPI_CAPTURE_EXPERIMENT_PASS", self.source)
        self.assertNotIn('SPI_CAPTURE_EXPERIMENT_%s', self.source)

    def test_length_log_names_the_driver_reported_value(self) -> None:
        self.assertIn(
            "SPI_CAPTURE_SPI2: driver_reported_trans_len_bits=%u",
            self.source,
        )
        self.assertIn(
            "SPI_CAPTURE_SPI3: driver_reported_trans_len_bits=%u",
            self.source,
        )
        self.assertNotIn(
            "SPI_CAPTURE_SPI2: trans_len_bits=%u mosi_match=%s",
            self.source,
        )
        self.assertNotIn(
            "SPI_CAPTURE_SPI3: trans_len_bits=%u expected=%s match=%s",
            self.source,
        )


if __name__ == "__main__":
    unittest.main()
