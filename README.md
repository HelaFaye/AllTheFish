# AllTheFish

AllTheFish is an experimental Nintendo GameCube Serial Port 2 (SP2) expansion project.

The proposed system combines:

- An SP2-connected microSD storage path intended to preserve compatibility with existing GameCube software and Swiss workflows.
- An ESP32-S3 coprocessor path for network, Bluetooth, and other services.
- An optional downstream I2SPI v3 chain.

The initial prototype is an **ESP32-S3 SuperMini HW-747 V0.0.2** using an **ESP32-S3FH4R2** (4 MB in-package Quad-SPI flash + 2 MB in-package Quad-SPI PSRAM). Its 18 outer pads, 20 underside GPIO pads, mirrored viewing conventions, and board caveats are recorded in the [canonical pinout inventory](hardware/boards/hw-747-v0.0.2/pinout.json).

This repository starts with an engineering audit, not a fabrication-ready design. The supplied baseline handoff contains several electrical and protocol inconsistencies that must be resolved before schematic capture, PCB layout, or hardware ordering.

## Current status

**Stage: PRs #2–#4 merged; one-shot SPI2/SPI3 reporting and capture-profile status are explicitly scoped. Physical qualification remains open.**

PR [#2 — Assess ESP32-S3 GPIO resources and SPI slave constraints](https://github.com/HelaFaye/AllTheFish/pull/2) was merged on 2026-12-02 with merge commit [`a68bf983bd7ab96f76351f82d16f35c907c8093d`](https://github.com/HelaFaye/AllTheFish/commit/a68bf983bd7ab96f76351f82d16f35c907c8093d). PR [#3 — Scope one-shot SPI capture results to vector matching](https://github.com/HelaFaye/AllTheFish/pull/3) followed with merge commit [`2c2f251c81fa5d43cc438e094c34dd70eb4fbb94`](https://github.com/HelaFaye/AllTheFish/commit/2c2f251c81fa5d43cc438e094c34dd70eb4fbb94). It replaces the one-shot generic PASS marker with `SPI_CAPTURE_VECTOR_RESULT: MATCH|MISMATCH`, explicitly marks exact wire length as requiring a logic-analyzer trace, and adds a regression test to the existing platform workflow.\n\nPR [#4 — Separate SPI bench status from platform qualification](https://github.com/HelaFaye/AllTheFish/pull/4) merged on 2026-12-03 at commit [`400f4d7`](https://github.com/HelaFaye/AllTheFish/commit/400f4d7e3c61297355e2bdc977fd29a871c771d3). The capture-enabled image now emits `PLATFORM_PROFILE: CAPTURE_BENCH_OPT_IN` and its independent `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL` result before entering the blocking fixture wait. The bench starts only after base flash/PSRAM/internal-heap/SPI-API prerequisites pass; otherwise it reports `SPI_CAPTURE_SKIPPED`. The normal profile alone emits `PLATFORM_QUALIFICATION_PASS/FAIL`. Exact PR-head platform run [47003661995](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995) passed both jobs, including four UART parser tests, seven capture/profile contract tests, both ESP-IDF builds/ELF inspections, and normal-image QEMU startup/memory smoke. The capture-enabled image was not booted. Artifact [15671327280](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15671327280).\n\n[Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open for unresolved SP2, SD-safe control, power-domain, physical-board and EXI/Swiss blockers.

**PR #2 merge-head software evidence (`fd895cb3918f92329ffea314a2b449d9a924dbb9`):**

- Board validation [46983383872](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383872) passed **22 Phase A regression tests** and verified the blank schema-v2 record against all 38 canonical pad positions. This validates record structure/provenance, not the physical board.
- Platform qualification [46983383930](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930) passed both jobs. The normal profile kept `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` disabled; the separate opt-in profile enabled it and its ELF contained the experiment entry point and all four SPI-slave API symbols. The normal firmware image passed QEMU startup/memory smoke. The opt-in image was compile/ELF-inspected only and was not booted. Qualification artifact: [15658384691](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930/artifacts/15658384691).
- The Phase A validator now requires recorded operator/reviewer identities to differ for a reviewed disposition (case/whitespace insensitive). It cannot prove actual human independence; that remains a process/review requirement.

The harness has three selectable paths: SPI2 full duplex; SPI3 receive-only; and paired SPI2/SPI3 with the temporary GPIO13-to-GPIO9 MISO tap. It queues one 16-byte transaction and is only a controlled-master bench fixture, not a sustained capture engine or GameCube-facing snooper. Candidate pins remain provisional.



**Latest firmware software gate — PR #3:** [platform workflow 46985551306](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306) passed both jobs on PR head `d568044ba81602ae994af6226d5d3a50b79ab75f`, subsequently merged to `main` at `2c2f251c81fa5d43cc438e094c34dd70eb4fbb94`. It passed four existing UART parser tests, four new result-contract tests, the pinned ESP-IDF v6.1.1 build, the normal/default-off profile, the isolated enabled capture build and ELF checks, and the normal-image QEMU startup/memory smoke. The enabled capture image was not booted. Artifact: [15663290201](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306/artifacts/15663290201).

The opt-in firmware's vector result is explicitly limited to a fixed-buffer comparison. Per ESP-IDF v6.1.1, `trans_len` saturates at the configured descriptor length on an overlong master transfer; a result showing 128 bits therefore does not prove exactly 128 clocks. The firmware emits `SPI_CAPTURE_WIRE_LENGTH: LOGIC_ANALYZER_REQUIRED`; a retained CS/SCLK trace is required.

**Physical status remains `NOT_QUALIFIED`.** No board photographs, continuity values, BAT/charger/regulator identification, rail/power-tree measurements, reset captures, actual-board flash/PSRAM/USB recovery, SPI transaction, DMA transaction, logic-analyzer trace, MISO electrical result, EXI timing capture or Swiss compatibility result have been produced. No PCB release, fabrication or GameCube-host connection is authorized.

## Design principles

- **Evidence before implementation.** Separate source-backed facts, calculations, design proposals, and hardware measurements.
- **Preserve existing interfaces.** Treat the SD2SP2 SP2 footprint and the normative I2SPI v3 document as reference interfaces, not as informal guidance.
- **Fail safe.** Reset and fault states must leave all peripheral chip selects inactive and avoid bus contention.
- **No undocumented protocol changes.** AllTheFish-specific framing must be identified as an adapter protocol; it must not be described as stock I2SPI v3 behavior.
- **Simulation is not hardware validation.** QEMU and host-side models are useful for regression and fault injection, but electrical timing and GameCube compatibility still require measurements on real hardware.

## Reference material

- [SD2SP2](https://github.com/citrus3000psi/SD2SP2) — SP2 connector symbol, PCB footprint, netlist, and mechanical precedent.
- [I2SPI v3 specification](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/docs/I2SPI.md) — normative chain protocol and optional SPI_READY extension.
- [I2SPI protocol constants](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/src/sensorinterface/ATTinyCSProtocol.h) — shared v3 command and status definitions.
- [qemu_esp32](https://github.com/HelaFaye/qemu_esp32) — ESP32 firmware emulation, board modelling, and fault-injection approach.
- [Swiss](https://github.com/Extrems/Swiss) — GameCube EXI implementation and storage integration reference.
- [ESP32-S3 Series Datasheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf) and [ESP32-S3 hardware design guidelines](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html) — FH4R2 memory configuration, pin reservations, and peripheral use.
- [Prototype platform notes](docs/engineering/prototype-platform.md) — pinout, memory configuration, and SPI2/SPI3 allocation.
- [GPIO resource assessment](docs/engineering/gpio-resource-assessment.md) — silicon routing, board-level pin penalties, and SPI slave driver constraints.
- [SPI capture architecture](docs/engineering/spi-capture-architecture.md) — proposed SPI2 MOSI + SPI3 MISO-tap capture topology and falsifiable bench tests.
- [Engineering plan](docs/engineering/PLAN.md) and [progress log](docs/engineering/PROGRESS.md) — current gates, verified checkpoint and next actions.
- [Pinout validator](tools/validate_hw747_pinout.py) — checks the exact pad inventory and mirrored underside views.
- [HW-747 platform firmware](firmware/hw747-platform) — pinned ESP-IDF 6.1.1 startup, flash/PSRAM and internal DMA-heap smoke test; QEMU coverage does not include GP-SPI slave mode.

## Repository status labels

Documents and future implementation work should use these labels:

- **Verified source fact** — directly supported by a cited normative document, schematic, datasheet, or source implementation.
- **Calculated** — derived from stated inputs; include the calculation.
- **Proposed** — a design choice that has not yet been verified.
- **Bench verified** — measured on identified hardware with test conditions and captures/logs retained.
- **Open** — unresolved, ambiguous, or not yet independently checked.

## Immediate milestone

Complete physical HW-747 Phase A on the exact unit using the [qualification procedure](hardware/qualification/hw-747-v0.0.2/phase-a/README.md) and a unit-specific copy of the template. Keep continuity tests unpowered/disconnected and do not bridge BAT. Obtain independent human review before changing the physical disposition. Only after Phase A and the required actual-board Phase B checks are safe should the isolated SPI2, SPI3 receive-only and paired MISO-tap experiments be run with a controlled 3.3 V master and logic analyzer. Do not connect the GameCube host or boot the enabled image in QEMU. Keep SP2/OOB/power-domain and EXI/Swiss blockers open; do not begin PCB layout or fabrication until they have evidence-backed dispositions and executable tests.


The Phase A record validator currently has 22 standard-library regression tests in the existing board-validation workflow. It requires unpowered conditions for resistance/continuity checks, records separate operator and reviewer identities for reviewed dispositions, and rejects a `QUALIFIED` status unless all required evidence categories and an approved review are recorded. The identity comparison is only a record-integrity guard; human independence must still be established. The validator does not validate the truth or electrical safety of entered measurements.
