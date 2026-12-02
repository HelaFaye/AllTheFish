# AllTheFish

AllTheFish is an experimental Nintendo GameCube Serial Port 2 (SP2) expansion project.

The proposed system combines:

- An SP2-connected microSD storage path intended to preserve compatibility with existing GameCube software and Swiss workflows.
- An ESP32-S3 coprocessor path for network, Bluetooth, and other services.
- An optional downstream I2SPI v3 chain.

This repository starts with an engineering audit, not a fabrication-ready design. The supplied baseline handoff contains several electrical and protocol inconsistencies that must be resolved before schematic capture, PCB layout, or hardware ordering.

## Current status

**Stage: feasibility and interface validation.**

The initial audit is in [docs/engineering/initial-audit.md](docs/engineering/initial-audit.md). The primary blockers are:

1. Correctly establish the SP2 connector pinout and footprint from the SD2SP2 reference design.
2. Design an out-of-band control mechanism that cannot be mistaken for an SD command or disturb an active SD transaction.
3. Preserve I2SPI v3's distinction between continuously powered node MCUs and individually switched sensor rails.
4. Correct and independently verify the ESP32-S3-WROOM-1 module pin mapping.
5. Define a real-time-safe SPI capture and dispatch architecture, then test it in simulation and on a bench.
6. Confirm the GameCube EXI software and speed/transfer constraints from the actual libogc and Swiss implementations.

No PCB is approved for fabrication. No throughput, stock-boot compatibility, electrical safety, or hardware conformance claim should be treated as established until it has been measured.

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
- [ESP32-S3-WROOM-1 datasheet](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) — module pin numbering and hardware requirements.

## Repository status labels

Documents and future implementation work should use these labels:

- **Verified source fact** — directly supported by a cited normative document, schematic, datasheet, or source implementation.
- **Calculated** — derived from stated inputs; include the calculation.
- **Proposed** — a design choice that has not yet been verified.
- **Bench verified** — measured on identified hardware with test conditions and captures/logs retained.
- **Open** — unresolved, ambiguous, or not yet independently checked.

## First milestone

Complete a source-grounded SP2 interface and control-path design review. Do not begin the PCB layout until the critical blockers in the initial audit have dispositions and executable tests.
