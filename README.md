# AllTheFish

AllTheFish is an experimental Nintendo GameCube Serial Port 2 (SP2) expansion project.

The proposed system combines:

- An SP2-connected microSD storage path intended to preserve compatibility with existing GameCube software and Swiss workflows.
- An ESP32-S3 coprocessor path for network, Bluetooth, and other services.
- An optional downstream I2SPI v3 chain.

The initial prototype is an **ESP32-S3 SuperMini HW-747 V0.0.2** using an **ESP32-S3FH4R2** (4 MB in-package Quad-SPI flash + 2 MB in-package Quad-SPI PSRAM). Its 18 outer pads, 20 underside GPIO pads, mirrored viewing conventions, and board caveats are recorded in the [canonical pinout inventory](hardware/boards/hw-747-v0.0.2/pinout.json).

This repository starts with an engineering audit, not a fabrication-ready design. The supplied baseline handoff contains several electrical and protocol inconsistencies that must be resolved before schematic capture, PCB layout, or hardware ordering.

## Current status

**Stage: feasibility and interface validation.**

The current handoff is in [docs/engineering/ENGINEER_HANDOFF.md](docs/engineering/ENGINEER_HANDOFF.md), the sequenced work is tracked in [PLAN.md](docs/engineering/PLAN.md), and verified changes/open questions are recorded in [PROGRESS.md](docs/engineering/PROGRESS.md). The source-backed review is in [docs/engineering/initial-audit.md](docs/engineering/initial-audit.md); the proposed dual-direction capture and one-shot test fixture are documented in [spi-capture-architecture.md](docs/engineering/spi-capture-architecture.md). The pinned ESP-IDF v6.1.1 default platform target passed build/link and QEMU startup/PSRAM smoke on the earlier pre-experiment PR head in [platform run 46974325307](https://github.com/HelaFaye/AllTheFish/actions/runs/46974325307). The initial new-harness run [46977062045](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045) built/linked the normal profile and found all four SPI-slave symbols, but failed the default-profile Kconfig assertion because the options file was outside a registered ESP-IDF component. It has been moved to `firmware/hw747-platform/main/Kconfig.projbuild`. Board validation [46977872777](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872777) passed all 20 schema tests and the blank 38-pad check. Follow-up platform run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) passed its QEMU build/parser/payload job; the firmware job is in progress. The corrected enabled-configuration build is not yet confirmed successful. The normal QEMU profile remains experiment-disabled. All CI results are software/schema evidence only; actual HW-747 startup/recovery and electrical work remain open. The primary blockers are:

1. Correctly establish the SP2 connector pinout and footprint from the SD2SP2 reference design.
2. Design an out-of-band control mechanism that cannot be mistaken for an SD command or disturb an active SD transaction.
3. Preserve I2SPI v3's distinction between continuously powered node MCUs and individually switched sensor rails.
4. Keep the HW-747 V0.0.2 pin inventory authoritative and measure the board-specific power, charger, BAT jumper, and GPIO continuity before circuit design.
5. Define a real-time-safe SPI capture and dispatch architecture, then test it in simulation and on a bench.
6. Confirm the GameCube EXI software and speed/transfer constraints from the actual libogc and Swiss implementations.

Physical Phase A remains the next hardware qualification step; the current software work proceeds in parallel using the documented pad map as a provisional configuration baseline. The [Phase A procedure and unit-specific record template](hardware/qualification/hw-747-v0.0.2/phase-a/README.md) covers all 38 exposed pad positions, BAT/charger identification, regulator and rail mapping, and reset-strap evidence. Its schema-v2 validator covers continuity safety/provenance, photo integrity, charger/power-tree/rail/strap completeness and qualification-review prerequisites. The current blank record contains no physical measurements; schema validation is not board qualification.

No PCB is approved for fabrication. The firmware target and QEMU workflow are software qualification only; neither validates HW-747 copper, voltage/current, reset-strapping, native USB ROM recovery, GameCube timing or SPI slave behavior. No throughput, stock-boot compatibility, electrical safety, or hardware conformance claim should be treated as established until it has been measured.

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

Continue the software-side SPI capture path using the documented GPIO map as a provisional configuration baseline: first confirm the separate enabled-profile CI build, then prepare a controlled 3.3 V master/analyzer procedure for SPI2-only, SPI3-only and paired MISO-tap tests. Do not connect the GameCube host or boot the enabled image in QEMU. Physical HW-747 Phase A/B remains a separate open qualification gate and must be completed before treating any candidate pad, power or reset assumption as measured. Keep SP2/OOB/power-domain and EXI/Swiss blockers open; do not begin PCB layout or fabrication until they have evidence-backed dispositions and executable tests.


The Phase A record validator currently has 20 standard-library regression tests in the existing board-validation workflow. The validator requires unpowered conditions for resistance/continuity checks and rejects a `QUALIFIED` status unless all required evidence categories and an approved independent review are recorded. This only constrains the record; it does not validate the truth of entered measurements.
