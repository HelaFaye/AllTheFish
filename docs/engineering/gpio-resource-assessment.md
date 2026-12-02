# ESP32-S3 GPIO resource assessment — HW-747 V0.0.2

**Target:** ESP32-S3FH4R2 on ESP32-S3 SuperMini HW-747 V0.0.2  
**Status:** Source-backed allocation guidance. No GPIO assignment is frozen; no board-level electrical measurement is implied.  
**Documentation baseline:** ESP32-S3 Series Datasheet v2.2; ESP-IDF GPIO and SPI Slave Driver v6.1.1.

The HW-747 pinout and onboard components form a **soft resource/penalty mask**, not a binary list of forbidden GPIOs. A pad with an onboard function may remain usable after the competing function is disabled, isolated, moved, or deliberately sacrificed. Record the cost and mitigation; do not silently exclude it.

## 1. Silicon routing capabilities

The ESP32-S3 has 45 GPIOs: GPIO0–GPIO21 and GPIO26–GPIO48. The GPIO matrix can source peripheral input signals from GPIOs and route peripheral outputs to GPIO pads. This makes GPIO-matrix routing a first-class allocation option, not a last resort.

For an SPI bus, ESP-IDF routes all signals through the GPIO matrix if any one signal uses the matrix. For this project the ESP32-S3 acts as an SPI **slave**, so use the SPI Slave Driver guidance:

- ESP-IDF documents SPI2's default direct IO-MUX mapping as CS0=GPIO10, SCLK=GPIO12, MISO=GPIO13, MOSI=GPIO11, QUADWP=GPIO14 and QUADHD=GPIO9.
- The SPI-slave guide says GPIO-matrix routing behaves like IO-MUX routing at host clock frequencies up to 80 MHz. It separately specifies that the ESP32-S3 SPI slave is designed for up to 60 MHz SCLK and requires a 50% duty cycle. The 60 MHz slave limit is the relevant ceiling; the 80 MHz matrix statement is not an operating guarantee.
- SPI3 can use GPIO-matrix-routed pads. Do not infer that SPI3 needs a dedicated printed FSPI pin group.
- The chip datasheet also lists FSPI-associated IO-MUX functions on GPIO33–GPIO38. These are exposed on the HW-747 underside. FH4R2's in-package Quad-SPI memory does not automatically consume GPIO33–GPIO37 for the Octal-SPI DQ4–DQ7/DQS use found on other ESP32-S3 package variants. Keep GPIO33–GPIO38 as alternate candidates, but qualify whether the selected ESP-IDF SPI-slave driver configures this bank directly through IO-MUX or through the GPIO matrix. The driver's published default mapping remains GPIO9–GPIO14.
- The SPI slave is CPU-serviced. ESP-IDF warns that response timing is not real-time and can have noticeable latency; it recommends queued transactions and a readiness GPIO/handshake.

Sources: [ESP32-S3 Series Datasheet v2.2](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf), [ESP32-S3 Technical Reference Manual](https://documentation.espressif.com/esp32-s3_technical_reference_manual_en.pdf), [ESP-IDF v6.1.1 GPIO documentation](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/gpio.html), [ESP-IDF v6.1.1 SPI Slave Driver](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html).

## 2. Board-level penalty mask

The canonical physical pads and viewing conventions remain in [pinout.json](../../hardware/boards/hw-747-v0.0.2/pinout.json).

| GPIO / group | Board-level complication | Allocation treatment |
|---|---|---|
| GPIO1, 2, 4–8, 15–18, 21 | Exposed GPIO pads; no onboard function currently recorded in this inventory | Good general GPIO-matrix candidates, pending continuity and loading checks |
| GPIO9–14 | Outer header; documented default SPI2/FSPI IO-MUX bank | Preferred first SPI2 slave candidate; accessible for bench probing |
| GPIO33–38 | Underside pads; FSPI-associated IO-MUX functions listed in datasheet | Alternate candidate bank; underside access and driver routing require qualification |
| GPIO3, 45, 46 | Exposed strapping pins | Usable as normal GPIOs after reset if desired; preserve required reset-time levels. GPIO46 is input/output-capable, not input-only |
| GPIO39–42 | Exposed underside pads; default external JTAG signals | Retain if external JTAG is required; otherwise potentially reclaim when USB Serial/JTAG is the chosen debug path |
| GPIO43–44 | Outer header UART0 TX/RX | Reclaimable if UART0 is not needed. GPIO43 TX is 3.3 V CMOS; GPIO inputs are not 5 V tolerant |
| GPIO48 | Onboard WS2812 | High penalty, not an exclusion. Reclaim only after deciding whether the LED is disabled, isolated or intentionally shared |
| GPIO19–20 | Native USB D−/D+ connected directly to USB-C; not header-exposed | High access/function penalty; requires a board-level access and USB/recovery decision |
| GPIO0 | Onboard BOOT button and strap; not among the exposed header pads | Very high penalty, not a silicon exclusion: reclaim only with an alternate way to preserve reliable ROM download/boot recovery and required reset strap behavior |
| GPIO26–32 | In-package flash/PSRAM interface; not exposed on this board | Treat as unavailable for this prototype |

The SPI0/1 warning for GPIO33–GPIO37 applies when an Octal memory configuration uses those lines. The FH4R2 in-package Quad-SPI configuration is different. Re-evaluate if the package or external memory configuration changes.

This table is not proof that a pad is electrically clear. The HW-747 schematic has not been located and continuity/loading measurements are outstanding.

## 3. SPI allocation strategy

### SPI2 application slave — baseline candidate

| Signal | GPIO | Board pad |
|---|---:|---|
| SCLK | 12 | Outer right header |
| MOSI (host to slave) | 11 | Outer right header |
| MISO (slave to host) | 13 | Outer right header |
| CS0 | 10 | Outer right header |

GPIO9 (QUADHD) and GPIO14 (QUADWP) are optional for ordinary 1-bit SPI. This is a baseline for testing, not a frozen assignment.

### Alternate bank and GPIO-matrix candidates

Keep GPIO33–GPIO38 in the search space because the silicon datasheet lists FSPI-related IO-MUX functions there and this FH4R2 does not use the Octal-memory configuration that would reserve GPIO33–GPIO37. However, ESP-IDF's SPI-slave API guide documents the GPIO9–GPIO14 direct mapping; do not claim the alternate bank is a driver-supported direct mapping until a minimal build and logic-analyzer test prove it. Matrix routing remains valid and should be evaluated rather than treated as disqualifying.

GPIO3/45/46, GPIO39–42, GPIO43/44 and GPIO48 are not forbidden by the silicon. They carry specific penalties: strap-at-reset, external JTAG, UART0, or WS2812. These can be mitigated, but the mitigation must be explicit.

### SPI3 observer and bus direction

The preferred **full-duplex capture hypothesis** is asymmetric:

- SPI2 is the application slave. Its RX buffer records host-to-device MOSI; its TX path drives device-to-host MISO.
- SPI3 is a receive-only observer. Route SPI3's MOSI/data-in input from a separate GPIO pad electrically tapped onto SPI2's MISO net. Route the same SCLK and CS to both controllers and configure both for the same SPI mode.
- Disable SPI3's MISO output. Leave its MISO output signal unused (`-1`) and queue receive-only transactions (no SPI3 TX buffer). Confirm that it cannot drive the shared GameCube-facing MISO line.

This does **not** make SPI3 a native MISO receiver. The SPI3 input signal is still its MOSI/data-in path; the external tap simply presents the response-direction wire to that input. SPI2 therefore captures MOSI while SPI3 captures MISO.

For a first bench experiment, GPIO9 is a candidate SPI3 data-input pad: it is exposed on the outer header and QUADHD is unused by the proposed one-bit SPI2 mapping. A short temporary jumper from the SPI2 MISO pad (candidate GPIO13) to GPIO9 would let SPI3's MOSI input sample the response signal. This is a test fixture, not a final assignment. Verify continuity, onboard loading, GPIO9 availability, input routing, pad capacitance and MISO timing with the jumper attached. Use another verified input-capable GPIO if this candidate proves unsuitable.

The GPIO documentation also describes dual-purpose pads where a peripheral output and GPIO input coexist, with `gpio_input_enable()` enabling the input path. Same-pad internal loopback may be tested later, but do not assume the two SPI drivers permit it until their exact pin setup is measured. Prefer the separate-pad jumper for the first experiment because it makes the observed net explicit.

The GPIO matrix supports peripheral input routing, but common SCLK/CS fan-out and the SPI3 data tap are not proven on this board. See [spi-capture-architecture.md](spi-capture-architecture.md) for the topology, driver configuration intent and pass/fail sequence. Compare SPI2 RX against analyzer MOSI and SPI3 RX against analyzer MISO; do not compare both buffers against MOSI.

## 4. SPI-slave driver constraints

### DMA and short transfers

ESP-IDF supports SPI-slave transfers up to 64 bytes without DMA; longer transfers use DMA. With DMA enabled:

- RX buffers must start on a 32-bit boundary.
- RX-buffer lengths must be multiples of four bytes.
- The host should clock lengths that are multiples of four bytes; inappropriate lengths are discarded.

Test 1-, 2-, 3-, 7- and 9-byte boundaries through a DMA-disabled path. Use separate DMA-enabled cases for 4-, 8-, 12-, 16-, 32-, 64-, 128-, 512- and 4096-byte transfers. Do not pad a short protocol transaction and describe that as a non-word-sized DMA test.

### Descriptor overrun

A transaction descriptor's `length` is a buffer limit, not a promise about how many bits the host will clock. If the host clocks beyond the configured capacity, ESP-IDF sets `trans_len` to the configured `length`, not the actual wire length. Use a descriptor larger than the maximum expected transaction and retain CS/SCLK logic-analyzer captures. Test exact-capacity and overrun cases separately. Do not use an eight-byte descriptor to conclude that an arbitrary-length transaction ended after eight bytes.

### Queueing, readiness and interrupt service

- Prefer `spi_slave_queue_trans()` and `spi_slave_get_trans_result()` over relying only on repeated blocking `spi_slave_transmit()`; ESP-IDF says queued operation can double response rate compared with the single blocking path.
- Add a readiness/handshake GPIO where the host protocol permits it. The host must not start until a descriptor is armed and readiness is advertised.
- The SPI ISR executes on the core that called `spi_slave_initialize()`. Do not starve that core; keep ISR callbacks bounded and ISR-safe.
- Perform blocking I2C forwarding and protocol dispatch in task context.
- Record queue occupancy, re-arm latency, missed readiness transitions and transaction gaps.

The 60 MHz SCLK figure is a device capability statement, not a guarantee for the HW-747 traces, GameCube EXI timing, dual-controller fan-out, or every mode. Begin conservatively and measure clock, duty cycle, timing margin and error rate.

## 5. Qualification sequence

1. Measure candidate-pad continuity and onboard loading on the actual HW-747 V0.0.2. Mark findings as source-backed, measured, proposed or open.
2. Build a minimal SPI2 slave using GPIO12/11/13/10.
3. Test SPI2 alone with DMA-disabled short transfers and DMA word-aligned transfers.
4. Test SPI3 receive-only using its MOSI/data-in input and an isolated signal source; leave its MISO output unused.
5. Verify a candidate MISO tap pad and short jumper (initial candidate GPIO13 MISO → GPIO9 SPI3 data input).
6. Run SPI2 and SPI3 concurrently with common SCLK/CS and the same measured SPI mode; verify SPI2 RX=MOSI and SPI3 RX=MISO.
7. Confirm SPI3 MISO cannot drive the bus and inspect both controller pad/matrix configuration.
8. Exercise exact-capacity, overrun, continuous-CS, back-to-back-CS, clock pause, independent queue starvation and reset cases against a logic analyzer.
9. Record GPIO33–GPIO38 alternate FSPI-bank driver routing separately; do not conflate it with this MISO-tap experiment.
10. Freeze assignments only after electrical, firmware and debug-resource trade-offs are documented.

No hardware pass is implied. Board traces, onboard loading, driver routing, signal integrity, GPIO fan-out, MISO high impedance and performance remain bench-verification tasks.
