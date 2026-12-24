# AllTheFish test implementation checklist

**Date:** 2026-12-22  
**Status:** P1 source-derived/host-contract checks passed (9/9 tests and 5/5 GPIO mappings); P2 QTests passed (22/22 cases). Board CI passed 2/2 and platform CI passed 4/4 on implementation checkpoint 9d7e8ae57b4f40998fbcec847172058c296c83e8. Runtime negative/recovery and queue/timeout tests remain open.  
**Parent strategy:** [TEST_STRATEGY.md](TEST_STRATEGY.md)  
**Execution branch:** claude/sp2-board-design (PR #6).

This checklist is intentionally ordered by dependency. Keep the existing ESP-IDF and QEMU pins stable while adding coverage. Do not combine the work with PCB, connector, power-design or unrelated firmware changes.

## P0 — preserve the validated baseline

- [x] Keep the HW-747 QEMU pin and its cache independent from the SP2 EXI QEMU pin/cache.
- [x] Keep ESP-IDF v6.1.1 pinned to commit 051e4c4eb20346e043cdd47bc388fde75ff8af63.
- [x] Keep the SP2 fixture QEMU pin at 79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff; no emulator pin bump was needed.
- [x] 2026-12-23: SP2 fixture QEMU pin moved to 575b64f8e3ea2f9c272b2b22f102e1c15d8a7945 (patches 0045/0046); the runtime test now requires partial `trans_len` 16.
- [x] 2026-12-23: SP2 fixture QEMU pin moved to f42b2daea08c0789b9c2b456ceaa9051d14152a4 (patch 0047, exi-slave protocol v2); fixture contract tests rewritten for v2.
- [x] 2026-12-24: SP2 fixture QEMU pin moved to a7296ca (reports on UART0), with HelaFaye/dolphin `466926a` (failure-path scenarios). Earlier the same day: to 9afe296e77c059258d41ba75fe99cf4235d09f3e (exi-slave-3 writes, patch 0050) with HelaFaye/dolphin `2130051`; P3 and P4 run writes.
- [x] Preserve the existing 24-read sweeps at 27 MHz and 1 MHz, full payload byte checks, status sequence/state checks, ready-line checks and descriptor-length checks. the exact-head platform rerun also passed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz.
- [x] Add exact AllTheFish, qemu_esp32 and Espressif QEMU base revisions to the SP2 QTest artifact manifest; the separate ESP-IDF jobs verify the pinned ESP-IDF version.
- [x] Re-run both existing board and platform workflows on the first code-bearing follow-up. Board workflow passed 2/2; platform workflow passed 4/4, including the QEMU/QTest job, HW-747 qualification and SP2 firmware-in-QEMU repeat-read sweeps.

**Exit:** baseline evidence remains independently reproducible and its limitations remain explicit.

## P1 — pin-map and ESP-IDF driver-contract coverage

- [x] Add a deterministic validator that follows the five fixture GPIO macros through the ESP32-S3 symbol pins, generated U1 net assignments, connector contacts and `nets.json`.
- [x] Add host-side framing tests for byte order, opcode/count/LBA fields, zero-filled reserved bytes, status sequence/state, and the synthetic payload pattern.
- [x] Add static source-contract checks for DMA-capable RX allocations, alignment-compatible buffer lengths, maximum transfer capacity, descriptor length reporting and queue/result retrieval ordering. These are not runtime DMA/queue stress tests.
- [ ] Add runtime tests for queue-full behavior, host timeout, descriptor ownership under delayed completion, short/partial transfers, missing/stuck ready and reset/re-arm.
- [x] Keep this fixture's test-only framing in a host test helper; do not present it as the production protocol.

**Exit:** wrong GPIO wiring, descriptor misuse and malformed-frame handling produce deterministic, actionable failures.

## P2 — QEMU device-model QTests

- [x] Build and run esp32s3-exi-host-test: 3/3 cases passed.
- [x] Build and run esp32s3-gpspi-test: 8/8 cases passed.
- [x] Build and run esp32s3-gpio-test: 8/8 cases passed.
- [x] Build and run esp32s3-brownout-test: 3/3 cases passed.
- [x] Upload QTest build/run logs and AllTheFish, qemu_esp32 and Espressif-QEMU revision metadata: [artifact 17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059).
- [x] Keep the SD-card SPI-device test out of any claim of 4-bit SDMMC coverage.
- [ ] Run the QEMU test suite under ASan/UBSan when QEMU model code is changed, as directed by qemu_esp32 testing documentation. (2026-12-24: run after 0047/0050, all 24 suites, no sanitizer findings; two test-synchronisation fixes in qemu_esp32 0051. Repeat on each later model change.)

**Exit:** each used QEMU model has direct register-level regression evidence, not just a successful QEMU binary build.

## P3 — Dolphin host conformance with a deterministic mock

- [x] Add a fork-only SP2 test-device implementation in HelaFaye/dolphin; do not submit AI-assisted changes upstream. (2026-12-23: `EXI_DeviceAllTheFishSP2Test`, branch `claude/allthefish-sp2-p3` at `de5a873`.)
- [x] Make the test guest exercise actual EXI channel 2/device 0 through Dolphin's EXI MMIO path. (libogc EXI calls; `Tools/AllTheFishSP2Test/guest`.)
- [x] Verify SetCS, immediate read/write/read-write, DMA read/write, transfer completion and repeated operations.
- [x] Verify that the guest driver can operate by polling and does not require an SP2 interrupt.
- [x] Add bounded guest-side timeouts and machine-readable pass/fail markers.
- [x] Run Dolphin headless in CI with a pinned commit and test guest image hash. (2026-12-23: `dolphin-sp2-conformance` in `platform-bringup.yml`, pins in `firmware/sp2-exi/dolphin.json`; first pass on `3543974`, run [51398540993](https://github.com/HelaFaye/AllTheFish/actions/runs/51398540993).)

**Exit:** the GameCube-side driver behavior is tested against Dolphin's real EXI controller/device dispatch, independently of the ESP32 model.

## P4 — Dolphin-to-QEMU emulated bridge

- [x] Write down the CS lifetime and byte/word-order contract between Dolphin EXI operations and ESP32 GP-SPI transactions. (2026-12-23, proposed: `sp2-p4-bridge-contract.md`, which also covers readiness by polling, protocol v2, and EXI DMA vs GDMA.)
- [x] Extend the test-side socket protocol if required to represent persistent select/session boundaries; current xfer is one CS-framed GP-SPI transfer. (done: patch 0047 `sel`/`clk`/`desel`)
- [x] Map GameCube immediate transfers and GameCube DMA deliberately; do not equate them to ESP32 GDMA. (done: contract §3; the bridge records the operation kind)
- [x] Test select/deselect, multi-operation command sequences, short transfers, timeout, ready polling and reset/recovery. (2026-12-24: P4 guest in HelaFaye/dolphin `466926a`: short read and short write, a refused request with a bounded wait, and a reset with a read pending through QEMU's monitor; the runner cross-checks each. Timeout here is the host's bounded wait; a slave that never arms is covered by the spi-slave contract.)
- [x] Run a GameCube test guest through Dolphin while the exact pinned ESP-IDF firmware runs in QEMU; collect traces from both sides. (2026-12-24: bridge in HelaFaye/dolphin `aad4659`; runner `run_p4.py` cross-checks both sides, `4a771be`; CI job `dolphin-qemu-p4`.)
- [ ] Keep this bridge test-only and fork-local. Do not turn it into a production Dolphin feature.

**Exit:** a named GameCube guest test drives the pinned emulated ESP32-S3 firmware through the actual Dolphin EXI path and the explicit bridge, with all framing and DMA semantics accounted for.

## P5 — OpenEMS-inspired scenario runner and result schema

- [ ] Define an AllTheFish-owned JSON/CSV scenario profile with deterministic virtual-time steps and explicit expected results.
- [ ] Include normal, repeated-read, boundary, malformed-header, delayed-ready, timeout, reset and modeled power-cut scenarios.
- [ ] Reuse the OpenEMS pattern of explicit input profiles, controlled lifecycle, named observations and serialized results; do not add OpenEMS as a dependency.
- [ ] Do not invoke OpenEMS Simulator-App; its documented behavior replaces/deletes the active Edge component configuration.
- [ ] Record hashes and exact source/tool pins, virtual timestamps, actual transfer lengths, status/ready state, reset cause and payload digests.
- [ ] Keep virtual-time values clearly distinct from instrument timestamps and physical measurements.

**Exit:** one scenario definition can be replayed deterministically by the appropriate QEMU and/or Dolphin runner and produces a comparable machine-readable report.

## P6 — physical bench tests

- [ ] Complete the applicable unpowered continuity/isolation and physical safety gates before applying power or connecting a console.
- [ ] Use a controlled 3.3 V host/master fixture before any GameCube connection.
- [ ] Capture CS, SCLK, GC_OUT, GC_IN and INT at 1 MHz, 10 MHz and the measured target-console EXI clock.
- [ ] Measure actual slave output-valid time, setup/hold margin, CS framing, ready assertion/release and reset behavior with suitable instruments.
- [ ] Measure raw SP2 rail and switched rail, current, inrush, reset ramp and brown-out response on the actual power path.
- [ ] Verify real 4-bit SDMMC initialization, card detection, mount and read/write integrity; do not substitute an SPI-mode SD QEMU test.
- [ ] Run the finalized Swiss driver against the physical board and exact protocol revision.
- [ ] Archive raw captures, instrument setup, board revision, firmware hash, source hashes, conditions and independent review.

**Exit:** hardware claims are supported by identified physical hardware, raw evidence and approved project qualification records.

## Deferred until the product interfaces exist

- [ ] Production command/protocol conformance: only after the command set, framing, timeout, reset and error behavior are versioned.
- [ ] SDMMC firmware-in-QEMU: only after the exact SDMMC peripheral/controller path is supported and validated by the selected emulator. Until then, use physical SDMMC tests.
- [ ] Wi-Fi/BBA application compatibility: only after the board-side network service, host protocol and Swiss integration are implemented. QEMU Wi-Fi model tests alone are not BBA compatibility.
- [ ] Long-duration throughput and stress: keep separate from fast PR regression jobs; publish load, duration, seed, thermal and power conditions.
- [ ] Physical RF, antenna, enclosure, mechanical retention and DOL-001 clearance: keep outside emulator acceptance.

## Change-control rules

- [ ] Integrate new checks into the existing board/platform workflows when their purpose and triggers fit; do not duplicate workflow setup.
- [ ] Keep exact QEMU and ESP-IDF pins visible in logs and artifacts.
- [ ] Update this checklist, TEST_STRATEGY.md, PLAN.md, PROGRESS.md and ENGINEER_HANDOFF.md when a gate changes.
- [ ] Report passed, failed, skipped and not-yet-implemented cases separately.


## Verified checkpoint — 2026-12-22

- Source/test checkpoint: [9d7e8ae57b4f40998fbcec847172058c296c83e8](https://github.com/HelaFaye/AllTheFish/commit/9d7e8ae57b4f40998fbcec847172058c296c83e8).
- Board workflow: [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432), 2/2 jobs passed.
- Platform workflow: [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773); both QEMU build jobs, HW-747 qualification, and SP2 QTest/host-contract job passed. The separate SP2 firmware-in-QEMU sweep completed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz; both ended at status a7f11700.
- Host/source-contract suite: 9/9 tests passed. Fixture GPIO/netlist validator: all five pins passed.
- QTest suite: 22/22 cases passed across the four named targets. Artifact: [17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059).
- Remaining P1 work is runtime queue exhaustion/timeout, delayed completion and ownership, partial transfers, ready-line faults, and reset/re-arm. QTest coverage does not supply those ESP-IDF driver-runtime cases.
