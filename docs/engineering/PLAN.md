# AllTheFish engineering plan

**Last updated:** 2026-12-02  
**Stage:** Source-backed feasibility and interface qualification  
**Primary blocker tracker:** [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1)  
**Active review:** [Draft PR #2](https://github.com/HelaFaye/AllTheFish/pull/2)

This is the sequenced plan. The [engineer handoff](ENGINEER_HANDOFF.md) contains implementation detail; [PROGRESS.md](PROGRESS.md) records verified changes and current evidence. A checked box means the stated engineering deliverable exists, not that hardware is validated unless the gate explicitly says so.

## Project gates

| Gate | Status | Exit condition |
|---|---|---|
| G0 — Correct the source handoff and board inventory | **Source/documentation baseline complete** | Canonical pin inventory and validator pass; SP2/OOB/power contradictions remain tracked rather than silently accepted |
| G1 — ESP32-S3 GPIO resource assessment | **Documented; PR #2 open** | Source-backed silicon capabilities, board penalties and reset caveats documented; exact hardware pad use still measured separately |
| G2 — Physical HW-747 identification | **Open / blocking — procedure and record scaffold added; no physical measurements** | Annotated front/back photos; pad continuity; BAT marking/charger IC identification; regulator and rail measurements; reset-state readings |
| G3 — Toolchain and memory bring-up | **Pinned firmware build + QEMU smoke pass; physical gate open** | CI builds ESP-IDF 6.1.1 and boots the image on qemu_esp32; actual HW-747 QSPI flash/PSRAM startup and native USB/ROM recovery measured repeatably |
| G4 — SPI2/SPI3 dual-direction capture | **Compile/link API probe, four parser tests, four ELF-symbol checks, QEMU smoke, artifact cleanup and immutable Node 24 action pins passed on current PR head; no SPI runtime or bench proof** | API/build/ELF-symbol guard passes; then SPI2 RX matches MOSI, SPI3 receive tap matches MISO, neither drops/reorders transactions, SPI3 never drives MISO, timing/queue margins measured |
| G5 — SP2 and SD-safe control transport | **Open / P0** | Physical connector orientation/footprint verified; control sideband/gating demonstrated not to corrupt SD traffic; all parser/reset/truncation cases pass |
| G6 — I2SPI v3 bridge and power domains | **Open** | Normative command semantics retained; node-controller VBUS independent of switched sensor rail; discovery and fault recovery demonstrated |
| G7 — GameCube EXI and Swiss compatibility | **Open** | Pinned libogc/libogc2 APIs, EXI timing/DMA/cache behavior measured; SD2SP2/Swiss read path remains functional |
| G8 — Schematic and PCB release | **Blocked** | G2–G7 have documented dispositions; ERC/DRC, netlist, power, mechanical and independent design reviews pass |

## Ordered execution

### Phase A — identify and measure the prototype

1. Photograph the exact HW-747 V0.0.2 front and back with orientation visible.
2. Verify continuity for every exposed pad against `hardware/boards/hw-747-v0.0.2/pinout.json`.
3. Identify what the BAT marking connects to; do not bridge it.
4. Read the charger IC marking and verify its datasheet and programming network.
5. Identify regulator, input paths and 3V3/5V/battery power domains.
6. Measure safe no-load and known-load rail behavior, current and temperature.
7. Record reset-time levels for GPIO0/3/45/46 and verify native USB recovery.

**No inferred measurement values.** Keep raw photos, meter readings, scope captures and instrument details.

**Controlled record package:** [Phase A procedure and record template](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md). Copy `phase-a-record.template.json` to a unit-specific filename; do not edit the template in place. The inventory contains 38 physical pads (18 outer, including 5V/GND/3V3, plus 20 underside GPIO pads) and the four strap observations. Run `python tools/validate_hw747_phase_a.py --record <record.json>` and `python -m unittest discover -s tools -p 'test_validate_hw747_phase_a.py' -v`. These checks validate record shape, pad identity and traceability fields only; they do not validate measurements or electrical limits.

### Phase B — pin and qualify the firmware platform

1. Pin ESP-IDF v6.1.1 at commit 051e4c4eb20346e043cdd47bc388fde75ff8af63; CI pins `espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91` and verifies the IDF commit.
2. Build firmware/hw747-platform with 4 MiB flash and Quad-SPI PSRAM enabled (2 MiB expected; initial 40 MHz setting).
3. Record chip revision, CPU frequency, reset reason, flash image and physical sizes, PSRAM size, internal DMA-capable free heap and minimum free heap.
4. Run PSRAM write/read tests at 4 KiB, 64 KiB and 256 KiB, plus an internal DMA-capable allocation/read/write smoke test. This is not a DMA transaction test.
5. Build pinned qemu_esp32 revision 47327463992ef6c4ba9dcc6154a21c6148a943ff from the Espressif QEMU base in its patches/espressif-qemu/BASE; boot the actual firmware image with the SuperMini board model.
6. Treat that QEMU run as CPU/flash/PSRAM/startup coverage only. The pinned model does not implement GP-SPI2/3 slave mode; see the firmware platform README.
7. Repeat flash/PSRAM boot, USB Serial/JTAG connection, ROM-download recovery and reset-strap checks on the actual HW-747. These cannot be closed by QEMU.

**Current-head CI evidence:** [46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599) passed the HW-747 inventory validator and [46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043) passed both platform jobs on PR head `121fa8a40b7d8b4344e16e6eecfa1486d72b3c94`. The platform job passed the four strict UART parser tests, immutable Node 24 action pins, ESP-IDF v6.1.1 source verification, firmware compile/link, all four final-ELF SPI-slave symbol assertions, exact UART marker validation and QEMU startup/memory smoke. The retained [qualification artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492) reports 4 MiB flash image and physical capacity, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM patterns, and a passing 16 KiB internal DMA-capable heap allocation/read/write test (not a DMA-engine transaction). It contains `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED`, all four defined SPI-slave symbols, `idf.py` v6.1.1, GCC 15.2.0 and GNU NM 2.45. It contains 12 regular files; QMP-socket cleanup eliminated the prior unsupported-entry warning. These results are QEMU/software evidence only, not physical HW-747 qualification, actual DMA transfer testing or SPI slave validation.

### Phase C — prove SPI capture

1. Keep the compile/link-only API probe in `firmware/hw747-platform`: it checks pinned v6.1.1 SPI-slave declarations, function symbols and candidate configuration structures. CI checks final ELF definitions using `xtensa-esp-elf-nm` for the four SPI-slave functions. The current code uses one-word 32-bit descriptor shapes but never queues them. It must remain non-executing; a QEMU boot must not initialize either slave controller. The QEMU checker requires the API marker to occupy a complete UART line, with LF/CRLF and substring-rejection unit cases run in the existing platform workflow. The compile/link and marker guard passed in run 46963231007 and again on later heads; QMP-socket cleanup passed in run 46963979287. The immutable Node 24 action-pin migration passed on PR head `121fa8a` in run 46964902043.
2. Confirm the actual GameCube EXI mode, clock, CS timing and bit order from source plus a physical capture. Mode 0 in the compile probe is only a placeholder.
3. Verify candidate pad continuity/loading on the actual HW-747 before runtime allocation; GPIO9 is a temporary MISO-tap candidate, not a reserved pin.
4. Prove SPI2 alone on a controlled external master (MOSI RX and MISO TX).
5. Prove SPI3 receive-only alone, with its MOSI/data-in pin driven from a known signal and MISO output disabled.
6. Prove the temporary GPIO13-to-GPIO9 response tap and compare SPI3 RX to analyzer MISO.
7. Prove concurrent SPI2/SPI3 capture with shared SCLK/CS, measured mode and paired queued descriptors.
8. Stress DMA/non-DMA lengths, exact/oversized descriptors, continuous CS, queue starvation and reset. Retain analyzer captures, raw buffers and counters.
9. Implement application/snooper state machines only after capture-layer acceptance criteria pass.

The pinned qemu_esp32 SPI2/3 model is master-only. QEMU and the API compile/link marker cannot validate SPI slave transactions, DMA behavior, CS framing, MISO drive/tri-state or the MISO tap. Those remain physical-bench gates.

### Phase D — resolve SP2 and SD-safe control

1. Reconstruct the SD2SP2 reference footprint from source project files and verify connector orientation against the physical connector.
2. Keep the `A5 5A 5C 03` preamble rejected.
3. Treat SP2 INT/DAT2 as occupied until card and host behavior prove a safe independent use.
4. Evaluate a physically independent sideband or hardware isolation/gating architecture first.
5. Model all SD parser states, partial frames, deselection, reset, timeout, truncation and retry cases.
6. Test multiple real cards and an instrumented GameCube host only after the model and electrical isolation review passes.

### Phase E — preserve I2SPI v3 semantics and power model

1. Keep node-controller VBUS independently powered for I2C discovery.
2. Switch sensor rails separately using the normative I2SPI operations.
3. Preserve `0x20 IDENTIFY` semantics and the separate four-byte identify read.
4. Keep any GameCube-facing adapter framing separate from I2SPI v3.
5. Test missing nodes, reset, timeouts, power faults and readiness semantics.

### Phase F — prove GameCube EXI and storage coexistence

1. Pin the exact libogc/libogc2 revision.
2. Verify Channel 2 selection/locking, immediate and DMA transfer APIs, alignment/cache behavior and clock divider.
3. Build a minimal homebrew EXI test.
4. Capture actual EXI bus transactions.
5. Verify Swiss and SD2SP2 reads before/after AllTheFish activity.
6. Prove deselection and return-to-SD recovery.

### Phase G — schematic, review and fabrication

PCB layout remains blocked until G2–G7 have documented pass/fail dispositions or explicit redesign decisions. Complete ERC/DRC, netlist comparison, power/thermal/current budget, test points, reset safety, mechanical review, BOM review and independent engineering sign-off before ordering.

## Non-negotiable engineering rules

- Read the complete relevant source/documentation and current implementation before editing.
- Keep source facts, calculations, proposals, simulated results and bench measurements distinct.
- Never invent pin continuity, voltage/current ratings, charger behavior, timing or test results.
- A green inventory CI job validates the JSON/validator contract, not physical hardware.
- The qemu_esp32 ESP32-S3 GP-SPI2/3 model at the pinned revision is master-only; QEMU must not be used to claim SPI slave behavior.
- QEMU/host tests validate only their model boundary, not electrical or GameCube compatibility.
- Do not close Issue #1 or release a PCB while its P0 blockers remain unresolved.
- Update [PROGRESS.md](PROGRESS.md) and [ENGINEER_HANDOFF.md](ENGINEER_HANDOFF.md) whenever a material checkpoint changes.


## Phase A record-tooling checkpoint — 2026-12-02

- Added a unit-specific physical evidence record template and a procedure covering photographs/orientation, continuity endpoints, BAT marking (no bridging), charger/regulator identification, source/load mapping, 5V/3V3/battery-domain readings, and GPIO0/3/45/46 reset observations.
- Added a validator and regression tests to the existing board-validation workflow. It derives the 38-pad list from the canonical `pinout.json`; it does not synthesize readings or decide whether an observed connection is correct.
- Implementation commit: `d3531b5514b16c452beb444f61df3798f4a87094`. CI runs [46971848535](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848535) (board record/inventory validation) and [46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) (existing QEMU/platform workflow); their final conclusions must be taken from GitHub, not assumed from dispatch.
- **Physical status remains unchanged:** no board photographs, continuity measurements, BAT/charger identification, power measurements, or reset-strap captures have been supplied or performed in this work session. G2 remains open and G3 physical qualification remains open.


## Phase A validator hardening and CI checkpoint — 2026-12-02

- Follow-up commits `5e1b3fd` and `29ceb8a` hardened continuity-record provenance. A measured continuity observation now requires two named physical probe points, an expected relationship, a stated basis, raw meter display, timezone-qualified timestamp, and references to instrument and test-condition records. Instrument records require type, manufacturer, model, serial number and explicit calibration status; test conditions require a power-state classification and description. `not_accessible` cannot by itself establish a measured connection.
- Nine regression tests cover canonical 38-pad completeness, missing/duplicate/mislabeled pads, empty measured records, missing instrument serial metadata, invalid metadata types, inaccessible endpoints, and valid continuity provenance.
- Latest board validation [46972793082](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793082) passed all nine tests and the blank-record inventory check on `29ceb8a`.
- Latest platform workflow [46972793114](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793114): QEMU build/parser/payload job passed; the separate ESP-IDF firmware/QEMU job remained in progress at latest inspection. The earlier full platform run [46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) passed both jobs on the original Phase A package commit.
- The record validator is a structural/provenance guard. It does not interpret continuity correctness, certify a charger identification, establish regulator limits, or qualify voltage/current/thermal behavior. **G2 remains open** until evidence from the exact physical unit is attached and independently reviewed.


## Phase A evidence schema v2 — 2026-12-02

- Expanded `tools/validate_hw747_phase_a.py` beyond pad continuity to validate photo hashes/safe relative paths, instrument and test-condition metadata, BAT observations, exact charger identification fields, power-tree map records, rail measurements, reset-strap captures and review metadata.
- Resistance/continuity rows must resolve to an `unpowered_disconnected` condition. They require two distinct physical probe points, an expected relation and basis, a raw instrument display, a timezone-qualified timestamp and at least one supporting evidence path.
- Schema version is now 2. A `QUALIFIED` record additionally requires all 38 pad rows measured and assessed as matching their expectations, measured BAT observations assessed against their stated expectations, identified charger IC/datasheet, mapped power tree with verified paths, complete 5V/3V3/battery-domain entries, measured GPIO0/3/45/46 straps, hashed original front/back photos, no open findings, and an approved independent review.
- Regression suite: **20 tests**. Board-validation run [46974060398](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060398) passed on implementation head `d90f9d4`, including all 20 tests and blank-record validation against the canonical 38-pad inventory.
- Platform run [46974060404](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060404): QEMU build/parser/payload job passed; the separate ESP-IDF firmware/QEMU job was in progress at the latest inspection. The immediately preceding platform run [46973119645](https://github.com/HelaFaye/AllTheFish/actions/runs/46973119645) completed both jobs successfully on head `f024c9b`; the later schema changes do not modify firmware or the platform workflow.
- The validator enforces record completeness and provenance; it does not decide whether readings match the actual copper/net topology, whether a datasheet mapping is correct, or whether measured power limits are safe. Physical G2 remains open.
