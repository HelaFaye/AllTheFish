# AllTheFish

AllTheFish is an experimental Nintendo GameCube Serial Port 2 (SP2) expansion project.

The proposed system combines:

- A single ESP32-S3FH4R2 device on GameCube SP2, operating as an EXI/SPI slave and presenting a framed command interface.
- A microSD card attached behind the ESP32-S3 on its 4-bit SDMMC interface, plus Wi-Fi BBA emulation over the SP2 link.
- An optional downstream I2SPI v3 chain.

The initial prototype is an **ESP32-S3 SuperMini HW-747 V0.0.2** using an **ESP32-S3FH4R2** (4 MB in-package Quad-SPI flash + 2 MB in-package Quad-SPI PSRAM). Its 18 outer pads, 20 underside GPIO pads, mirrored viewing conventions, and board caveats are recorded in the [canonical pinout inventory](hardware/boards/hw-747-v0.0.2/pinout.json).

This repository starts with an engineering audit, not a fabrication-ready design. The supplied baseline handoff contains electrical and protocol inconsistencies that must be resolved before the schematic can be frozen, production PCB layout can be approved, or hardware can be ordered. Under the owner's Pro-equivalence assumption, provisional passive-daughterboard geometry and interface layout may proceed; this does not qualify electrical behavior or authorize fabrication.

## Current status — 2026-12-22

**Stage: source-backed feasibility and interface qualification; PR #6 remains preliminary.** PRs #2–#5 are merged. The HW-747 one-shot capture experiment remains default-off and physically unqualified. The unified-slave SP2 board concept is a preliminary schematic / insertion-daughterboard design, not a released split-board assembly.

PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6) remains **open, draft, unmerged and mergeable**; [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open. The tested P1/P2 implementation checkpoint is [9d7e8ae57b4f40998fbcec847172058c296c83e8](https://github.com/HelaFaye/AllTheFish/commit/9d7e8ae57b4f40998fbcec847172058c296c83e8); the current branch also contains documentation-only handoff updates. No firmware source, QEMU pin, ESP-IDF pin, schematic, PCB, connector geometry or production protocol was changed.

**Exact-head board validation:** workflow [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432) passed **2/2 jobs** on the implementation checkpoint, including SP2 schematic/net contracts, ERC, renders, report-only DRC and board geometry checks. KiCad report/render artifact: [17532054474](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432/artifacts/17532054474).

**Exact-head platform/QEMU validation:** workflow [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773) passed **4/4 jobs**: both QEMU build jobs, HW-747 platform qualification, and SP2 firmware-in-QEMU emulation. The latter completed **24/24 full-length reads at 27 MHz and 24/24 at 1 MHz**, with all payload bytes checked and both sweeps ending at status a7f11700. These are synthetic firmware-in-QEMU results; turnaround is virtual time, not physical timing.

**P1/P2 test results:** all five fixture GPIOs matched the generated schematic/netlist and connector contacts (CS GPIO10, SCLK GPIO12, console data out GPIO11, console data in GPIO13, optional INT GPIO14); all **9 host/source-contract tests** passed. The four selected QTests passed **22 cases total**: EXI-host 3, GP-SPI 8, GPIO 8, brown-out 3. Artifacts: SP2 QEMU [17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059), SP2 firmware emulation [17532684020](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17532684020), HW-747 QEMU [17533297408](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17533297408), HW-747 platform [17534187603](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534187603). The QEMU/fixture pin is 79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff; Espressif QEMU base 7411393a2f61e6f0b05af00276d30780769e0839; ESP-IDF v6.1.1 051e4c4eb20346e043cdd47bc388fde75ff8af63. The HW-747 QEMU model reported 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal-DMA-heap test passing; free internal DMA heap 381,152 bytes, minimum free heap 2,205,368 bytes.

All CI evidence remains software/model validation. It does not prove real GameCube electrical compatibility, EXI channel arbitration or DMA behavior, SPI setup/hold timing, physical rail/inrush behavior, 4-bit SDMMC operation, RF performance, mechanical fit, or Swiss compatibility. P1 runtime queue/timeout/recovery tests remain open. No fabrication or hardware qualification is claimed.

**Connector geometry and pin correspondence:** Amphenol J2 model offset remains `(6.4, -8.89, 2.415)`; the 8/8 tail-tip-to-drilled-hole grid check is unordered with 0.000000 mm maximum XY residual. It does not establish physical pin 1, electrical pin mapping or odd/even mating-row polarity. The generic Samtec STEP is not oriented against the manufacturer numbering view; the mainboard footprint remains unplaced.

**Retention and datum disposition:** Amphenol lists no connector-level retention feature. Its 2 lbf / 0.9 kg value is individual pin-to-housing retention before reflow. Samtec's 1.5 lbf value is individual female-contact pushout, not mated-pair withdrawal. Pair-withdrawal and board-retention ratings remain unpublished; independent structural support is required. The 8.51 mm Samtec reference and 7.30 mm generic STEP Z envelope differ by 1.21 mm numerically, but their datum endpoints are unreconciled.

**CAD and release blockers:** no exact MPN-native Samtec housing model has been obtained. The female functional datums/orientation, male physical row polarity, pin-indexed mating, independent support design, DOL-001/arc clearance, fabricator DFM/solderability and five report-only DRC findings remain open. Preserve the Pro connector pair and donor lands/copper unchanged. Do not place the mainboard or release fabrication from generic STEP or QEMU results.

**Console-envelope source review:** the BitBuilt [GameCube Console Scan](https://bitbuilt.net/forums/threads/gamecube-console-scan.4136/) post describes meshes for the top and bottom shells and Serial/BBA covers, but reports approximately 2.5 million triangles per mesh and explicitly warns that scan gaps may contain "blobs"; it calls the files reference-only. The post does not identify a DOL-001-specific dimensional accuracy/scale certification or show a license for the scan asset. It is not accepted as a clearance datum or redistributed into this repository. A separate [DOL-001/DOL-101 backplate model](https://bitbuilt.net/forums/threads/nintendo-gamecube-backplate-dol-001-dol-101.6857/) is explicitly marked CC0, but covers the rear backplate rather than the bottom SP2 bay/slot envelope, so it cannot close this clearance gate. Continue to require either a dimensionally controlled DOL-001 bottom-shell/slot survey or a properly scaled, locally validated model plus physical fit checks.

**Next sequence:** (1) obtain exact female housing CAD/datum information through an authorized route; (2) resolve the male-row/pin mapping; (3) build a common full-body assembly and establish an admissible DOL-001 envelope; (4) dimension and assess independent retention from verified loads; (5) close fabricator DFM and report-only DRC; (6) perform instrumented physical power, EXI and contact tests only under the existing qualification procedures.

**Amphenol J2 model-placement correction:** the previous 3D render was invalid and is withdrawn. The 2D J2 footprint anchor `(77.160286, 116.25, 90°)`, all eight pad centres, drilled holes, copper and Pro-derived placement were already on the daughterboard. The error was only the attached 3D STEP model offset: old `(6.4, -1.27, 2.415)` displaced its post grid by up to 7.62 mm. The corrected offset is `(6.4, -8.89, 2.415)`; the footprint and PCB geometry were not moved. A KiCad-export regression compares the eight native Amphenol bent tail-tip centres with the actual `pcbnew` drilled-pad centres after STEP export. Exact current board validation on source/data/test head `3265aaeec87a7148c1b38e848f30da95f08e1ee6`: **8/8 registered as an unordered spatial grid, maximum XY residual 0.000000 mm**; see artifact [17419373351](https://github.com/HelaFaye/AllTheFish/actions/runs/50758502541/artifacts/17419373351). This confirms tail-grid-to-hole-grid coincidence only; it does not identify which physical unshrouded post is pin 1 or prove electrical pin mapping, mating-post polarity, housing clearance, mating qualification or physical validation.

The exact SD2SP2 Pro 2.0 connector pair remains fixed: Samtec `SSW-104-22-F-D-VS-K-TR` female and Amphenol `10129382-908002BLF` right-angle male. Preserve Pro outer J2's stock footprint, copper, numbering and orientation as-is. The 5.04 mm / 3 × 1 mm donor lands differ from Samtec SSW-DVS Rev A's 6.10 mm / 2.54 × 1.27 mm recommendation; this is the owner's selected variance, not supplier approval. No land-pattern change or acceptance request is being made.

The insertion-depth screen remains conditional: Amphenol 5.84 ± 0.20 mm and Samtec SSW-SMT catalog 3.683–6.350 mm yield a mathematical 0–1.957 mm datum-gap interval only if functional datums can be reconciled. This is not a PCB gap or standoff. Cross-vendor post acceptance, physical row orientation, engagement and common datum remain unresolved. The mainboard footprint is unplaced.

Samtec's SSW-SMT catalog gives 0.10 mm maximum lead coplanarity. Its 100-cycle qualification is stated for 10 µin Au; DigiKey's exact -TR MPN listing separately reports 3.00 µin mating-contact gold. Selected-variant cycle life therefore remains unestablished. Samtec PSS Rev B §1.1 defaults to through-hole mating; §§4.1–4.2 alignment figures are not SSW-SMT acceptance limits, and §4.8 generic standoff context is not a retention design for the perpendicular boards. The public exact-MPN Adom CAD record identifies its model as generic KiCad geometry and skips package-fit verification; it is not exact Samtec vendor STEP. DigiKey's exact model page (ID 7892510) currently reports no models available for this part and prompts guest login/account creation; no account or download action was taken.

The corrected daughterboard render delivered in this checkpoint is generated from the corrected CI STEP artifact, with J2 aligned to its drilled-pad grid. The export still does not contain the mainboard PCB, Samtec female, support bridge, DOL-001 shell or copper artwork; it is not a complete mated assembly or clearance result.

The daughterboard has no NPTH mounting holes; its eight through-hole pads belong to the Amphenol connector and are not mounting points. The [mechanical support concept](hardware/sp2-board/study/mechanical-support-concept.md) records a mainboard-anchored dielectric edge-capture bridge as the preferred architecture to study. It is not dimensioned, placed, simulated with FEA or retention-qualified. The selected edge segment and anchor points must await exact housing CAD, reconciled datums and DOL-001 enclosure clearance.

No exact MPN-native Samtec STEP has been obtained from public routes: official model download is email-gated, Ultra Librarian exact -TR download requires login, SnapMagic's visible page is for the base non-TR part, not the -TR variant, and Adom's exact-MPN STEP is generic KiCad geometry with package-fit skipped. No email or account was submitted. The unsent [Samtec mechanical-data checklist](hardware/sp2-board/study/samtec-ssw-smt-data-request.md) has **NOT been sent**. Mainboard placement/full-body and DOL-001/arc clearance, independent retention, fabricator DFM/solderability, five DRC dispositions, Same Sky `MSD-4-A`, power/inrush, physical EXI timing, RF, SDMMC and Swiss compatibility remain open. No fabrication or hardware qualification is claimed.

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
- [Test strategy](docs/engineering/TEST_STRATEGY.md) and [implementation checklist](docs/engineering/TEST_IMPLEMENTATION_CHECKLIST.md) — layered GameCube EXI, ESP32-S3 QEMU, deterministic scenario and physical qualification coverage.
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
