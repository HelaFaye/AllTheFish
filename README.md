# AllTheFish

AllTheFish is an experimental Nintendo GameCube Serial Port 2 (SP2) expansion project.

The proposed system combines:

- A single ESP32-S3FH4R2 device on GameCube SP2, operating as an EXI/SPI slave and presenting a framed command interface.
- A microSD card attached behind the ESP32-S3 on its 4-bit SDMMC interface, plus Wi-Fi BBA emulation over the SP2 link.
- An optional downstream I2SPI v3 chain.

The initial prototype is an **ESP32-S3 SuperMini HW-747 V0.0.2** using an **ESP32-S3FH4R2** (4 MB in-package Quad-SPI flash + 2 MB in-package Quad-SPI PSRAM). Its 18 outer pads, 20 underside GPIO pads, mirrored viewing conventions, and board caveats are recorded in the [canonical pinout inventory](hardware/boards/hw-747-v0.0.2/pinout.json).

This repository starts with an engineering audit, not a fabrication-ready design. The supplied baseline handoff contains electrical and protocol inconsistencies that must be resolved before the schematic can be frozen, production PCB layout can be approved, or hardware can be ordered. Under the owner's Pro-equivalence assumption, provisional passive-daughterboard geometry and interface layout may proceed; this does not qualify electrical behavior or authorize fabrication.

## Current status

**Stage: PRs #2–#5 merged; source-backed feasibility and interface qualification.** The HW-747 one-shot capture work remains default-off and physically unqualified. A separate preliminary unified-slave SP2 board concept exists on `claude/sp2-board-design`; it is not a released schematic or PCB.

PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6) is the repository's only open PR. It remains **draft**, open and technically mergeable; [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open. Current restored engineering head 202e53776435d0ac0cb12a47826ed10e1025cb63 on claude/sp2-board-design passed both exact-head workflows: board [50648552431](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552431) and platform/QEMU [50648552532](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532). The KiCad 9.0.9 artifact [17375710270](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552431/artifacts/17375710270) confirms 0 mainboard ERC errors / 2 warnings, 0 daughterboard ERC errors / 1 warning, and **7 report-only daughterboard DRC findings**: 2 copper-to-edge clearances at 0.25 mm against the 0.50 mm rule, 1 starved B.Cu thermal at J2.2 (1 spoke vs 2 required), 2 library-footprint parity warnings, and 2 silkscreen-height warnings (0.60 mm vs 0.80 mm minimum); 0 unconnected pads and 0 footprint errors. The edge-contact pad/arc geometry, contact-2 B.Cu fill topology and 0.60 mm pinout silk text match the pinned Pro 2.0 donor. The 45° and 22.5° contact-2 angle experiments did not increase spoke count and have been reverted; no global rule is weakened and no solid connection is substituted. Embedded and library J1/J2 pad/graphic geometry compares equal in the source review, but KiCad's DRC parity warnings remain and the exact DRC-relevant difference has not been isolated—do not treat them as harmless or suppress them. Platform CI passed both cached QEMU payload checks, HW-747 firmware/QEMU memory smoke, and the ESP-IDF 6.1.1 SP2 EXI fixture: 24 two-phase reads at 27 MHz and 24 at 1 MHz, all 48 successful with full-length reports and status through a7f11700; artifacts [SP2 fixture 17374688721](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532/artifacts/17374688721), [HW-747 qualification 17375487615](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532/artifacts/17375487615), [HW-747 QEMU 17375850320](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532/artifacts/17375850320). QEMU turnarounds are virtual time only. The exact Pro BOM connectors remain selected; Samtec's land-pattern mismatch and unassigned Same Sky footprint remain fabrication blockers. Edge clearance, thermal sufficiency, footprint parity, silk legibility, connector/mating, power/inrush, actual EXI timing, RF and physical qualification remain open. No fabrication or hardware qualification is claimed.

PR [#2 — Assess ESP32-S3 GPIO resources and SPI slave constraints](https://github.com/HelaFaye/AllTheFish/pull/2) was merged on 2026-12-02 with merge commit [`a68bf983bd7ab96f76351f82d16f35c907c8093d`](https://github.com/HelaFaye/AllTheFish/commit/a68bf983bd7ab96f76351f82d16f35c907c8093d). PR [#3 — Scope one-shot SPI capture results to vector matching](https://github.com/HelaFaye/AllTheFish/pull/3) followed with merge commit [`2c2f251c81fa5d43cc438e094c34dd70eb4fbb94`](https://github.com/HelaFaye/AllTheFish/commit/2c2f251c81fa5d43cc438e094c34dd70eb4fbb94). It replaces the one-shot generic PASS marker with `SPI_CAPTURE_VECTOR_RESULT: MATCH|MISMATCH`, explicitly marks exact wire length as requiring a logic-analyzer trace, and adds a regression test to the existing platform workflow.

PR [#4 — Separate SPI bench status from platform qualification](https://github.com/HelaFaye/AllTheFish/pull/4) merged on 2026-12-03 at commit [`400f4d7`](https://github.com/HelaFaye/AllTheFish/commit/400f4d7e3c61297355e2bdc977fd29a871c771d3). The capture-enabled image now emits `PLATFORM_PROFILE: CAPTURE_BENCH_OPT_IN` and its independent `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL` result before entering the blocking fixture wait. The bench starts only after base flash/PSRAM/internal-heap/SPI-API prerequisites pass; otherwise it reports `SPI_CAPTURE_SKIPPED`. The normal profile alone emits `PLATFORM_QUALIFICATION_PASS/FAIL`. Exact PR-head platform run [47003661995](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995) passed both jobs, including four UART parser tests, seven capture/profile contract tests, both ESP-IDF builds/ELF inspections, and normal-image QEMU startup/memory smoke. The capture-enabled image was not booted. Artifact [15671327280](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15671327280).

[Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open for unified-slave SP2 connector/power/timing qualification, SDMMC/storage, RF, I2SPI power domains, physical HW-747 qualification and EXI/Swiss integration. The former direct-SD/OOB sideband proposal is explicitly superseded.

PR [#5 — Correct repository guidance after pin inventory integration](https://github.com/HelaFaye/AllTheFish/pull/5) merged on 2026-12-19 at commit [`f328a571`](https://github.com/HelaFaye/AllTheFish/commit/f328a571a26899a9eae6a7e6eab6b01f21f9e216). It updates `AGENTS.md` and records that the canonical HW-747 pin inventory and validator are now on `main`.

The current SP2 board direction is the unified-slave design recorded in [board-design.md](docs/engineering/board-design.md): the ESP32-S3 is the only device on SP2; microSD is behind it on SDMMC. This is not stock SD2SP2 behavior and requires a Swiss device handler. The mechanical envelope and preliminary schematic remain concepts; SP2 power capacity, connector orientation, SPI output timing, bay clearances and RF tuning are not measured. See [the board-source README](hardware/sp2-board/README.md).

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
- [HW-747 platform firmware](firmware/hw747-platform) — pinned ESP-IDF 6.1.1 startup, flash/PSRAM and internal DMA-heap smoke test; its pinned QEMU is master-only. The separate experimental SP2 EXI fixture under `firmware/sp2-exi/` tests a synthetic slave protocol in a different, separately pinned emulator.

## Repository status labels

Documents and future implementation work should use these labels:

- **Verified source fact** — directly supported by a cited normative document, schematic, datasheet, or source implementation.
- **Calculated** — derived from stated inputs; include the calculation.
- **Proposed** — a design choice that has not yet been verified.
- **Bench verified** — measured on identified hardware with test conditions and captures/logs retained.
- **Open** — unresolved, ambiguous, or not yet independently checked.

## Immediate milestone

Complete physical HW-747 Phase A on the exact unit using the [qualification procedure](hardware/qualification/hw-747-v0.0.2/phase-a/README.md) and a unit-specific copy of the template. Keep continuity tests unpowered/disconnected and do not bridge BAT. Obtain independent human review before changing the physical disposition. Only after Phase A and the required actual-board Phase B checks are safe should the isolated SPI2, SPI3 receive-only and paired MISO-tap experiments be run with a controlled 3.3 V master and logic analyzer. Separately, the custom SP2 board path must first measure DOL-001 bay/metal clearance and SP2 supply behavior, and measure ESP32-S3 slave timing at the actual EXI clock. Do not connect the GameCube host or boot the enabled HW-747 image in QEMU. Keep SP2 power, physical interface and EXI/Swiss blockers open; do not approve production PCB layout or fabricate until they have evidence-backed dispositions and executable tests. Pro-based preliminary daughterboard layout is permitted under the owner-approved V1.3 assumption, with the curved/arc reserve untouched.


The Phase A record validator currently has 22 standard-library regression tests in the existing board-validation workflow. It requires unpowered conditions for resistance/continuity checks, records separate operator and reviewer identities for reviewed dispositions, and rejects a `QUALIFIED` status unless all required evidence categories and an approved review are recorded. The identity comparison is only a record-integrity guard; human independence must still be established. The validator does not validate the truth or electrical safety of entered measurements.


### Preliminary SP2 insertion-board PCB

A passive source-derived insertion-board PCB is now part of the preliminary SP2 design at `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb`. It starts from pinned SD2SP2 Pro 2.0 inner-board CAD and its Amphenol EconoStik `10129382-908002BLF` donor BOM header. This is a preliminary CAD baseline, not proof of the in-hand SD2SP TF V1.3's exact construction or a fabrication/hardware qualification. See [hardware/sp2-board/README.md](hardware/sp2-board/README.md) for source, interface mapping and outstanding acceptance gates.
