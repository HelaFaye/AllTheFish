"""Source-derived contract helpers for qemu_esp32's synthetic EXI fixture, protocol v2.

This is test-only framing from the pinned qemu_esp32 firmware (firmware/exi-slave/main/main.c,
exi-slave-3), not a production protocol. Protocol v2 is section 4 of
docs/engineering/sp2-p4-bridge-contract.md: every chip-select session opens with an 8-byte
header/status exchange; a read is ready after READY_AFTER_POLLS polls; the ready transaction is
the status followed by the payload, clocked under one chip select. A write request takes the
state to receiving, the payload goes in the session that shows it, and status byte 4 carries
the last write's result (step 7).
"""
from pathlib import Path
import re


REQUIRED_DEFINES = (
    "PIN_CS", "PIN_SCLK", "PIN_IN", "PIN_OUT", "PIN_INT",
    "OP_POLL", "OP_READ", "OP_WRITE", "MAX_SECTORS", "HEADER_LEN", "READY_AFTER_POLLS",
)
STATES = ("STATE_IDLE", "STATE_PREPARING", "STATE_READY", "STATE_RECEIVING")
WRITE_RESULTS = ("WRITE_NONE", "WRITE_MATCHED", "WRITE_MISMATCHED")


def _numeric_define(source, name):
    matches = re.findall(
        rf"^\s*#define\s+{re.escape(name)}\s+([^\s/]+)",
        source,
        re.MULTILINE,
    )
    if len(matches) != 1:
        raise ValueError(f"expected exactly one numeric #define for {name}, found {len(matches)}")
    try:
        return int(matches[0], 0)
    except ValueError as exc:
        raise ValueError(f"{name} is not a numeric literal: {matches[0]}") from exc


class FixtureContract:
    def __init__(self, source):
        self.source = source
        self.defines = {name: _numeric_define(source, name) for name in REQUIRED_DEFINES}

        def enum_values(names):
            values = {}
            for name in names:
                m = re.findall(rf"\b{name}\s*=\s*(\d+)", source)
                if len(m) != 1:
                    raise ValueError(f"expected exactly one value for {name}, found {len(m)}")
                values[name] = int(m[0], 10)
            return values

        self.states = enum_values(STATES)
        self.write_results = enum_values(WRITE_RESULTS)

        status = re.search(
            r"tx\[0\]\s*=\s*(0x[0-9a-fA-F]+)\s*;\s*"
            r"tx\[1\]\s*=\s*(0x[0-9a-fA-F]+)\s*;\s*"
            r"tx\[2\]\s*=\s*seq\s*;\s*"
            r"tx\[3\]\s*=\s*state\s*;\s*"
            r"tx\[4\]\s*=\s*write_result\s*;",
            source,
        )
        if not status:
            raise ValueError("could not parse the fixture's five status-byte assignments")
        self.status_magic = (int(status.group(1), 16), int(status.group(2), 16))

        pattern = re.search(
            # exi-slave-3: "receiving ? 0 :" first (a write session sends zeros after the status)
            r"tx\[HEADER_LEN\s*\+\s*i\]\s*=\s*receiving\s*\?\s*0\s*:\s*\(uint8_t\)\s*"
            r"\(\s*lba\s*\*\s*(\d+)\s*\+\s*"
            r"i\s*\*\s*(\d+)\s*\)\s*;",
            source,
        )
        if not pattern:
            raise ValueError("could not parse the fixture's synthetic payload expression")
        self.pattern_lba_multiplier = int(pattern.group(1), 10)
        self.pattern_index_multiplier = int(pattern.group(2), 10)

        if "memset(tx, 0, HEADER_LEN)" not in source:
            raise ValueError("fixture no longer zero-initializes the complete status header")

    @classmethod
    def from_path(cls, path):
        return cls(Path(path).read_text(encoding="utf-8"))

    @property
    def header_len(self):
        return self.defines["HEADER_LEN"]

    @property
    def max_sectors(self):
        return self.defines["MAX_SECTORS"]

    @property
    def write_opcode(self):
        return self.defines["OP_WRITE"]

    def encode_write_header(self, count, lba):
        if not 1 <= count <= self.max_sectors:
            raise ValueError(f"count must be between 1 and {self.max_sectors}")
        if not 0 <= lba <= 0xFFFFFFFF:
            raise ValueError("LBA must fit in 32 bits")
        return bytes((self.write_opcode, count)) + lba.to_bytes(4, "big") + bytes(self.header_len - 6)

    @property
    def read_opcode(self):
        return self.defines["OP_READ"]

    @property
    def poll_opcode(self):
        return self.defines["OP_POLL"]

    @property
    def ready_after_polls(self):
        return self.defines["READY_AFTER_POLLS"]

    def encode_read_header(self, count, lba):
        if not 1 <= count <= self.max_sectors:
            raise ValueError(f"count must be between 1 and {self.max_sectors}")
        if not 0 <= lba <= 0xFFFFFFFF:
            raise ValueError("LBA must fit in 32 bits")
        header = bytes((self.read_opcode, count)) + lba.to_bytes(4, "big") + b"\x00\x00"
        if len(header) != self.header_len:
            raise ValueError("encoded header length disagrees with the pinned fixture")
        return header

    def encode_poll_header(self):
        return bytes((self.poll_opcode,)) + bytes(self.header_len - 1)

    def decode_read_header(self, header):
        header = bytes(header)
        if len(header) != self.header_len:
            raise ValueError(f"header must be exactly {self.header_len} bytes")
        if header[0] != self.read_opcode:
            raise ValueError("unsupported fixture opcode")
        count = header[1]
        if not 1 <= count <= self.max_sectors:
            raise ValueError("unsupported fixture sector count")
        lba = int.from_bytes(header[2:6], "big")
        return count, lba, header[6:]

    def encode_status(self, sequence, state, write_result=0):
        if not 0 <= sequence <= 0xFF:
            raise ValueError("status sequence must fit in one byte")
        if state not in self.states.values():
            raise ValueError("unknown fixture state")
        if write_result not in self.write_results.values():
            raise ValueError("unknown write result")
        status = bytearray(self.header_len)
        status[0], status[1] = self.status_magic
        status[2], status[3], status[4] = sequence, state, write_result
        return bytes(status)

    def decode_status(self, status, expected_sequence, expected_state, expected_write_result=None):
        status = bytes(status)
        if len(status) != self.header_len:
            raise ValueError(f"status must be exactly {self.header_len} bytes")
        if status[:2] != bytes(self.status_magic):
            raise ValueError("status magic mismatch")
        if status[2] != expected_sequence:
            raise ValueError("status sequence mismatch")
        if status[3] != expected_state:
            raise ValueError("status state mismatch")
        if status[4] not in self.write_results.values():
            raise ValueError("unknown write result")
        if expected_write_result is not None and status[4] != expected_write_result:
            raise ValueError("write result mismatch")
        if status[5:] != bytes(self.header_len - 5):
            raise ValueError("status reserved bytes are not zero")
        return status[2], status[3]

    def expected_payload(self, lba, count):
        if not 1 <= count <= self.max_sectors:
            raise ValueError(f"count must be between 1 and {self.max_sectors}")
        if not 0 <= lba <= 0xFFFFFFFF:
            raise ValueError("LBA must fit in 32 bits")
        length = count * 512
        return bytes(
            (lba * self.pattern_lba_multiplier + i * self.pattern_index_multiplier) & 0xFF
            for i in range(length)
        )

    def ready_transaction(self, sequence, lba, count):
        """What the slave sends in a ready session: the status (state ready), then the payload."""
        return self.encode_status(sequence, self.states["STATE_READY"]) + self.expected_payload(lba, count)
