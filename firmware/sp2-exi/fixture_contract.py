"""Source-derived contract helpers for qemu_esp32's synthetic EXI fixture.

This is test-only framing from the pinned qemu_esp32 firmware, not a production protocol.
"""
from pathlib import Path
import re


REQUIRED_DEFINES = (
    "PIN_CS", "PIN_SCLK", "PIN_IN", "PIN_OUT", "PIN_INT",
    "OP_READ_PREP", "MAX_SECTORS", "HEADER_LEN",
)


def _numeric_define(source, name):
    matches = re.findall(
        rf"^\\s*#define\\s+{re.escape(name)}\\s+([^\\s/]+)",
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

        status = re.search(
            r"hdr_tx\\[0\\]\\s*=\\s*(0x[0-9a-fA-F]+)\\s*;\\s*"
            r"hdr_tx\\[1\\]\\s*=\\s*(0x[0-9a-fA-F]+)\\s*;\\s*"
            r"hdr_tx\\[2\\]\\s*=\\s*seq\\s*;\\s*"
            r"hdr_tx\\[3\\]\\s*=\\s*(\\d+)\\s*;",
            source,
        )
        if not status:
            raise ValueError("could not parse the fixture's four status-byte assignments")
        self.status_magic = (int(status.group(1), 16), int(status.group(2), 16))
        self.status_state = int(status.group(3), 10)

        pattern = re.search(
            r"pay_tx\\[i\\]\\s*=\\s*\\(uint8_t\\)\\s*"
            r"\\(\\s*lba\\s*\\*\\s*(\\d+)\\s*\\+\\s*"
            r"i\\s*\\*\\s*(\\d+)\\s*\\)\\s*;",
            source,
        )
        if not pattern:
            raise ValueError("could not parse the fixture's synthetic payload expression")
        self.pattern_lba_multiplier = int(pattern.group(1), 10)
        self.pattern_index_multiplier = int(pattern.group(2), 10)

        if "memset(hdr_tx, 0, HEADER_LEN)" not in source:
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
    def read_opcode(self):
        return self.defines["OP_READ_PREP"]

    def encode_read_header(self, count, lba):
        if not 1 <= count <= self.max_sectors:
            raise ValueError(f"count must be between 1 and {self.max_sectors}")
        if not 0 <= lba <= 0xFFFFFFFF:
            raise ValueError("LBA must fit in 32 bits")
        header = bytes((self.read_opcode, count)) + lba.to_bytes(4, "big") + b"\\x00\\x00"
        if len(header) != self.header_len:
            raise ValueError("encoded header length disagrees with the pinned fixture")
        return header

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

    def encode_status(self, sequence):
        if not 0 <= sequence <= 0xFF:
            raise ValueError("status sequence must fit in one byte")
        status = bytearray(self.header_len)
        status[0], status[1] = self.status_magic
        status[2], status[3] = sequence, self.status_state
        return bytes(status)

    def decode_status(self, status, expected_sequence):
        status = bytes(status)
        if len(status) != self.header_len:
            raise ValueError(f"status must be exactly {self.header_len} bytes")
        if status[:2] != bytes(self.status_magic):
            raise ValueError("status magic mismatch")
        if status[2] != expected_sequence:
            raise ValueError("status sequence mismatch")
        if status[3] != self.status_state:
            raise ValueError("status state mismatch")
        if status[4:] != bytes(self.header_len - 4):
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
