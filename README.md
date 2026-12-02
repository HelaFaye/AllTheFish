# AllTheFish

AllTheFish is an experimental Nintendo GameCube Serial Port 2 (SP2) expansion project.

The proposed system combines:

- An SP2-connected microSD storage path intended to preserve compatibility with existing GameCube software and Swiss workflows.
- An ESP32-S3 coprocessor path for network, Bluetooth, and other services.
- An optional downstream I2SPI v3 chain.

The initial prototype is an **ESP32-S3 SuperMini HW-747 V0.0.2** using an **ESP32-S3FH4R2** (4 MB in-package Quad-SPI flash + 2 MB in-package Quad-SPI PSRAM). Its 18 outer pads, 20 underside GPIO pads, mirrored viewing conventions, and board caveats are recorded in the [canonical pinout inventory](hardware/boards/hw-747-v0.0.2/pinout.json).

This repository starts with an engineering audit, not a fabrication-ready design. The supplied baseline handoff contains several electrical and protocol inconsistencies that must be resolved before schematic capture, PCB layout, or hardware ordering.

## Current status

**Stage: software-side one-shot SPI2/SPI3 capture harness implemented; corrected enabled-profile build is being revalidated. Physical qualification remains open.**

The active branch is [`bringup/gpio-resource-assessment`](https://github.com/HelaFaye/AllTheFish/tree/bringup/gpio-resource-assessment), currently at `98f722cb89d032cba0b430d9a2e7aca3a9763444`. It is 106 commits ahead and zero behind `main` (`d50fbfc4f052cade45425b4d451a995e668db9f7`). The SPI source fix is commit [`1ec9bb3`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9); the current head adds the synchronized engineering-record closeout. [PR #2](https://github.com/HelaFaye/AllTheFish/pull/2) remains open, draft and mergeable; [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open.

- Board validation [46978950964](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950964) passed all 20 Phase A regression tests and the blank schema-v2 record check for all 38 canonical pad positions. The validator explicitly does not infer physical results.
- Platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) completed successfully on the SPI source-fix commit. It verified the default profile remained disabled, the separate profile enabled the experiment, the capture ELF contained the experiment entry point and four SPI-slave API symbols, and the normal firmware passed QEMU startup/memory smoke. The opt-in image was not booted. Artifact [15660825279](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959/artifacts/15660825279) retains the firmware/qualification outputs.
- The preceding platform run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) completed and exposed a compile error in the enabled profile: three references used `GPIO_SHARED_SCLK`, while the defined macro is `GPIO_SPI_SHARED_SCLK`. Commit [`1ec9bb3`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9) corrected those three references without changing any GPIO assignments. The corrected build passed in run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959).
- The normal image remains experiment-disabled. The enabled profile is built separately and must never be booted in QEMU because the pinned emulator does not implement SPI-slave transactions.

The one-shot harness supports SPI2 full duplex, SPI3 receive-only and paired SPI2/SPI3 MISO-tap test paths. Its enabled build is now CI-verified; it remains a controlled-master fixture, not sustained capture or a GameCube-facing snooper.

A documentation-head workflow rerun [46979955574](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955574) is also running because the platform README was updated; board validation [46979955580](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955580) has passed. The source-fix firmware build gate is already verified by run 46978950959.

Physical Phase A remains `NOT_QUALIFIED`. No board measurements, photos, continuity matrix, BAT/charger identification, power-tree/rail measurements or reset captures have been produced. Actual-board Phase B, SPI transactions, MISO electrical behavior, DMA, EXI timing and Swiss compatibility remain unverified. No PCB release or fabrication is authorized.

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
