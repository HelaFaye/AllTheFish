# P4 contract: Dolphin EXI ↔ QEMU ESP32-S3 GP-SPI slave

Status: **proposed, 2026-12-23.** It is written before any bridge code, as P4's first checklist
item asks (`TEST_IMPLEMENTATION_CHECKLIST.md`). Its sources are the inspected code:
- HelaFaye/dolphin `de5a873`: `EXI_Channel.cpp`, `EXI.cpp`, `EXI_Device.cpp`;
- qemu_esp32 master `a69ec8c` (patches 0044 and 0046): `esp32s3_exi_host.c`, `esp32s3_gpspi.c`,
  `esp_gdma.c`;
- ESP-IDF v6.1.1's `spi_slave` driver.

The bridge is test-only and fork-local on the Dolphin side. Nothing here is a claim about the
real console or the AllTheFish board.

## 1. One chip select is one SPI transaction

- **Dolphin side.** The guest writes EXI channel 2's status register to select device 0,
  which reaches `IEXIDevice::SetCS(1)`. Every immediate and DMA operation until the deselect
  (`SetCS(0)`) goes to the same device.
- **ESP32-S3 side.** One transaction is CS low → bytes → CS high. ESP-IDF's `spi_slave`
  completes it when CS rises: TRANS_DONE, then `trans_len` from `SLAVE1.DATA_BITLEN`
  (patch 0046 semantics).
- **The rule.** The bytes of all operations inside one Dolphin select are one contiguous ESP32
  transaction, in issue order. The ESP32 sees CS rise only at Dolphin's deselect. A bridge
  must never end the transaction at an operation boundary.
- **What QEMU lacks today.** qemu_esp32's `esp32s3.exi-host` frames exactly one transaction per
  `xfer` command. A Dolphin session made of several operations cannot be expressed with it,
  because the guest reads the first bytes' answer before deciding what to clock next. P4
  therefore needs persistent chip select in QEMU (§6, step 1).

## 2. Byte and bit order

- **Wire.** SPI mode 0 on both sides, most significant bit first. EXI is MSB first, and the
  ESP-IDF slave uses mode 0 with `CTRL` bit-order MSB first.
- **Immediates (1–4 bytes).** The first byte on the wire is bits 31–24 of the EXI data
  register; Dolphin's `IEXIDevice::ImmWrite`/`ImmRead` do the same.
- **Read-write immediates.** These are a true exchange: the host's byte k goes out while the
  device's byte k comes back. Dolphin's default `ImmReadWrite` does nothing, so the bridge
  must implement it, as the P3 mock does.
- **Bytes are bytes.** No byte swapping and no word framing is added at any layer.

## 3. GameCube EXI DMA is not ESP32 GDMA

- **GameCube side.** EXI DMA moves bytes between console memory and the EXI shift register:
  32-byte aligned, length a multiple of 32.
- **ESP32 side.** GDMA moves bytes between the GP-SPI controller and ESP32 RAM.
- **Independent.** The two are unrelated. An EXI DMA of N bytes is N bytes on the wire,
  exactly like N/4 four-byte immediates. The bridge carries the bytes and records which kind
  of EXI operation produced them (`imm_w`/`imm_r`/`imm_rw`/`dma_w`/`dma_r`) in its trace.
  Nothing on the ESP32 side may depend on that kind.

## 4. Readiness travels in the protocol; INT is optional

**Finding.** Dolphin computes channel 2's EXI interrupt from SP1 (channel 0, device 2) on
every update (`ExpansionInterfaceManager::UpdateInterrupts`). An SP2 device's own interrupt
line counts only while it is selected, and the next update overwrites it. Whether a real
console routes the SP2 INT contact to channel 2's EXIINT is not established. So:

- **Hosts poll.** A host must be able to run the protocol by polling alone. The INT line
  (AllTheFish GPIO14, active low) stays driven, as an optional hint for hosts that can see
  it. The bridge reports INT edges in its trace, but does not deliver them to the guest.
- **Protocol v2 (proposed).** This fixes the race in the current fixture, where the payload is
  a separate transaction armed only after the header:
  1. Every session starts with the 8-byte exchange. The host sends the header (op, count,
     LBA big-endian, 2 pad bytes); the slave sends the status: `A7 F1`, seq, state, then
     write result and 3 reserved bytes.
  2. While a request is being prepared, the slave keeps an 8-byte status-only transaction
     armed, with state 1 (preparing).
  3. When the payload is ready, the slave arms one transaction of the 8 status bytes (state 2,
     ready) followed directly by the count × 512 payload bytes.
  4. A host that reads state 2 keeps CS asserted and clocks the payload in the same session.
     A host that reads anything else deselects after 8 bytes.
  5. If a host deselects after 8 bytes on a ready transaction, the slave sees `trans_len` = 64
     bits, shorter than armed. The payload was not taken, and the slave arms it again.
  6. If the slave is not armed when the host selects (between transactions, or while booting),
     the model returns 0xFF. The host sees no `A7 F1`, treats it as "no answer" and retries
     within its bound.
  7. **Writes** (added 2026-12-24; qemu_esp32 `exi-slave-3`, HelaFaye/dolphin `2130051`):
     - A write request is op `0x20` with count 1–2, from idle. It takes the state to 3
       (receiving), and the slave arms the 8 status bytes with room for count × 512 bytes
       as one transaction.
     - A host that reads state 3 keeps CS asserted and clocks the payload in the same
       session. A host that deselects after 8 bytes has declined: the write stays armed,
       as a ready read does in step 5.
     - The write result is status byte 4 of every later status: 0 none yet, 1 the full
       payload matched, 2 a byte differed or the payload was short. In the test fixtures,
       "matched" is against the same synthetic pattern as reads.
     - State 3 exists because the slave is sometimes between transactions. A host must not
       clock a payload into a session it has not seen in state 3.
- **What changes.** The qemu_esp32 `exi-slave` fixture and the P3 mock both need v2. The P3
  mock currently uses a separate payload session after a ready status; it is a small change.
  AllTheFish's own SP2 firmware protocol must follow the same rule.

## 5. Time, clock and determinism

- **No shared clock.** Dolphin and QEMU share no timebase. The bridge is synchronous:
  Dolphin's CPU thread blocks on each EXI operation until QEMU answers, so Dolphin's emulated
  time does not advance meanwhile. QEMU's virtual time (with `-icount`) advances by the
  clocked bits at the configured clock.
- **Clock rate.** The bridge sends a fixed clock rate (configuration; default 27 MHz). It
  makes no claim about real EXI timing.
- **What results may say.** They are poll counts, ordering and data, never latency.
  Turnaround figures stay in QEMU virtual time, labelled as such, as in the existing fixture.
- **Bounds.** Every guest wait is bounded by a poll count and a time limit.

## 6. Implementation steps

1. **qemu_esp32 (patch 0047): persistent select.**
   - `esp32s3_gpspi`: split the slave transfer into select, clock and deselect.
     - Select fetches the armed TX data once (the GDMA model reads from the chain's head on
       every call).
     - Clock serves bytes from that copy and collects the received bytes.
     - Deselect writes the received bytes to RX DMA (or W0–W15), sets `DATA_BITLEN` from the
       bits clocked, and raises TRANS_DONE.
     - `xfer` keeps its behaviour as select + clock + deselect.
   - `esp32s3.exi-host`: new commands `sel` (answers `ok A t=T`), `clk HZ HEX` (answers
     `ok HEX t=T`) and `desel` (answers `ok BITS t=T` after TRANS_DONE).
   - qtests: chunked sessions equal one `xfer`; short sessions; an unarmed select reads 0xFF.
2. **Fixture v2.** qemu_esp32 `firmware/exi-slave` speaks §4's protocol, with a `check.py`
   mode for v2. The P3 mock in the Dolphin fork moves to v2, and the P3 guest follows.
3. **Dolphin fork bridge.** A new device type, `AllTheFishQemuBridge`, selected by
   `Dolphin.Core.SerialPort2`. It maps SetCS(1)/(0) to `sel`/`desel` and every immediate or
   DMA operation to `clk`. It connects to the exi-host chardev socket named by
   `ATF_SP2_BRIDGE` and writes the same JSON-lines trace as the mock, plus QEMU's answers and
   virtual times.
4. **Runner.** It starts QEMU, with the pinned ESP-IDF v6.1.1 fixture firmware and the exi-host
   on a socket, then headless Dolphin with the bridge, and runs the P4 guest:
   - select/deselect, multi-operation sessions, short transfers, polling to ready;
   - a timeout (QEMU paused);
   - reset and recovery (QEMU `system_reset`).

   It collects both sides' traces.
5. **CI.** A job in `platform-bringup.yml`, reusing the cached Dolphin build and pinned QEMU.

## 7. Open questions

- Does a real console route the SP2 INT contact to channel 2's EXIINT? This needs console
  documentation or a measurement. It does not block P4, because the protocol never depends on
  INT.
- Which EXI clock rate does Swiss use for SP2? It is not needed for P4, which claims no
  timing (§5).
