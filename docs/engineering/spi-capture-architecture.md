# Dual-direction SPI capture architecture — HW-747 V0.0.2

**Target:** ESP32-S3FH4R2 on ESP32-S3 SuperMini HW-747 V0.0.2  
**Status:** Proposed bench topology only. No firmware implementation, continuity measurement, logic-analyzer capture or electrical validation is available.  
**Driver documentation baseline:** ESP-IDF v6.1.1 ESP32-S3 SPI Slave and GPIO documentation. The exact ESP-IDF implementation release must still be pinned before firmware work.

## 1. Problem statement

The application interface is a GameCube-facing SPI slave. A conventional SPI slave RX buffer records the host-to-device data direction (MOSI); the slave TX buffer drives the device-to-host response (MISO). An independent SPI3 RX stream connected to the same MOSI net would duplicate the command stream, not capture the response.

The observer must define which direction it records. The candidate below provides both directions using the two general-purpose SPI controllers without asking one SPI RX path to sample two independent data wires.

## 2. Proposed signal topology

Use SPI2 as the application slave and SPI3 as a receive-only tap of the response wire:

| GameCube / bus signal | Proposed pad | SPI2 connection | SPI3 connection |
|---|---:|---|---|
| SCLK | GPIO12 | SPI2 SCLK input | SPI3 SCLK input (shared net) |
| Host MOSI | GPIO11 | SPI2 MOSI/data-in | Not separately sampled; SPI2 RX is the canonical capture |
| Device MISO | GPIO13 | SPI2 MISO/data-out | Short passive jumper to a second pad used as SPI3 MOSI/data-in |
| CS | GPIO10 | SPI2 CS input | SPI3 CS input (shared net) |
| MISO tap input | GPIO9 candidate | Unused by the one-bit SPI2 mapping (QUADHD) | SPI3 MOSI/data-in |

Conceptual flow:

```text
GameCube host MOSI ── GPIO11 ──> SPI2 RX buffer
GameCube host SCLK ── GPIO12 ──┬─> SPI2 SCLK
                              └─> SPI3 SCLK
GameCube host CS   ── GPIO10 ──┬─> SPI2 CS
                              └─> SPI3 CS

SPI2 TX buffer ──> GPIO13 ──> GameCube host MISO
                        │
                        └── short temporary jumper ──> GPIO9 ──> SPI3 data-in
                                                               (SPI3 RX buffer)

SPI3 MISO output: disabled / no GPIO route
```

The direction split is therefore:

- SPI2 RX = host MOSI (GameCube → AllTheFish).
- SPI2 TX = response MISO (AllTheFish → GameCube).
- SPI3 RX = passive sample of the same response MISO wire (AllTheFish → GameCube).
- SPI3 must never drive the GameCube-facing MISO net.

GPIO9 is only the first bench candidate for the tap. It is an exposed outer-header pad and is QUADHD in the silicon mapping; QUADHD is unused in this proposed one-bit SPI2 bus. The board schematic has not been located and the physical pad continuity/loading is not measured. Use another verified input-capable GPIO if GPIO9 is loaded, inaccessible, or electrically unsuitable. Do not freeze GPIO9 as a final assignment.

A dedicated second-pad tap is preferred for the first test because the net being observed is explicit. The ESP-IDF GPIO guide also describes dual-purpose pads where a peripheral output and GPIO input coexist and documents `gpio_input_enable()`; same-pad internal loopback may be a later optimization. It still requires checking that both peripheral drivers' pin setup can coexist on the exact target and driver release.

## 3. Driver configuration concept

This is configuration intent, not drop-in firmware. Confirm all structure fields and driver requirements against the pinned ESP-IDF release before coding.

**SPI2 application slave**

- Bus data input / MOSI: GPIO11.
- Bus data output / MISO: GPIO13.
- SCLK: GPIO12.
- SPI2 CS input: GPIO10.
- QUADWP and QUADHD: unused (`-1`) for one-bit SPI.
- Queue full-duplex transactions with a pre-populated TX response and an RX buffer.

**SPI3 response tap**

- Bus data input / MOSI: GPIO9 (or another pad physically tapped to the SPI2 MISO net).
- Bus data output / MISO: unused (`-1`).
- SCLK: GPIO12.
- SPI3 CS input: GPIO10.
- Use the same SPI mode as SPI2 and the external host.
- Queue receive-only transactions; leave the SPI3 TX buffer null.
- Do not map SPI3 MISO to GPIO13, GPIO9, or any other GameCube-facing net.

The ESP-IDF SPI Slave documentation describes full-duplex transfers, independent RX/TX buffer selection (a null RX or TX buffer skips that direction), unused signal pins set to `-1`, GPIO-matrix routing, and the need to queue transactions before the host starts. It also warns that a slave is CPU-serviced and can exhibit response latency. This is why SPI2 response data must be prepared before the host transaction; the MISO tap observes what actually appeared on the wire, not what the application intended to send.

## 4. Synchronization and failure handling

Both controllers must be armed for the same transaction window:

1. Allocate SPI2 and SPI3 transaction descriptors/buffers from internal DMA-capable memory for the initial tests.
2. Queue a matched SPI2/SPI3 descriptor pair before allowing the host to assert CS.
3. Ensure the descriptors use the same SPI mode, expected transaction capacity and CS framing.
4. Re-arm both controllers before another host transaction can begin.
5. Maintain a monotonically increasing software sequence number for each paired descriptor set.
6. Record independent completion/error state for each controller. If one side misses, times out, overruns or returns out of order, mark the pair invalid; never concatenate it with the next pair.
7. Preserve raw SPI2 RX, SPI2 TX and SPI3 RX buffers alongside the logic-analyzer capture.
8. Keep callbacks bounded and ISR-safe. Re-arm/dispatch and analysis must not block in an ISR.

A GameCube EXI host may not offer a new readiness wire. Do not assume that a ready/handshake GPIO can be added to the legacy connector. If no host handshake is available, the implementation must demonstrate that descriptors remain queued across the complete expected transaction cadence and must expose an explicit capture-overrun/drop counter.

## 5. Qualification sequence

### Stage 0 — prerequisites

- Complete board pad continuity and onboard-loading checks on the actual HW-747 V0.0.2.
- Pin the ESP-IDF release and record the compiler/target configuration.
- Determine actual GameCube EXI mode, clock, bit order, CS timing and transaction cadence from the target source and a physical capture. Do not infer them from a generic SPI assumption.
- Confirm the candidate tap pad has no active onboard driver or conflicting use.

### Stage 1 — isolated SPI2 application path

- Use a controlled SPI master and a logic analyzer on CS/SCLK/MOSI/MISO.
- Test known MOSI patterns and known preloaded MISO responses.
- Verify SPI2 RX equals the analyzer's MOSI bytes and the analyzer's MISO equals the intended SPI2 TX bytes.
- Measure setup/hold margin, clock duty cycle and transaction gaps at increasing clock rates.

### Stage 2 — isolated SPI3 receive-only path

- Drive a known signal pattern onto the candidate tap input, with known SCLK/CS.
- Configure SPI3's MOSI/data-in input to the candidate pad; leave SPI3 MISO output unused.
- Verify SPI3 RX against the analyzer.
- Confirm that SPI3 does not drive any data output pin.
- Validate the chosen SPI mode and input route across the target's real clock range.

### Stage 3 — concurrent dual-direction capture

- Connect a short temporary jumper from the SPI2 MISO output net (candidate GPIO13) to the SPI3 data-input pad (candidate GPIO9).
- Share SCLK and CS between SPI2 and SPI3; use the same measured SPI mode.
- Keep SPI2 as the only device driving MISO.
- Queue matched descriptors and perform repeated full-duplex transactions.
- Compare SPI2 RX byte-for-byte against analyzer MOSI and SPI3 RX byte-for-byte against analyzer MISO.
- Exercise back-to-back CS, continuous CS, clock pauses, both-controller queue starvation, DMA errors and reset during a transfer.
- Inspect actual pin configuration and measure the MISO edge/setup margin again with the tap connected.

### Stage 4 — boundaries, DMA and overrun

- Test 1-, 2-, 3-, 7- and 9-byte transactions with DMA disabled.
- Test DMA transactions only with word-aligned RX buffers, buffer lengths divisible by four, and host transfer lengths divisible by four.
- Include 4-, 8-, 12-, 16-, 32-, 64-, 128-, 512- and 4096-byte cases, plus the actual protocol sizes.
- Test exact-capacity and oversized host transactions separately.
- Do not use `trans_len` as the actual wire length when the host exceeds descriptor capacity. The ESP-IDF guide documents that it saturates at the configured descriptor length; use CS/SCLK logic-analyzer traces to establish the true boundary.
- Make the descriptor larger than the maximum supported protocol transaction, but retain an explicit oversize test to prove detection and failure handling.

## 6. Acceptance criteria

Do not claim full-duplex capture until all of the following are recorded:

- SPI2 RX reproduces MOSI exactly across all target modes, sizes and stress cases.
- SPI3 RX reproduces MISO exactly with the tap connected.
- Neither controller loses, reorders or silently pairs the wrong transaction.
- SPI3 MISO remains electrically non-driving in every mode and fault/reset state tested.
- Tap loading and signal integrity remain within measured margins at the actual host clock.
- Queue starvation, overrun, reset and malformed transactions are detected and reported rather than silently accepted.
- Raw buffers, analyzer captures, toolchain version, board revision and test conditions are retained in the repository.

## 7. Known limitations and non-claims

- This topology is source-informed but not yet demonstrated on silicon.
- GPIO9 is a temporary candidate, not an allocated or continuity-verified pad.
- Shared SCLK/CS fan-out to both SPI controllers is not yet measured.
- RX-only SPI3 setup with MISO unused must be built and checked against the pinned IDF release.
- The host's actual EXI mode, clock and transaction timing have not yet been captured.
- No firmware, QEMU model, physical measurement, throughput result or PCB readiness is claimed.

## References

- [ESP-IDF v6.1.1 SPI Slave Driver — ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html) — full-duplex transfer semantics, RX/TX buffers, unused pins, GPIO matrix, queues and CPU-serviced slave timing.
- [ESP-IDF v6.1.1 GPIO — ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/gpio.html) — peripheral I/O routing, dual-purpose IO use and `gpio_input_enable()`.
- [ESP32-S3 Technical Reference Manual](https://documentation.espressif.com/esp32-s3_technical_reference_manual_en.pdf) — GPIO matrix input/output routing details.
- [ESP32-S3 Series Datasheet v2.2](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf) — pad and IO-MUX capabilities.
