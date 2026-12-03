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

    def test_capture_profile_does_not_emit_platform_qualification_pass(self) -> None:
        app_source = (SOURCE.parent / "app_main.c").read_text(encoding="utf-8")
        marker_index = app_source.index(
            "PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS"
        )
        status_start = app_source.rfind(
            "#if CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT", 0, marker_index
        )
        status_end = app_source.index("#endif", marker_index)
        status_block = app_source[status_start:status_end]
        capture_profile, normal_profile = status_block.split("#else", 1)
        self.assertIn(
            "PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS", capture_profile
        )
        self.assertNotIn("PLATFORM_QUALIFICATION_PASS", capture_profile)
        self.assertIn("PLATFORM_QUALIFICATION_PASS", normal_profile)
        self.assertIn("PLATFORM_PROFILE: CAPTURE_BENCH_OPT_IN", app_source)

    def test_capture_base_status_precedes_blocking_bench(self) -> None:
        app_source = (SOURCE.parent / "app_main.c").read_text(encoding="utf-8")
        base_status_index = app_source.index(
            'printf("PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS\\n");'
        )
        bench_call_index = app_source.index(
            "(void)allthefish_spi_capture_experiment_run();"
        )
        smoke_guard_index = app_source.rfind(
            "if (platform_smoke_ok)", 0, bench_call_index
        )
        self.assertLess(base_status_index, bench_call_index)
        self.assertGreaterEqual(smoke_guard_index, 0)
        self.assertIn(
            "SPI_CAPTURE_SKIPPED: capture profile base smoke did not pass",
            app_source,
        )

    def test_fixture_prompt_requires_analyzer_clock_verification(self) -> None:
        capture_source = SOURCE.read_text(encoding="utf-8")
        self.assertIn(
            "analyzer must verify 128 SCLK clocks and CS framing",
            capture_source,
        )
        self.assertNotIn("clock exactly 128 bits after READY", capture_source)

if __name__ == "__main__":
    unittest.main()
