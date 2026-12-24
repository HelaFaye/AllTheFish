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

The reusable GP-SPI slave and test-side EXI host were merged into `qemu_esp32` master through
[qemu_esp32 PR #6](https://github.com/HelaFaye/qemu_esp32/pull/6), using merge commit
`79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`. The AllTheFish SP2 fixture now pins that exact commit in
`qemu_esp32.commit`; it does not follow a floating branch head.

The previous corrected-head AllTheFish platform pass [50530242589](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242589)
used the earlier baseline `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`; it is historical baseline evidence, not validation of the merged QEMU PR #6 revision. The exact-merge-SHA ESP-IDF v6.1.1 integration gate passed on AllTheFish head `0249ed88371665b0664686016b5cdc61cfc29136` in platform run [50561771473](https://github.com/HelaFaye/AllTheFish/actions/runs/50561771473): 24 two-phase reads at 27 MHz and 24 at 1 MHz, all successful with full-length reports and sequence/state validation. That pin was later moved, as a reviewed update, to `575b64f8e3ea2f9c272b2b22f102e1c15d8a7945` (see the 2026-12-23 section below). Keep the pin fixed unless a separately reviewed emulator update is intentionally adopted. Do not change the separate `firmware/hw747-platform/qemu_esp32.commit` as part of this work.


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


## Integration status — 2026-12-19

QEMU PR #6 is merged. The downstream pin and the workflow's exact-pin assertion both resolve to `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`. Exact-pin validation against ESP-IDF v6.1.1 passed in AllTheFish platform run [50561771473](https://github.com/HelaFaye/AllTheFish/actions/runs/50561771473) on head `0249ed88371665b0664686016b5cdc61cfc29136`, including 24 two-phase reads at 27 MHz and 24 at 1 MHz with full-length reports and exact status sequence/state assertions. The earlier baseline run [50530242589](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242589) remains historical evidence for the old emulator pin only.

QEMU PR #7 (linked GDMA and pending-reset/re-arm qtests) and PR #8 (GPIO-matrix input routing)
remain separate stacked changes; neither is included in this pin. This fixture continues to cover
synthetic firmware/protocol behavior only, not GameCube EXI timing, electrical behavior, SDMMC,
Wi-Fi/BBA, Swiss integration or hardware qualification.


## CI contracts and device-model tests

The AllTheFish platform workflow fetches this fixture from the exact commit recorded in
`qemu_esp32.commit`. It runs:

- `validate_fixture_pinmap.py`, which follows each fixture GPIO macro through the generated
  ESP32-S3 symbol, U1 net assignment, SP2 connector map and `nets.json`;
- `test_fixture_contract.py`, which tests the source-derived 8-byte read header, big-endian
  LBA, status sequence/state, synthetic payload pattern, DMA-capable RX buffer declarations,
  descriptor sizing, and queue/result retrieval ordering;
- the pinned qemu_esp32 QTests for EXI-host/GDMA, GP-SPI, GPIO and brown-out models.

Set `SP2_EXI_FIXTURE_MAIN` to the pinned fixture's `main/main.c` before running the host
contract tests locally. These host tests include static source checks; they do not exercise
queue-full or timeout behavior, ISR callbacks, short-transfer recovery, or physical signal
timing. The QTests validate QEMU models, not GameCube EXI channel arbitration, board wiring,
4-bit SDMMC or physical power behavior.

`driver_runtime_main.c` with `run_driver_runtime_tests.py` runs ESP-IDF's own SPI-slave
driver on the pinned QEMU model. For the 16-bit partial transfer it accepts `trans_len` 16
(the ESP-IDF contract: the actual length of a transfer shorter than `.length`) or 15, and
reports which. The pinned qemu_esp32 GP-SPI slave model (patch 0044) stores
`SLAVE1.DATA_BITLEN` as bits − 1 for every transfer and notes that short transfers were not
checked against the chip; `spi_slave_hal_store_result()` adds the bit back only for a full
transfer, so QEMU yields 15. Real ESP32-S3 short-transfer behaviour is unmeasured; fixing the
model belongs in qemu_esp32.

The runtime test prints through `rt_printf()`. ESP-IDF's USB-Serial-JTAG console rejects writes
while its SOF-based connection monitor thinks the host is gone (about four FreeRTOS ticks without
SOF), and printf then drops the line. The tick ISR replays missed ticks back-to-back, so a tick
serviced four or more ticks late looks like a disconnect; in QEMU this happened intermittently
around `spi_slave_free()`/`spi_slave_initialize()` (a marker vanished, the firmware carried on, and the runner waited for it;
reproduced locally in 4 of 8 runs). `rt_printf()` waits, bounded, for the monitor to see the host
and retries a rejected line; the counts are printed as `CONSOLE_RECONNECT_WAITS` and recorded in
`result.txt`. The runtime test also uses its own `main/CMakeLists.txt`
(`driver_runtime_CMakeLists.txt`) to add `esp_driver_usb_serial_jtag`.

Patch 0046 on `HelaFaye/qemu_esp32` branch `claude/esp32s3-gpspi-slave-bitlen` (`3a590aa`, not
merged or pinned here) makes the slave model report short transfers as ESP-IDF expects; with it
the runtime test reads `trans_len` 16. Once it is merged and `qemu_esp32.commit` is bumped, the
test can require 16.

## Pin update — 2026-12-23

`qemu_esp32.commit` and the workflow's exact-pin assertion now name
`575b64f8e3ea2f9c272b2b22f102e1c15d8a7945` (qemu_esp32 master after PRs #12 and #13). Since `79ab3c1` that adds:
- patch 0045: ESP32-S3 watchdog stages take effect, so the Task and interrupt watchdogs can now fire under QEMU;
- patch 0046: a GP-SPI slave short transfer reports the bits received, so ESP-IDF's `trans_len` reads 16 for the 16-bit partial transfer;
- `kicad/emsim.py`, which is not used here.

`firmware/exi-slave` is byte-identical between the two pins; `test_fixture_contract.py` passes 9/9 against the new pin's `main.c`. The runtime test now requires `trans_len` 16 on both boots (`driver_runtime_main.c`, `run_driver_runtime_tests.py`); 15 is no longer accepted. Before merge the same patches (0045 + 0046 on the series base) gave `trans_len` 16 on two boots in three local runs. The exact-pin result is the platform workflow on this commit.

## Dolphin host conformance (P3) — 2026-12-23

`dolphin.json` pins HelaFaye/dolphin `de5a873` (branch `claude/allthefish-sp2-p3`, fork only),
the `devkitpro/devkitppc` image digest and the SHA-256 of the two guests (`sp2test.dol` and
the deliberately wrong `sp2test-negative.dol`). The platform workflow's
`dolphin-sp2-conformance` job:
1. builds `dolphin-emu-nogui` at that commit;
2. builds both guests in the image and checks their hashes;
3. runs the guest against the fork's SP2 test mock on EXI channel 2, device 0;
4. requires the no-device run to exit 2 and the wrong-pattern run to exit 1.

`dolphin-sp2/*/result.json` and `trace.jsonl` are uploaded as the `dolphin-sp2-conformance`
artifact. The mock, guest and runner live in the fork under `Tools/AllTheFishSP2Test/`.

### Protocol v2 — 2026-12-23

The pins moved to HelaFaye/dolphin `01ed19d`, where the mock and guest speak protocol v2:
- every session opens with the 8-byte status exchange;
- the payload is carried in the same chip select as the "ready" status;
- a host may decline a ready payload, which is then carried again.

The guest hashes moved with the commit. Locally: PASS with 203 guest checks, and both negative
runs fail as required.

## Pin update to protocol v2 — 2026-12-23

`qemu_esp32.commit` and the workflow's exact-pin assertion now name
`f42b2daea08c0789b9c2b456ceaa9051d14152a4`: qemu_esp32 master after PRs #11–#16. Since
`575b64f` that adds:
- patch 0047: the EXI host's `sel`/`clk`/`desel`, for a transaction clocked in pieces;
- protocol v2 in `firmware/exi-slave` (`exi-slave-2`): readiness in the status, the payload in
  the same chip select, declines re-armed;
- `firmware/spi-slave-contract` (PR #11), not used here.

What changed here:
- `fixture_contract.py` and `test_fixture_contract.py` were rewritten for v2: the three states,
  status plus payload as one transaction, ready after `READY_AFTER_POLLS`, a declined payload
  armed again. They now refuse the v1 source.
- The workflow no longer patches the v1 `check.py`. It checks instead that the pinned v2 checker
  still asserts the sequence, the poll count, INT, declines and the payload bytes.

Local, before pushing:
- the 10 fixture contract tests pass on master's `main.c`, and the pin-map validator agrees;
- the v2 fixture (ESP-IDF v6.1.1) reads 24 of 24, with 8 of 8 declines, at 27 MHz and 1 MHz;
- the runtime test passes on two boots with partial `trans_len` `[16, 16]`.

## Dolphin to QEMU (P4) — 2026-12-24

`dolphin.json` now pins HelaFaye/dolphin `4a771be` (fork only). It adds the AllTheFish QEMU
bridge (SP2 device 16), the P4 guest `sp2test-p4.dol` and the runner `run_p4.py`.

The `dolphin-qemu-p4` job:
1. takes the Dolphin binary from `dolphin-sp2-conformance`, and the exi-slave `flash.bin` and
   QEMU from `sp2-exi-emulation`, all at the pins;
2. builds the P4 guest in the pinned devkitPPC image and checks its hash;
3. runs the cross-check unit tests;
4. runs the guest three times against the firmware in QEMU;
5. checks that blank flash gives no verdict.

Each run needs the guest's PASS and every cross-check of the bridge trace against the firmware
console (the list is in the fork's `Tools/AllTheFishSP2Test/README.md`). Results go up as the
`dolphin-qemu-p4` artifact.

This is evidence for the emulated chain only: this firmware, the ESP32-S3 model, the bridge and
Dolphin's EXI. It says nothing about console, board or timing behaviour.

## Writes — 2026-12-24

The pins move together:
- `qemu_esp32.commit` goes to `9afe296`, qemu_esp32 master after #17–#19. That adds the
  `exi-slave-3` writes and patch 0050, the EXI host's line buffer.
- `dolphin.json` goes to HelaFaye/dolphin `2130051`, where the mock, guest and runner do writes.

Protocol v2's writes are the contract's §4 step 7:
- a request takes the state to 3 (receiving);
- the payload goes in the session that shows state 3;
- declining after 8 bytes keeps the write armed;
- status byte 4 holds the result.

What the jobs check:
- `sp2-exi-emulation`: the pinned `check.py` runs 6 writes beside its reads. One of every three
  is corrupted at byte 100, and one of every three is declined first. The CI asserts the
  checker still checks the result byte, state 3 and the firmware's write reports.
- `fixture_contract.py`: parses `OP_WRITE`, `STATE_RECEIVING`, the result enum and status byte
  4, and refuses the `exi-slave-2` source.
- `dolphin-sp2-conformance`: requires writes of 1 and 2 sectors, matching and corrupted, and a
  declined write carried again.
- `dolphin-qemu-p4`: runs the guest's writes against the firmware, with four write
  cross-checks.

## Failure paths, and reports on UART0 — 2026-12-24

- **`qemu_esp32.commit` moves to `a7296ca`.** The fixture now sends its `exi-slave:` reports
  over UART0, which blocks rather than drops. ESP-IDF's USB-Serial-JTAG console drops output
  while its connection monitor judges the host gone, and it lost a line in 2 of 21 P4 runs.
- **`dolphin.json` moves to HelaFaye/dolphin `466926a`.** P4 now also runs:
  - a short read and a short write;
  - a refused 3-sector request, with a bounded wait;
  - a reset with a read pending. The runner resets QEMU through its monitor when it sees the
    guest's `0xE1` hook.

  The runner cross-checks each.
