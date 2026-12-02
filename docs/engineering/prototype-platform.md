# Prototype platform: ESP32-S3 SuperMini

**Target selection:** ESP32-S3 SuperMini development board  
**Integrated memory:** 4 MB Quad-SPI flash + 2 MB Quad-SPI PSRAM  
**Chip:** ESP32-S3FH4R2 (user-confirmed)  
**Exact SuperMini board revision:** Not yet independently identified  
**Status:** Prototype target selected; pinout and memory configuration remain to be verified

## 1. Architectural impact

The prototype will use an ESP32-S3 SuperMini instead of the ESP32-S3-WROOM-1-N16R8 module described in the original handoff.

This is a board/module substitution, not a change to the AllTheFish system goal. The firmware plan should therefore use ESP32-S3 chip peripherals and GPIO names internally, with a separate board-specific GPIO assignment for the exact SuperMini revision.

Do not copy WROOM-1 module-pad numbers into the SuperMini schematic or wiring diagram.

## 2. The SPI controller distinction

The ESP32-S3 has four SPI controllers:

| Controller | Role | AllTheFish use |
|---|---|---|
| SPI0 | Memory-system SPI controller | Reserved for in-package flash/PSRAM access |
| SPI1 | Memory-system SPI controller sharing the flash/PSRAM bus | Reserved for memory subsystem |
| SPI2 | General-purpose SPI controller | Candidate: GameCube-facing coprocessor slave |
| SPI3 | General-purpose SPI controller | Candidate: independent OOB/control snooper |

Espressif documents SPI2 and SPI3 as independent general-purpose SPI controllers, each usable as master or slave. They are not consumed merely by having PSRAM fitted; flash/PSRAM use the SPI0/1 memory interface.

Therefore, the SuperMini does not create an additional general-purpose SPI controller compared with another ESP32-S3. The important architecture is that both GP-SPI2 and GP-SPI3 are available on the ESP32-S3, so they can be assigned separate roles.

The proposed dual-controller architecture remains a feasibility target:

- SPI2: receive/transmit the application RPC stream.
- SPI3: observe the raw control framing independently.
- GPIO matrix: route the shared SCK and MOSI inputs to both peripherals, if supported by the selected driver configuration.
- SPI3 MISO output: leave unconnected/disabled.
- Both SPI controllers: use distinct CS inputs where the hardware framing requires them.

Do not assume this dual-slave configuration is already validated. Verify simultaneous initialization, shared input routing, CS behavior, DMA allocation, and callback/ISR timing in the selected ESP-IDF release and on the actual board.

Sources:
- [ESP32-S3 Series Datasheet, Table 1-1 and §2.7](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)
- [ESP32-S3 hardware design guidelines, in-package Flash/PSRAM mapping](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [ESP-IDF SPI Slave Driver, ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html)
- [ESP-IDF SPI peripheral overview](https://docs.espressif.com/projects/esp-idf/en/v5.1/esp32s3/api-reference/peripherals/spi_master.html)

## 3. PSRAM and GPIO implications

The user has identified the chip marking as ESP32-S3FH4R2. Per Espressif's current datasheet and hardware-design guidelines, this part integrates 4 MB Quad-SPI flash and 2 MB Quad-SPI PSRAM. Therefore the earlier 4 MB PSRAM assumption is not correct for the integrated memory in this chip. If a particular SuperMini board has additional external PSRAM, that would be a separate part and must be identified from the board schematic/BOM; no such external device is assumed here. The exact SuperMini board revision and pin breakout remain to be inspected.

The memory interface matters to GPIO availability:

- ESP32-S3FH4R2's in-package Quad-SPI flash and PSRAM use the dedicated flash/PSRAM pin group (SPICLK, SPICS0, SPICS1, SPID, SPIQ, SPIWP and SPIHD). Espressif says those pins must not be repurposed.
- Its in-package Quad-SPI PSRAM does **not** consume GPIO33–GPIO37; those pins are consumed by the Octal-SPI PSRAM variants instead.
- The board schematic and exact chip marking determine any additional reservations. Do not infer the pin map from the RAM capacity advertised by a shop.

Espressif's hardware-design guidelines explicitly identify ESP32-S3FH4R2 as 4 MB in-package Quad-SPI flash plus 2 MB in-package Quad-SPI PSRAM. This is the exact part the user has identified. The guidance also states that its in-package Quad-SPI PSRAM does not consume GPIO33–GPIO37.

Source: [Espressif ESP32-S3 schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html).

### Prototype identification gate

Before freezing GPIO assignments, record:

- Exact chip/module marking printed on the board.
- Board manufacturer and hardware revision, if marked.
- Flash size and interface mode.
- PSRAM size and interface mode (quad or octal).
- Whether GPIO33–GPIO37 are exposed and connected to memory.
- Onboard LED/button/USB wiring.
- Which GPIOs are physically available on headers and underside pads.

An ESP-IDF startup diagnostic should log the detected chip revision, flash size, and PSRAM size. Firmware runtime detection is useful but does not replace inspection of the board schematic and memory wiring.

## 4. Candidate peripheral assignment

This is a logical allocation only; GPIO numbers are intentionally not frozen here.

| Signal | Peripheral/resource | Direction at ESP32-S3 | Notes |
|---|---|---|---|
| SPI_SCK | GP-SPI2 CLK + GP-SPI3 CLK input | Input | Shared input via GPIO matrix |
| SPI_MOSI | GP-SPI2 D + GP-SPI3 D input | Input | Shared input via GPIO matrix |
| ESP_CS | GP-SPI2 CS input | Input | Gated local coprocessor select |
| CS_STROBE raw | GP-SPI3 CS input + GPIO edge monitor as needed | Input | Raw host strobe |
| SPI_MISO_RAW | GP-SPI2 Q output | Output/Hi-Z | Must not be driven outside selected SPI2 transaction |
| SPI_READY_DBG | GPIO output | Output | Scope/debug mirror; not a substitute for normative identity status |
| SD_ARMED_N | GPIO output | Output | Gate control |
| ESP_ARMED_N | GPIO output | Output | Gate control |
| EXT_PWR_G | GPIO output, if retained | Output | Only for a separately specified power domain |
| CHAIN_SDA | I2C_NUM_1 SDA | Bidirectional/open drain | Downstream I2SPI control |
| CHAIN_SCL | I2C_NUM_1 SCL | Output/open drain | Downstream I2SPI control |
| USB | Native USB D-/D+ | Peripheral | Prefer USB CDC/JTAG for debug if board routing supports it |

The exact GPIO selection must account for boot strapping, USB, PSRAM/flash, board LEDs/buttons, and physical accessibility. Keep a machine-readable board pin map in the repository and validate it against the chosen schematic.

## 5. DMA memory policy

The 4 MB PSRAM is useful for larger application buffers, network payloads, virtual-storage caches, and non-real-time data.

For the first deterministic SPI prototype, allocate the SPI2/SPI3 descriptors and latency-sensitive RX/TX buffers in internal DMA-capable SRAM. This avoids adding PSRAM/MSPI contention, cache effects, and PSRAM DMA alignment behavior to the first bring-up.

PSRAM-backed DMA may be evaluated later, but it should be a measured optimization rather than an assumption. ESP-IDF's current SPI slave documentation permits PSRAM DMA in supported configurations and explicitly notes shared MSPI bandwidth; internal DMA SRAM remains the simpler first qualification target.

Source: [ESP-IDF SPI Slave Driver — ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html).

## 6. Prototype validation gates

### Gate A — identify the actual board

- [ ] Capture the chip/module marking and board revision.
- [x] Identify the chip as ESP32-S3FH4R2.
- [x] Resolve the in-package memory configuration from Espressif documentation: 4 MB Quad-SPI flash + 2 MB Quad-SPI PSRAM.
- [ ] Verify the runtime-detected flash/PSRAM capacities and ESP-IDF memory mode on the actual board.
- [ ] Map the accessible GPIO pads against the exact board revision.
- [ ] Record onboard LED, buttons and USB connections.

### Gate B — prove both GP-SPI peripherals independently

- [ ] Initialize SPI2 as a slave and perform repeated transactions from an external master.
- [ ] Initialize SPI3 as a slave on separate pins and verify its transaction framing.
- [ ] Confirm both controllers can be active concurrently with separate CS signals.
- [ ] Confirm the selected ESP-IDF version and DMA channel allocation permit both.
- [ ] Confirm the intended ISR core/task placement.

### Gate C — prove shared-input observation

- [ ] Route SCK and MOSI into both peripherals through the GPIO matrix.
- [ ] Verify SPI2 and SPI3 capture identical input bits under separate CS control.
- [ ] Verify SPI3 never drives the shared MISO net.
- [ ] Stress short and long transactions, CS edges, queue starvation, and back-to-back frames.
- [ ] Measure missed/shifted bytes against a logic-analyzer reference.

### Gate D — integrate the AllTheFish protocol

Only after Gates A–C pass should firmware combine the SPI2 application path, SPI3 snooper, bus arbitrator, and downstream I2C bridge.

## 7. Open item

The precise GPIO map cannot responsibly be frozen from the phrase "ESP32-S3 SuperMini with 4 MB PSRAM." Board variants and memory interfaces differ. Keep this as an explicit platform identification gate rather than copying the original WROOM-1-N16R8 pin numbers.
