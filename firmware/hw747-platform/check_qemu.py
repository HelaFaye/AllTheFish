#!/usr/bin/env python3
"""Boot the platform firmware on qemu_esp32's ESP32-S3 SuperMini model.

This validates startup/memory software behavior only. It is not an SPI slave test.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import sys
import unittest

SPI_API_MARKER = "SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED"


def has_exact_uart_line(log_text: str, expected_line: str) -> bool:
    """Return true only when the complete expected UART line is present."""
    return expected_line in log_text.splitlines()


class ExactUartLineTests(unittest.TestCase):
    def test_exact_line_is_accepted(self) -> None:
        self.assertTrue(has_exact_uart_line(f"boot\n{SPI_API_MARKER}\nready\n", SPI_API_MARKER))

    def test_crlf_line_endings_are_accepted(self) -> None:
        self.assertTrue(has_exact_uart_line(f"boot\r\n{SPI_API_MARKER}\r\n", SPI_API_MARKER))

    def test_prefixed_substring_is_rejected(self) -> None:
        self.assertFalse(has_exact_uart_line(f"UART: {SPI_API_MARKER}\n", SPI_API_MARKER))

    def test_suffixed_substring_is_rejected(self) -> None:
        self.assertFalse(has_exact_uart_line(f"{SPI_API_MARKER} extra\n", SPI_API_MARKER))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("flash_image", type=Path)
    parser.add_argument("work_dir", type=Path)
    parser.add_argument("--qemu-repo", required=True, type=Path)
    parser.add_argument("--timeout", type=int, default=90)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    qemu_repo = args.qemu_repo.resolve()
    firmware_api = qemu_repo / "firmware"
    if not (firmware_api / "boards.py").is_file():
        print(f"qemu_esp32 firmware API not found under {firmware_api}", file=sys.stderr)
        return 2

    args.flash_image = args.flash_image.resolve()
    args.work_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("QEMU_XTENSA", "qemu-system-xtensa")
    sys.path.insert(0, str(firmware_api))

    from boards import boot  # pylint: disable=import-outside-toplevel

    node = None
    try:
        node = boot(
            "esp32s3-supermini",
            str(args.flash_image),
            str(args.work_dir),
            name="hw747-platform",
        )
        marker = node.wait_for(r"PLATFORM_QUALIFICATION_(?:PASS|FAIL)", args.timeout)
        log_text = node.log()
        summary_match = re.search(r"ALLTHEFISH_PLATFORM: ([^\r\n]+)", log_text)

        if marker is None:
            print(f"Timed out waiting for platform result after {args.timeout}s", file=sys.stderr)
            print("\n".join(log_text.splitlines()[-100:]), file=sys.stderr)
            print(node.qemu_output(), file=sys.stderr)
            return 1

        if "PLATFORM_QUALIFICATION_FAIL" in marker.group(0):
            print("\n".join(log_text.splitlines()[-100:]), file=sys.stderr)
            print(node.qemu_output(), file=sys.stderr)
            return 1

        if summary_match is None:
            print("Firmware pass marker appeared without the structured summary", file=sys.stderr)
            print("\n".join(log_text.splitlines()[-100:]), file=sys.stderr)
            return 1

        # The SPI API marker is a separate UART line, not part of the platform summary.
        if not has_exact_uart_line(log_text, SPI_API_MARKER):
            print("Missing compile/link-only SPI-slave API marker", file=sys.stderr)
            print("\n".join(log_text.splitlines()[-100:]), file=sys.stderr)
            return 1

        summary = summary_match.group(1)
        required = {
            "HW-747 profile": r"profile=HW-747-V0\.0\.2",
            "ESP32-S3 target": r"target=esp32s3",
            "CPU reset reason": r"reset_reason=[0-9]+",
            "4 MiB flash image": r"flash_image_bytes=4194304",
            "4 MiB physical flash": r"flash_physical_bytes=4194304",
            "2 MiB PSRAM": r"psram_bytes=2097152",
            "4 KiB PSRAM test": r"psram_test_4k=PASS",
            "64 KiB PSRAM test": r"psram_test_64k=PASS",
            "256 KiB PSRAM test": r"psram_test_256k=PASS",
            "internal DMA heap test": r"internal_dma_heap_test=PASS",
        }
        missing = [label for label, pattern in required.items() if re.search(pattern, summary) is None]
        if missing:
            print(f"Missing expected runtime fields: {', '.join(missing)}", file=sys.stderr)
            print(summary, file=sys.stderr)
            return 1

        if re.search(r"Guru Meditation|abort\(\)|Backtrace:", log_text):
            print("Firmware emitted a panic/backtrace", file=sys.stderr)
            print("\n".join(log_text.splitlines()[-100:]), file=sys.stderr)
            return 1

        print("QEMU platform smoke test passed")
        print(summary)
        return 0
    finally:
        if node is not None:
            qmp_socket = Path(node.qmp_path)
            try:
                node.stop()
            finally:
                # qemu_esp32 closes the QMP connection but leaves its Unix socket path.
                # Remove it so artifact upload contains only regular files.
                qmp_socket.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
