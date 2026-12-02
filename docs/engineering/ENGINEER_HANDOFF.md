# AllTheFish — Engineer Handoff

**Date:** 2026-12-02  
**Repository:** [HelaFaye/AllTheFish](https://github.com/HelaFaye/AllTheFish)  
**Target prototype:** ESP32-S3 SuperMini HW-747 V0.0.2, SoC ESP32-S3FH4R2  
**Stage:** Source-backed interface review plus ESP-IDF v6.1.1 platform smoke target; pinned QEMU startup/flash/PSRAM checks pass. No SPI firmware, electrical validation, schematic or PCB is validated  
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

The repository was initially empty. The initial board-inventory baseline and validator were established on main at 499e2e6. Main then advanced through ba91f3e and most recently to 7089a59 (Audit project rules and add living AGENTS maintenance). The active PR branch includes ba91f3e through merge commit e728fed, but was one commit behind current main at the last comparison. I did not merge/rebase the latest AGENTS update: the current root guidance says fetching is not permission to merge or rebase. Reconcile that base commit deliberately before merge; keep PR #2 in draft pending review and hardware gates.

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

The current-head platform run [46916885131](https://github.com/HelaFaye/AllTheFish/actions/runs/46916885131) passed both jobs. The QEMU build/payload job passed, and the ESP-IDF job verified the release, built the firmware, booted it and passed the runtime assertions. The UART log is retained in artifact [hw747-platform-qualification](https://github.com/HelaFaye/AllTheFish/actions/runs/46916885131/artifacts/15626565541). The successful QEMU run is software-level startup and memory evidence only.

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

1. Use the pinned ESP-IDF v6.1.1 release, target commit 051e4c4eb20346e043cdd47bc388fde75ff8af63, verified from Espressif's signed release tag. CI uses the matching espressif/idf:v6.1.1 container and checks its IDF commit.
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

The QEMU workflow now passes. Do not call Phase B complete until the actual HW-747 has repeatable flash/PSRAM startup and native USB/ROM recovery recorded. Do not begin SPI slave implementation until the pinned toolchain and memory startup are stable; do not use QEMU's master-only GP-SPI model as an SPI slave test.


### Phase C — SPI2 and SPI3 proofs

Candidate first mapping for GP-SPI2 uses the IO-MUX pins already exposed on the right outer header:
- SCK: GPIO12 / FSPICLK
- MOSI: GPIO11 / FSPID
- MISO: GPIO13 / FSPIQ
- CS: GPIO10 / FSPICS0

This is a **baseline candidate**, not a final electrical assignment. It follows ESP-IDF's documented default direct IO-MUX mapping for the SPI slave. GPIO9/14 are additional FSPI signals; the chip datasheet lists FSPI-associated IO-MUX functions on GPIO33–GPIO38 as an alternate candidate group, but the selected ESP-IDF driver's route must be tested before calling it direct IO-MUX. The GPIO matrix can route SPI through other exposed, direction-capable pads. The board inventory and onboard components form a soft penalty mask, not a hard exclusion list: account for straps, UART, USB, JTAG, WS2812 loading, underside access and unknown board traces. See [GPIO resource assessment](gpio-resource-assessment.md) and [dual-direction SPI capture architecture](spi-capture-architecture.md).

The revised capture hypothesis is documented in [spi-capture-architecture.md](spi-capture-architecture.md). It avoids asking one SPI RX lane to observe both directions: SPI2's RX buffer records host MOSI while SPI3's MOSI/data-in input is routed to a separate GPIO pad temporarily tapped onto SPI2's MISO output net. SPI3 uses the same SCLK, CS and SPI mode as SPI2, with its MISO output disabled. GPIO9 is the first bench candidate for the tap because it is exposed and unused as QUADHD in the proposed one-bit SPI2 mapping; it is not a frozen pin assignment.

Test sequence:

1. Identify the actual GameCube EXI SPI mode, clock, CS behavior and bit ordering from source plus a physical capture. Do not assume mode or clock.
2. SPI2 slave standalone: compare its RX buffer against host MOSI and its TX output against the expected host response.
3. SPI3 receive-only standalone: drive a known pattern onto the proposed input-tap pad; verify SPI3 RX while its MISO output is disabled.
4. Verify pad continuity/loading, then connect the proposed MISO tap (initially GPIO13 MISO to GPIO9 input via a short jumper). Keep SPI2's unused QUADWP/QUADHD signals at `-1`.
5. Enable SPI2 and SPI3 together with common SCLK and CS, identical mode, and pre-armed/paired descriptor queues. SPI2 RX records MOSI; SPI3 RX records the MISO tap. The GPIO matrix must fan out SCLK/CS without corrupting either receiver.
6. Confirm SPI3 cannot drive the GameCube-facing MISO net. Check its configuration (MISO output pin unused / `-1`, no SPI3 TX buffer) and physical high-impedance behavior.
7. Test transaction sizes: 1, 2, 3, 4, 7, 8, 9, 12, 16, 32, 64, 128, 512, 4096 bytes and long continuous-CS cases. Use a DMA-disabled CPU/FIFO path for short non-word-aligned cases (up to 64 bytes); with DMA, use word-aligned RX buffers and transfer lengths divisible by four, and clock host lengths divisible by four.
8. Test back-to-back CS edges, gaps, clock pauses, descriptor starvation on either controller, DMA errors, reset mid-transfer and malformed transactions.
9. Compare SPI2 RX byte-for-byte with analyzer MOSI and SPI3 RX byte-for-byte with analyzer MISO. Track paired transaction sequence IDs; if either controller misses/reorders a transaction, invalidate the pair rather than silently shifting alignment. Use analyzer CS/SCLK traces for actual boundaries and overruns because `trans_len` saturates at the configured descriptor length.
10. Repeat at the actual host clock and across every SPI mode used by the target. Measure MISO edge quality and setup margin with the tap attached.
11. Only after standalone and concurrent capture pass should application/snooper state machines be implemented.

This is a proposed receive-tap topology, not a claim that the existing board or driver configuration has already demonstrated it. The selected ESP-IDF release must be pinned before coding; validate the RX-only SPI3 configuration and shared input routing against that exact release.

DMA/real-time policy:
- Use internal DMA-capable SRAM for the first transaction descriptors and latency-critical buffers.
- Keep ISR callbacks bounded and ISR-safe.
- Hand completed transaction metadata to a task using an ISR-safe notification/queue.
- Perform I2C and protocol dispatch in task context.
- Measure queue depth/latency and prove there is no dropped or shifted transaction.
- Prefer queued descriptors (`spi_slave_queue_trans()` / `spi_slave_get_trans_result()`) over repeated blocking `spi_slave_transmit()` calls.
- Add a readiness/handshake GPIO so the host does not start until a descriptor is armed, if the host protocol can support it.
- Ensure the core that owns the SPI ISR is not starved; the ISR executes on the core that called `spi_slave_initialize()`.
- Do not assume PSRAM DMA is necessary; evaluate it later.

Deliverables: minimal firmware project, test harness source, test matrix, logic-analyzer captures, throughput/latency logs, and pass/fail report.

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
- Exact ESP-IDF release and compiler/toolchain.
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

Then follow [PLAN.md](PLAN.md), beginning with **Phase A** physical board identification and **Phase B** pinned toolchain/memory qualification. Build and inspect run [46914388572](https://github.com/HelaFaye/AllTheFish/actions/runs/46914388572) for the firmware target before progressing. Read [spi-capture-architecture.md](spi-capture-architecture.md) before implementing the SPI test harness. Do not begin with the OOB preamble, do not power a downstream I2SPI chain through a switch that removes node-MCU VBUS, and do not create a PCB from the original handoff pin table.

The next checkpoint should contain:
1. Physical pin continuity results and any pinout corrections, with annotated photos.
2. BAT/charger continuity and IC identification notes; no bridging before identification.
3. Power-rail measurements and an updated source/load diagram.
4. A pinned ESP-IDF project with logged FH4R2 memory configuration and repeatable USB recovery.
5. Isolated SPI2 and SPI3 tests, then the MISO-tap experiment with raw buffers and logic-analyzer captures.
6. CI passing for the inventory/validator and host-side tests added with firmware.

Record each completed gate in [PROGRESS.md](PROGRESS.md), update [PLAN.md](PLAN.md), and keep this handoff synchronized.
