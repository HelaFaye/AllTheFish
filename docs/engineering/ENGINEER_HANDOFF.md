# AllTheFish — Engineer Handoff

**Date:** 2026-12-02  
**Repository:** [HelaFaye/AllTheFish](https://github.com/HelaFaye/AllTheFish)  
**Target prototype:** ESP32-S3 SuperMini HW-747 V0.0.2, SoC ESP32-S3FH4R2  
**Stage:** Pinned ESP-IDF v6.1.1 platform smoke passed on a pre-probe merge head; SPI2/SPI3 compile/link probe, final-ELF symbol guard and strict UART-marker regression tests are integrated into the existing workflow, but no updated-head Actions result is yet observed. No SPI runtime, electrical validation, schematic or PCB is validated  
**Active review:** [Draft PR #2 — GPIO resources and SPI slave constraints](https://github.com/HelaFaye/AllTheFish/pull/2)  
**Primary tracking issue:** [#1 — P0 interface and power blockers](https://github.com/HelaFaye/AllTheFish/issues/1)

This handoff is intended to let the next engineer continue without relying on chat history. Treat it as the current source of project direction. The initial supplied handoff is not authoritative where it conflicts with this document or cited sources.

---

## 1. Project objective

AllTheFish is an experimental GameCube Serial Port 2 (SP2) expansion concept. The proposed system combines:

1. An SP2-connected microSD storage path, intended to preserve compatibility with existing GameCube software and Swiss/SD2SP2 workflows.
2. An ESP32-S3 coprocessor for network, Bluetooth and other services.
3. An optional downstream I2SPI v3 chain.

The immediate objective is **not** to build the complete device. It is to prove the electrical interfaces and control transport, then build a minimal ESP32-S3 prototype that demonstrates independent data and control handling. Do not start production PCB layout while the P0 blockers remain open.

Engineering rules:

- Keep source facts, calculations, proposals and bench measurements distinct.
- Do not invent pin assignments, voltage/current limits or timings.
- Preserve SD-card and I2SPI protocol semantics.
- Every electrical claim must have either a datasheet/schematic source or a documented measurement.
- A QEMU or host-side test is not hardware validation.
- Safe reset and fault state: all chip selects inactive, no push-pull bus contention, downstream node controllers not unintentionally depowered.

## 2. Repository state and existing artifacts

The initial board-inventory baseline was established on main at 499e2e6. PR #2 is based on `ba91f3ef72d4b3e2649fde2cb0fa838cab1bee66` (`ba91f3e`). Current main is `d50fbfc4f052cade45425b4d451a995e668db9f7` (`d50fbfc`); the latest comparison shows this feature branch 36 commits ahead and two commits behind. The most recent firmware/workflow source commit is `bd4405fa9752b51246345431173ccbb585cefd8e` (`bd4405f`); subsequent closeout commits update documentation only. The branch-specific root `AGENTS.md` has been refreshed from current main's generic rules while preserving a concise HW-747 branch addendum. I have not merged/rebased the newer main commits: current guidance explicitly says fetching is not permission to merge or rebase. Reconcile the base deliberately before merge. PR #2 remains open/draft; issue #1 remains open.

The current engineering workspace contains:

| Path | Purpose |
|---|---|
| `README.md` | Project scope, current status, references and engineering principles |
| `docs/engineering/initial-audit.md` | Audit of the original v1.0 handoff; records interface/protocol/power blockers |
| `docs/engineering/prototype-platform.md` | HW-747 V0.0.2 platform facts, pad inventory, memory and GPIO caveats |
| `docs/engineering/gpio-resource-assessment.md` | ESP32-S3 GPIO matrix/IO-MUX capabilities, board-level pin penalties, and SPI slave driver constraints |
| `docs/engineering/spi-capture-architecture.md` | Proposed dual-direction capture: SPI2 RX records MOSI while SPI3 samples a passive tap of SPI2 MISO |
| `docs/engineering/PLAN.md` | Sequenced engineering gates and conditions that block PCB work |
| `docs/engineering/PROGRESS.md` | Timestamped repository checkpoint, evidence, changes and unresolved work |
| `firmware/hw747-platform/` | Minimal ESP-IDF 6.1.1 platform smoke target; flash/PSRAM and internal DMA-capable heap allocation checks |
| `firmware/hw747-platform/esp-idf.commit` | Exact ESP-IDF release commit pin |
| `firmware/hw747-platform/qemu_esp32.commit` | Exact qemu_esp32 revision used by the platform boot test |
| `firmware/hw747-platform/main/spi_slave_api_compile_probe.c` | Compile/link-only ESP-IDF SPI2/SPI3 slave API and candidate-structure guard; runtime is deliberately not executed |
| `.github/workflows/platform-bringup.yml` | Separate firmware build + QEMU boot workflow; distinct from fast inventory validation |
| `hardware/boards/hw-747-v0.0.2/pinout.json` | Canonical structured board pin inventory |
| `tools/validate_hw747_pinout.py` | Validates the pin inventory and both underside viewing conventions |
| `.github/workflows/validate-board.yml` | Runs the board pin inventory validator in CI |

GitHub Actions has passed the board-inventory validator on the current PR branch after synchronizing with the latest `main`. The latest run is:

- Workflow: **Validate board definitions**
- Run: [46906937259](https://github.com/HelaFaye/AllTheFish/actions/runs/46906937259)
- Job: `validate-hw-747`
- Result: success
- Steps: checkout, Python setup, and `python tools/validate_hw747_pinout.py` all completed successfully.

The preceding documentation-sync run [46906619648](https://github.com/HelaFaye/AllTheFish/actions/runs/46906619648) also passed. The main-branch baseline run is [46897039058](https://github.com/HelaFaye/AllTheFish/actions/runs/46897039058). This job validates the structured HW-747 pad inventory and validator assertions; it does not build firmware, exercise the SPI drivers, or verify physical continuity, loading or timing.

The first platform run [46914388572](https://github.com/HelaFaye/AllTheFish/actions/runs/46914388572) built and packaged QEMU successfully, then stopped because the ESP-IDF export environment was not sourced (idf.py was not on PATH). Commit c6614f7 fixed environment activation. Run [46916032825](https://github.com/HelaFaye/AllTheFish/actions/runs/46916032825) then verified the ESP-IDF pin, built the firmware and merged the 4 MiB image, but boot testing found that the artifact omitted qemu_esp32/firmware/boards.py. Commit b4fb8b4 added the pinned helper directory, a cache keyed by the exact qemu_esp32 commit, reset-reason reporting and precise DMA-heap test naming.

The latest successful platform run before the SPI-slave API probe was [46918498254](https://github.com/HelaFaye/AllTheFish/actions/runs/46918498254), on the PR's synthetic merge head `288f950699628353debca934d64994e6310f2b88`. It passed the pinned QEMU build/payload and ESP-IDF firmware/boot jobs, but its merge commit predates compile-probe commit `887dace`; it therefore does **not** verify the new compile/link probe or ELF symbol guard. The retained pre-probe smoke-test UART artifact is [15625098259](https://github.com/HelaFaye/AllTheFish/actions/runs/46918498254/artifacts/15625098259). Treat it as platform startup/memory evidence only.

Run locally after any board inventory change:

```sh
python tools/validate_hw747_pinout.py
```

The validator checks data consistency only. It does not prove copper connectivity, voltage/current capability, charger behavior, or electrical safety.

### GitHub tracking

Issue [#1](https://github.com/HelaFaye/AllTheFish/issues/1) is the P0 blocker tracker. Keep it open until the SP2 connector, OOB control, power domains and prototype validation plan have documented dispositions. The plan and progress log are now separate maintained documents; update them whenever a gate changes.

A minimal platform-only ESP-IDF target now exists. There is still no SPI application/slave implementation, SD/OOB control firmware, schematic, PCB, physical continuity evidence, charger identification or power-rail measurement.

## 3. Prototype hardware facts

### 3.1 Board identity and memory

Prototype board: **ESP32-S3 SuperMini HW-747 V0.0.2**.

SoC: **ESP32-S3FH4R2**.

Integrated memory, per Espressif:
- 4 MB in-package Quad-SPI flash.
- 2 MB in-package Quad-SPI PSRAM.

Do not describe this as 4 MB PSRAM. Do not configure OPI/Octal PSRAM. Enable QSPI PSRAM in the selected framework and verify it at runtime. Some default development-board profiles leave PSRAM disabled.

References:
- [Espressif ESP32-S3 datasheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)
- [Espressif ESP32-S3 hardware design guidelines — in-package flash/PSRAM](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [ESP32-S3 Super Mini board reference](https://www.espboards.dev/esp32/esp32-s3-super-mini/)

### 3.2 Physical board pin inventory

The canonical map lives in `hardware/boards/hw-747-v0.0.2/pinout.json`. Do not reproduce it independently in code or documents.

Outer castellated pads (component-side view, USB-C at top):

| Left, top → bottom | Right, top → bottom |
|---|---|
| TX / GPIO43 | 5V |
| RX / GPIO44 | GND |
| GPIO1 | 3V3 |
| GPIO2 | GPIO13 |
| GPIO3 | GPIO12 |
| GPIO4 | GPIO11 |
| GPIO5 | GPIO10 |
| GPIO6 | GPIO9 |
| GPIO7 | GPIO8 |

Underside solder pads (back-view, USB-C at top):

| Left inner, top → bottom | Middle, top → bottom | Right inner, top → bottom |
|---|---|---|
| 34 | 38 | 48 |
| 33 | 37 | 47 |
| 21 | 36 | 46 |
| 18 | 35 | 45 |
| 17 |  | 42 |
| 16 |  | 41 |
| 15 |  | 40 |
| 14 |  | 39 |

That is 18 outer pads (15 GPIO plus 5V/GND/3V3) and 20 underside GPIO pads, or 35 unique exposed GPIOs.

**Viewing convention:** when viewed through the board from the component side, looking down with USB-C at top, the underside columns mirror horizontally. The middle column stays in the middle. The machine-readable pinout records both views and CI checks the mirror transform.

### 3.3 Board connections and cautions

- BOOT button: GPIO0 (not an external header pin).
- Reset: EN.
- Native USB: GPIO19 D− and GPIO20 D+ directly to USB-C; not broken out to header pads.
- UART0: GPIO43 TX / GPIO44 RX. GPIO43/UART0_TX is a **3.3 V CMOS logic output**, not 5 V logic. GPIO44/RX is also a 3.3 V-domain input and is **not 5 V tolerant**. The adjacent 5V header is a separate power connection and does not change UART logic levels. Use a 3.3 V UART adapter/receiver; level-shift any 5 V logic UART; never connect a 5 V TTL adapter directly to GPIO44/RX. Reusing GPIO43/44 loses or complicates UART console and serial-download access.
- Onboard WS2812: GPIO48. Treat it as a high-penalty candidate, not a hard exclusion; reclaim it only after LED operation is disabled, isolated, or intentionally shared and the board loading is understood.
- Strapping pins: GPIO0, GPIO3, GPIO45, GPIO46. Preserve reset-time levels. GPIO46 is input/output-capable according to the ESP32-S3 datasheet; it is not input-only. GPIO45 participates in VDD_SPI voltage selection.
- GPIO39–GPIO42 are the default external JTAG pins. Keep them available if external JTAG debug is required.
- B+ and B− are the battery terminal pads on the underside.
- The top-right BAT marking is **not to be treated as a standalone battery terminal**. Board reference material describes a charge-current selection/BOOST jumper (approx. 100 mA to 300 mA for cells above 500 mAh); the user reports a BAT marking in this location on the physical board. Verify continuity with a multimeter before soldering or bridging it. Confirm the exact charger IC marking and its datasheet before relying on its behavior.
- Do not infer 5V/3V3 current limits from the header labels. Measure the board power path and identify the regulator and charger.

### 3.4 Memory pins and SPI mux facts

For FH4R2's in-package Quad-SPI flash/PSRAM:

- GPIO33–GPIO37 are **not** consumed by the in-package Quad-SPI PSRAM. They remain usable unless an off-package Octal-SPI memory device is added.
- Octal memory variants such as ESP32-S3R8/R16V do consume GPIO33–GPIO37 for DQ4–DQ7 and DQS; this does not apply to this FH4R2.
- GPIO26–GPIO32 are memory-interface GPIOs and are not exposed on the HW-747 board.
- GPIO9–GPIO14 are exposed and have alternate IO-MUX functions for general-purpose SPI2/FSPI: GPIO9=FSPIHD, 10=FSPICS0, 11=FSPID, 12=FSPICLK, 13=FSPIQ, 14=FSPIWP. Those labels do not mean they are automatically consumed by the FH4R2's in-package Quad-SPI memory.

The official Espressif schematic checklist is the deciding source for FH4R2 package-memory allocation, not generic SuperMini pinout libraries that collapse QSPI and OPI cases.

## 4. Initial source-backed findings

### 4.1 SP2 connector map

The supplied handoff's SP2 pin table is wrong. Cross-check the SD2SP2 symbol, netlist, schematic export and PCB footprint:

| SP2 contact | SD2SP2 signal | SD2SP2 connection |
|---:|---|---|
| 1 | +3.3 | microSD VDD |
| 2 | GND | Ground |
| 3 | INT | microSD DAT2 |
| 4 | CLK | microSD CLK |
| 5 | DO | microSD CMD |
| 6 | DI | microSD DAT0 |
| 7 | CS | microSD DAT3/CD |
| 8 | GND | Ground |

Sources:
- [SD2SP2 V1.2a schematic export](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.xml)
- [SD2SP2 V1.2a netlist](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.net)
- [SD2SP2 V1.2a KiCad PCB](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.kicad_pcb)
- [SD2SP2 repository](https://github.com/citrus3000psi/SD2SP2)

The reference edge footprint alternates copper sides. Do not rely on the pin table alone: confirm actual connector insertion orientation, view side, pad order, board thickness, bevel/chamfer and dimensions using the physical SP2 connector and reference PCB. SD2SP2 documents a 1.2 mm board and ENIG as its manufacturing precedent; confirm connector tolerances before adopting those values.

### 4.2 Proposed OOB frame is rejected

The handoff's `A5 5A 5C 03` preamble is not proven SD-safe. SD SPI command-start bytes use the `01xxxxxx` pattern. `0x5A` and `0x5C` fall in that range (CMD26 and CMD28 command-byte values). Making only the first byte look like an ignored/stuff byte does not prevent later bytes being consumed by a selected SD card's command parser.

Do not implement or test this proposed preamble against a console/card as a safe protocol.

The SP2 contact named INT is tied to microSD DAT2 in the SD2SP2 reference. Do not assume it is a free sideband pin. Determine card state, host behavior, electrical levels, and whether DAT2 is driven/biased during initialization and SPI operation before assigning any new use.

Preferred investigation order:
1. Explore whether an independent sideband or hardware isolation/gating method is possible.
2. If proposing byte framing, prove safety for every parser state, packet alignment, truncation, reset, error and retry case against an SD card model.
3. Test on multiple real cards and an instrumented GameCube host only after the model and electrical isolation pass.
4. Never disturb stock SD2SP2 transactions just to deliver an AllTheFish control packet.

### 4.3 I2SPI v3 power model

The supplied I2SPI v3 design distinguishes node-MCU supply from the local switched sensor rail:

- RJ45 VBUS keeps each node controller powered so it can receive I2C commands and answer discovery.
- The node switches its own sensor rail via its high-side sensor-power FET.
- `POWER_ALL (0x03)`, `SET_SENSOR_POWER (0x12)` and `SET_SENSOR_RESET (0x13)` control sensor power/reset; they are not a substitute for powering the node MCU itself.

Do not put the node-controller VBUS behind a gate that is OFF during I2C discovery. Keep optional whole-chain isolation, node MCU VBUS, and sensor rails as separate domains.

Normative references:
- [I2SPI v3 specification](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/docs/I2SPI.md)
- [Shared I2SPI v3 command header](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/src/sensorinterface/ATTinyCSProtocol.h)

### 4.4 I2SPI identify semantics

I2SPI v3 defines `0x20 IDENTIFY`. The host writes the normal three-byte frame; the selected node then answers a separate four-byte I2C read containing magic `0x5C`, protocol version `0x03`, compiled node ID and status.

The handoff's proposed `0x21 IDENTIFY_READ` is not present in the referenced v3 header. Do not present it as an existing v3 operation. If AllTheFish needs a GameCube-facing adapter command, specify it as an AllTheFish transport operation; keep the downstream I2SPI node protocol unchanged unless there is a deliberate, versioned change.

### 4.5 Power reservoir calculation is wrong

The handoff calculates 100 µF droop as 175 mV for a 350 mA, 500 µs load pulse. The ideal capacitor calculation is:

```
ΔV = I × Δt / C
   = 0.35 A × 500 µs / 100 µF
   = 1.75 V
```

That is ten times the stated droop. 1 mF would produce 175 mV ideal droop for those same inputs, before ESR/ESL/source impedance. Rebuild the rail budget from measured current waveforms, source impedance, regulator transient response, inrush and brownout thresholds. Do not select capacitors from the original calculation.

### 4.6 ESP-IDF SPI slave callbacks

ESP-IDF SPI slave transaction callbacks execute in interrupt context. Callback code must remain short and ISR-safe. Do not perform blocking I2C forwarding or arbitrary protocol dispatch from the callback. Use the callback to capture minimal metadata and notify a high-priority task; let a task validate and route complete transactions.

References:
- [ESP-IDF SPI Slave Driver, ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html)

### 4.7 Fixed eight-byte snooper descriptor not qualified

The handoff assumes an eight-byte SPI3 DMA descriptor can observe a transaction of any length. That assumption is unproven and unsafe as a length-detection strategy. ESP-IDF documents that if the host clocks beyond the configured descriptor length, `trans_len` is set to the descriptor's configured `length`, not the actual wire length. Use a descriptor larger than the maximum expected transaction and capture CS/SCK independently with a logic analyzer; software descriptor length alone cannot prove where an overrun ended. Test short and long transactions, exact-capacity and overrun cases while CS remains asserted, back-to-back transfers, clock pauses, queue starvation and reset. Also decide whether SPI3 must observe only host MOSI or both bus directions: a standard SPI slave RX path does not also capture the SPI2 slave's MISO output.

### 4.8 GameCube EXI / libogc / Swiss

Current public devkitPro libogc source implements `EXI_Imm`, `EXI_ImmEx`, `EXI_Dma` and `EXI_Transfer`. Generic API source does not show an explicit channel-2 reject in `EXI_Dma`; `EXI_Transfer` performs 32-byte DMA alignment and cache maintenance for suitably large transfers.

This does not prove the exact target toolchain, physical SP2 behavior, transfer timing, lock semantics or game coexistence. The current Swiss `cube/swiss/source/exi.c` helper uses immediate transactions in up-to-four-byte chunks; keep Swiss's internal helper distinct from the generic libogc DMA API.

Sources:
- [devkitPro libogc exi.c](https://github.com/devkitPro/libogc/blob/master/libogc/exi.c)
- [devkitPro libogc exi.h](https://github.com/devkitPro/libogc/blob/master/gc/ogc/exi.h)
- [Swiss EXI source](https://github.com/Extrems/Swiss/blob/master/cube/swiss/source/exi.c)

The original handoff's illustrative API spellings `EXIDma`, `EXILock`, `EXISelect` do not match current public libogc naming unless the engineer introduces wrappers or targets a different library version.

## 5. Ordered engineering plan

Follow this order. Do not skip ahead to PCB layout.

### Phase A — confirm the physical prototype

1. Clone the repo and run the board pinout validator.
2. Photograph the actual HW-747 V0.0.2 front and back with USB-C orientation visible.
3. Confirm continuity of outer and underside GPIO pads against `pinout.json`; record any differences as a new board revision or inventory correction.
4. With no battery connected, use a multimeter to determine what the top-side BAT marking connects to. Do not bridge it.
5. Identify and photograph the charger IC marking. Find its datasheet and confirm charge-current programming and battery path.
6. Identify the 5V input, 3V3 regulator output and ground planes. Measure no-load voltages and regulator temperature under a known safe test load.
7. Record any board-level connections to GPIO48 (WS2812), BOOT/EN, native USB, UART0, and JTAG pads.
8. Record measured supply current at idle, Wi-Fi/BLE radio activity, PSRAM use and SPI stress.

Deliverables: measurement sheet, annotated board photos, charger datasheet and any corrections to `pinout.json`.

### Phase B — toolchain and memory qualification

1. Use the pinned ESP-IDF v6.1.1 release, target commit 051e4c4eb20346e043cdd47bc388fde75ff8af63, verified from Espressif's signed release tag. CI pins `espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91`, sources `$IDF_PATH/export.sh` and checks the source commit. The pinned v6.1.1 manifest names the Xtensa tools `xtensa-esp-elf-gcc` and `xtensa-esp-elf-nm`.
2. The initial target is firmware/hw747-platform. It enables 4 MiB flash and Quad-SPI PSRAM (2 MiB expected, 40 MHz initial setting, auto-detected device type).
3. Runtime output records chip revision, CPU count/frequency, reset reason, flash image/physical sizes, PSRAM size, internal DMA-capable free heap, minimum free heap and read/write test results for 4 KiB, 64 KiB and 256 KiB PSRAM allocations.
4. Build it with:
   ```sh
   idf.py -C firmware/hw747-platform set-target esp32s3
   idf.py -C firmware/hw747-platform build
   ```
5. The separate platform-bringup.yml workflow builds patched QEMU from the pinned qemu_esp32 commit and boots the real merged firmware image on its esp32s3-supermini model.
6. QEMU limitation: at qemu_esp32 commit 47327463992ef6c4ba9dcc6154a21c6148a943ff, the ESP32-S3 GP-SPI2/3 model is master-only. In patch 0002-esp32s3-GP-SPI2-3-masters-with-GDMA-pin-link-to-wire.patch, the A_CMD handler checks the slave-mode bit, logs slave mode with LOG_UNIMP, and returns. QEMU therefore cannot qualify SPI slave DMA, CS timing, MISO behavior or the dual-controller receive tap.
7. The QEMU SuperMini model checks the SoC/firmware/memory software path; it is not the exact HW-747 electrical netlist. The successful run reported 4,194,304-byte flash image and physical flash, 2,097,152-byte PSRAM, chip revision 0, two cores, 160 MHz CPU frequency, reset reason 1, 386,624 bytes free internal DMA heap and 2,210,840 bytes minimum free heap. The 4 KiB, 64 KiB and 256 KiB PSRAM pattern tests and 16 KiB internal DMA-heap allocation/read-write smoke test passed. The internal DMA-heap test is not an actual DMA transfer. QEMU emitted `rtcinit: o_code calibration fail` but continued to `PLATFORM_QUALIFICATION_PASS`; retain this as a simulator warning, not a hardware conclusion. Native USB ROM-download recovery, USB wiring, straps and all power/board measurements remain physical gates.

The QEMU software subgate passes, but the physical portion of Phase B remains open until the actual HW-747 demonstrates repeatable flash/PSRAM startup, USB Serial/JTAG connection, ROM-download recovery and reset/strap behavior. Do not begin SPI slave runtime implementation until that physical startup/recovery gate passes. Never use the master-only QEMU GP-SPI model as an SPI-slave test.


### Phase C — SPI2 and SPI3 proofs

Candidate first mapping for GP-SPI2 uses the IO-MUX pins already exposed on the right outer header:
- SCK: GPIO12 / FSPICLK
- MOSI: GPIO11 / FSPID
- MISO: GPIO13 / FSPIQ
- CS: GPIO10 / FSPICS0

This is a baseline candidate, not a final electrical assignment. It follows ESP-IDF's documented default direct IO-MUX mapping for the SPI slave. GPIO9/14 are additional FSPI signals; GPIO33–GPIO38 remain alternate silicon candidates, not a driver-qualified replacement. Apply the board soft-penalty mask and measure continuity/loading before freezing pins.

**Software/API compile-link gate now added:** `firmware/hw747-platform/main/spi_slave_api_compile_probe.c` compiles the ESP-IDF v6.1.1 `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free` signatures and links those symbols. It defines candidate SPI2 and SPI3 bus/interface structures:
- SPI2 candidate: SCLK=12, MOSI=11, MISO=13, CS=10.
- SPI3 receive tap candidate: MOSI/data-in=GPIO9, MISO output=-1, SCLK=12, CS=10.
- DMA channel symbol: `SPI_DMA_CH_AUTO`; candidate mode field currently 0 only to type-check the struct.
- SPI2 descriptor shape has one-word TX and RX placeholders; SPI3 descriptor shape has RX only and a null TX buffer. These static descriptors are not queued.

The app reports `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED` when this code compiles/links and the candidate structure fields are present. The API reference table is volatile to retain the symbol references, and CI also inspects the final ELF for all four SPI-slave API definitions using `xtensa-esp-elf-nm`. The QEMU log checker now accepts the API marker only when it is an entire UART line. Four standard-library `unittest` cases cover exact LF/CRLF records and reject prefix/suffix substring matches; the existing `platform-bringup.yml` runs them before the QEMU build. The current-head workflow query for source/workflow commit `bd4405f` returned no run and its combined status had no checks, so the parser tests, SPI compile/link gate, ELF-symbol assertions and QEMU boot remain pending/unobserved on this branch. The earlier passing QEMU run predates the probe. **The probe never calls `spi_slave_initialize()`, starts a bus, enables output pins or queues a transaction.** This remains a compile/link/API guard only, not a runtime driver or electrical test. Do not treat mode 0 or GPIO9 as a frozen configuration.

Required physical/firmware qualification remains:

1. Identify actual GameCube EXI mode, clock, CS behavior and bit order from the target source and a logic-analyzer capture.
2. Verify pad continuity and onboard loading on the actual HW-747, including GPIO9 as a possible temporary input tap.
3. SPI2 slave standalone: compare RX against host MOSI and TX against expected response on a controlled external master.
4. SPI3 receive-only standalone: drive a known pattern into its MOSI/data-in input while its MISO output is disabled.
5. Connect the temporary GPIO13-to-GPIO9 MISO tap only after electrical checks; verify the tap does not degrade MISO edges/setup margin.
6. Enable SPI2 and SPI3 concurrently with common SCLK/CS and the same measured SPI mode. Pre-arm paired descriptors and verify SPI2 RX=MOSI and SPI3 RX=MISO.
7. Confirm SPI3 cannot drive the GameCube-facing MISO net, including reset/fault states.
8. Test DMA-disabled short cases, DMA word-aligned cases, exact/oversized descriptors, continuous CS, back-to-back CS, clock pauses, independent queue starvation and reset.
9. Compare both capture buffers with analyzer MOSI/MISO, retain raw logs and invalidate a paired transaction if either controller misses or reorders a descriptor.

Use the detailed [dual-direction capture plan](spi-capture-architecture.md). The qemu_esp32 GP-SPI slave model is master-only; QEMU must never be used to claim any of the slave-mode tests above.

DMA/real-time policy:
- Use internal DMA-capable SRAM for initial descriptors and latency-sensitive buffers.
- Keep ISR callbacks bounded and ISR-safe.
- Move completed transaction processing and protocol/I2C dispatch to task context.
- Measure queue depth, re-arm latency, drops and transaction ordering.
- Prefer queued descriptors over repeated blocking single-transaction calls.
- Do not assume a readiness GPIO can be added to the GameCube interface.
- Do not assume PSRAM DMA is suitable until separately measured.

Deliverables: compile/API CI result, minimal hardware slave harness, test matrix, logic-analyzer captures, raw buffers, timing/throughput logs and pass/fail report.


### Phase D — SD-safe out-of-band control feasibility

1. Model SD SPI command parsing and the selected-card state.
2. Reconfirm why `A5 5A 5C 03` is invalid as a safety argument; keep it rejected.
3. Investigate independent sideband choices and hardware gating. Treat SP2 INT/DAT2 as occupied until protocol/electrical evidence says otherwise.
4. Define complete command framing, response framing, timeout, CRC, replay protection, parser reset, retry and power-loss behavior for any AllTheFish-specific transport.
5. Test all legal packets and truncations against the SD-card model.
6. Test on multiple real microSD cards and a real console only after model tests and electrical isolation are accepted.

Deliverables: written transport specification, executable SD-parser tests, real-card test matrix and captures.

### Phase E — I2SPI v3 bridge

1. Keep downstream node controllers powered while the sensor rails are switched independently.
2. Use normative three-byte I2SPI v3 commands and normal four-byte identify reads.
3. Validate one-hot ARM/IDENTIFY, error recovery, POWER_ALL, node power and sensor-rail behavior.
4. Use the optional SPI_READY extension only with nodes that advertise support via status bit 5; sample bit 4 live as the normative spec requires.
5. Do not invent or silently deploy `0x21 IDENTIFY_READ`.
6. Test resets, missing nodes, stale readiness, I2C timeouts and node power faults.

Deliverables: adapter bridge tests, protocol conformance report and power-domain diagram.

### Phase F — GameCube EXI and Swiss compatibility

1. Identify and pin the exact libogc/libogc2 toolchain version.
2. Build a minimal homebrew test for EXI Channel 2 selection, locking, immediate transfers and DMA transfers.
3. Confirm alignment, cache maintenance, transfer size, speed divider and callback semantics on hardware.
4. Capture actual SP2 SCK/MOSI/MISO/CS behavior for each test.
5. Confirm SD2SP2 storage remains readable before and after the AllTheFish transaction path.
6. Test Swiss and normal boot separately; only then test any stock-game coexistence scenarios.
7. Keep failure recovery able to deselect the AllTheFish interface and return the SD card to a known-safe state.

Deliverables: homebrew EXI test application, libogc version note, Swiss test log and raw captures.

### Phase G — schematic and PCB

Only begin after Phases A–F have a written disposition and the P0 items are closed or explicitly redesigned.

- Use the SD2SP2 reference connector symbol/netlist/edge footprint as the geometric source; verify against the physical connector.
- Confirm board thickness, copper side, ENIG, edge bevel and contact wear assumptions with the manufacturer.
- Make the board power tree explicit: SP2 3.3 V, ESP32-S3 board input, 3V3 rail, 5V rail, battery, charger, node-controller VBUS and switched sensor rails.
- Add test points for every power domain, reset, strapping, SPI, SD CS, I2C and strobe.
- Include safe reset pull states and hardware MISO isolation.
- Run ERC/DRC and netlist comparison against the structured pin inventory.
- Include a current/thermal budget with measured peak and steady-state load profiles.
- Do not order boards until independent review signs off the complete schematic, layout, BOM and manufacturing outputs.

## 6. Specific decisions not yet made

Do not silently make these decisions in a schematic or firmware patch:

- Exact AllTheFish control transport and whether INT/DAT2 is usable.
- How control packets are isolated from the microSD transaction.
- Whether ESP32-S3 is powered from SP2 3.3 V, a separate 5 V source, USB, battery or a managed power tree.
- Power budget and safe current limits for the console, board regulator and downstream chain.
- Charge-current jumper behavior on the exact HW-747 V0.0.2 unit.
- Final GPIO assignments for SPI3, I2C, control gates, status and power enables.
- Actual-board USB Serial/JTAG versus UART0 console/recovery behavior; the IDF release and immutable image digest are pinned, but the exact compiler version is being captured as a CI artifact and physical console/recovery remains open.
- Target libogc/libogc2 version and EXI API wrapper strategy.
- Whether external JTAG is required or USB Serial/JTAG is sufficient.

## 7. Useful references

- [AllTheFish repository](https://github.com/HelaFaye/AllTheFish)
- [SD2SP2](https://github.com/citrus3000psi/SD2SP2)
- [Swiss](https://github.com/Extrems/Swiss)
- [qemu_esp32](https://github.com/HelaFaye/qemu_esp32)
- [I2SPI v3 specification](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/docs/I2SPI.md)
- [I2SPI shared protocol header](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/src/sensorinterface/ATTinyCSProtocol.h)
- [ESP32-S3FH4R2 schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [ESP32-S3 Super Mini board reference](https://www.espboards.dev/esp32/esp32-s3-super-mini/)
- [Espressif ESP32-S3 UART0 hardware setup](https://docs.espressif.com/projects/esp-techpedia/en/latest/esp-friends/get-started/try-firmware/try-firmware-hardware/esp32s3.html)
- [Espressif esptool serial connection guidance](https://docs.espressif.com/projects/esptool/en/release-v4/esp32s3/esptool/serial-connection.html)
- [devkitPro libogc EXI implementation](https://github.com/devkitPro/libogc/blob/master/libogc/exi.c)

---

## 8. First actions for the next engineer

Start here:

```sh
git clone https://github.com/HelaFaye/AllTheFish.git
cd AllTheFish
git fetch origin bringup/gpio-resource-assessment
git switch --track origin/bringup/gpio-resource-assessment
git status -sb
python tools/validate_hw747_pinout.py
```

Then follow [PLAN.md](PLAN.md). First inspect the new platform-bringup CI result for the compile/link guard and final-ELF symbol assertions; the most recent successful run [46918498254](https://github.com/HelaFaye/AllTheFish/actions/runs/46918498254) predates the probe. If that gate passes, complete physical Phase A and the physical portion of Phase B on the actual HW-747 before implementing SPI2/SPI3 runtime tests. Read [spi-capture-architecture.md](spi-capture-architecture.md) before the bench harness. Do not begin with the OOB preamble, do not power a downstream I2SPI chain through a switch that removes node-MCU VBUS, and do not create a PCB from the original handoff pin table.

The next checkpoint should contain:
1. Physical pin continuity results and any pinout corrections, with annotated photos.
2. BAT/charger continuity and IC identification notes; no bridging before identification.
3. Power-rail measurements and an updated source/load diagram.
4. The pinned firmware running on the actual HW-747 with flash/PSRAM startup, USB Serial/JTAG console/recovery and reset/strap behavior recorded; the QEMU smoke pass is not a substitute.
5. Isolated SPI2 and SPI3 tests, then the MISO-tap experiment with raw buffers and logic-analyzer captures.
6. CI passing for the inventory validator, platform QEMU smoke and SPI API compile/link + ELF-symbol guard; add host tests for protocol/driver logic before runtime SPI work.

Record each completed gate in [PROGRESS.md](PROGRESS.md), update [PLAN.md](PLAN.md), and keep this handoff synchronized.


## Continuation closeout — strict UART marker validation — 2026-12-02

- Read root `AGENTS.md` and `firmware/AGENTS.md` before making changes. Their current requirements remain satisfied; no instruction-file edit was warranted.
- Updated `firmware/hw747-platform/check_qemu.py` so the SPI API marker must match a complete UART line. Added four unit cases: exact LF, exact CRLF, prefixed substring rejection and suffixed substring rejection.
- Extended the existing `.github/workflows/platform-bringup.yml` job to run those tests before the pinned QEMU build. No standalone workflow or dependency was introduced.
- Firmware/workflow source checkpoint: `bd4405fa9752b51246345431173ccbb585cefd8e`. Documentation was refreshed afterward; these later changes do not alter the firmware or workflow implementation.
- Verification limitation: no Actions run or commit status was returned for `bd4405f`. The last known green platform run `46918498254` predates the compile/link probe, so it cannot close the current G4 software gate. Do not mark the new parser tests, firmware link, four-symbol ELF check or current QEMU boot as passed.
- Current review state at latest inspection: PR #2 open/draft, not mergeable; latest PR head before this documentation clarification was `6244a72035a6e930af5e56067559b0187bb3b494`. The firmware/workflow source checkpoint is `bd4405fa9752b51246345431173ccbb585cefd8e`; later commits are documentation/PR-description updates only. Current `main` is `d50fbfc4f052cade45425b4d451a995e668db9f7`; live comparison showed the feature branch 41 commits ahead and two behind. Issue #1 remains open. No merge/rebase was performed.

**Next engineer action:** manually run the existing [platform-bringup workflow](https://github.com/HelaFaye/AllTheFish/actions/workflows/platform-bringup.yml) on `bringup/gpio-resource-assessment` and inspect both job logs plus the retained `hw747-platform-qualification` artifact. If the run is green, update the CI evidence and then proceed to physical Phase A. Do not proceed to SPI-slave runtime or make hardware claims from QEMU.
