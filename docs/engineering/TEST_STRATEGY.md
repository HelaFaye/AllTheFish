# AllTheFish test strategy: GameCube EXI, ESP32-S3, and scenario simulation

**Date:** 2026-12-22  
**Status:** P1 source-derived/host-contract checks and P2 device-model QTests passed on implementation checkpoint 9d7e8ae57b4f40998fbcec847172058c296c83e8; board CI passed 2/2 and platform CI passed 4/4, including the repeated firmware-in-QEMU EXI sweeps. No QEMU/ESP-IDF pin, firmware source, schematic or PCB was changed.  
**Target:** the unified-slave SP2 design: the ESP32-S3 is the sole GameCube SP2 device; the microSD card is behind the ESP32-S3 on its separate 4-bit SDMMC interface.

## 1. Purpose and evidence boundary

The test system must distinguish three different things:

1. **GameCube host behavior:** the EXI controller's channel/device selection, chip-select lifetime, immediate transfers, DMA transfers, transfer-complete state, and interrupt/polling behavior.
2. **ESP32-S3 peripheral and firmware behavior:** the ESP-IDF SPI-slave driver, GP-SPI2 hardware path, DMA descriptors, ready/interrupt GPIO, and the AllTheFish command framing.
3. **System scenarios:** repeatable sequences of requests, readiness delays, resets, supply events and fault injections, with machine-readable results.

Use the repositories for complementary purposes rather than treating any one emulator as a complete model:

- [HelaFaye/dolphin](https://github.com/HelaFaye/dolphin) is the GameCube/Wii host-side EXI reference and, later, a fork-local host conformance harness.
- [HelaFaye/qemu_esp32](https://github.com/HelaFaye/qemu_esp32) supplies ESP32-S3 peripheral models, QTests, firmware-in-QEMU execution, GPIO modeling, and fault-injection patterns.
- [OpenEMS/openems](https://github.com/OpenEMS/openems) supplies useful patterns for deterministic scenario profiles, controlled test lifecycles, virtual-clock steps, and collected result channels. It is not an AllTheFish runtime dependency or an electrical model of this board.

No result from Dolphin, QEMU, OpenEMS, host tests, compilation, KiCad ERC/DRC, or a synthetic fixture qualifies physical signal integrity, rail behavior, SDMMC operation, RF performance, mechanical fit, or GameCube compatibility. Those claims require appropriately instrumented physical tests on the actual target.

## 2. Exact baseline and pinned sources

### AllTheFish

The existing PR #6 branch is claude/sp2-board-design. The branch tip before this implementation is 7cd1d01326c711b8656d723c2e0f993f463e95a0; it is a documentation-only descendant of the latest source/test checkpoint f8fdc4752a144fcde0294082baa1acfcc2e66442.

At f8fdc47, the exact-head board workflow passed 2/2 jobs and 96/96 regression tests, plus the 22-test Phase A record-validator suite: [board workflow 51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754). The exact-head platform workflow passed 4/4 jobs: [platform workflow 51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845).

The existing synthetic SP2 EXI fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz. The reads alternated 512- and 1024-byte payloads, verified every synthetic payload byte, checked the status sequence/state and active-low ready transition, and verified the firmware's full descriptor-length report. These are QEMU virtual-time and software/protocol results; they do not measure physical turnaround or SPI edges.

The current schematic-derived SP2 signal map is:

| SP2 contact | GameCube-side direction | AllTheFish net | ESP32-S3 GPIO | Test role |
|---|---|---|---:|---|
| 3 | optional interrupt/ready to console | SP2_INT | 14 | Open-drain, active-low ready |
| 4 | clock from console | SP2_CLK | 12 | GP-SPI2 SCLK |
| 5 | data from console | SP2_GC_OUT | 11 | ESP32-S3 slave data-in / MOSI |
| 6 | data to console | SP2_GC_IN | 13 | ESP32-S3 slave data-out / MISO |
| 7 | chip select from console | SP2_CS | 10 | GP-SPI2 CS |

Contacts 1, 2 and 8 are power/ground contacts, not additional SPI signals. The SP2 interrupt is optional and Swiss does not provide an SP2 interrupt service; firmware and host software must remain correct with polling. The fixture's GPIO assignments must continue to be checked against the AllTheFish netlist contract.

### ESP-IDF and QEMU

AllTheFish pins ESP-IDF v6.1.1 at commit 051e4c4eb20346e043cdd47bc388fde75ff8af63, using the existing container image digest in firmware/AGENTS.md.

The SP2 fixture uses a separate QEMU pin, a7296cafdb0a245d5a088537915b58cdbffeff8f (moved on 2026-12-24 from 9afe296 for the fixture's reports on UART0, and earlier that day from f42b2da for exi-slave-3 writes and patch 0050; on 2026-12-23 from 575b64f for patch 0047 and protocol v2; before that from 79ab3c1 for patches 0045/0046), in firmware/sp2-exi/qemu_esp32.commit. Keep it separate from the older, independently qualified HW-747 QEMU pin in firmware/hw747-platform/qemu_esp32.commit. Do not float either dependency to a branch head as part of test work.

### Reference repository revisions reviewed

- Dolphin: HelaFaye/dolphin master at dace086c4f9c1954bb9306a5a15b489dc5a98483. P3 conformance code: branch `claude/allthefish-sp2-p3` at `de5a873` (fork only).
- QEMU ESP32: the AllTheFish fixture pin is a7296cafdb0a245d5a088537915b58cdbffeff8f (qemu_esp32 master after PRs #17–#20, 2026-12-24; was 9afe296, f42b2da, before that 575b64f and 79ab3c1).
- OpenEMS: OpenEMS/openems develop at 517119ccaf1906666676cfeeee2662b4513e5aad.

## 3. Test architecture

The intended test path is layered. Each layer should have a narrow claim and a reproducible input.

### Layer A — schematic, firmware pin-map and configuration contracts

Keep the existing KiCad netlist export, source/net assertions, footprint checks, ERC/DRC reporting and Phase A validator in their current workflows.

Add a focused regression that compares the five SP2 signal assignments in the schematic/netlist with the pin constants used by the pinned synthetic fixture and, later, production firmware:

- CS GPIO10
- console-to-ESP32 data GPIO11
- SCLK GPIO12
- ESP32-to-console data GPIO13
- optional active-low open-drain INT GPIO14

The regression should fail on a swapped direction, a changed GPIO, or a mismatch between the fixture and the schematic. It should parse the actual pinned fixture source fetched by CI rather than silently maintaining a second hand-copied pin table. Preserve the distinction between logical net names and signal direction from the console's perspective.

This layer proves source consistency only. It does not prove that the physical connector or PCB routes those nets correctly.

### Layer B — ESP-IDF driver-contract and firmware unit tests

Build firmware with the pinned ESP-IDF v6.1.1 toolchain. Tests should be organized around the documented SPI-slave API contract and the exact driver source/header at the pinned commit.

Required cases:

- RX DMA buffer starts on a 4-byte boundary; DMA RX buffer size is a multiple of four bytes.
- Requested transfer length does not exceed the configured maximum transfer size.
- Actual trans_len is checked against the requested length after completion; never assume the master clocked the full descriptor.
- A queued descriptor and its buffers are treated as owned by the driver until the completion result is retrieved. Every queued transaction has a matching result retrieval unless the documented no-return-result mode is deliberately used with its required callback.
- Queue depth and timeout behavior are tested, including a full queue and a host that never clocks a queued descriptor.
- Short, exact, and over-capacity transfers have explicit expected outcomes.
- Callback code that runs in interrupt context is bounded and uses only ISR-safe operations; verify IRAM requirements when the selected interrupt configuration requires them.
- Re-arm behavior is exercised after success, short transfer, reset, and error paths.
- Firmware rejects malformed headers and unsupported commands without arming a payload or leaving INT asserted.
- The idle and fault states leave CS inactive and do not drive the open-drain INT line high against another device.

Prefer pure host tests for framing/codec logic and firmware tests for behavior that depends on ESP-IDF. Do not mistake symbol presence in an ELF or an internal DMA-capable heap allocation for a DMA transaction test.

The synthetic fixture is still not a production protocol specification. Its current 8-byte header, status bytes, one read-preparation opcode, and LBA-dependent payload pattern are test-fixture details only.

### Layer C — qemu_esp32 device-model QTests

The pinned QEMU source has a documented device-test suite. Add the relevant QTests to the existing SP2 QEMU build path rather than creating a second workflow with duplicate setup.

| QTest | What it should protect for AllTheFish | What it does not prove |
|---|---|---|
| esp32s3-exi-host-test | Test-side EXI-host device framing, full-duplex words, GDMA, CS-framed completion, transaction-done state, armed/unarmed behavior, INT transitions and host wait timeout | GameCube EXI channel arbitration or GameCube EXI DMA |
| esp32s3-gpspi-test | GP-SPI controller phases, CS, SCLK/MOSI pin timing, GDMA and modeled pin transitions | ESP32-S3 slave firmware behavior or real-board edge timing |
| esp32s3-gpio-test | GPIO matrix/pulls, open-drain behavior, interrupt transitions and logic-analyzer drive semantics used by INT | Board pull-up value, line capacitance, voltage thresholds or physical timing |
| esp32s3-brownout-test | Modeled supply events, brown-out detector behavior and reset/power-cut state transitions | Actual SP2 source impedance, load-switch inrush, voltage droop or board reset ramp |

Build and run the tests using the commands documented in the pinned QEMU docs/testing.md: build each selected QTest target under tests/qtest with Ninja, then run it with QTEST_QEMU_BINARY pointing at the matching qemu-system-xtensa. Preserve QEMU's test output as a CI artifact and record the exact QEMU pin and base commit.

Do not include the SD-card SPI-device QTest as evidence for AllTheFish's 4-bit SDMMC path. The board puts the microSD behind the ESP32-S3 SDMMC host; SPI-mode SD tests cover a different interface. Do not claim SDMMC coverage until the exact ESP32-S3 SDMMC path is modeled and validated, or the physical card test is run.

QEMU's esp32s3.exi-host is a test-side GP-SPI master. Its spi=2 argument selects ESP32-S3 GP-SPI2; it does not mean GameCube EXI channel 2/device 0. Its xfer command performs a CS-framed GP-SPI transfer. The model is not a GameCube EXI controller and does not implement GameCube channel arbitration or GameCube-side DMA.

### Layer D — firmware-in-QEMU SP2 integration

Keep the existing firmware/exi-slave fixture fetched from the pinned qemu_esp32 commit. Keep its firmware source and test harness in qemu_esp32 rather than copying a second version into AllTheFish.

Retain the existing baseline:

- ESP-IDF v6.1.1 exact commit check.
- QEMU exact commit check and separate build/cache from HW-747 QEMU.
- Repeated 8-byte phase-A header/status transfer.
- Wait for active-low INT before phase B; verify INT releases and phase A is re-armed.
- Alternating one- and two-sector synthetic payloads, with every byte checked.
- Full descriptor-length reports checked after the last transfer.
- Existing 27 MHz and 1 MHz sweeps, each with 24 reads.

Expand the fixture and checker with negative and recovery scenarios, in this order:

1. Header lengths 0 through 7, unsupported opcode, count 0, and count above the fixture's two-sector limit.
2. A host polling before the slave is armed; verify bounded retry/timeout behavior without accepting stale status.
3. A missing ready transition and a ready line that does not release after phase B.
4. A truncated phase-A or phase-B transfer and a descriptor reporting fewer bits than requested.
5. Reset between phase A and phase B, then verify clean boot/re-arm with no stale transaction.
6. Repeated reads with sequence wrap and changing LBAs; verify that a previous payload is never replayed.
7. Queue exhaustion and delayed completion, with every descriptor eventually reclaimed.
8. Fault-injected power/brownout events where the QEMU model supports them; verify reset cause and protocol recovery, not board-level voltage behavior.

Do not write tests that infer physical turnaround from QEMU's virtual timestamps. Record them as emulator timing diagnostics only. When fixture code changes, update the qemu_esp32 source, validate it there, then change the AllTheFish pin only in a separately reviewed dependency update.

### Layer E — Dolphin GameCube-host conformance

Use Dolphin's EXI implementation to define and later exercise GameCube-side behavior. The inspected source establishes:

- SP2 maps to EXI channel 2, device 0.
- EXI channel code switches the selected device through SetCS.
- Immediate transfers dispatch to ImmRead, ImmWrite, or ImmReadWrite.
- DMA transfers dispatch to DMARead and DMAWrite.
- Transfer completion is exposed through channel status, and device interrupts contribute to EXI interrupt state.
- Channel 2 does not use the ordinary external-presence bit in the same way as channels 0 and 1; do not make SP2 readiness depend on an assumed presence interrupt.

Implement this in two separable steps in the HelaFaye Dolphin fork:

**E1 — deterministic mock device.** Add a test-only SP2 EXI device selected as channel 2/device 0 and a small GameCube test DOL/ELF that drives the real Dolphin EXI MMIO path. The mock returns known status/payload data and records transaction boundaries. Cover device selection, CS assertion/deassertion, 1–4 byte immediate operations, DMA read/write, transfer-complete status, repeated transactions, and polling with no SP2 interrupt. Run headless and emit a stable machine-readable result marker.

**E2 — QEMU firmware bridge.** After E1 passes, add a fork-local bridge from the Dolphin test device to the qemu_esp32 EXI-host socket. Specify and test how Dolphin's EXI chip-select lifetime maps to the QEMU host's CS-framed transfers. The current QEMU xfer command frames one GP-SPI transfer; it is not by itself a persistent GameCube EXI CS session. If the host driver keeps CS asserted across multiple EXI operations, extend the test-side socket protocol with explicit selection/session boundaries or a transaction adapter that preserves the exact framing. Map immediate and DMA operations deliberately; do not assume GameCube EXI DMA is equivalent to ESP32 GDMA.

Only a passing E2 run demonstrates an end-to-end emulated GameCube-host-to-ESP32-firmware software path. It still does not prove console electrical compatibility or timing on a real DOL-001.

Dolphin's repository-level AGENTS.md and Contributing.md explicitly prohibit AI/LLM-assisted contributions upstream. Any AI-assisted test harness or bridge work must remain in the HelaFaye fork; do not submit it to dolphin-emu upstream. If fork-local C++ code is later added, follow the fork's coding-style requirements, including its clang-format version.

### Layer F — deterministic scenario profiles and telemetry

Borrow the useful OpenEMS testing patterns without bringing OpenEMS into AllTheFish:

- Use explicit scenario inputs rather than hidden test state.
- Give each scenario a deterministic clock and ordered steps.
- Separate input profiles from the component/harness being tested.
- Collect named observations and serialize the result.
- Use a test lifecycle equivalent to activate, advance one or more cases, and deactivate/tear down.

OpenEMS examples reviewed include its simulator's CSV/direct and single-value datasources, time-leap simulation clock, selected-channel collection, and JUnit ComponentTest lifecycle. These patterns are useful for organizing tests; OpenEMS's energy-management components do not model the AllTheFish board.

Implement an AllTheFish-owned JSON/CSV scenario format consumed by the QEMU and Dolphin test runners. A scenario may define relative virtual time, requested operation, LBA/count, host clock, ready timeout, reset/power event, expected result, and collected fields. At minimum, record:

- AllTheFish commit and source/test checkpoint.
- ESP-IDF commit and container digest.
- qemu_esp32 commit and Espressif QEMU base commit.
- Dolphin commit and guest-test image hash when the Dolphin layer is used.
- Scenario file hash, seed, host clock, requested/actual transfer lengths, status sequence, ready transitions, reset cause, and payload digest.
- Virtual timestamps with an explicit virtual label; physical captures with wall-clock/instrument time and instrument setup kept separately.

Do not run OpenEMS's Simulator-App as part of AllTheFish tests. Its documentation warns that it takes control of the full OpenEMS Edge application and deletes existing component configurations. Do not reuse OpenEMS EVSE/grid/ESS values as board-current, rail-voltage, thermal, or inrush models. Scenario profiles may schedule externally driven events; they do not establish electrical behavior.

### Layer G — physical qualification

The physical test plan remains separate from routine CI and must use the actual board revision and a controlled, reviewed bench setup.

Minimum evidence before claiming the SP2 transport works electrically:

1. Verify the unpowered connector/contact mapping and ground/power isolation against the reviewed schematic and actual assembled hardware.
2. Use a controlled 3.3 V host/master fixture first; do not connect a GameCube until the physical and electrical safety gates permit it.
3. Capture CS, SCLK, console-to-ESP32 data, ESP32-to-console data, and INT simultaneously with suitable probes/instruments. Measure output-valid time, setup/hold margin, CS framing, edge integrity and ready-to-payload delay at 1 MHz, 10 MHz and the measured target-console EXI clock. Do not assume 27 MHz is the actual clock until measured.
4. Measure raw SP2 rail, load-switch output, board current, inrush, reset ramp and brown-out behavior with the actual power path. QEMU supply events do not substitute for these measurements.
5. Verify real 4-bit SDMMC card initialization, identification, mount, read/write integrity and card-detect behavior on the physical board. The current EXI fixture has no SDMMC or FAT implementation.
6. Validate the finalized Swiss host driver against the physical board and exact protocol revision. Stock Swiss compatibility is not implied by the current architecture.

Retain captures, raw logs, board serial/revision, firmware and source hashes, instrument model/probe setup, test conditions and independent review. Do not turn a successful software/emulation test into a physical qualification status.

## 4. Acceptance vocabulary

Use these labels consistently in CI, issue comments and engineering handoffs:

- **Source-contract pass:** schematic, firmware pin map, or API contract is consistent.
- **Host-unit pass:** pure codec or state-machine tests pass.
- **QTest pass:** the specific QEMU device-model behavior tested passes.
- **Firmware-in-QEMU pass:** the built ESP-IDF image passes the named synthetic/modelled scenarios.
- **Dolphin EXI pass:** the GameCube host software path passes in Dolphin with the named mock or QEMU bridge.
- **Bench verified:** measurements were made on identified physical hardware with raw evidence and test conditions retained.
- **Hardware qualified:** only after the project-specific physical gates and independent review are complete.

Every report must state what was not tested. In particular, do not report a generic “SP2 passed” when only the QEMU GP-SPI fixture passed.

## 5. Source references

### AllTheFish and firmware baseline

- [AllTheFish PR #6](https://github.com/HelaFaye/AllTheFish/pull/6)
- [AllTheFish SP2 fixture notes](../../firmware/sp2-exi/README.md)
- [AllTheFish platform workflow](../../.github/workflows/platform-bringup.yml)
- [AllTheFish SP2 board design record](board-design.md)
- [AllTheFish schematic net contract](../../hardware/sp2-board/schematic/nets.json)
- [ESP-IDF SPI slave API guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html)
- [Pinned ESP-IDF v6.1.1 SPI slave header](https://github.com/espressif/esp-idf/blob/051e4c4eb20346e043cdd47bc388fde75ff8af63/components/esp_driver_spi/include/driver/spi_slave.h)
- [Pinned ESP-IDF v6.1.1 SPI slave implementation](https://github.com/espressif/esp-idf/blob/051e4c4eb20346e043cdd47bc388fde75ff8af63/components/esp_driver_spi/src/gpspi/spi_slave.c)

### Dolphin

- [Dolphin EXI slot/channel mapping](https://github.com/HelaFaye/dolphin/blob/dace086c4f9c1954bb9306a5a15b489dc5a98483/Source/Core/Core/HW/EXI/EXI.cpp)
- [Dolphin EXI channel MMIO, immediate/DMA dispatch and CS](https://github.com/HelaFaye/dolphin/blob/dace086c4f9c1954bb9306a5a15b489dc5a98483/Source/Core/Core/HW/EXI/EXI_Channel.cpp)
- [Dolphin EXI device interface](https://github.com/HelaFaye/dolphin/blob/dace086c4f9c1954bb9306a5a15b489dc5a98483/Source/Core/Core/HW/EXI/EXI_Device.h)
- [Dolphin EXI default device operations](https://github.com/HelaFaye/dolphin/blob/dace086c4f9c1954bb9306a5a15b489dc5a98483/Source/Core/Core/HW/EXI/EXI_Device.cpp)
- [Dolphin fork contribution policy](https://github.com/HelaFaye/dolphin/blob/dace086c4f9c1954bb9306a5a15b489dc5a98483/AGENTS.md)
- [Dolphin coding style and legal requirements](https://github.com/HelaFaye/dolphin/blob/dace086c4f9c1954bb9306a5a15b489dc5a98483/Contributing.md)

### QEMU ESP32

- [Pinned QEMU test strategy](https://github.com/HelaFaye/qemu_esp32/blob/a7296cafdb0a245d5a088537915b58cdbffeff8f/docs/testing.md)
- [Pinned synthetic EXI-slave fixture](https://github.com/HelaFaye/qemu_esp32/tree/a7296cafdb0a245d5a088537915b58cdbffeff8f/firmware/exi-slave)
- [Pinned GP-SPI/EXI-host implementation patch](https://github.com/HelaFaye/qemu_esp32/blob/a7296cafdb0a245d5a088537915b58cdbffeff8f/patches/espressif-qemu/0044-esp32s3.gpspi-slave-mode-and-an-EXI-host-to-drive-it.patch)
- [QEMU patch-series base](https://github.com/HelaFaye/qemu_esp32/blob/a7296cafdb0a245d5a088537915b58cdbffeff8f/patches/espressif-qemu/BASE)

### OpenEMS

- [OpenEMS simulator documentation](https://github.com/OpenEMS/openems/blob/517119ccaf1906666676cfeeee2662b4513e5aad/io.openems.edge.simulator/readme.adoc)
- [OpenEMS simulator component test example](https://github.com/OpenEMS/openems/blob/517119ccaf1906666676cfeeee2662b4513e5aad/io.openems.edge.simulator/test/io/openems/edge/simulator/io/SimulatorIoDigitalInputOutputImplTest.java)
- [OpenEMS ComponentTest harness](https://github.com/OpenEMS/openems/blob/517119ccaf1906666676cfeeee2662b4513e5aad/io.openems.edge.common/src/io/openems/edge/common/test/ComponentTest.java)
- [OpenEMS simulator app test and lifecycle](https://github.com/OpenEMS/openems/blob/517119ccaf1906666676cfeeee2662b4513e5aad/io.openems.edge.simulator/test/io/openems/edge/simulator/app/SimulatorAppImplTest.java)


## 8. Initial CI implementation boundary

The first executable slice adds a source-derived GPIO validator and host-side tests for the
pinned fixture's current header/status/payload contract. The pin validator derives GPIO
numbers from the ESP32-S3 symbol and checks both U1 pin/net and SP2 connector-contact
assignments; it does not maintain a second GPIO-number table. The host tests parse protocol
constants and the synthetic payload expression from the fetched `main.c`, then test byte
order, count/LBA limits, status sequence/state, reserved zeros and payload bytes.

The same tests perform static source checks for DMA-capable receive-buffer allocation,
four-byte-compatible descriptor sizes, maximum transfer capacity and retrieval of a queued
payload descriptor. They do not prove runtime pointer alignment, queue exhaustion/timeout,
ISR callback safety or recovery from partial transfers.

The existing SP2 QEMU build/cache now includes four documented QTests:
`esp32s3-exi-host-test`, `esp32s3-gpspi-test`, `esp32s3-gpio-test` and
`esp32s3-brownout-test`. They remain emulator-model tests. The QEMU pin and the separate
HW-747 QEMU pin remain independent, and the SD-over-SPI test is not treated as 4-bit SDMMC
coverage.


## 9. Verified P1/P2 CI evidence — 2026-12-22

Implementation checkpoint: [9d7e8ae57b4f40998fbcec847172058c296c83e8](https://github.com/HelaFaye/AllTheFish/commit/9d7e8ae57b4f40998fbcec847172058c296c83e8).

- Board workflow [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432): 2/2 jobs passed.
- Platform workflow [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773): QEMU build, SP2 QEMU/QTest, and HW-747 platform jobs passed. The repeated EXI firmware-in-QEMU job passed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, both ending at a7f11700; all four platform jobs passed.
- Pin-map validator: all five fixture macros match the ESP32-S3 symbol, U1 net assignment, nets.json, and connector contact: GPIO10/12/11/13/14.
- Host/source-contract suite: 9/9 tests passed, including the golden read-header vector, fixed status signature, fixed payload byte vectors, DMA buffer/length constraints, descriptor capacity and queue/result retrieval ordering.
- QEMU QTests: 22/22 cases passed — EXI-host 3, GP-SPI 8, GPIO 8, brown-out 3. Logs and manifest: [SP2 QEMU artifact 17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059).
- Exact pins: ESP-IDF 051e4c4eb20346e043cdd47bc388fde75ff8af63; qemu_esp32 a7296cafdb0a245d5a088537915b58cdbffeff8f; Espressif QEMU base 7411393a2f61e6f0b05af00276d30780769e0839.

This evidence validates the named host/source contracts and emulator models. It does not validate the real GameCube EXI controller or channel arbitration, GameCube-side DMA, physical timing/levels, 4-bit SDMMC, board power/inrush, RF, mechanical fit, or Swiss compatibility. P1 runtime queue/timeout/recovery cases remain open.


### Completed existing fixture regression

The same exact-head platform run also rebuilt the synthetic ESP-IDF v6.1.1 fixture and ran the existing two-phase GP-SPI2 EXI host scenario. It completed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, with all payload bytes checked, ready/status sequencing intact, and final status a7f11700 for both sweeps. Artifact: [SP2 firmware-in-QEMU 17532684020](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17532684020). These results remain virtual-model evidence only.
