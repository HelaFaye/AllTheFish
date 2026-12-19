# SP2 EXI-slave emulator fixture

This directory pins the companion `qemu_esp32` revision that carries the GP-SPI slave model,
the `esp32s3.exi-host` device and a synthetic two-phase EXI read fixture. The fixture source
and test script are intentionally fetched from that exact repository commit in CI rather than
copied into AllTheFish:

- `firmware/exi-slave/main/main.c`
- `firmware/exi-slave/check.py`
- `firmware/boards.py`

The pin is `qemu_esp32.commit`. It is separate from
`firmware/hw747-platform/qemu_esp32.commit`: the existing HW-747 qualification path continues
to use its previously qualified master-only emulator. The new job builds a second emulator so
that this experimental EXI fixture cannot silently change the existing HW-747 baseline.

## What the fixture checks

The synthetic firmware uses ESP-IDF's `spi_slave` API on ESP32-S3 GP-SPI2 (CS GPIO10, SCLK
GPIO12, data-in GPIO11, data-out GPIO13) and an open-drain ready/interrupt output on GPIO14.
It exchanges an 8-byte request/status header, waits for the ready line to assert, then transfers
a synthetic 512- or 1024-byte payload. CI checks the status, every payload byte, ready-line
assertion/release and the firmware's descriptor-length report.

This is a **software/protocol experiment**, not production firmware. It has no SDMMC, FAT,
Wi-Fi/BBA, storage driver, or finalized command specification. The payload is generated from an
LBA-dependent pattern; it is not a card read.

## Upstream model contribution

The reusable GP-SPI slave and test-side EXI host are proposed for integration into
[qemu_esp32 PR #6](https://github.com/HelaFaye/qemu_esp32/pull/6). That PR is currently a
draft with current-master CI pending. Keep `qemu_esp32.commit` pinned to
`4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8` until the upstream PR is merged and the
resulting master revision passes this repository's ESP-IDF v6.1.1 fixture. Do not silently
replace the pin with upstream master.


The Swiss source-backed SP2 address is EXI channel 2/device 0. The QEMU host argument
`spi=2` selects the ESP32-S3 GP-SPI2 peripheral; it does **not** encode a GameCube EXI channel
or device address.

## Evidence boundary

The workflow builds this fixture against ESP-IDF v6.1.1 and the exact QEMU pin above. CI strengthens the pinned companion checker with an exact-match assertion for the status sequence and state bytes, then runs 24 alternating 512/1024-byte reads at each of 27 MHz and 1 MHz. The unmodified six-read/27 MHz smoke completed successfully in [run 50467439204](https://github.com/HelaFaye/AllTheFish/actions/runs/50467439204). The expanded checker passed 24 reads at 27 MHz and 24 reads at 1 MHz, including status sequence/state assertions, in [run 50468354180](https://github.com/HelaFaye/AllTheFish/actions/runs/50468354180). The full platform workflow [run 50468405570](https://github.com/HelaFaye/AllTheFish/actions/runs/50468405570) subsequently completed all four jobs successfully, including the same SP2 two-rate gate and the independent HW-747 baseline. QEMU reports
instruction-counted virtual time, not silicon turnaround or electrical edges. The model's
unarmed-slave and post-buffer behavior are assumptions documented by the companion emulator;
the test does not establish real GPIO output delay, 27 MHz signal integrity, CS framing on a
physical connector, board power, SDMMC operation, GameCube interoperability, or Swiss support.

Do not use this result to qualify the PCB or connect a GameCube. Physical connector, power,
EXI timing and RF gates remain open. The SPI-slave test does not replace HW-747 Phase A/B or the
separate controlled-master SPI2/SPI3 bench gates.
