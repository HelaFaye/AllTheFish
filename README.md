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

The current handoff is in [docs/engineering/ENGINEER_HANDOFF.md](docs/engineering/ENGINEER_HANDOFF.md), the sequenced work is tracked in [PLAN.md](docs/engineering/PLAN.md), and verified changes/open questions are recorded in [PROGRESS.md](docs/engineering/PROGRESS.md). The source-backed review is in [docs/engineering/initial-audit.md](docs/engineering/initial-audit.md); the SPI direction-capture experiment is specified in [spi-capture-architecture.md](docs/engineering/spi-capture-architecture.md). The pinned ESP-IDF v6.1.1 platform target, SPI-slave compile/link probe, four-symbol final-ELF guard, strict UART-marker parser tests and Node 24 action migration all pass on current PR head `121fa8a` in [platform run 46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043); [board inventory run 46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599) also passes. The retained [platform artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492) contains the exact `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED` marker, all four linked symbols, the 4 MiB flash / 2 MiB PSRAM startup summary, memory smoke-test results, and toolchain versions. QMP socket cleanup removed the unsupported artifact entry; the latest upload contains 12 regular files and no artifact warning. This is software/QEMU evidence only; actual HW-747 startup/recovery and all electrical work remain open. The primary blockers are:

1. Correctly establish the SP2 connector pinout and footprint from the SD2SP2 reference design.
2. Design an out-of-band control mechanism that cannot be mistaken for an SD command or disturb an active SD transaction.
3. Preserve I2SPI v3's distinction between continuously powered node MCUs and individually switched sensor rails.
4. Keep the HW-747 V0.0.2 pin inventory authoritative and measure the board-specific power, charger, BAT jumper, and GPIO continuity before circuit design.
5. Define a real-time-safe SPI capture and dispatch architecture, then test it in simulation and on a bench.
6. Confirm the GameCube EXI software and speed/transfer constraints from the actual libogc and Swiss implementations.

The immediate next step is physical Phase A on the actual board. The [Phase A procedure and unit-specific record template](hardware/qualification/hw-747-v0.0.2/phase-a/README.md) covers all 38 exposed pad positions, BAT/charger identification, regulator and rail mapping, and reset-strap evidence. Its schema-v2 validator covers continuity safety/provenance, photo integrity, charger/power-tree/rail/strap completeness and qualification-review prerequisites. The current blank record contains no physical measurements; schema validation is not board qualification.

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

Complete physical Phase A using the exact HW-747 V0.0.2 unit and the [controlled qualification procedure](hardware/qualification/hw-747-v0.0.2/phase-a/README.md). Then perform actual-board Phase B startup/recovery checks. Keep SP2/OOB/power-domain and EXI/Swiss blockers open until separately resolved. Do not begin PCB layout until the critical blockers in the initial audit have evidence-backed dispositions and executable tests.


The Phase A evidence package is now in the repository: [procedure and unit-specific record template](hardware/qualification/hw-747-v0.0.2/phase-a/README.md), plus a validator and nine regression tests. Board-validation run [46972793082](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793082) passed on head `29ceb8a`, including all nine tests and the blank 38-pad record check. The matching platform run [46972793114](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793114) passed its QEMU build/payload job; its separate ESP-IDF firmware/QEMU job was still running at the latest inspection. Earlier platform run [46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) passed both jobs on the initial package implementation. These CI checks validate the records/software model only; the physical HW-747 remains **NOT QUALIFIED** until its measurements and evidence are entered and reviewed.


The Phase A record validator currently has 20 standard-library regression tests in the existing board-validation workflow. The validator requires unpowered conditions for resistance/continuity checks and rejects a `QUALIFIED` status unless all required evidence categories and an approved independent review are recorded. This only constrains the record; it does not validate the truth of entered measurements.
