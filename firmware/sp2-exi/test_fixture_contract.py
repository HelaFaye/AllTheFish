"""Host-side and static source-contract tests for the pinned synthetic EXI fixture.

Set SP2_EXI_FIXTURE_MAIN to main.c from the exact qemu_esp32 pin. These tests do not claim
runtime coverage of queue exhaustion, timeouts, ISR behavior, or electrical timing.
"""
import os
import re
import unittest

from fixture_contract import FixtureContract


FIXTURE_MAIN = os.environ.get("SP2_EXI_FIXTURE_MAIN")


class FixtureContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not FIXTURE_MAIN:
            raise RuntimeError("SP2_EXI_FIXTURE_MAIN must name the pinned fixture main.c")
        with open(FIXTURE_MAIN, encoding="utf-8") as source_file:
            cls.source = source_file.read()
        cls.contract = FixtureContract(cls.source)

    def test_read_header_uses_big_endian_lba_and_zero_reserved_bytes(self):
        header = self.contract.encode_read_header(2, 0x12345678)
        self.assertEqual(header, bytes.fromhex("10 02 12 34 56 78 00 00"))
        self.assertEqual(
            self.contract.decode_read_header(header),
            (2, 0x12345678, b"\\x00\\x00"),
        )

    def test_header_codec_rejects_bad_length_opcode_and_sector_count(self):
        valid = self.contract.encode_read_header(1, 0x10203040)
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(valid[:-1])
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(bytes([valid[0] ^ 1]) + valid[1:])
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(bytes([valid[0], 0]) + valid[2:])
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(
                bytes([valid[0], self.contract.max_sectors + 1]) + valid[2:]
            )
        with self.assertRaises(ValueError):
            self.contract.encode_read_header(1, -1)

    def test_status_magic_sequence_state_and_reserved_bytes(self):
        status = self.contract.encode_status(0xA5)
        self.assertEqual(status[:4], bytes((*self.contract.status_magic, 0xA5, self.contract.status_state)))
        self.assertEqual(status[4:], bytes(self.contract.header_len - 4))
        self.assertEqual(self.contract.decode_status(status, 0xA5), (0xA5, self.contract.status_state))
        with self.assertRaises(ValueError):
            self.contract.decode_status(status, 0xA4)
        with self.assertRaises(ValueError):
            self.contract.decode_status(status[:-1], 0xA5)

    def test_payload_pattern_matches_fixture_for_one_and_two_sectors(self):
        for lba, count in ((1000, 1), (1037, 2)):
            with self.subTest(lba=lba, count=count):
                data = self.contract.expected_payload(lba, count)
                self.assertEqual(len(data), count * 512)
                for index, byte in enumerate(data):
                    self.assertEqual(
                        byte,
                        (lba * self.contract.pattern_lba_multiplier
                         + index * self.contract.pattern_index_multiplier) & 0xFF,
                    )

    def test_fixture_declares_spi2_slave_mode_zero_with_the_mapped_signals(self):
        for expression in (
            r"spi_slave_initialize\\(SPI2_HOST",
            r"\\.spics_io_num\\s*=\\s*PIN_CS",
            r"\\.mosi_io_num\\s*=\\s*PIN_IN",
            r"\\.miso_io_num\\s*=\\s*PIN_OUT",
            r"\\.sclk_io_num\\s*=\\s*PIN_SCLK",
            r"\\.mode\\s*=\\s*0",
        ):
            with self.subTest(expression=expression):
                self.assertRegex(self.source, expression)

    def test_receive_buffers_request_dma_memory_and_have_aligned_sizes(self):
        self.assertRegex(
            self.source,
            r"hdr_rx\\s*=\\s*heap_caps_malloc\\(\\s*HEADER_LEN\\s*,\\s*MALLOC_CAP_DMA\\s*\\)",
        )
        self.assertRegex(
            self.source,
            r"pay_rx\\s*=\\s*heap_caps_malloc\\(\\s*MAX_SECTORS\\s*\\*\\s*512\\s*,\\s*MALLOC_CAP_DMA\\s*\\)",
        )
        self.assertEqual(self.contract.header_len % 4, 0)
        self.assertEqual((self.contract.max_sectors * 512) % 4, 0)

    def test_payload_descriptor_is_bounded_and_reports_the_completed_length(self):
        self.assertRegex(
            self.source,
            r"\\.max_transfer_sz\\s*=\\s*MAX_SECTORS\\s*\\*\\s*512",
        )
        self.assertRegex(
            self.source,
            r"spi_slave_transaction_t\\s+b\\s*=\\s*\\{\\s*\\.length\\s*=\\s*n\\s*\\*\\s*8",
        )
        self.assertIn("done->trans_len", self.source)
        self.assertRegex(
            self.source,
            r"a\\.trans_len\\s*!=\\s*HEADER_LEN\\s*\\*\\s*8",
        )

    def test_queued_payload_descriptor_result_is_retrieved_before_loop_reuse(self):
        queued = self.source.find("spi_slave_queue_trans(SPI2_HOST, &b")
        retrieved = self.source.find("spi_slave_get_trans_result(SPI2_HOST, &done")
        self.assertGreaterEqual(queued, 0)
        self.assertGreater(retrieved, queued)

    def test_firmware_rejects_short_or_malformed_headers_before_payload_queue(self):
        guard = re.search(
            r"if\\s*\\(\\s*a\\.trans_len\\s*!=\\s*HEADER_LEN\\s*\\*\\s*8"
            r".*?op\\s*!=\\s*OP_READ_PREP"
            r".*?count\\s*==\\s*0"
            r".*?count\\s*>\\s*MAX_SECTORS\\s*\\)",
            self.source,
            re.DOTALL,
        )
        self.assertIsNotNone(guard)
        queue = self.source.find("spi_slave_queue_trans(SPI2_HOST, &b")
        self.assertGreater(queue, guard.start())


if __name__ == "__main__":
    unittest.main()
