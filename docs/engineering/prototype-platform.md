# Prototype platform: ESP32-S3 SuperMini HW-747 V0.0.2

**Board:** ESP32-S3 SuperMini  
**PCB marking / revision:** HW-747 V0.0.2  
**SoC:** ESP32-S3FH4R2  
**Integrated memory:** 4 MB Quad-SPI flash + 2 MB Quad-SPI PSRAM  
**Breakout:** 18 outer castellated header pins + 20 underside solder pads  
**Status:** Board identity and user-supplied physical pin inventory recorded; pin map is machine-checked; charger jumper and board-level electrical details still require measurement.

The canonical machine-readable pin inventory is [hardware/boards/hw-747-v0.0.2/pinout.json](../../hardware/boards/hw-747-v0.0.2/pinout.json). Validate it with:

```sh
python tools/validate_hw747_pinout.py
```

Do not maintain a second hand-copied GPIO table in firmware. Firmware and future pin-allocation documents should refer back to the canonical inventory.

## 1. Confirmed chip and memory

The prototype uses an **ESP32-S3FH4R2**. Espressif identifies this part as containing:

- 4 MB in-package Quad-SPI flash.
- 2 MB in-package Quad-SPI PSRAM.

Do not configure this part as having 4 MB PSRAM or as using Octal/OPI PSRAM. Enable the correct Quad-SPI PSRAM mode in the chosen toolchain and verify detected memory at runtime.

Sources:
- [Espressif ESP32-S3 Series Datasheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)
- [Espressif ESP32-S3 schematic checklist — in-package Flash and PSRAM](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [ESP32-S3 Super Mini board reference](https://www.espboards.dev/esp32/esp32-s3-super-mini/)

## 2. Physical header inventory

### 2.1 Outer castellated headers

View: **component side, USB-C at the top**.

| Left column, top → bottom | Signal | Right column, top → bottom | Signal |
|---|---|---|---|
| TX | GPIO43 / UART0 TX | 5V | 5V VBUS / board power input |
| RX | GPIO44 / UART0 RX | GND | Ground |
| 1 | GPIO1 | 3V3 | Regulated 3.3 V output |
| 2 | GPIO2 | 13 | GPIO13 |
| 3 | GPIO3 | 12 | GPIO12 |
| 4 | GPIO4 | 11 | GPIO11 |
| 5 | GPIO5 | 10 | GPIO10 |
| 6 | GPIO6 | 9 | GPIO9 |
| 7 | GPIO7 | 8 | GPIO8 |

There are 18 outer castellated pads: 15 GPIO and three power/ground pads.

### 2.2 Underside solder pads

View: **back of board, USB-C at the top**.

| Column, left → right | Top → bottom |
|---|---|
| Left inner | GPIO34, GPIO33, GPIO21, GPIO18, GPIO17, GPIO16, GPIO15, GPIO14 |
| Middle | GPIO38, GPIO37, GPIO36, GPIO35 |
| Right inner | GPIO48, GPIO47, GPIO46, GPIO45, GPIO42, GPIO41, GPIO40, GPIO39 |

There are 20 underside pads, all GPIO.

### 2.3 Underside orientation warning

The table above is explicitly a **back-view** table. If the board is viewed from the component side looking down through it, the underside columns mirror horizontally:

| Top-down through-board view, left → right | Top → bottom |
|---|---|
| Left inner | GPIO48, GPIO47, GPIO46, GPIO45, GPIO42, GPIO41, GPIO40, GPIO39 |
| Middle | GPIO38, GPIO37, GPIO36, GPIO35 |
| Right inner | GPIO34, GPIO33, GPIO21, GPIO18, GPIO17, GPIO16, GPIO15, GPIO14 |

Do not mirror the middle column or reverse the top-to-bottom ordering. The orientation distinction is encoded in the JSON inventory and checked by the validator.

## 3. Board-level connections and cautions

### 3.1 GPIO logic voltage — TX is not 5 V

The outer-header **TX** pad is **GPIO43 / UART0_TX**, driven directly by the ESP32-S3 UART/GPIO domain. Its logic level is **3.3 V CMOS**, not 5 V. The separate **5V** pad is a power/VBUS connection and does not set the UART signal voltage.

Espressif documents UART0 TXD0 on GPIO43 and shows UART download/debug connections using a 3.3 V-powered ESP32-S3. Espressif's esptool guidance explicitly says the ESP ROM UART uses a 3.3 V connection and warns not to connect a 5 V TTL serial adapter directly.

- Use a 3.3 V UART adapter/receiver.
- If interfacing to a 5 V logic UART, level-shift the signal(s) appropriately.
- Do not apply 5 V to GPIO44/RX or any other ESP32-S3 GPIO; the GPIOs are not 5 V tolerant.
- A series resistor used for edge/ringing control is not a level shifter.

Sources: [Espressif UART0 GPIO assignment and 3.3 V UART wiring](https://docs.espressif.com/projects/esp-techpedia/en/latest/esp-friends/get-started/try-firmware/try-firmware-hardware/esp32s3.html), [Espressif esptool serial connection guidance](https://docs.espressif.com/projects/esptool/en/release-v4/esp32s3/esptool/serial-connection.html), and [ESP32-S3FH4R2 electrical characteristics](https://www.espressif.com/sites/default/files/documentation/esp32-s3fh4r2.pdf).


| Function | Board connection | Engineering treatment |
|---|---|---|
| Native USB D− / D+ | GPIO19 / GPIO20 directly to USB-C | Not exposed on the outer/underside GPIO headers; preserve for native USB |
| UART0 | GPIO43 TX / GPIO44 RX | Keep available for UART logging/download unless native USB workflow is proven sufficient |
| BOOT button | GPIO0 | Not listed among the 38 header pads; preserve reset/boot behavior |
| RST button | EN | Chip reset |
| Onboard WS2812 RGB LED | GPIO48 | Reserve GPIO48 unless the prototype intentionally shares/repurposes the LED signal |
| Battery terminal | B+ / B− pads on underside | These are the battery connection points identified for this board |
| Top-side BAT marking | Near 5V at top right | Treat as a possible charge-current selection jumper, not a battery lead terminal; continuity-test before bridging or soldering |

The board reference describes a BOOST solder jumper that changes charge current from approximately 100 mA to 300 mA, intended for cells larger than 500 mAh. The user's board has a top-side marking reported as **BAT** in this location. Because board revisions and silkscreen variants exist, do not assume the marking's net or jumper function from the label. Verify the exact copper connection with a multimeter and inspect the actual board before touching it. Use B+ and B− for battery leads.

The onboard LTH7 charger identification and the battery-jumper function are recorded as reported board facts, not independently schematic-verified facts. Do not design the product's battery charging or protection path around them until the physical board and charger datasheet have been checked.

Reference: [ESP32-S3 Super Mini — backside pads and charge-current jumper](https://www.espboards.dev/esp32/esp32-s3-super-mini/).

## 4. GPIO constraints specific to ESP32-S3FH4R2

### 4.1 Strapping and boot

Treat GPIO0, GPIO3, GPIO45 and GPIO46 as strapping pins. Their reset-time levels must remain compatible with the board's boot configuration:

- GPIO0: BOOT button / download-mode selection.
- GPIO3: JTAG signal-source strapping.
- GPIO45: VDD_SPI voltage selection.
- GPIO46: boot-mode / ROM-log strapping; input/output-capable according to the ESP32-S3 datasheet. Preserve its reset-time strap level; after reset it can be used as a normal GPIO.

Avoid external pull networks or attached devices that force these pins to unintended levels while reset is asserted. GPIO0 is on the BOOT button, not in the exposed 35-GPIO header inventory.

### 4.2 UART, USB and JTAG

- GPIO43 / GPIO44 are the default UART0 TX/RX signals. Reusing them removes or complicates UART0 console and serial-download access.
- GPIO19 / GPIO20 are native USB D− / D+ and route directly to USB-C. They are not exposed on this board's headers.
- GPIO39–GPIO42 have default external JTAG functions. They can be considered for GPIO use only after deciding whether external-pin JTAG is needed. Native USB Serial/JTAG is a separate path; test the intended debug configuration before assigning these pins.

### 4.3 Quad-SPI memory versus general-purpose SPI pins

Be careful not to confuse **GPIO numbers**, **package pin numbers**, and **IO-MUX function names**.

The FH4R2's in-package Quad-SPI flash and Quad-SPI PSRAM use the dedicated memory signals SPICLK, SPICS0, SPICS1, SPID, SPIQ, SPIWP and SPIHD. Espressif explicitly says the memory-connected chip pins must not be repurposed.

For this exact Quad-SPI memory configuration:

- GPIO33–GPIO37 are **not** consumed by the in-package Quad-SPI PSRAM. Espressif says they remain available, provided they are not used by off-package Octal-SPI flash/PSRAM.
- In-package Octal-SPI PSRAM variants such as ESP32-S3R8/R16V use GPIO33–GPIO37 for DQ4–DQ7 and DQS; that restriction does not apply to this FH4R2 configuration.
- The board exposes GPIO33–GPIO38 on underside solder pads.
- GPIO26–GPIO32 are memory-interface GPIOs and are not exposed on this board's pinout.

### 4.4 GPIO9–GPIO14 are FSPI mux options, not FH4R2 in-package memory pins

GPIO9–GPIO14 are alternate IO-MUX pins for the **general-purpose SPI2 / FSPI** signal group:

| GPIO | Relevant IO-MUX function |
|---:|---|
| 9 | FSPIHD |
| 10 | FSPICS0 |
| 11 | FSPID |
| 12 | FSPICLK |
| 13 | FSPIQ |
| 14 | FSPIWP |

These six GPIOs are exposed on the outer right header. The FSPI labels do not mean that these GPIOs are automatically consumed by the FH4R2's in-package Quad-SPI memory. They are candidates for the application SPI2 interface and may be useful for IO-MUX routing. Check the board's actual traces and the chosen peripheral configuration before assigning them.

The ESP32-S3 GPIO matrix can route peripheral input signals from GPIOs and peripheral output signals to GPIO pads. GPIO9–GPIO14 are the documented default direct-IO-MUX SPI2 group, not the only pads that can carry SPI signals. The datasheet also lists FSPI-associated IO-MUX functions on GPIO33–GPIO38. The FH4R2 uses Quad-SPI memory, so GPIO33–GPIO37 are not automatically consumed by the Octal-SPI DQ4–DQ7/DQS arrangement found on some other variants. Treat GPIO33–GPIO38 as an alternate candidate group, but verify the exact ESP-IDF driver route before calling it a direct-IO-MUX configuration.

The board pinout and existing components are a **soft resource/penalty mask**, not a binary exclusion list. A pad connected to an onboard function may still be usable after deliberate reassignment, isolation, or acceptance of a lost board feature. Apply penalties for reset straps, USB/UART/JTAG access, LED loading, physical pad access and unverified board traces; do not mark a pad unavailable solely because it has a secondary function.

### 4.5 Other GPIO cautions

- GPIO48 is connected to the onboard WS2812; treat it as a high-penalty candidate, not an automatic exclusion. Reclaim it only after LED operation is disabled or isolated and board loading is understood.
- GPIO47 is not used by the FH4R2 Quad-SPI memory configuration; still validate startup levels and board routing before assigning it to a timing-critical bus.
- GPIO39–GPIO42 carry default external JTAG functions. They can be reclaimed if external-pin JTAG is not required and the selected debug/recovery workflow remains available.
- GPIO3, GPIO45 and GPIO46 are exposed strapping pads. They may be normal GPIOs after reset, but attached circuitry must preserve reset-time levels. GPIO46 is input/output-capable, not input-only.

Sources:
- [Espressif ESP32-S3 schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [Espressif ESP32-S3 Series Datasheet, GPIO and IO-MUX definitions](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)

## 5. General-purpose SPI controller allocation

The ESP32-S3 provides two general-purpose SPI controllers, SPI2 and SPI3, in addition to the memory subsystem controllers. The FH4R2's in-package flash/PSRAM does not consume either GP-SPI2 or GP-SPI3.

Proposed logical assignment:

| Controller | Intended role | Status |
|---|---|---|
| SPI2 | GameCube-facing application/RPC slave | Candidate; no hardware validation yet |
| SPI3 | Receive-only tap of SPI2's MISO response net | Proposed capture role; not built or measured |

The proposed division of work is asymmetric: SPI2 is the application slave and its RX buffer already records host-to-device MOSI; SPI2 TX drives device-to-host MISO. SPI3 can potentially capture the response direction by using its own MOSI/data-in input as a receiver for a separate GPIO pad electrically tapped onto the SPI2 MISO net. SPI3 shares SCLK and CS with SPI2, uses the same SPI mode, and has its MISO output disabled. This is not a native second MISO receive lane: it is a GPIO-matrix-routed input tap that must be proved.

SPI2's documented default IO-MUX mapping is GPIO10–GPIO14 and GPIO9. GPIO-matrix routing can place peripheral inputs on other available pads; if any signal of an SPI bus uses the matrix, ESP-IDF routes the entire bus through the matrix. The 80 MHz matrix statement in the SPI-slave guide is not the slave's operating limit; the guide separately specifies a 60 MHz maximum SPI-slave SCLK. Neither figure guarantees this dual-controller tap, the HW-747 traces, GameCube EXI timing, or signal integrity. See [the proposed SPI capture architecture](spi-capture-architecture.md).

Test in this order:

1. SPI2 slave alone, with known external master and exact MOSI/MISO captures.
2. SPI3 receive-only alone, with a controlled signal applied to its proposed GPIO data-input tap.
3. Verify the input-tap pad and short-jumper loading on the real board.
4. Enable both controllers with common SCLK and CS; route SPI2 MOSI to SPI2 RX and the SPI2 MISO net to SPI3's MOSI/data-in input.
5. Pre-arm paired descriptors and verify that SPI3 never drives MISO.
6. Compare SPI2 RX to analyzer MOSI and SPI3 RX to analyzer MISO, including transaction-boundary and queue-starvation stress.

Do not rely on a fixed 8-byte snoop descriptor to cover arbitrary-length SPI transactions until overrun behavior is measured. ESP-IDF documents that `trans_len` saturates at the configured descriptor length if the host clocks more data than the buffer can hold; software cannot use it to recover the actual wire length. Use a descriptor larger than the maximum expected transaction and retain CS/SCK logic-analyzer evidence for overrun tests.

With DMA enabled, RX buffers must be word-aligned and their lengths must be multiples of four bytes; the host transaction length must also be a multiple of four bytes. Run 1-, 2-, 3-, 7- and 9-byte cases in a separate DMA-disabled path (the driver supports CPU/FIFO transfers up to 64 bytes). Prefer queued descriptors over repeatedly calling the blocking single-transaction API, add a readiness GPIO where the host protocol allows it, and do not starve the core that owns the SPI ISR.

Sources:
- [ESP32-S3 Series Datasheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)
- [ESP-IDF SPI Slave Driver, ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html)

## 6. DMA memory policy

For first deterministic SPI tests, allocate descriptors and latency-sensitive RX/TX buffers in internal DMA-capable SRAM. Use the 2 MB PSRAM for larger application buffers, non-real-time network payloads, storage caches and later experiments.

PSRAM-backed DMA should be a measured optimization, not the starting assumption. Keep the initial DMA and latency path independent of PSRAM/MSPI traffic.

## 7. Board inventory validation

Run:

```sh
python tools/validate_hw747_pinout.py
```

The validator checks:
- HW-747 V0.0.2 and ESP32-S3FH4R2 identity.
- 4 MB flash / 2 MB PSRAM memory facts.
- 18 outer pads and exact ordering.
- 20 underside pads and exact ordering.
- Back-view and top-down-through-board mirroring.
- 35 unique exposed GPIOs.
- Strapping GPIO list, GPIO48 WS2812, and B+/B− battery pad names.

It does **not** validate board trace routing, voltage/current limits, charger behavior, battery protection, or the BAT jumper. Those require schematic review and bench measurements.

## 8. Remaining board-specific verification

- [ ] Inspect physical silkscreen and pad layout against this inventory.
- [ ] Verify top-side BAT marking and its relationship to B+ with a multimeter; do not bridge first.
- [ ] Confirm charger part marking and inspect its datasheet.
- [ ] Identify board 5V and 3V3 paths and regulator limits.
- [ ] Verify the battery charger configuration and battery protection path.
- [ ] Confirm exact GPIO-to-header continuity on at least one HW-747 V0.0.2 board.
- [ ] Record measured reset-state levels for GPIO0, GPIO3, GPIO45 and GPIO46.
- [ ] Verify native USB CDC/JTAG flashing and recovery.
- [ ] Verify runtime flash and PSRAM detection after enabling QSPI PSRAM.

The exact board pin inventory is now recorded; it is not yet an electrical schematic or fabrication package. No proposed MISO tap, shared-CS/SCLK routing, SPI3 receive-only mode or dual-controller capture has been physically verified.
