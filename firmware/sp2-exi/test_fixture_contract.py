"""Host-side and static source-contract tests for the pinned synthetic EXI fixture (protocol v2).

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
            (2, 0x12345678, b"\x00\x00"),
        )
        self.assertEqual(self.contract.encode_poll_header(), bytes(8))

    def test_header_codec_rejects_bad_length_opcode_and_sector_count(self):
        valid = self.contract.encode_read_header(1, 0x10203040)
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(valid[:-1])
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(bytes([valid[0] ^ 1]) + valid[1:])
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(bytes([valid[0], 0]) + valid[2:])
        with self.assertRaises(ValueError):
            self.contract.decode_read_header(bytes([valid[0], self.contract.max_sectors + 1]) + valid[2:])
        with self.assertRaises(ValueError):
            self.contract.encode_read_header(0, 1)

    def test_status_magic_sequence_four_states_write_result_and_reserved_bytes(self):
        self.assertEqual(self.contract.states,
                         {"STATE_IDLE": 0, "STATE_PREPARING": 1, "STATE_READY": 2, "STATE_RECEIVING": 3})
        self.assertEqual(self.contract.write_results,
                         {"WRITE_NONE": 0, "WRITE_MATCHED": 1, "WRITE_MISMATCHED": 2})
        for state in (0, 1, 2, 3):
            for result in (0, 1, 2):
                status = self.contract.encode_status(0xA5, state, result)
                self.assertEqual(status[:5], bytes((0xA7, 0xF1, 0xA5, state, result)))
                self.assertEqual(status[5:], bytes(self.contract.header_len - 5))
                self.assertEqual(self.contract.decode_status(status, 0xA5, state, result), (0xA5, state))
        status = self.contract.encode_status(0xA5, 2)
        with self.assertRaises(ValueError):
            self.contract.decode_status(status, 0xA4, 2)
        with self.assertRaises(ValueError):
            self.contract.decode_status(status, 0xA5, 1)
        with self.assertRaises(ValueError):
            self.contract.decode_status(status[:-1], 0xA5, 2)
        with self.assertRaises(ValueError):
            self.contract.decode_status(status, 0xA5, 2, expected_write_result=1)
        with self.assertRaises(ValueError):
            self.contract.decode_status(status[:7] + b"\x01", 0xA5, 2)   # a reserved byte set
        with self.assertRaises(ValueError):
            self.contract.encode_status(1, 4)
        with self.assertRaises(ValueError):
            self.contract.encode_status(1, 0, 3)

    def test_payload_pattern_matches_fixture_for_one_and_two_sectors(self):
        vectors = (
            (1000, 1, bytes.fromhex("18 1f 26 2d 34 3b 42 49"), 0x11),
            (1037, 2, bytes.fromhex("93 9a a1 a8 af b6 bd c4"), 0x8C),
        )
        for lba, count, prefix, last_byte in vectors:
            with self.subTest(lba=lba, count=count):
                data = self.contract.expected_payload(lba, count)
                self.assertEqual(len(data), count * 512)
                self.assertEqual(data[:8], prefix)
                self.assertEqual(data[-1], last_byte)

    def test_ready_transaction_is_status_then_payload(self):
        t = self.contract.ready_transaction(7, 1000, 1)
        self.assertEqual(len(t), self.contract.header_len + 512)
        self.assertEqual(t[:4], bytes((0xA7, 0xF1, 7, 2)))
        self.assertEqual(t[self.contract.header_len:], self.contract.expected_payload(1000, 1))

    def test_fixture_declares_spi2_slave_mode_zero_with_the_mapped_signals(self):
        for expression in (
            r"spi_slave_initialize\(SPI2_HOST",
            r"\.spics_io_num\s*=\s*PIN_CS",
            r"\.mosi_io_num\s*=\s*PIN_IN",
            r"\.miso_io_num\s*=\s*PIN_OUT",
            r"\.sclk_io_num\s*=\s*PIN_SCLK",
            r"\.mode\s*=\s*0",
        ):
            with self.subTest(expression=expression):
                self.assertRegex(self.source, expression)

    def test_buffers_request_dma_memory_for_status_plus_payload(self):
        self.assertRegex(self.source, r"max_len\s*=\s*HEADER_LEN\s*\+\s*MAX_SECTORS\s*\*\s*512")
        self.assertRegex(self.source, r"\brx\s*=\s*heap_caps_malloc\(\s*max_len\s*,\s*MALLOC_CAP_DMA\s*\)")
        self.assertRegex(self.source, r"\btx\s*=\s*heap_caps_malloc\(\s*max_len\s*,\s*MALLOC_CAP_DMA\s*\)")
        self.assertRegex(self.source, r"\.max_transfer_sz\s*=\s*max_len")
        self.assertEqual(self.contract.header_len % 4, 0)
        self.assertEqual((self.contract.max_sectors * 512) % 4, 0)

    def test_one_transaction_carries_the_status_and_the_ready_payload(self):
        # status-only while not ready; status plus count x 512 when ready, as one transaction
        self.assertRegex(self.source, r"n\s*=\s*\(state\s*==\s*STATE_READY\s*\|\|\s*receiving\)\s*\?\s*\(size_t\)count\s*\*\s*512\s*:\s*0")
        self.assertRegex(self.source, r"\.length\s*=\s*\(HEADER_LEN\s*\+\s*n\)\s*\*\s*8")
        self.assertIn("t.trans_len", self.source)

    def test_ready_after_polls_and_a_declined_payload_is_armed_again(self):
        self.assertEqual(self.contract.ready_after_polls, 3)
        self.assertRegex(self.source, r"state\s*==\s*STATE_PREPARING\s*&&\s*\+\+polls\s*>=\s*READY_AFTER_POLLS")
        delivered = re.search(r"if\s*\(\s*bits\s*>=\s*\(HEADER_LEN\s*\+\s*n\)\s*\*\s*8\s*\)", self.source)
        self.assertIsNotNone(delivered)
        # only a complete payload returns to idle; a short one leaves the state ready
        self.assertIn("state = STATE_IDLE;", self.source[delivered.end():delivered.end() + 400])
        self.assertIn("declined", self.source[delivered.end():delivered.end() + 600])

    def test_write_request_receiving_session_result_and_decline(self):
        self.assertEqual(self.contract.encode_write_header(2, 0x01020304),
                         bytes.fromhex("2002010203040000"))
        with self.assertRaises(ValueError):
            self.contract.encode_write_header(3, 0)
        # from idle only, with a valid count, after the 8-byte guard
        guard = re.search(r"if\s*\(\s*bits\s*!=\s*HEADER_LEN\s*\*\s*8\s*\)", self.source)
        write = re.search(
            r"op\s*==\s*OP_WRITE\s*&&\s*state\s*==\s*STATE_IDLE\s*&&\s*c\s*>=\s*1\s*&&\s*c\s*<=\s*MAX_SECTORS",
            self.source,
        )
        self.assertIsNotNone(write)
        self.assertGreater(write.start(), guard.start())
        self.assertIn("state = STATE_RECEIVING;", self.source[write.end():write.end() + 200])
        # a receiving session: 8 bytes is a decline (armed again), else the result, then idle
        recv = re.search(r"if\s*\(\s*receiving\s*\)\s*\{", self.source)
        self.assertIsNotNone(recv)
        body = self.source[recv.end():recv.end() + 1600]
        decline = re.search(r"if\s*\(\s*bits\s*==\s*HEADER_LEN\s*\*\s*8\s*\)\s*\{[^}]*declined[^}]*continue;", body)
        self.assertIsNotNone(decline)
        self.assertRegex(body, r"write_result\s*=\s*\(got\s*>=\s*n\s*&&\s*bad\s*==\s*n\)\s*\?\s*WRITE_MATCHED\s*:\s*WRITE_MISMATCHED")
        self.assertIn("state = STATE_IDLE;", body)
        # the payload is checked against the same pattern as reads
        self.assertRegex(body, r"rx\[HEADER_LEN\s*\+\s*i\]\s*!=\s*\(uint8_t\)\(lba\s*\*\s*%d\s*\+\s*i\s*\*\s*%d\)"
                         % (self.contract.pattern_lba_multiplier, self.contract.pattern_index_multiplier))

    def test_firmware_rejects_short_or_malformed_headers(self):
        guard = re.search(r"if\s*\(\s*bits\s*!=\s*HEADER_LEN\s*\*\s*8\s*\)", self.source)
        self.assertIsNotNone(guard)
        read = re.search(
            r"op\s*==\s*OP_READ\s*&&\s*state\s*==\s*STATE_IDLE\s*&&\s*c\s*>=\s*1\s*&&\s*c\s*<=\s*MAX_SECTORS",
            self.source,
        )
        self.assertIsNotNone(read)
        self.assertGreater(read.start(), guard.start())


if __name__ == "__main__":
    unittest.main()
