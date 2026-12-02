# Initial engineering audit

**Revision:** 0.1  
**Reviewed:** 2026-12-02  
**Input:** AllTheFish comprehensive engineering handoff v1.0  
**Status:** Feasibility review; not a released electrical or firmware specification

This document records inconsistencies found by comparing the handoff with the supplied reference implementations and datasheets. It deliberately does not replace unresolved sections with guessed values.

## Executive disposition

The overall product concept is plausible: use the GameCube SP2 interface for a storage path, add an ESP32-S3 coprocessor, and optionally bridge to an I2SPI v3 chain. The supplied architecture is not ready for schematic capture.

The following items are **P0 blockers**:

1. The handoff's SP2 connector pin map conflicts with the SD2SP2 reference schematic, netlist, symbol and PCB footprint.
2. The proposed OOB preamble can contain valid SD SPI command-start bytes while the microSD card is selected.
3. The proposed downstream power control conflicts with I2SPI's node-MCU and sensor-rail power model.
4. The original WROOM-1 pin map is superseded; the prototype now has a revision-specific HW-747 V0.0.2 pin inventory, with charger/power measurements still outstanding.
5. The proposed callback and DMA scheme has not established safe transaction framing or an ISR-safe execution path.

Do not order a PCB or connect this design to a retail console until these items are resolved and the relevant bench tests pass.

---

## 1. SP2 connector mapping: handoff is incorrect

### Evidence

The SD2SP2 reference design provides mutually reinforcing sources:

- `Kicad/gc_sp2.lib`: the `SerialPort` symbol and its pin names.
- `V1.2a/gc_sp2.xml` and `V1.2a/gc_sp2.net`: the schematic net mapping.
- `V1.2a/gc_sp2.kicad_pcb`: the physical edge-footprint pad numbering and copper-layer assignment.
- The SD2SP2 README: specifies a 1.2 mm PCB and ENIG finish.

Reference files:
- [SD2SP2 V1.2a schematic export](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.xml)
- [SD2SP2 V1.2a netlist](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.net)
- [SD2SP2 V1.2a PCB](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.kicad_pcb)
- [SD2SP2 README](https://github.com/citrus3000psi/SD2SP2/blob/master/README.md)

### Reference pin map

| SP2 contact | SD2SP2 symbol name | SD2SP2 connection | Interpretation for AllTheFish |
|---:|---|---|---|
| 1 | +3.3 | microSD VDD | 3.3 V supply from console |
| 2 | GND | GND | Ground |
| 3 | INT | microSD DAT2 | Preserve as a separately identified signal; do not silently relabel |
| 4 | CLK | microSD CLK | GameCube clock to card |
| 5 | DO | microSD CMD | GameCube data out / card command input |
| 6 | DI | microSD DAT0 | Card data out / GameCube data in |
| 7 | CS | microSD DAT3/CD | Card chip select in SPI mode |
| 8 | GND | GND | Ground |

The handoff's table assigns GND to contacts 1/2, 3.3 V to 3/4, and SPI signals to 5–8. That assignment is incompatible with the SD2SP2 sources and would put power and signals on the wrong contacts.

The reference footprint uses alternating front/back copper pads for contacts 1–8. The CAD footprint must be imported or independently reconstructed from the reference and then checked for insertion orientation, top/bottom viewing convention, pad order, tongue dimensions, chamfer, and board thickness. A matching pin-number table alone is insufficient.

**Disposition:** replace the handoff pin table. Do not create a new edge footprint from the incorrect table. Treat 1.2 mm thickness and ENIG as a reference-design precedent, then verify the connector's mechanical tolerances and fabrication notes before release.

---

## 2. OOB control framing: proposed preamble is not SD-safe

The handoff proposes the byte sequence:

```
A5 5A 5C 03 opcode target value crc8
```

It argues that `0xA5` has bit 7 set and will be ignored by an SD card, so the rest of the frame cannot be mistaken for a command. That reasoning is incomplete.

An SD SPI command packet begins with a start bit of 0, a transmission bit of 1, and a six-bit command index. Therefore a command-start byte has the form `01xxxxxx` (`0x40..0x7F`). In the proposed sequence:

- `0xA5` is outside that command-start range.
- The next byte, `0x5A`, is inside the command-start range and corresponds to the CMD26 command byte if the card's command parser is looking for a command start at that boundary.
- `0x5C` is also inside the command-start range and is the CMD28 command byte.

The SD card remains selected on the default boot path in the proposed design. It is therefore not sufficient to make only the first byte look like an idle/stuff byte. A later byte can be consumed as a command start, and the design cannot assume that a CRC-8 appended to the complete AllTheFish packet protects the card's separate SD command parser.

The SD Physical Layer Simplified Specification describes the six-byte command format (start/transmission bits, command index, argument, CRC and end bit). See the SD command-format section in the [SD Physical Layer Simplified Specification](https://www.sdcard.org/downloads/pls/).

### Required design work

Before implementing a preamble:

1. Enumerate every byte and wire-level transition that can reach the selected card, including OOB frames, retries, partial transfers, reset, power loss and malformed frames.
2. Establish the card's parser state at every point where the host may inject control traffic.
3. Prove that no injected frame can be accepted as an SD command, data token, or write-data sequence.
4. Prefer a genuinely independent sideband/control path or hardware isolation if a byte encoding cannot be proven safe.
5. Add exhaustive tests for all legal OOB frames and fault-injected truncations against an SD SPI card model; then verify with multiple real cards.

The SP2 contact labelled `INT` is a possible subject for interface research, not an assumed spare wire. Its electrical and console-side behavior must be verified before assigning it a new role.

**Disposition:** P0 blocker. The `A5 5A 5C 03` framing is rejected as a safe design assumption. No replacement magic value is selected in this audit.

---

## 3. I2SPI v3: distinguish node power from sensor power

The normative [I2SPI v3 specification](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/docs/I2SPI.md) and shared [ATTinyCSProtocol.h](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/src/sensorinterface/ATTinyCSProtocol.h) define two different power concepts:

- RJ45 VBUS supplies the node MCU.
- The node MCU switches its local sensor supply through a high-side P-channel MOSFET.

In particular:

- `POWER_ALL (0x03)` controls sensor supply on every node.
- `SET_SENSOR_POWER (0x12)` controls the sensor rail on the addressed node.
- `SET_SENSOR_RESET (0x13)` holds/releases the addressed sensor by switching that sensor rail.
- Node MCUs must remain powered to receive I2C commands and answer identity reads.

The handoff proposes a Q1 switch on J3.1 `EXT_VBUS`, then maps the local GPIO to the I2SPI power/reset commands. It also proposes boot discovery while keeping `EXT_VBUS` OFF. A chain whose node MCUs are unpowered cannot be expected to receive `DISARM_ALL`, `IDENTIFY`, or `POWER_ALL` over I2C.

### Required separation

Maintain these as separate domains in the design:

1. **Node VBUS:** powers the downstream I2SPI node controllers and must be available for discovery/control.
2. **Per-node sensor rail:** switched by each node according to I2SPI v3.
3. **Optional chain-wide power isolation:** a separate fault/service feature, not a substitute for `POWER_ALL` or `SET_SENSOR_POWER`. If fitted, document that disabling it makes the chain unavailable.

The actual node-power budget, inrush, connector current, cable drop and fault behavior still need measurement and a source-backed limit. Do not assume the SP2 3.3 V rail can supply the ESP32-S3 plus an arbitrary downstream chain simply because the console rail's aggregate rating appears adequate.

**Disposition:** P0 blocker. Redraw power domains and sequence the bring-up so node controllers are powered before any I2C discovery/control.

---

## 4. ESP32-S3 prototype target, memory configuration and physical GPIO map

The prototype board is the **ESP32-S3 SuperMini HW-747 V0.0.2**, using the **ESP32-S3FH4R2**.

Espressif specifies the FH4R2 with 4 MB in-package Quad-SPI flash and 2 MB in-package Quad-SPI PSRAM. It is not a 4 MB PSRAM part and must not be configured as an Octal/OPI PSRAM device.

The board's physical breakout is:

- 18 outer castellated pads: 15 GPIO plus 5V, GND and 3V3.
- 20 underside solder pads, all GPIO.
- 35 unique exposed GPIOs in total.
- Native USB D−/D+ on GPIO19/GPIO20 directly to the USB-C connector, not broken out.
- Onboard BOOT switch on GPIO0 and reset on EN.
- Onboard WS2812 on GPIO48.
- Battery terminals B+ and B− on underside pads; the top-side BAT marking may be a charge-current selection jumper and must be continuity-checked before being touched.

The authoritative pad ordering and both underside viewing conventions are stored in [hardware/boards/hw-747-v0.0.2/pinout.json](../../hardware/boards/hw-747-v0.0.2/pinout.json). Its validator is `python tools/validate_hw747_pinout.py`. Do not recreate a competing pin map in firmware or documents. The [GPIO resource assessment](gpio-resource-assessment.md) evaluates silicon routing options and treats onboard features as resource penalties rather than automatic GPIO exclusions.

### 4.1 Memory and GPIO reservations

The FH4R2's in-package Quad-SPI memories use the dedicated memory signals SPICLK, SPICS0, SPICS1, SPID, SPIQ, SPIWP and SPIHD. GPIO33–GPIO37 are **not** consumed by its in-package Quad-SPI PSRAM and remain available unless an off-package Octal-SPI flash/PSRAM device uses them. Octal-memory variants such as ESP32-S3R8/R16V use GPIO33–GPIO37 as data/DQS lines; that is not this prototype configuration.

GPIO26–GPIO32 are memory-interface GPIOs and are not exposed on the HW-747 V0.0.2 header/pad inventory.

GPIO9–GPIO14 are exposed on the outer right header and offer alternate IO-MUX functions for the general-purpose SPI2/FSPI signal group:

| GPIO | Alternate IO-MUX function |
|---:|---|
| 9 | FSPIHD |
| 10 | FSPICS0 |
| 11 | FSPID |
| 12 | FSPICLK |
| 13 | FSPIQ |
| 14 | FSPIWP |

Those function names do **not** mean GPIO9–GPIO14 are being used by the FH4R2's in-package Quad-SPI memory. They are candidate general-purpose SPI2 signal pins; board routing and peripheral configuration still need inspection.

### 4.2 Boot, console and debug constraints

- Strapping GPIOs: **GPIO0, GPIO3, GPIO45, GPIO46**. Preserve their required reset-time levels. GPIO0 is used by BOOT; GPIO3, GPIO45 and GPIO46 are exposed.
- GPIO46 is input/output-capable according to the ESP32-S3 datasheet. It remains a strapping pin, so preserve its reset-time level; after reset it can be reassigned as a normal GPIO.
- GPIO45 controls VDD_SPI voltage strapping.
- GPIO43/GPIO44 are UART0 TX/RX; repurposing them can remove UART console/serial-download access.
- GPIO19/GPIO20 are native USB and are wired directly to USB-C.
- GPIO39–GPIO42 are default external JTAG pins; reserve them when external JTAG debugging is needed.
- GPIO48 is the onboard WS2812 pin; reserve it unless the LED is intentionally shared.
- GPIO47 is not consumed by this FH4R2 Quad-SPI memory configuration, but should still be checked for board-level loading and boot-state effects before high-speed use.

### 4.3 Battery and charger cautions

Use B+ and B− as the documented battery connection points. The board reference describes a BOOST charge-current jumper changing the charge current from approximately 100 mA to 300 mA for cells larger than 500 mAh. The user's physical board has a top-side marking reported as BAT at this location. Do not assume this pad is a standalone battery terminal or short it based on its label. Confirm its copper connections with a multimeter and inspect the charger circuit and part marking before using it.

These board-level battery/charger observations are not yet schematic- or bench-verified.

### 4.4 SPI controller allocation

The ESP32-S3 provides two general-purpose SPI controllers, SPI2 and SPI3, in addition to its memory subsystem. The in-package FH4R2 flash/PSRAM does not consume GP-SPI2 or GP-SPI3.

Proposed allocation:

- GP-SPI2: GameCube-facing application/RPC slave.
- GP-SPI3: separate control-frame observer/snooper.

This is feasible at controller-allocation level, not yet a proven dual-slave design. Concurrent operation, shared SCK/MOSI input routing, independent CS framing, DMA queue behavior, long-transaction overruns, callback timing and MISO high-impedance behavior require tests on the actual board and selected ESP-IDF release.

Sources:
- [Espressif ESP32-S3 datasheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)
- [Espressif ESP32-S3 schematic checklist — FH4R2 in-package memory](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [ESP32-S3 Super Mini board pinout and underside pads](https://www.espboards.dev/esp32/esp32-s3-super-mini/)
- [ESP-IDF SPI Slave Driver, ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html)

**Disposition:** exact board identity, pin inventory and memory configuration are recorded. The BAT jumper, power limits, external traces, runtime memory mode and SPI2/SPI3 dual-use behavior remain open bench checks.

---

## 5. Power reservoir arithmetic

The handoff calculates the ideal capacitor droop for a 350 mA, 500 µs load pulse on 100 µF as 175 mV.

Using:

[
Delta V = rac{I cdot Delta t}{C}
]

the stated inputs give:

[
Delta V = rac{0.35 cdot 500 	imes 10^{-6}}{100 	imes 10^{-6}}
= 1.75 	ext{V}
]

That is ten times the handoff's result. This is an ideal capacitor-only calculation; real droop also depends on ESR, ESL, source impedance, layout and the load waveform. A reservoir capacitor does not establish that the console rail is adequate.

**Disposition:** P0 calculation correction. Rebuild the power budget with measured load profiles and an explicit source-impedance model. Do not select C1 from the erroneous droop result.

---

## 6. I2SPI command compatibility and identity reads

The current I2SPI v3 command definitions allocate:

- `0x20 IDENTIFY`: select which node will answer the next read.
- A separate four-byte I2C read returns `magic, version, node_id, status`.

The supplied header defines `0x20` but does not define `0x21 IDENTIFY_READ`. The v3 document's `0x20–0x2F` range is an extension range for addressed read-content commands; that does not make `0x21` an already implemented command.

AllTheFish may define its own GameCube-to-adapter transport operation, but it must be named and versioned as an AllTheFish transport feature. It must not be described as an existing I2SPI v3 command or silently added to shared node firmware.

The handoff's proposed 12-byte transaction also needs a complete turnaround definition. For a downstream node, the adapter must send `IDENTIFY` over I2C and obtain the four-byte identity response before the corresponding response bytes are clocked to the GameCube. The current description does not establish a bounded mid-transaction pause/turnaround or a second read phase, and the shown code is not compilable as written. A simpler candidate to evaluate is two explicitly framed SP2 operations: one to select/dispatch the identity request, then a distinct response-read operation after the adapter reports completion. That is a proposal for the AllTheFish transport, not stock I2SPI behavior.

**Disposition:** P1 protocol design. Preserve the normative I2SPI v3 node command set; specify and test the adapter transport separately.

---

## 7. ESP-IDF SPI slave callback architecture

Espressif's SPI Slave Driver documentation states that `post_setup_cb` and `post_trans_cb` execute in interrupt context. They are not ordinary task callbacks.

The handoff currently places frame validation, GPIO arbitration, downstream I2C forwarding and descriptor re-arming in the post-transaction callback path. The design must separate bounded ISR work from operations that can wait on a bus or scheduler.

Recommended division to validate:

- ISR callback: capture minimal completion metadata, update bounded atomic state, and notify a pinned high-priority task using an ISR-safe mechanism.
- Protocol task: validate packet content, perform downstream I2C operations, arbitrate, and manage transaction ownership.
- Network/application task: handle Wi-Fi/BLE/RPC operations and communicate with the protocol task through bounded queues or rings.

The exact driver lifecycle must be tied to the selected ESP-IDF release, including queue depth, transaction-result retrieval, DMA alignment/capability constraints, and behavior when the master clocks more data than a queued descriptor describes.

Source: [ESP-IDF SPI Slave Driver documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/spi_slave.html).

**Disposition:** P1 architecture blocker before firmware implementation.

---

## 8. Fixed eight-byte SPI3 snooper: transaction boundary is unproven

The handoff proposes one eight-byte SPI3 slave DMA descriptor to observe every transaction, including ordinary SD traffic and 64-byte SPI2 coprocessor transfers.

The source material reviewed so far does not establish what the ESP32-S3 SPI3 peripheral and ESP-IDF driver do when the host continues clocking after the queued eight-byte length has been reached while the same CS assertion remains active. The design cannot assume that the remainder of a longer transaction is harmless or that the next descriptor begins at a clean transaction boundary.

Required tests:

1. 1–7 byte transactions.
2. Exactly 8 bytes.
3. 9, 12, 64, 512 and multi-kilobyte transactions.
4. Continuous CS with descriptor-length overrun.
5. Back-to-back transactions with normal CS deassertion.
6. Clock gaps and SCK pauses.
7. Simultaneous SPI2 traffic and SPI3 snooping.
8. Reset, queue starvation, DMA error and malformed preamble injection.

The test must assert exact RX bytes, transaction lengths, callback count, CS boundaries, queue state and whether subsequent traffic is lost or shifted. The behavior must be verified on the actual ESP32-S3 silicon as well as in any emulator.

**Disposition:** P1 feasibility question. Do not build protocol correctness around the one-descriptor assumption until this is characterized.

---

## 9. GameCube EXI and Swiss integration

The current public devkitPro libogc source confirms that its EXI implementation exposes `EXI_Imm`, `EXI_ImmEx`, `EXI_Dma` and `EXI_Transfer`. The `EXI_Dma` implementation indexes the EXI state/registers by channel and has no channel-2 rejection path. `EXI_Transfer` selects DMA for sufficiently large transfers, aligns the DMA middle section to 32-byte boundaries, and performs cache maintenance. This is source-level evidence that the API is designed to use DMA generically on EXI channels; actual SP2 hardware behavior and the exact target library must still be tested.

The libogc API names use underscores (for example, `EXI_Dma`, `EXI_Lock`, `EXI_Select`). The handoff's illustrative names `EXIDma`, `EXILock`, and `EXISelect` do not match the current public devkitPro libogc spelling unless AllTheFish deliberately wraps them or targets a different libogc2 API. Resolve the library/version choice before treating those snippets as compilable code.

Swiss's current `cube/swiss/source/exi.c` contains its own EXI helper using immediate transactions in chunks of up to four bytes. It is useful for understanding Swiss behavior, but it is not evidence of the proposed AllTheFish DMA call path. Swiss's driver path and libogc's generic API should be assessed separately.

Before the GameCube driver is designed, verify against the exact libogc/libogc2 version and hardware:

- Channel 2/device 0 selection, locking and interrupt behavior.
- DMA alignment, transfer-length, cache flush/invalidate and callback rules.
- EXI clock divider values and actual resulting frequencies.
- Whether a transaction can be paused while chip select remains asserted.
- Interaction with Swiss's SD2SP2-backed `sd2:` path and concurrent callers.

References: [devkitPro libogc exi.c](https://github.com/devkitPro/libogc/blob/master/libogc/exi.c), [devkitPro libogc exi.h](https://github.com/devkitPro/libogc/blob/master/gc/ogc/exi.h), and [Swiss exi.c](https://github.com/Extrems/Swiss/blob/master/cube/swiss/source/exi.c).

**Disposition:** P1 integration investigation. The generic libogc DMA API exists, but exact AllTheFish channel-2 behavior, target API compatibility, timing and retail-game coexistence still require proof.

---

## 10. Simulation strategy

[qemu_esp32](https://github.com/HelaFaye/qemu_esp32) is a useful foundation for ESP32 firmware testing: it runs ESP32 firmware in QEMU, models connected devices and boards, and supports fault injection. Its README describes constructing boards from KiCad PCB designs.

However, the existing repository does not by itself constitute a model of the complete AllTheFish system. The project will need models/tests for at least:

- SD SPI command parsing and card selection.
- SP2 host behavior and EXI transaction boundaries.
- The two local chip-select gates and MISO output-enable behavior.
- SPI2/SPI3 interaction and DMA length/queue behavior.
- I2SPI v3 command semantics and identity selection.
- Downstream node-controller and sensor power domains.
- Reset sequencing, bus contention, queue starvation and power faults.

The test harness should be layered: pure host protocol tests first, ESP-IDF/QEMU tests second, and real bench measurements for electrical/timing claims. A passing QEMU test must never be labelled hardware conformance.

---

## 11. Proposed work sequence

### Milestone 0 — freeze and correct interfaces

- [ ] Replace the SP2 pin table with the SD2SP2-backed mapping.
- [ ] Import/reconstruct and verify the SP2 edge footprint from the reference board.
- [ ] Correct the ESP32-S3-WROOM-1 physical module pin map.
- [ ] Separate node VBUS from switched sensor power in the power tree and startup sequence.
- [ ] Correct the reservoir-capacitor calculation and mark current figures provisional.

### Milestone 1 — control transport feasibility

- [ ] Reject or redesign the proposed `A5 5A 5C 03` preamble.
- [ ] Investigate whether SP2 INT can safely serve as an independent sideband, without assuming that it is spare.
- [ ] Specify host-to-adapter framing, adapter-to-host responses, timeout/retry behavior, and reset recovery.
- [ ] Preserve I2SPI v3 command semantics on the downstream I2C bus.
- [ ] Write exhaustive SD-command collision and truncation tests.

### Milestone 2 — controller and firmware proof

- [ ] Select the exact ESP-IDF release and supported SPI2/SPI3 configuration.
- [ ] Prototype SPI2 slave DMA independently from the snooper.
- [ ] Characterize SPI3 behavior for short, exact, oversized and back-to-back transactions.
- [ ] Keep blocking I2C and application work out of interrupt callbacks.
- [ ] Prove break-before-make and MISO high-impedance behavior at the pins.

### Milestone 3 — GameCube driver proof

- [ ] Verify libogc EXI APIs and Channel 2 behavior from source.
- [ ] Build a minimal homebrew test for identity, select, 64-byte RPC and restore-SD.
- [ ] Confirm Swiss/SD2SP2 boot and read compatibility before attempting retail-game integration.

### Milestone 4 — schematic, layout and hardware

- [ ] Generate schematic/netlist from verified interface data.
- [ ] Run pin, net and power-domain checks in CI.
- [ ] Review SP2 dimensions and 1.2 mm/ENIG manufacturing notes.
- [ ] Bench-test current, brownout, edge timing, MISO tri-state and signal integrity.
- [ ] Only then release PCB manufacturing files.

## Source references

1. [SD2SP2 repository](https://github.com/citrus3000psi/SD2SP2), especially `V1.2a/gc_sp2.xml`, `V1.2a/gc_sp2.net`, `V1.2a/gc_sp2.kicad_pcb`, `Kicad/gc_sp2.lib`, and README.
2. [I2SPI v3 normative specification](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/docs/I2SPI.md).
3. [I2SPI v3 shared protocol header](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/src/sensorinterface/ATTinyCSProtocol.h).
4. [ESP32-S3-WROOM-1 / WROOM-1U Datasheet v1.8](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf).
5. [ESP-IDF SPI Slave Driver documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/spi_slave.html).
6. [qemu_esp32](https://github.com/HelaFaye/qemu_esp32).
7. [Swiss EXI source](https://github.com/Extrems/Swiss/blob/master/cube/swiss/source/exi.c).

---

**Review conclusion:** retain the product goals, but do not implement the current handoff literally. The first engineering deliverable is a corrected, source-verified SP2 interface and a safe control-transport proof. PCB work follows those proofs, not the other way around.
