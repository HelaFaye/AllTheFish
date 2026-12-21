# AllTheFish

AllTheFish is an experimental Nintendo GameCube Serial Port 2 (SP2) expansion project.

The proposed system combines:

- A single ESP32-S3FH4R2 device on GameCube SP2, operating as an EXI/SPI slave and presenting a framed command interface.
- A microSD card attached behind the ESP32-S3 on its 4-bit SDMMC interface, plus Wi-Fi BBA emulation over the SP2 link.
- An optional downstream I2SPI v3 chain.

The initial prototype is an **ESP32-S3 SuperMini HW-747 V0.0.2** using an **ESP32-S3FH4R2** (4 MB in-package Quad-SPI flash + 2 MB in-package Quad-SPI PSRAM). Its 18 outer pads, 20 underside GPIO pads, mirrored viewing conventions, and board caveats are recorded in the [canonical pinout inventory](hardware/boards/hw-747-v0.0.2/pinout.json).

This repository starts with an engineering audit, not a fabrication-ready design. The supplied baseline handoff contains electrical and protocol inconsistencies that must be resolved before the schematic can be frozen, production PCB layout can be approved, or hardware can be ordered. Under the owner's Pro-equivalence assumption, provisional passive-daughterboard geometry and interface layout may proceed; this does not qualify electrical behavior or authorize fabrication.

## Current status — 2026-12-21

**Stage: source-backed feasibility and interface qualification; PR #6 remains preliminary.** PRs #2–#5 are merged. The HW-747 one-shot capture experiment remains default-off and physically unqualified. The unified-slave SP2 board concept on `claude/sp2-board-design` is a preliminary schematic / insertion-daughterboard design, not a released split-board assembly.

PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6) remains **open, draft, unmerged and mergeable**; [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open. Latest validated source/data/test head: `b671f8b72afdd4c3d31903a971a1f3ddbc9de948`. The documentation-only refresh below preserves the validated source, schematic and PCB state.

**Board and schematic validation:** exact-head board workflow [50763894492](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894492) passed **2/2 jobs and 64/64 regression tests**. The KiCad ERC/render/report-only DRC artifact is [17421318017](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894492/artifacts/17421318017). Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Five daughterboard DRC findings remain report-only: two J1 copper-to-edge clearances (0.25 mm vs 0.50 mm), one J2.2 contact-2 B.Cu thermal with one spoke vs two required, and two 0.60 mm silkscreen-height findings vs 0.80 mm minimum. There are zero unconnected pads and zero footprint errors. The DRC report is not fabrication clearance.

**Platform/QEMU:** exact-head workflow [50763894599](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599) passed **4/4 jobs**: both QEMU build jobs, SP2 EXI emulation and HW-747 platform qualification. EXI firmware reported **24/24 full-length reads at 27 MHz and 24/24 at 1 MHz**; both sweeps ended at status `a7f11700`. Turnaround is virtual QEMU time, not physical timing. The HW-747 V0.0.2 platform smoke booted the ESP32-S3FH4R2 image in QEMU and reported 4,194,304-byte flash image / physical flash, 2,097,152-byte PSRAM, passing 4/64/256 KiB PSRAM tests and a passing internal-DMA-heap test. The QEMU record reported 381,152 bytes of free internal DMA heap and 2,205,368 bytes minimum free heap. Artifacts: SP2 EXI emulation [17422445535](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17422445535), SP2 EXI QEMU [17422221598](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17422221598), HW-747 QEMU [17421932509](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17421932509), and HW-747 platform qualification [17421039637](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17421039637). These are software/emulation results, not physical hardware qualification.

**Connector geometry and pin correspondence:** Amphenol J2 3D model offset remains `(6.4, -8.89, 2.415)`; the regression compares eight bent THT tail-tip centres with eight drilled-hole centres as an unordered 2×4 spatial grid. The verified result remains 8/8 with 0.000000 mm maximum XY residual. This does not identify physical post pin 1, prove electrical pin mapping or confirm odd/even mating-row polarity. The generic Samtec STEP remains unaligned to the manufacturer numbering view; the mainboard footprint remains unplaced.

**Retention data is machine-readable and regression-tested:** Amphenol lists no connector retention feature. Its drawing's 2 lbf / 0.9 kg minimum is individual pin-to-housing retention in either direction before reflow. Samtec SSW series print sheet 1 note 10 gives 1.5 lbf minimum contact pushout; its direction/test condition are not specified in the reviewed drawing. Neither figure is a mating-pair withdrawal-force or board-level retention rating; do not add or combine them. Both pair-withdrawal and board-level ratings remain `NOT_PUBLISHED_IN_REVIEWED_SOURCES`; independent structural support remains an open requirement. The analytical simulation report now emits these component-level values with explicit assembly-level unknowns.

**Samtec drawing and datum status:** sheet 1 Figure 1 is the `-VS` double-row numbering view (pin 01 lower-row/rightmost, pin 02 upper-row/rightmost); sheet 2 Figure 4 shows the optional `-XX` polarization feature; sheet 3 Figure 6 shows the `-K` Kapton pad option. The selected `SSW-104-22-F-D-VS-K-TR` has no `-XX`. The Samtec Figure 1 8.51 mm side-profile reference and generic STEP 7.30 mm Z envelope differ numerically by 1.21 mm, but their datum endpoints have not been reconciled; the study explicitly does not classify this as a housing-height error or placement offset.

**Exact-MPN CAD access:** no exact Samtec-native `SSW-104-22-F-D-VS-K-TR` housing model has been obtained. Samtec's official route is email-gated; DigiKey model page [7892510](https://www.digikey.com/en/models/7892510) currently says no models are available for the exact part and prompts account/login; Ultra Librarian requires login; SnapMagic exposes the base non-`-TR` page with no 3D preview; Adom's exact-MPN package uses generic KiCad socket geometry with package-fit skipped. No account/login/email/model request/supplier message was submitted; the request checklist remains **NOT SENT**.

**Disposition:** preserve the SD2SP2 Pro 2.0 pair and donor copper/land pattern unchanged. The mainboard footprint remains unplaced. Exact female housing datums/orientation, male physical row polarity, pin-indexed mating, independent retention/support, DOL-001/arc clearance, fabricator DFM/solderability and the five report-only DRC findings remain open. No physical mating, fit, electrical, fabrication or hardware qualification is claimed.


Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Daughterboard report-only DRC retains five findings: two J1 copper-to-edge clearances (0.25 mm against 0.50 mm), one J2.2 contact-2 B.Cu thermal with one spoke vs two required, and two 0.60 mm silkscreen-height findings vs 0.80 mm minimum. There are 0 unconnected pads and 0 footprint errors. [Latest board artifact 17419373351](https://github.com/HelaFaye/AllTheFish/actions/runs/50758502541/artifacts/17419373351). These findings are not fabrication clearance.

The exact-source-head platform/QEMU checkpoint and retained artifacts are recorded above; earlier workflow snapshots remain in the engineering history.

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
