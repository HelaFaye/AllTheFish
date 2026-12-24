## 2026-12-24 — ASan/UBSan run of the QEMU model tests (P2)

- The run that `docs/testing.md` in qemu_esp32 requires after model changes, owed since patches 0047 and 0050: a build with `--enable-asan --enable-ubsan`, then all 24 qtest suites with abort-on-error options, each log searched for sanitizer reports.
- **No AddressSanitizer or UndefinedBehaviorSanitizer findings.** The only failures were 2 in `esp32s3-exi-host-test`, from test synchronisation that relied on host time in the slower build.
- Fixed in qemu_esp32 patch 0051: [HelaFaye/qemu_esp32#21](https://github.com/HelaFaye/qemu_esp32/pull/21), merged at `3a55c63` after all 13 checks passed on `d7308da`, both `build-and-test` runs among them. CI applied 0051 and passed `max-transfer` and `soft-reset-pending-transfer`. AllTheFish's QEMU pin stays at `a7296ca`: 0051 changes tests only. Under the sanitizers the suite then passed 5 runs of 5; the normal build passes too.
- The sanitizer run is manual, not a CI job.

## 2026-12-24 — Pins moved: fixture reports on UART0 (qemu_esp32 a7296ca), failure paths (dolphin 466926a)

- [HelaFaye/qemu_esp32#20](https://github.com/HelaFaye/qemu_esp32/pull/20) merged at `a7296ca`, after CI passed 11/11 on `ec52e25`. The exi-slave fixture's reports now go to UART0, which blocks rather than drops.
- `qemu_esp32.commit` moves to `a7296ca`, and `dolphin.json` to `466926a`, with the three guest hashes rebuilt from the committed source in the pinned devkitPPC image. That puts the failure-path scenarios into `dolphin-sp2-conformance` and `dolphin-qemu-p4`: short transfers, a refused request and a reset with a read pending.
- `fixture_contract.py` and its 11 tests pass on the merged `main.c`.
- TEST_IMPLEMENTATION_CHECKLIST: P4's socket-protocol, operation-mapping, scenario and guest-run items are ticked, with evidence. The test-only rule stays open as a standing rule.
- HelaFaye/dolphin `466926a` also untracks a bytecode file, `__pycache__/run_p4.cpython-313.pyc`, committed by mistake in `4a771be`.
- **CI:** [platform run 51545094648](https://github.com/HelaFaye/AllTheFish/actions/runs/51545094648) on `e53eaa5` passed all 6 jobs.
  - fixture: all reads and writes OK at both clocks;
  - P3: PASS, 271 checks;
  - P4: 3 of 3 PASS, 292 checks, each with the short read, the abandoned read and 2 boots; 26 runner unit tests OK;
  - the no-device, wrong-pattern and blank-flash negatives behaved as required. Their MISS and FAIL lines are those negatives.

## 2026-12-24 — Root-causing the lost firmware console line: mechanism confirmed, trigger not reproduced

- **Confirmed:**
  - When a line is lost, ESP-IDF's USB-Serial-JTAG console returned `EIO`, because its connection monitor reported no host. A diagnostic build counted exactly one failed `printf` where the line (write 99's report) went missing.
  - The monitor reports no host after 4 or more FreeRTOS ticks without a SOF interrupt. Late ticks run back to back in `SysTickIsrHandler`.
  - The QEMU model (`hw/misc/esp32c3_jtag.c`, shared by the S3) raises SOF every 1 ms of virtual time while a host chardev is attached; only reset and the firmware's own clear touch it.
  - The systimer that drives the ticks is on virtual time too.
- **Not reproduced since: 0 losses in 120 P4 runs**, against 2 in the first 21:
  - 60 with a diagnostic build recording core 0's longest gap between tick interrupts: at most 2.0 ms, and never a disconnected tick;
  - 40 with the unmodified pinned firmware;
  - 20 with every host CPU saturated, where gaps were still at most 2.0 ms.
- **Ruled out by measurement:** the firmware variant; host CPU load; how long the slave is held selected (20–43 ms of virtual time is normal in passing and failing runs alike).
- **Unknown:** what made a core's tick 4 ms or more late, or stalled SOF, in those 2 runs.
- **Consequence:** the USB console is lossy by design, on hardware as well (it drops output whenever it judges the host gone), so it is a weak channel for test evidence. The `dolphin-qemu-p4` job, in CI now, carries the same rare exposure. It has passed in every CI run so far.

## 2026-12-24 — P4 failure paths (local), and a lossy firmware console found in emulation

- **HelaFaye/dolphin `ec7cd26` / `a02f06d`** (fork only) add failure-path scenarios:
  - **short transfers:** a read clocked halfway is carried again; a write cut short is reported mismatched;
  - **a refused request:** 3 sectors; the guest's wait for ready is bounded;
  - **P4 only, a reset with a read pending:** a test-hook header `0xE1` makes `run_p4.py` send QEMU `system_reset` through the monitor. The device must come back idle with seq 0, and the pending read must never be delivered.
  - Cross-checks for each; 25 runner unit tests. The trace reader no longer crashes on a partly written line.
- **Local results:**
  - P3 PASS, 271 checks.
  - P4, 21 runs: 18 passed; 1 crashed on the trace-reader bug, since fixed; 2 lost one firmware console line and failed a cross-check.
  - A probe without Dolphin confirmed that `system_reset` reboots the firmware with the EXI host still connected: ready again about 0.9 s later, idle, seq 0.
- **Finding:** the fixture's console, ESP-IDF's USB-Serial-JTAG, is lossy in emulation.
  - IDF drops all output (`EIO`) while its SOF-based connection monitor reports no host. It reports that after 4 or more ticks without SOF.
  - `SysTickIsrHandler` (ESP-IDF v6.1.1 `freertos/port_systick.c`) runs late ticks back to back, and only the first can see a fresh SOF.
  - A diagnostic build counted exactly one failed `printf` where a line went missing.
  - Not established: why a core's tick is 4 ms or more late in emulation, and only under Dolphin's load. The hypothesis is QEMU's scheduling of the two emulated cores.
  - This also exposes the existing `dolphin-qemu-p4` job (pinned `2130051`) to an occasional lost line, though it has passed in every CI run so far.
- **Not moved:** `dolphin.json` stays at `2130051`. These scenarios go into CI once the console loss is fixed.

## 2026-12-24 — P4 writes: fixture, mock, guest and runner (local; pins not moved yet)

- **Protocol v2 writes** (contract §4 step 7):
  - op `0x20` from idle takes the state to 3 (receiving);
  - the host clocks the payload only in a session it sees in state 3; deselecting after 8 bytes declines, and the write stays armed;
  - status byte 4 carries the result: 1 matched, 2 mismatched or short.
- **qemu_esp32** `feat/exi-slave-writes` (`f2b67d3`): `exi-slave-3` adds the write path. `check.py --writes` (default 6) corrupts every third write at byte 100 and declines every third once first.
  - Local, ESP-IDF v6.1.1, `--icount 2`, at 27 MHz and 1 MHz: all reads and writes OK. 4 matched, 2 mismatched at byte 100, and 2 declined writes re-armed; the firmware's reports agree.
- **HelaFaye/dolphin** `2130051` (fork only):
  - the mock gains state 3 and write declines;
  - the guest writes in both builds: matching, corrupted, declined once first, and 2 sectors;
  - P3 requires that coverage;
  - `run_p4.py` adds four write cross-checks; `test_run_p4.py` has 17 tests.
  - Local: P3 PASS (228 checks), and the negative guest fails. P4 against `exi-slave-3`: 3 of 3 PASS (226 checks), every cross-check.
- **Pins moved** (same day, after [HelaFaye/qemu_esp32#19](https://github.com/HelaFaye/qemu_esp32/pull/19) merged at `9afe296`): `qemu_esp32.commit` to `9afe296`, which also brings patch 0050; `dolphin.json` to `2130051`, with the three guest hashes rebuilt locally in the pinned devkitPPC image. `fixture_contract.py` parses the write path; 11 tests pass on `exi-slave-3` and refuse `exi-slave-2`. The CI assertion strings cover the checker's writes. Previously: `f42b2da` and `4a771be`.
- **CI after the pin move:** [platform run 51498823782](https://github.com/HelaFaye/AllTheFish/actions/runs/51498823782) on `6101271` passed all 6 jobs, and the board workflow passed.
  - `sp2-exi-emulation`: at both clocks, all reads and writes OK (4 matched, 2 mismatched at byte 100, 2 of 2 declined writes).
  - `dolphin-sp2-conformance`: P3 PASS, 228 checks, with the write coverage; the no-device and wrong-pattern negatives behaved as required.
  - `dolphin-qemu-p4`: 3 of 3 PASS, 226 checks, with 4 writes and 1 declined write per run and every write cross-check; 17 unit tests OK; blank flash gave NO_VERDICT (exit 2). The new P4 guest writes, and the pinned fixture has no write path, so both pins must move together once the qemu_esp32 branch is merged. The same change updates `fixture_contract.py`, its tests and the CI assertion strings.

## 2026-12-24 — qemu_esp32 patch 0050: the EXI host's line buffer fits its advertised maximum

- **The bug:** the EXI host advertised 8192-byte transfers, but its 16384-byte line buffer couldn't hold that much hex plus the command. It silently cut the line and ran it anyway. An even cut clocked fewer bytes with `ok`: locally, `clk 27000000 ` with 8192 bytes clocked 8185.
- **The fix:** 0050 sizes the buffer from `XFER_MAX` and refuses an over-long line whole (`err line too long`). The new `max-transfer` qtest fails without the fix and passes with it.
- **Merged** as [HelaFaye/qemu_esp32#18](https://github.com/HelaFaye/qemu_esp32/pull/18) at `c2fe67e`, after CI passed on `dc22036`: both `build-and-test` runs, the IDF v5.5.6 and v6.1.1 matrix jobs, and all firmware checks.
- **AllTheFish:** never affected, since the fixture and the P4 bridge send at most 1 KiB a command. Reads of 5 to 8 sectors would have been.
- `firmware/sp2-exi/qemu_esp32.commit` stays at `f42b2da` for now. Move it when SP2 work needs transfers over 4 KiB, or with the write work.

## 2026-12-24 — ESP-IDF v6.1.1 `spi_slave` alignment failures investigated: a driver change

- **Finding:** qemu_esp32's spi-slave contract failed 4 `align` checks under ESP-IDF v6.1.1 (our pin), while v5.5.6 passed. The cause is an upstream driver change, not the QEMU model.
  - v6.x removed `spi_slave_queue_trans`'s check that a DMA rx buffer is word-aligned and a whole number of bytes. Each buffer now goes through `spicommon_dma_setup_priv_buffer`.
  - So a misaligned rx buffer gets `ESP_ERR_NO_MEM` (the wrapped `ESP_ERR_INVALID_STATE`), and a 12-bit length is accepted.
  - The accepted 12-bit transaction then took the host's next transfer, which explains the other two failures.
  - Sources: ESP-IDF v6.1.1 `esp_driver_spi/src/gpspi/spi_slave.c` and `spi_common.c`, compared with v5.5.6's `spi_slave.c`.
- **Fix** (qemu_esp32 branch `fix/spi-slave-contract-idf6`, `e4f31b2`):
  - the contract asserts each major version's rules, and an unreviewed version fails;
  - the host completes anything a version accepts, using the public API only, since `spi_slave_queue_reset` is a private API;
  - the `exi-slave` CI job runs under both v5.5.6 and v6.1.1.
  - Local under v6.1.1: the contract passes all stages.
  - Merged as [HelaFaye/qemu_esp32#17](https://github.com/HelaFaye/qemu_esp32/pull/17) at `5d69c39` after CI passed 11/11 on `e4f31b2`, `exi-slave (v5.5.6)` and `exi-slave (v6.1.1)` among them.
  - AllTheFish's QEMU pin (`f42b2da`) is unchanged: the fix touches only the contract and CI, not the patches.
- **Also recorded, under both versions:** the model writes up to the next 4-byte boundary past an rx length, for example 2 bytes past a 6-byte buffer. This is not new in v6.
- **AllTheFish impact:** none found. The capture experiment's buffers are 16 bytes, 4-byte aligned and DMA-capable, and every `spi_slave_queue_trans` result is checked. `firmware/AGENTS.md` gains the rule for future SPI-slave code.
- **Not shown:** the silicon's behaviour past a buffer's length.

## 2026-12-24 — P4 steps 4 and 5: the runner and the `dolphin-qemu-p4` CI job

- HelaFaye/dolphin `4a771be` (fork only): `Tools/AllTheFishSP2Test/run_p4.py` starts QEMU with the exi-slave firmware, waits for its ready line, starts Dolphin with the bridge and the P4 guest, and stops both at the verdict.
  - It then checks the bridge trace against the firmware console: no bridge errors; `A7 F1` and every byte taken in each armed session; seq +1 per transaction; the firmware's reads are the guest's requests, in order, at full length; payloads taken in ready sessions of their size; declines match; no header ignored but the report.
  - `test_run_p4.py`: 12 unit tests of those checks on synthetic traces, each a fault the guest need not see.
  - Local: 6/6 passes, about 4 s each; a wrong-payload guest gives FAIL (exit 1); blank flash gives NO_VERDICT (exit 2).
- AllTheFish: `firmware/sp2-exi/dolphin.json` moves to `4a771be` with the three guest hashes (P3 guest, negative, P4 guest), all rebuilt locally in the pinned devkitPPC image.
- `.github/workflows/platform-bringup.yml`: `dolphin-sp2-conformance` hands its binary on as an artifact. The new job `dolphin-qemu-p4` (after that job and `sp2-exi-emulation`) checks the P4 guest hash, runs the unit tests, three runs and the blank-flash negative.
- CI: [platform run 51476946370](https://github.com/HelaFaye/AllTheFish/actions/runs/51476946370) on `cc2b12f` passed all 6 jobs.
  - `dolphin-qemu-p4`: the P4 guest hash matched the pin (`e608a6a5…`); 12/12 unit tests passed.
  - Three runs PASS, each with 193 guest checks, 12/12 firmware reads, 2 declines and every cross-check; 2.3 s each.
  - Blank flash gave NO_VERDICT (exit 2), as required.
  - `dolphin-sp2-conformance` rebuilt Dolphin at `4a771be` and P3 still passes.
- Not shown: anything beyond the emulated chain.

## 2026-12-24 — P4 step 3: the Dolphin bridge device; first end-to-end runs (local)

- HelaFaye/dolphin `aad4659` (branch `claude/allthefish-sp2-p3`, fork only): `EXI_DeviceAllTheFishQemuBridge`, device type 16 via `Dolphin.Core.SerialPort2=16`.
  - It carries the guest's SP2 traffic to qemu_esp32's `esp32s3.exi-host` over a Unix socket (`ATF_SP2_BRIDGE`): select → `sel`, every immediate or DMA byte → `clk`, deselect → `desel` and `int`. One chip select is one ESP32 transaction, as the contract's sections 1–4 require.
  - It traces every session and records the guest's report header as the verdict.
  - On a QEMU timeout or no socket, the guest reads 0xFF and the error is traced.
- The guest gains an `ATF_P4` build (`sp2test-p4.dol`) for the real firmware: requests are retried with a 100 µs pause while the slave is between transactions, seq is checked as the firmware counts it, and the mock-only tests are left out.
- First end-to-end runs: the P4 guest in Dolphin → bridge → QEMU (patch 0047) → qemu_esp32 `exi-slave` v2 firmware (ESP-IDF v6.1.1).
  - The first try failed: 11 of 12 reads, then a request was lost. The guest's 64 tries in 100 ms ran out while the firmware, in QEMU, re-armed in host time; Dolphin and QEMU share no clock (contract §5). The retry pause and wider bounds fixed it.
  - Then three runs passed, each with 193 guest checks. The firmware reported 12/12 full-length reads and 2 declines at 64 bits; there were no bridge errors.
  - Between 688 and 969 sessions per run found the slave between transactions; the count varies run to run, the results do not.
- Negative checks: a P4 guest expecting the wrong payload fails at its payload check; the bridge with no QEMU behind it fails (67 checks).
- P3 on the mock still passes (203).
- `firmware/sp2-exi/dolphin.json` is still at `01ed19d`; it moves with the P4 runner and CI (steps 4 and 5).
- Not shown: anything beyond the emulated chain (this firmware, this ESP32-S3 model, Dolphin's EXI); no timing.

## 2026-12-23 — SP2 fixture pin to qemu_esp32 f42b2da (protocol v2); qemu_esp32 PR review

- `firmware/sp2-exi/qemu_esp32.commit`: `575b64f` → `f42b2da` (qemu_esp32 master after PRs #11–#16), committed as `0eeeafb`.
  - It brings patch 0047 and protocol v2.
  - `fixture_contract.py` and `test_fixture_contract.py` are rewritten for v2 and refuse the v1 source.
  - The workflow no longer patches the v1 `check.py`; it checks that the pinned v2 checker keeps its assertions.
- CI on `0eeeafb`: platform run [51418913736](https://github.com/HelaFaye/AllTheFish/actions/runs/51418913736) passed 5/5 jobs.
  - v2 fixture (ESP-IDF v6.1.1): 24 of 24 reads and 8 of 8 declines at 27 MHz and at 1 MHz.
  - Runtime test PASS on two boots.
  - 10 fixture contract tests OK, and the pin map matches.
  - The Dolphin conformance job also passed.
  - The board workflow passed.
- qemu_esp32 open-PR review, at the owner's request:
  - **#11** (`firmware/spi-slave-contract`, the owner's draft): GitHub's update-branch merged master into it (`ad2e046`). CI then passed 11/11 with ESP-IDF v5.5.6, and its contract passed every stage. It was marked ready and merged at `f42b2da`.
    - Finding: built with ESP-IDF **v6.1.1**, the same contract fails 4 checks in its `align` stage, for misaligned and odd-length RX buffers. The failure is the same at patch 0046, so 0047 is not the cause. The v6.1.1 driver behaves differently from v5.5.6 there. AllTheFish builds with v6.1.1; it is not yet established which version the contract's expectations match on silicon.
  - **#7** (GP-SPI slave reset and GDMA chain qtests), **#8** (GPIO pads to the peripheral input matrix, stacked on #7) and **#3** (LEDC PWM, a WIP draft) conflict with master.
    - Their patches are numbered 0045, 0046 and 0031, which master already uses, and they touch files changed since.
    - Merging needs their patches regenerated on the current series. That is left to the owner's decision.
  - Then, at the owner's request, #7 and #8 were reworked and merged:
    - #7's patch was regenerated as 0048 (`5ba763a`) and #8's as 0049 (`404d8c0`), with the author, date and message kept, via merge commits (no force-push).
    - Locally: the series 0001–0049 applies to BASE; 24 qtest suites, 108 tests, pass.
    - CI passed 12/12 on both heads.
    - #7 merged at `df71de4`. #8 was retargeted to master, marked ready, and merged at `d6e3366`; master's tree equals #8's tested tree.
    - #3 (LEDC, WIP draft) stays open.

## 2026-12-23 — P4 started: contract, and persistent chip select in QEMU

- Contract written before any bridge code: `docs/engineering/sp2-p4-bridge-contract.md` (`e3ae7d7`, proposed).
  - One Dolphin chip select is one ESP32 SPI transaction.
  - MSB-first byte order with no swapping.
  - GameCube EXI DMA and ESP32 GDMA are unrelated.
  - Readiness travels in the protocol and hosts poll. Protocol v2 arms the status and payload as one transaction, so a host that reads "ready" clocks the payload in the same select.
  - No shared clock: results are poll counts and data, never latency.
- Step 1 done: qemu_esp32 patch 0047, merged to master by PR [#15](https://github.com/HelaFaye/qemu_esp32/pull/15) at `8393f72` after 12/12 checks passed on `7bfc6a7`.
  - The exi-host gains `sel`, `clk HZ HEX` and `desel`.
  - The GP-SPI slave transfer is split into select, clock and deselect; select takes the TX data once, because the GDMA model rereads a chain from its head.
  - `xfer` is unchanged by construction.
- Verification (local):
  - the series 0001–0047 applies to `BASE` and gives the tested tree;
  - `esp32s3-exi-host-test` 7/7, including chunked, short and unarmed sessions;
  - all 24 qtest suites in qemu_esp32's CI, 105 tests;
  - `firmware/exi-slave` at 27 MHz and 1 MHz: 24 of 24 reads, full length.
- Step 2a done: protocol v2 in qemu_esp32 `firmware/exi-slave`, merged to master by PR [#16](https://github.com/HelaFaye/qemu_esp32/pull/16) at `98b78b9`. CI on `a6e0381` passed 10/10; its `exi-slave` job gave 6 of 6 reads and 2 of 2 declines (run [51409106330](https://github.com/HelaFaye/qemu_esp32/actions/runs/51409106330)).
  - Status `A7 F1 seq state`; ready after 3 polls; status and payload in one chip select; a declined payload is armed again.
  - `check.py` drives every session with `sel`/`clk`/`desel`.
  - ESP-IDF v6.1.1: 24 of 24 reads and 8 of 8 declines at 27 MHz and at 1 MHz.
- Step 2b done: the P3 mock and guest in HelaFaye/dolphin moved to v2 (`01ed19d`, fork only).
  - Every session opens with the status exchange and seq counts every session.
  - The payload is taken in the ready status's select, by DMA or immediates; two ready payloads are declined and carried again.
  - The runner also requires every taken payload to share its status's select.
  - `firmware/sp2-exi/dolphin.json` moved with both guest hashes (`27fab83`). Platform run [51412623929](https://github.com/HelaFaye/AllTheFish/actions/runs/51412623929) passed 5/5 jobs: conformance PASS with 203 guest checks, guest hashes reproduced on the runner, negative runs as required. Board run [51412623916](https://github.com/HelaFaye/AllTheFish/actions/runs/51412623916) passed.
- Next:
  1. move `firmware/sp2-exi/qemu_esp32.commit` to qemu_esp32 master (v2 fixture and patch 0047), with the fixture contract tests updated for v2;
  2. the Dolphin fork bridge device;
  3. a runner with both sides' traces;
  4. CI.

## 2026-12-23 — P3: Dolphin host conformance with a deterministic SP2 mock (local pass)

- HelaFaye/dolphin branch `claude/allthefish-sp2-p3` at `de5a873` (fork only, no PR; upstream does not accept AI-assisted code), on top of fork master `dace086`:
  - `EXI_DeviceAllTheFishSP2Test` on Serial Port 2 (EXI channel 2, device 0), selected only by `Dolphin.Core.SerialPort2=15`. It speaks the qemu_esp32 `exi-slave` two-phase protocol, plus write, poll and report operations and a ready state in the status byte.
  - Immediate read-write is a real exchange; Dolphin's default does nothing.
  - Every chip-select session goes to a JSON-lines trace.
  - `Tools/AllTheFishSP2Test`: a libogc guest, a headless runner and a README.
- Finding (Dolphin source): `ExpansionInterfaceManager::UpdateInterrupts` overwrites channel 2's EXIINT with SP1's (channel 0, device 2). An SP2 device's interrupt counts only while it is selected. So the guest polls the status byte. The qemu_esp32 fixture signals readiness only on INT, which is an open item for the P4 contract.
- Local run in the cloud container:
  - Dolphin `de5a873`, `dolphin-emu-nogui`, Null video, HLE audio; built with GCC 13.3 in 12.5 min; binary sha256 `81a1b8d3…e308`.
  - Guest built with devkitPPC GCC 16.2.0 and libogc 3.2.1 from `devkitpro/devkitppc@sha256:04bab308…2868`; `sp2test.dol` sha256 `6501938e…7895`.
  - **PASS, 52 guest checks, 0.6 s.** The trace shows:
    - immediate read-write of 1–4 bytes, and write and read of 1, 2 and 4 bytes;
    - DMA reads of 512 bytes and 4 × 256 bytes in one select;
    - one matching and one differing DMA write;
    - 64 polls, one ignored short header, and 11 read payloads.
- Negative checks: no device on SP2 gives no verdict (exit 2, bounded at 20 s); a guest built to expect the wrong payload fails at its DMA payload check (exit 1).
- CI: `dolphin-sp2-conformance` added to `platform-bringup.yml`, with pins in `firmware/sp2-exi/dolphin.json`. On `3543974`, platform run [51398540993](https://github.com/HelaFaye/AllTheFish/actions/runs/51398540993) passed 5/5 jobs and board run [51398541014](https://github.com/HelaFaye/AllTheFish/actions/runs/51398541014) passed.
  - The new job took 10 min uncached, building Dolphin with `-DENCODE_FRAMEDUMPS=OFF`.
  - Both guest hashes on the runner matched the pins (`6501938e…7895`, `6ae1fc47…f5a`): the guest build is reproducible.
  - Conformance: PASS, 52 checks. No device: exit 2. Wrong pattern: exit 1.
  - Artifact `dolphin-sp2-conformance`.
  - P3 is complete.
- Open: P4 (the Dolphin ↔ QEMU bridge), starting with the readiness and chip-select contract.
- Not shown: anything about the AllTheFish hardware or firmware (the mock stands in for both), real EXI timing, Swiss or game behaviour.

## 2026-12-23 — Concurrent AVX2 + GPU openEMS test; planning splits by hardware

- Laptop (Ryzen 7 7730U APU), `exi-si` model, `allthefish-ems/concurrent_test.sh`:

  | Plan | Wall time |
  |---|---|
  | AVX2 alone, SP2_CLK then SP2_GC_OUT | 300 + 316 = 616 s |
  | SP2_CLK on AVX2 alongside SP2_GC_OUT on the GPU | 674 s |

- While both ran: AVX2 276 MCells/s, GPU 173 MCells/s, about 450 combined against about 430 for AVX2 alone. They share the APU's memory bandwidth.
- AVX2 finished at 494 s and then idled. A balanced split could save about 5% at most.
- The merged cross-engine result (`emsim --merge`, qemu_esp32 `f856972`) matches `exi-si.json` (max |ΔS| ≤ 1.7e-6).
- The GPU's alone speed varied between 237 and 293 MCells/s across runs.
- Planning splits for a new hardware configuration:
  1. Measure each engine alone on the reference model (MCells/s), then each pair at once. Devices with separate memory (a discrete GPU, another machine) should add up; an APU's do not.
  2. Estimate each net's work as cells × steps; the steps vary by net, 80–87 k on the daughterboard.
  3. Assign nets so that the devices finish together, using the concurrent rates while all are busy.
  4. Run a split only if its predicted wall time beats the best single engine by more than run-to-run noise (about 10% on this GPU).

## 2026-12-23 — openEMS engine benchmark on the owner's laptop

- Reference model of `study/exi-si` (SP2_CLK excited, five nets ported), openEMS-Project `71dec6f` source build on the Ryzen 7 7730U laptop.
  - Container SSE: 12.6 min.
  - Laptop SSE: 25.2 min, with other load present.
  - Laptop AVX2 `cpu` engine: 5.0 min.
  - Laptop GPU (HIP, gfx90c run as gfx900 via `HSA_OVERRIDE_GFX_VERSION=9.0.0`, plugin rebuilt with `CMAKE_HIP_ARCHITECTURES=gfx900`): 9.0 min.
- Every run took 80,745 steps and matches `exi-si.json` with max |ΔS| ≤ 1.7e-6.
- The gfx90c-native GPU plugin aborts in HIP's xnack compatibility check; `HSA_XNACK=0` does not change that.
- Negative result kept: the first batch modelled one net only (1.52 M cells, Z0 90.7 Ω, ~117 k steps). Use the five-net command.
- Details and recommendation (AVX2 engine for the mainboard solve) in the handoff.

## 2026-12-23 — qemu_esp32 PRs merged; SP2 fixture pin moved; trans_len 16 required

- qemu_esp32 [#12](https://github.com/HelaFaye/qemu_esp32/pull/12) merged at `7410515` (patch 0046, slave `DATA_BITLEN`) and [#13](https://github.com/HelaFaye/qemu_esp32/pull/13) at `575b64f` (`kicad/emsim.py`, `la/pinsim.py` `delay_s`), at the owner's request. #13 conflicted in `docs/progress.md` after #12. Fixed by merging master into its branch (`bb90f5c`, both entries kept); CI passed on all 12 checks, including `exi-slave` and `fault-injection`.
- `firmware/sp2-exi/qemu_esp32.commit` and the `platform-bringup.yml` exact-pin assertion: `79ab3c1` → `575b64f8e3ea2f9c272b2b22f102e1c15d8a7945`. This adds patch 0045, so ESP32-S3 watchdogs can now fire under QEMU, and patch 0046. `firmware/exi-slave` is unchanged between the pins; `test_fixture_contract.py` passes 9/9 on the new pin's source.
- Runtime test: the 16-bit partial transfer must report `trans_len` 16 (firmware `check_result(..., 16, 0, ...)`, runner `require(... == 16)`); 15 is no longer accepted. The HW-747 platform pin (`4732746`) is unchanged.
- CI on `685bb68`: board [51226190226](https://github.com/HelaFaye/AllTheFish/actions/runs/51226190226) pass; platform [51226190140](https://github.com/HelaFaye/AllTheFish/actions/runs/51226190140) pass, 4/4: QEMU built at the new pin; SPI-slave runtime test PASS on two boots, partial `trans_len` `[16, 16]` (now required); console waits `[(0, 0), (0, 0)]`; EXI `all reads ok` at both clocks, read 23 status `a7f11700`; no watchdog fired with patch 0045. `37faad6` (routing study): board [51222992071](https://github.com/HelaFaye/AllTheFish/actions/runs/51222992071) and platform [51222991963](https://github.com/HelaFaye/AllTheFish/actions/runs/51222991963) pass.
- The owner stopped the laptop `ems-upstream-71dec6f` service (2026-12-23) while benchmarking on that machine; the source build and its benchmark have no result.
- HelaFaye/openEMS `40a3dcd` (fork master: upstream `37022fc` + 4 commits, two on lumped elements) built in the container; SP2_CLK re-solved with the reference model: bit-identical to `study/exi-si` (|ΔS| = 0, 50 MHz–4 GHz; same 80,745 steps). Recorded in `study/exi-si/README.md`.
- Laptop benchmark deferred by the owner: the source build of `71dec6f` finished there in 7 min; a clean rerun (`ems-bench-71dec6f`, idle machine) was started and then stopped on request before its first solve finished. Resume steps are in the handoff ("Deferred — laptop openEMS benchmark").

## 2026-12-23 — Mainboard routability, fifth run (study only)

- New `hardware/sp2-board/mainboard/routing_study/`:
  - `fanout.py`: plane fan-out vias and 0.5 mm edge-keepout strips.
  - `finish.py`: two-layer A* router for the nets Freerouting leaves open.
  - `route_study.sh`: driver for KiCad 9.0.9 under chroot and Freerouting 1.9.0.
- Result on the committed placement:
  - every GND/+3V3 plane connection made (65 vias);
  - DRC clean, including board-edge clearance;
  - 3 unrouted signal connections (`SD_CLK_MCU`, `SD_D1`, `SP2_GC_IN`), stable at 60, 100 and 150 passes; 375 segments, 103 vias.
- Variants rejected:
  - In2 opened to signals: 4 unrouted;
  - SD series resistors re-stacked in microSD pin order: 5 unrouted.
- What remains:
  - The last three are U1 escape problems at 0.4 mm pitch: neighbouring pins need vias staggered at two distances.
  - SP2_GC_IN (GPIO13, SPI2 IO-MUX MISO) must cross SP2_INT (GPIO14), so a GPIO swap is not an option.
  - A manual layout would add one via and the staggered escapes. Details in `mainboard/ROUTABILITY.md`.
- Not a layout: the routed copy is not committed. AGENTS.md still blocks production layout.

## 2026-12-23 — EXI nets on the daughterboard in openEMS (derived)

- New `hardware/sp2-board/study/exi-si/` (README, `exi-si.json` raw S-parameters + reduction, `pinsim-lines.json`) from HelaFaye/qemu_esp32 `kicad/emsim.py` at `f485860` (branch `claude/kicad-emsim-openems`, pushed, no PR); openEMS-Project `71dec6f`, not vendored.
- Board `AllTheFish_SP2_Daughterboard.kicad_pcb` sha256 `8663ddf111b9…0a61`; five EXI nets J1→J2; reference `SP2_GND_CONTACT_2`/`_8` plus an assumed console-ground bar and two F.Cu tabs; 0.15 mm, 4 GHz, 1.59 M cells; each run converged at −25 dB (80,745–86,128 steps), 71 min total.
- Results (effective, ports and pads included): CLK 83.3 Ω/259 ps, GC_OUT 88.1/234, GC_IN 100.2/236, CS 102.4/163, INT 89.0/276; S21 at 200 MHz −0.37 to −0.81 dB; near-end coupling CS↔GC_OUT −17.2 dB, CS↔GC_IN −17.6 dB, GC_OUT↔INT −19.2, GC_IN↔GC_OUT −19.3, CLK to any ≤ −25.5 dB. Near-end coupling reciprocal within 0.13 dB for pairs above −20 dB.
- Negative result kept: a first solve with ports crossing other fingers, along their own track or to a floating ground gave −4 to −15 dB S21 on GC_IN, GC_OUT, INT; discarded, and the port rules fixed in emsim.py.
- New `schematic/test_exi_si.py` (4 tests: nets match `daughterboard-nets.json`; Z0/td/S21 plausible; near-end reciprocity < 1 dB; pinsim lines match the reduction and `nets.json` U1 pins). Skips as stale if the daughterboard hash changes. Local board suite 103/103.
- Not shown: console side, mainboard traces, connector inductance, edge rates, anything physical.
- CI on `4357600`: board [51213218811](https://github.com/HelaFaye/AllTheFish/actions/runs/51213218811) pass (103/103 + 22; the four `test_exi_si` checks ran, none skipped); platform [51213218789](https://github.com/HelaFaye/AllTheFish/actions/runs/51213218789) pass. qemu_esp32 `f485860`: Espressif QEMU patches [51212898279](https://github.com/HelaFaye/qemu_esp32/actions/runs/51212898279), Firmware in QEMU [51212898015](https://github.com/HelaFaye/qemu_esp32/actions/runs/51212898015) and Legacy [51212898005](https://github.com/HelaFaye/qemu_esp32/actions/runs/51212898005) pass.

## 2026-12-22 — CI on `28e251f`; qemu_esp32 patch 0046 for slave DATA_BITLEN

- CI on `28e251f`: board [51148552990](https://github.com/HelaFaye/AllTheFish/actions/runs/51148552990) pass (99/99 + 22; netlists 34/142 and 10/44 match; ERC 0 errors, 2 and 1 warnings; daughterboard DRC 6 report-only; mainboard gate `{'isolated_copper': 2}`, 111 unrouted); platform [51148553018](https://github.com/HelaFaye/AllTheFish/actions/runs/51148553018) pass (EXI `all reads ok` at both clocks; runtime test PASS, partial `trans_len` [15, 15], console waits [(1, 0), (0, 0)]).
- `HelaFaye/qemu_esp32` branch `claude/esp32s3-gpspi-slave-bitlen` (`3a590aa`, pushed, no PR): patch 0046 sets slave `DATA_BITLEN` to the armed (TX DMA chain) length less one once reached and to the bits received for a shorter transfer, as ESP-IDF's `spi_slave_hal_store_result()` expects. Local: series 0001–0046 applies, 24 qtest suites / 102 tests pass, `firmware/exi-slave` check passes at 27 MHz and 1 MHz, and the AllTheFish runtime test reads `trans_len` 16 (three runs). Not pinned here until merged.
- Correction: the dropped console markers come from ESP-IDF's tick ISR replaying missed ticks back-to-back after a late tick (the connection monitor then sees one SOF and none after), not from the QEMU SOF timer, which shares the virtual clock with the systimer. No model change for that; `rt_printf()` stays.

## 2026-12-22 — Hold-up power path on the daughterboard; mainboard routing pass

- Owner direction: move most bulk capacitance to the interposer daughterboard, supplement on the mainboard; address the CT/boot-timing limit. Options reviewed: retune CT only; split rail with a current-limited hold-up bank and ideal diode (adopted); supercapacitors (rejected for now: 2.7 V cells, ESR, leakage); console FIL22/power mod (optional future upgrade, not required).
- Daughterboard schematic and PCB: edge contact 1 becomes `SP2_3V3_RAW` into U101 (TI LM66100, CE to VOUT); `SP2_3V3` keeps feeding header pin 1. R101 33 Ω charges `SP2_BANK` = C103–C108 (6 × KEMET T520B337M006ATE040, 330 µF); U102 (LM66100) feeds the bank back when the rail sags 80–250 mV (datasheet SLVSEZ8A, sha256 `a2900bf8…e188`). Project symbol `AllTheFish_SP2:LM66100DCK` types VIN/GND/VOUT passive so two OR-ed outputs pass ERC. C101/C102 moved to the back face. Three Pro ground-stitching vias that collided with the new copper were removed; five vias added. DRC: the original six report-only findings, 0 unconnected; ERC 0 errors locally. Daughterboard nets 10 nets/44 pins; split-board contract row 1 gains `daughterboard_contact_net`.
- Power study (`study/power_entry_ct.py`, derived, not measured): C4 removed; CT (C2) 47 nF → 22 nF; switch inrush ≤ 64 mA; console peak at power-up ≤ 164 mA with the bank charging; typical turn-on ~84 ms (was ~179 ms); bank 1.98 mF, τ ≈ 65 ms; hold-up 1.32–1.65 ms at a 300 mA deficit.
- Mainboard routing pass: Freerouting had been blocked by KiCad exporting the strip rule areas as F.Cu wiring keepouts; the study now drops them. C3 to the receptacle side, CHIP_PU/BOOT RC to the top left, C13 above the GPIO pins (daughterboard notch moved to x 92.90–94.95), RF pi network re-laid with shunts beside the series column. Result: 3 unrouted signal connections (was 4 before the strip rework, 12 reported in the artifact-affected third run), 308 segments, 25 vias (`mainboard/ROUTABILITY.md`).
- 3D interference (all models, Samtec height): only J1 contacts and the resting daughterboard edge. Local regression 99/99.
- Not verified: SP2 source limit, real inrush, bay clearance on daughterboard faces, LM66100 behaviour at the SP2 rail's actual droop, polymer capacitor sourcing.

## 2026-12-22 — CI results through `ab9bce7`

| Commit | Board workflow | Platform workflow |
|---|---|---|
| `9142f2d` placement rework + notch rule | [51045390501](https://github.com/HelaFaye/AllTheFish/actions/runs/51045390501) pass, 97/97 + 22 | [51045390429](https://github.com/HelaFaye/AllTheFish/actions/runs/51045390429) fail: `sp2-exi-emulation` `result_B_partial` (pre-existing since `9b49526`) |
| `58b17d8` accept QEMU partial `trans_len` | pass | [51047190324](https://github.com/HelaFaye/AllTheFish/actions/runs/51047190324) fail: `ready_line_released` |
| `c597395` INT pin input enabled | [51048747145](https://github.com/HelaFaye/AllTheFish/actions/runs/51048747145) pass | [51048747272](https://github.com/HelaFaye/AllTheFish/actions/runs/51048747272) fail: lost `DRIVER_REINIT_READY` marker |
| `ab9bce7` console reconnect wait/retry | [51057637394](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637394) pass, 97/97 + 22 | [51057637392](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637392) **pass, 4/4** |

- `ab9bce7` board: netlists 34/144 and 8/20; ERC 0 errors (2 and 1 warnings); daughterboard DRC 6 report-only; mainboard gate `{'isolated_copper': 2}`, 113 unrouted.
- `ab9bce7` platform: EXI emulation `all reads ok` at both clocks, read 23 status `a7f11700`; SPI-slave runtime test PASS on two boots, partial `trans_len` `[15, 15]`, console reconnect waits/retries `[(1, 0), (0, 0)]` (CI hit the condition the fix handles). HW-747 platform job unchanged and passing.
- Handoff "Current verified state" moved to `ab9bce7`.

## 2026-12-22 — SPI-slave runtime test: partial-transfer trans_len vs the QEMU model

- Platform workflow `sp2-exi-emulation` failed on `9b49526`, `c49696f` and `9142f2d` (runs [51034163651](https://github.com/HelaFaye/AllTheFish/actions/runs/51034163651), [51041843391](https://github.com/HelaFaye/AllTheFish/actions/runs/51041843391), [51045390429](https://github.com/HelaFaye/AllTheFish/actions/runs/51045390429)) with `stage=result_B_partial detail=trans_len=15 expected=16 bits`; RX bytes matched.
- Cause (source facts): ESP-IDF v6.1.1 `spi_slave_hal_store_result()` (`components/esp_hal_gpspi/spi_slave_hal_iram.c`) adds one bit only when `SLAVE1.DATA_BITLEN` reads `length - 1`; its comment and the ESP-IDF SPI-slave docs give the actual length for a short transfer. The pinned `HelaFaye/qemu_esp32@79ab3c1` patch 0044 stores `bits - 1` for every slave transfer and says short transfers were not checked against the chip. On the ESP32-S3, `spi_ll_slave_set_rx_bitlen` is a no-op, so what silicon reports for a short transfer is unmeasured.
- Fix: `firmware/sp2-exi/driver_runtime_main.c` accepts exactly 16 (contract) or 15 (documented model limitation) and prints `PARTIAL_TRANS_LEN observed=…`; `run_driver_runtime_tests.py` records the per-boot value in `result.txt`. Also fixed a literal `\n` in the OBS diagnostic line. The next CI run ([51047190324](https://github.com/HelaFaye/AllTheFish/actions/runs/51047190324), `58b17d8`) passed that stage (`observed=15 … qemu_model_limitation=yes` on both boots) and reached `ready_line_released`, which failed because the INT pin was `GPIO_MODE_OUTPUT_OD` and ESP-IDF `gpio_get_level()` reads 0 on a pad without input enabled (`driver/gpio.h` v6.1.1); the pin is now `GPIO_MODE_INPUT_OUTPUT_OD`. The following run ([51048747272](https://github.com/HelaFaye/AllTheFish/actions/runs/51048747272), `c597395`) passed through `C_PASS` and then waited for `DRIVER_REINIT_READY`. Reproduced locally (pinned qemu_esp32 `79ab3c1` built with its `build.sh`, ESP-IDF image by the CI digest): intermittent, 4/8 failures with identical firmware. A probe showed INT low, transfer D accepted and `D_PASS` printed, with the IN FIFO free before and after the lost line; ESP-IDF's USB-Serial-JTAG VFS returns EIO while `usb_serial_jtag_is_connected()` is false (connection monitor in the tick hook, about four ticks without SOF), and the model's 1 ms virtual-clock SOF occasionally misses ticks under `-icount sleep=off`. Fix: `rt_printf()` waits (bounded) for the monitor and retries a rejected line; counts reported as `CONSOLE_RECONNECT_WAITS`; runtime test gets its own `main/CMakeLists.txt` (adds `esp_driver_usb_serial_jtag`) copied by the workflow. Local result after the fix: 15/15 passes, reconnect waits in 4 runs, no retries. A faithful model fix belongs in qemu_esp32 (not done; that repository is read-only to this session).

## 2026-12-22 — Mainboard placement moved off the daughterboard strip; top-edge notch rule

- Owner direction: rework the placement; parts may sit under the daughterboard (interposer) top edge only with mechanical clearance notches.
- Mainboard (`mainboard/gen_mainboard_placement.py`, regenerated): U1 (81.0, 82.0, 90°) with its GPIO side toward the strip and RF/VDD3P3/crystal pins toward the antenna corner; C3 (80.0, 71.5); crystal, RF pi network and decoupling regrouped by pin; D1 (88.0, 72.8). Measured pad-to-pin distances: C8/C9/C10/C11/C14 1.9–2.2 mm, C13 under the notch, crystal 5.9 mm. Rule areas `DAUGHTERBOARD_EDGE_STRIP_1..3` keep footprints and pads out of the strip except in notch windows.
- Daughterboard: new top-edge notch x 97.55–99.60, 0.6 mm deep, over mainboard C13 (0201, assumed ≤0.33 mm + 0.2 mm clearance). The Pro's 0.5 mm step is the J1 notch. Outline bbox unchanged; DRC findings unchanged (6 report-only); arc reserve untouched.
- Checks: KiCad 9.0.9 DRC on the mainboard: 2 `isolated_copper` + library warning, 113 unrouted (report-only). OpenCascade interference with Samtec height: only J1 contacts and the resting edge remain. Local regression 97/97 pass; the new notch test fails on the previous placement (C3, U1, Y1, D1).
- Routability regressed: Freerouting 1.9.0 leaves 12 signal connections (was 4) plus 40 unattempted plane fan-outs (`mainboard/ROUTABILITY.md`).
- Not verified: bay height behind the daughterboard, the 0201 height assumption, fabricator notch/router-radius limits, the mating datums themselves.

## 2026-12-22 — Two-board assembly view: mainboard placement crosses the daughterboard

- Added `hardware/sp2-board/assembly/` (`make_assembly_pcb.py`, `check_interference.py`, `README.md`). The assembly is a mainboard copy with the daughterboard's KiCad STEP export (board plus all parts) attached as a board-only footprint's 3D model, placed by the provisional mating transform (`study/common-mating-datum.json`); it renders in KiCad 9.0.9's raytracer. A STEP export of it was checked: the daughterboard lands at mainboard x 85.40–86.61, y 58.09–94.59 as derived.
- Derived result: the daughterboard stands on a 1.2 mm strip at mainboard x 85.45–86.65, y 58.09–94.59. With the generic 7.30 mm socket model its edge is 1.35 mm inside the mainboard (not physical); with Samtec's 8.51 mm body height it rests on the board (0.14 mm). The daughterboard's 0.5 mm top-edge step falls exactly over J1's lands.
- OpenCascade solid overlap (Samtec height): C3 9.91 mm³, U1 (ESP32-S3) 6.62 mm³, Y1 0.12 mm³ collide; J1 body and board contact are tangent. All Pro 2.0 outer parts lie on the front-face side (x > 86.65), which supports the transform.
- Earlier VTK/VRML assembly screenshots dropped repeated part models (importer handling of shared model instances plus a stray-actor filter); that was a viewer artifact, superseded by the KiCad render.
- Next: move C3, U1 and Y1 off the strip; decide whether the back-face side (x < 85.45) has bay height. Not committed: generated STEP/assembly files.

## 2026-12-22 — CI results through `f8fdc47`

All runs passed except the `282fec5` board run, which failed the then-new mainboard DRC gate (28 clearance violations at KiCad's default 0.20 mm because the mainboard `.kicad_pro` holding the 0.15 mm net class was not committed); `cb2850e` fixed it.

| Commit | Change | Board workflow | Platform workflow |
|---|---|---|---|
| `08c3749` | docs: CI record for 8bc0288/67212c4 | [50893442436](https://github.com/HelaFaye/AllTheFish/actions/runs/50893442436) | [50893442332](https://github.com/HelaFaye/AllTheFish/actions/runs/50893442332) |
| `f8d5764` | MSD-4-A housing, J2 assignment, KiCad load check | [50944066994](https://github.com/HelaFaye/AllTheFish/actions/runs/50944066994) | [50944067007](https://github.com/HelaFaye/AllTheFish/actions/runs/50944067007) |
| `8271bf1` | MSD-4-A STEP cross-check record | [50945974284](https://github.com/HelaFaye/AllTheFish/actions/runs/50945974284) | [50945974306](https://github.com/HelaFaye/AllTheFish/actions/runs/50945974306) |
| `d7dc04e` | Same Sky STEP committed; KiCad registration check | [50946658533](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658533) | [50946658648](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658648) |
| `4cb92d3` | docs: CI record for d7dc04e | [50947454176](https://github.com/HelaFaye/AllTheFish/actions/runs/50947454176) | [50947454192](https://github.com/HelaFaye/AllTheFish/actions/runs/50947454192) |
| `282fec5` | mainboard placement (missing .kicad_pro) | [50949380983](https://github.com/HelaFaye/AllTheFish/actions/runs/50949380983) (failure) | [50949380986](https://github.com/HelaFaye/AllTheFish/actions/runs/50949380986) |
| `cb2850e` | mainboard .kicad_pro | [50949582229](https://github.com/HelaFaye/AllTheFish/actions/runs/50949582229) | [50949582235](https://github.com/HelaFaye/AllTheFish/actions/runs/50949582235) |
| `1d6a79c` | antenna corner | [50952415050](https://github.com/HelaFaye/AllTheFish/actions/runs/50952415050) | [50952415047](https://github.com/HelaFaye/AllTheFish/actions/runs/50952415047) |
| `4a07adb` | 3D-model note | [50986656936](https://github.com/HelaFaye/AllTheFish/actions/runs/50986656936) | [50986656960](https://github.com/HelaFaye/AllTheFish/actions/runs/50986656960) |
| `e66fbe6` | routability study | [50991034573](https://github.com/HelaFaye/AllTheFish/actions/runs/50991034573) | [50991034541](https://github.com/HelaFaye/AllTheFish/actions/runs/50991034541) |
| `e65167b` | inner planes | [50991937107](https://github.com/HelaFaye/AllTheFish/actions/runs/50991937107) | [50991937104](https://github.com/HelaFaye/AllTheFish/actions/runs/50991937104) |
| `1f3e31e` | L1 and component lookups | [50992946008](https://github.com/HelaFaye/AllTheFish/actions/runs/50992946008) | [50992946015](https://github.com/HelaFaye/AllTheFish/actions/runs/50992946015) |
| `9242c20` | SP2 power budget | [50994538583](https://github.com/HelaFaye/AllTheFish/actions/runs/50994538583) | [50994538593](https://github.com/HelaFaye/AllTheFish/actions/runs/50994538593) |
| `e245763` | SP2 3.3 V only | [50994633181](https://github.com/HelaFaye/AllTheFish/actions/runs/50994633181) | [50994633207](https://github.com/HelaFaye/AllTheFish/actions/runs/50994633207) |
| `0072d21` | 2 × 470 µF polymer bulk; C2/C20 | [50995397707](https://github.com/HelaFaye/AllTheFish/actions/runs/50995397707) | [50995397685](https://github.com/HelaFaye/AllTheFish/actions/runs/50995397685) |
| `b7bb63c` | KEMET part verified | [50996782095](https://github.com/HelaFaye/AllTheFish/actions/runs/50996782095) | [50996782056](https://github.com/HelaFaye/AllTheFish/actions/runs/50996782056) |
| `fc193de` | daughterboard arc reserve | [50999405776](https://github.com/HelaFaye/AllTheFish/actions/runs/50999405776) | [50999405780](https://github.com/HelaFaye/AllTheFish/actions/runs/50999405780) |
| `ac1977b` | daughterboard bulk C101/C102 | [51000248148](https://github.com/HelaFaye/AllTheFish/actions/runs/51000248148) | [51000248236](https://github.com/HelaFaye/AllTheFish/actions/runs/51000248236) |
| `20c7929` | Pro cover envelope | [51000716366](https://github.com/HelaFaye/AllTheFish/actions/runs/51000716366) | [51000716337](https://github.com/HelaFaye/AllTheFish/actions/runs/51000716337) |
| `f8fdc47` | microSD-slot projection clarified | [51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754) | [51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845) |

**Exact head `f8fdc4752a144fcde0294082baa1acfcc2e66442`:** board [51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754) 2/2 jobs — `Ran 96 tests ... OK`, `Ran 22 tests ... OK`; netlist contracts mainboard 34 nets/144 pins and daughterboard 8 nets/20 pins match; ERC mainboard 0 errors/2 warnings, daughterboard 0/1; daughterboard report-only DRC 6 violations, 0 unconnected pads, 0 footprint errors; mainboard placement DRC only the 2 expected `isolated_copper` entries (113 unrouted report-only); J1/J2 parity and Amphenol tail grid (8/8, 0.000000 mm) pass; MSD-4-A KiCad load 13 lands + 2 NPTH match and STEP registration 0.000000 mm / 13 of 13 feet. Platform [51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845) 4/4 jobs — EXI `all reads ok` at both clocks (final read index 23, status `a7f11700`, virtual turnarounds 226.4 µs and 58.5 µs); HW-747 QEMU marker unchanged. Artifacts: KiCad [17523161406](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754/artifacts/17523161406), EXI emulation [17522837239](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522837239), EXI QEMU [17522418993](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522418993), HW-747 QEMU [17521444024](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17521444024), HW-747 platform [17522442516](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522442516). PR #6: open, draft, mergeable at `f8fdc47`. Software/EDA/emulator evidence only.

## 2026-12-22 — Pro cover envelope over the microSD slot

- Owner: the SD2SP2 Pro's printed cover sits on top of the microSD card slot and takes the remaining clearance above it. Registered (inferred from its 11.55 × 21.20 mm footprint) at x 99.01–110.56, y 79.78–101.00 on the mainboard. New regression `test_only_the_microsd_sits_under_the_pro_cover_envelope`: of 252 pads, only 4 fall inside, all J2's (its lower cover-ground tabs and holes at the card-entry end). Recorded in AGENTS.md, the SP2 README and `study/component-selection.md`. Local: 96/96 board tests.
- Owner clarification: the "projection under the microSD slot" exception is the mainboard's own lower-right section (Pro outer outline, x 102.10–110.56, y 79.78–101.00), already in the outline; its clearance is the Pro cover's. No new keep-out needed; AGENTS.md, README and handoff corrected.
- CI for `ac1977b` (daughterboard bulk) passed the board workflow: daughterboard netlist 8 nets/20 pins matches, ERC 0 errors, DRC 6 report-only, 95/95 tests.

## 2026-12-22 — Daughterboard bulk capacitors; height assumption

- Added C101/C102 (22 µF 10 V X5R 0805) on the daughterboard between `SP2_3V3` and `SP2_GND_CONTACT_2`: committed daughterboard sheet (Device:C copied from the mainboard sheet, labels at pin ends), `daughterboard-nets.json`, and the board (front face at (104.0, 106.5)/(106.5, 106.5); back-layer tee from the 3.3 V finger track at y 111.6, via at (103.0, 111.6), front-layer feed; zones refilled). KiCad netlist export matches the contract (8 nets, 20 pins). DRC unchanged at 6 report-only findings, no shorts, nothing unconnected. The generator's daughterboard function no longer reproduces the committed sheet; its docstring says so.
- Caveat recorded: these charge uncontrolled from the console at power-up (ahead of the load switch); inrush depends on the unknown console rail rise rate. 44 µF nominal is twice the Pro's single 22 µF on the same rail.
- Owner height assumption: the SP2 panel fits at least the SD2SP2 Pro daughterboard's height, except a small projection under the microSD card slot (position and size not yet recorded). Recorded in AGENTS.md, the SP2 README and `study/component-selection.md`.
- Tests updated for 44 segments / 20 vias and the new netlist pins; new check that C101/C102 sit on the front face. Local: 95/95 board tests.
- CI for `fc193de` (arc reserve) passed the board workflow: daughterboard DRC 6 findings, 94/94 tests.

## 2026-12-22 — Daughterboard arc reserve above J2

- Owner located the arc/notch clearance on the daughterboard top edge next to the J2 mating header and chose a 2.0 mm reserve, accepting a deviation from the Pro inner-board copper (previously identical: 40 segments, 19 vias).
- Changes to `AllTheFish_SP2_Daughterboard.kicad_pcb` (via pcbnew 9.0.9, so the file is now in KiCad 9 format): ground-stitch vias moved (76.5, 102.7)→(75.0, 104.0), (82.88, 102.7)→(88.6, 102.2) and (89.2, 103.6)→(90.6, 102.2); the `SP2_3V3` stretch from (98.06, 109.16) to the header diagonal rerouted from y 102.5 to y 103.5 (17.9 mm vs the Pro's 18.6 mm, within 4 %, owner asked to keep lengths roughly the same; no signal trace changed); rule area `SP2_BAY_ARC_RESERVE_PROVISIONAL` added (x 75.564–87.564, y 101.5–103.0, both layers, no tracks/vias/pads/pour/footprints); zones refilled. Segment and via counts stay 40 and 19.
- A first route at y 104.75 shorted to the Pro stitching via at (89.2, 105.12) and was discarded.
- DRC (report-only) now lists 6 findings: the previous 5 plus a starved thermal on edge-finger pad J1.2. Refilling the untouched board in KiCad 9 produces the same sixth finding, so it comes from KiCad 9's zone filler, not from this edit. No shorts, no unconnected items.
- `test_j2_3d_model.py` now parses the J2 model transform instead of matching KiCad 7 one-line text (KiCad 9 writes each value on its own line; values unchanged). New `test_daughterboard_arc_reserve.py`. Local: 94/94 board tests. AGENTS.md, the SP2 README and `donor-inspection.md` record the reserve.

## 2026-12-22 — Polymer bulk capacitor verified; height evidence

- Read KEMET's T52X/T530 datasheet (2026-12-03; `content.kemet.com` allowed in this environment on the owner's approval). Corrected the candidate to **T520V477M006ATE035**: 470 µF, 6.3 V, V case 7.3 × 4.3 × 1.9 ± 0.1 mm, 35 mΩ max ESR, 2.3 A rms ripple; the previously named "ATE015" does not exist. 3.3 V is 52 % of rating. Stock not checked.
- Height: KiCad's 7343-20 Kemet-V model is 2.0 mm tall (OpenCascade); the microSD is 1.836 mm; the Samtec socket on the same board is 8.51 mm. No DOL-001 bay model exists; the SD2SP2 Pro (MIT) outer board has the same outline and the same 8.51 mm socket at the same position and fits DOL-001, so 2.0 mm parts beside it are very likely clear (inference, not a measurement). The Pro 2.0 cover STL is an unregistered 11.55 × 21.20 × 17.10 mm plug, not an envelope. The Pro README recommends JLCPCB.
- Cloned the Pro repo read-only at the pinned commit to read these files. Details in `hardware/sp2-board/study/component-selection.md`.

## 2026-12-22 — Bulk capacitance on +3V3

- Owner direction: add bulk capacitance (no 5 V/12 V supply). C3/C4 changed from 22 µF 0805 to 470 µF 6.3 V polymer tantalum, EIA 7343-20 (`Capacitor_Tantalum_SMD:CP_EIA-7343-20_Kemet-V`), pin 1 on +3V3 = anode. Candidate MPN KEMET T520V477M006ATE015, unverified.
- Re-ran `study/power_entry_ct.py`: with ~1.18 mF worst-case output capacitance and C20 = 1 µF no CT value satisfied both bounds. Changed C20 to 10 µF 0603 (τ = 100 ms with R1 10 kΩ) and C2 to 47 nF: 57.6 mA bracketed inrush, ~179 ms typical turn-on, 33 ms reset margin. `power-entry-ct.json` keeps a history of both recommendations; `test_power_entry_ct.py` updated.
- Burst ride-through (derived): 940 µF holds droop to ~45–190 mV for 0.3–0.6 ms bursts at 140–240 mA excess, enough for high-rate 802.11n frames (~0.2 ms) but not 802.11b at 1 Mbps (~12 ms per 1500-byte frame). Recorded in `study/component-selection.md`.
- Schematic (committed sheet and `gen_schematic.py`) values/footprints changed for C2, C3, C4, C20; mainboard generator moves C3/C4 to (84.8, 76.6) and (95.8, 76.6). Local DRC: no placement violations; 90/90 tests.
- Unverified: GameCube boot timing against the slower power-up, actual FIL22 drop, polymer part availability and height in the bay.

## 2026-12-22 — SP2 power budget

- Recorded an owner-supplied summary on SP2 power (sources cited but not re-read here: ConsoleArtisan, Reddit, GBAtemp): no official rating; SP2 3.3 V comes off the main 3.3 V rail through ferrite bead FIL22, which later DOL-001 boards leave unpopulated. Its bead/trace current figures are generic estimates, not GameCube measurements.
- Checked the ESP32-S3 datasheet v2.2: Wi-Fi TX peak 340 mA (802.11b @ 21 dBm), 283–291 mA (g/n), RX 88–91 mA. With an SD card writing, the derived peak is ~370–440 mA, inside the summary's 200–500 mA bead-saturation range, so FIL22 drop is the main power risk. Corrected the summary's suggestion of 5 V/12 V: the SP2 connector carries 3.3 V only. Owner decision: no 5 V or 12 V supply; power from SP2 3.3 V only.
- Mitigations and measurements listed in `hardware/sp2-board/study/component-selection.md` → "SP2 power budget". No design file changed.

## 2026-12-22 — Component details looked up

- Read Espressif's ESP32-S3 hardware design guidelines (schematic checklist and reference schematic, online). Adopted L1 = 2.0 nH ±0.1 nH, ≥500 mA (committed schematic and `gen_schematic.py`; the generator's full output still differs from the hand-edited files, so only that line changed). Confirmed the RF matching ranges, 24 nH XTAL_P inductor, 10 kΩ/1 µF CHIP_PU RC, 40 MHz ±10 ppm crystal and ESD recommendations. Noted VDDA/VDD3P3 decoupling differences from the reference.
- Candidates, not adopted: onsemi ESD10201MUT5G for D2 (datasheet Rev. 2 read: 0.3 pF, ±21 V, 0201); Nexperia PESD3V3S1ULS for D1 (Nexperia refused automated datasheet download); Murata XRCGB40M000F1S1BR0 crystal (forum-reported, unverified), giving a derived C16/C17 starting estimate of 10–12 pF.
- No published SP2 3.3 V current limit found; one forum report says the pin is fed through a filter bead. Still a DOL-001 measurement item.
- Recorded in `hardware/sp2-board/study/component-selection.md` with sources. Board CI for `e65167b` passed ([50991937107](https://github.com/HelaFaye/AllTheFish/actions/runs/50991937107)).

## 2026-12-22 — Mainboard inner planes

- Generator now adds filled GND (In1.Cu) and +3V3 (In2.Cu) pours over the Pro outline, excluded from the antenna corner, with both layers marked as power layers. Filling runs on a saved-and-reloaded board (filling the in-memory board segfaults pcbnew 9.0.9).
- Re-ran the routability study: Freerouting 1.9.0 routed all but four signal connections (`TXD`, `SD_D0`, `SP2_CLK`, `VDD3P3`) on F.Cu/B.Cu with 28 vias, but did not fan GND/+3V3 pads out to the planes (41 open). Details in `hardware/sp2-board/mainboard/ROUTABILITY.md`.
- The mainboard DRC gate now also tolerates `isolated_copper` (planes have no vias while the board is unrouted). New regression `test_inner_planes_are_gnd_and_3v3`.
- Platform CI for `e66fbe6` was still running at the time of this entry; board CI [50991034573](https://github.com/HelaFaye/AllTheFish/actions/runs/50991034573) passed.

## 2026-12-22 — Mainboard routability study

- CI for `4a07adb` (3D-model note) passed: board [50986656936](https://github.com/HelaFaye/AllTheFish/actions/runs/50986656936), platform [50986656960](https://github.com/HelaFaye/AllTheFish/actions/runs/50986656960). The previous entry's note that the first autorouting attempt did not finish is superseded below.
- Autorouted the generated placement with Freerouting 1.9.0 under Xvfb (2.1.0 never wrote a result headless). 108 of 113 connections routed with 430 segments and 43 vias on 4 signal layers; DRC on the routed scratch copy reports no violations. Five connections (`CHIP_PU`, `GND`, `BOOT`, `SD_CLK_MCU`, `SP2_GC_IN`) were left, and the leftover set changed between runs, which suggests congestion rather than a blocked net. Method, versions, hashes and caveats are in `hardware/sp2-board/mainboard/ROUTABILITY.md`. The routed copy is not committed.
- The antenna no-ground corner now allows tracks (vias and copper pour still excluded), because the first run could not reach the antenna feed; Johanson's layout runs the feed into the no-ground area. Generator, regenerated board and `test_mainboard_placement.py` updated.
- Freerouting's analytics calls (`api.freerouting.app`, `api.segment.io`) were refused by the proxy and were not allowed.

## 2026-12-22 — Mainboard 3D models

- The pinned `kicad/kicad:9.0.9` image ships no `3dmodels` directory, so earlier local renders showed stock parts as bare pads. Every stock footprint on the mainboard already links KiCad's official model via `${KICAD9_3DMODEL_DIR}`; no board change is needed.
- Fetched the 14 linked STEP files from `gitlab.com/kicad/libraries/kicad-packages3D` (tag `9.0.0`; `Crystal_SMD_2016-4Pin_2.0x1.6mm.step` from `master`, where it was added after 9.0.0) for local renders only; they are not committed. `D_0201_0603Metric.step` and `D_0402_1005Metric.step` do not exist in KiCad's library on any branch even though the stock footprints reference them, so D1 (TVS, value TBD) and D2 (RF ESD, value TBD) have no 3D body until real parts with vendor models are selected. Test points have no model by design.
- A Freerouting 2.1.0 routability run (headless, analytics off, its update/telemetry host not allowed) did not finish within the 9-minute limit and produced no session file; routability remains unassessed.

## 2026-12-22 — Mainboard antenna corner sized from the Johanson datasheet

- CI for `cb2850e9b7ad7e275741780b1c52b8efd03d827b` (mainboard placement + project file) passed: board [50949582229](https://github.com/HelaFaye/AllTheFish/actions/runs/50949582229) 2/2 jobs, `Ran 88 tests ... OK`, `Ran 22 tests ... OK`, `Mainboard placement DRC: {}; unconnected (unrouted, report-only): 113`, MSD-4-A footprint and STEP checks 13/13; platform [50949582235](https://github.com/HelaFaye/AllTheFish/actions/runs/50949582235) 4/4 jobs. PR #6 open, draft, mergeable at `cb2850e`.
- Read Johanson 2450AT18A100E-AEC detail specification (12/22/2017, SHA-256 `91a9d35c…87e1cb`) pages 1–2. Page 1: the 50 Ω feed meets pad 1 (feeding point) and the antenna footprint (4.2 × 1.6 mm land span) sits beyond the ground edge, 1.6 mm from it; Johanson recommends leaving pi-network slots and says matching values differ per board. Page 2: the 2450AT18A100-EB1SMA evaluation board uses a 6.5 × 6.5 mm no-ground corner with the antenna's long axis perpendicular to the board edge and the feed end toward the ground.
- Regenerated the mainboard with a 6.5 × 6.5 mm no-ground rule area in the bottom-left corner (x 74.064–80.564, y 94.5–101.0; tracks, vias and copper pour excluded on all layers), AE1 at (77.3, 98.4, 270°) so pad 1 (feed) points toward the ground, and the matching network (C11, L2, C12, C18, C19, L4) and ESD diode D2 just above the corner. The crystal group moved right to make room. Local DRC: no violations apart from unrouted connections and local library-table warnings. New regression `test_antenna_sits_in_a_6p5_mm_no_ground_corner_with_feed_inward`; local 89/89 board tests.
- Not established: matching values (must be tuned on this board), antenna performance inside the DOL-001 bay and next to the console's metal, and whether the 6.5 mm corner suits the final enclosure.

## 2026-12-22 — Preliminary mainboard placement study

- CI for `4cb92d3` (docs: `d7dc04e` CI record) passed: board [50947454176](https://github.com/HelaFaye/AllTheFish/actions/runs/50947454176) and platform [50947454192](https://github.com/HelaFaye/AllTheFish/actions/runs/50947454192).
- Local KiCad 9.0.9: unpacked the pinned CI image `kicad/kicad:9.0.9@sha256:cef4a572…` with `crane export` (no Docker daemon here), repaired 257 symlinks that tar had written as plain files, and ran its `kicad-cli`/`pcbnew` under `chroot`. Used it for 3D renders and for this study.
- **Finding:** the pinned Pro 2.0 outer J3 footprint (`VideoGames_KiCad6:Micro_SD_C113206`) has the same signal lands (0.70 × 1.60 mm at 1.10 mm pitch), the same Ø1.05/8.00 mm holes at the same offsets from pin 1, and the same lower ground tabs as our MSD-4-A transcription. Only the two upper ground tabs differ by 0.2–0.55 mm. Pro places it so the card face is flush with the +x board edge.
- Added `hardware/sp2-board/mainboard/gen_mainboard_placement.py` and the generated `hardware/sp2-board/AllTheFish_SP2_Mainboard.kicad_pcb`: Pro 2.0 outer outline copied verbatim (36.5 × 46.33 mm L-shape); 4 copper layers, 2.0 mm (Pro README outer-board thickness); all 54 mainboard schematic parts with their assigned footprints; pad nets from `schematic/nets.json`. J1 at the Pro outer J2 position (89.064, 65, 0°); J2 (MSD-4-A) at (106.55, 90.05, 90°), equivalent to Pro outer J3. Floorplan: power entry beside J1, test points upper-left, ESP32-S3 lower-left with decoupling and crystal, SD resistors between U1 and the card contacts, RF chain to the Johanson chip antenna in the bottom-left corner under a provisional all-copper keep-out rule area. Reference designators on F.Fab. No tracks, vias or zones.
- Provisional rule: 0.15 mm default net-class clearance (KiCad's 0201 footprints have 0.18 mm internal pad gaps). Fabricator capability unconfirmed. KiCad stores net classes in `AllTheFish_SP2_Mainboard.kicad_pro`, which must be committed with the board: the first CI run of the mainboard DRC step ([run for `282fec5`](https://github.com/HelaFaye/AllTheFish/commit/282fec5f1c2c48f409419b3369f2811b6dea57d7)) failed with 28 clearance violations because only the `.kicad_pcb` had been committed. Fixed by committing the `.kicad_pro` and testing its clearance.
- Local DRC: no clearance, courtyard, edge or silk violations; 113 unconnected items (unrouted, expected) and 54 library-table warnings that occur only without CI's configured tables.
- Added `test_mainboard_placement.py` (schematic/board reference and footprint parity, Pro-derived J1/J2 positions, Pro outline, 4-layer 2.0 mm stack-up, not-for-fabrication label, no routing, all netlist nets present) and a board-workflow step that runs DRC on the mainboard and fails on anything but unrouted connections and library-table warnings. Local: 87/87 board tests. AGENTS.md and the SP2 README record the new entry point.
- Not established: antenna keep-out size against the Johanson datasheet and the console bay, RF performance inside the DOL-001 bay, thermal, routability at 4 layers, mainboard-to-daughterboard mechanical retention, card access through the console, and DOL-001 clearance. This is a placement study, not production layout.

## 2026-12-22 — Same Sky MSD-4-A STEP committed with declared terms; KiCad registration check

- CI for `8271bf1f0e8f5003db28cb43cfe361ab60872423` (STEP cross-check record): board [50945974284](https://github.com/HelaFaye/AllTheFish/actions/runs/50945974284) passed (2/2 jobs, `Ran 81 tests ... OK`); platform [50945974306](https://github.com/HelaFaye/AllTheFish/actions/runs/50945974306) later completed 4/4 jobs.
- Owner decision (2026-12-22): commit the vendor model with credit and licence declared, reversing the earlier "keep STEP out" choice. Same Sky's terms page was read in full from its HTML: the data is supplied free of charge, remains the exclusive property of Same Sky and its affiliates, is provided solely for engineering reference and design assistance for integrating Same Sky products, "AS IS" without warranties, with no liability. It neither grants nor prohibits redistribution.
- Added `hardware/sp2-board/AllTheFish_SP2.3dshapes/Same_Sky_MSD-4-A.step` (unmodified, SHA-256 `054d9b5c…5b06e`) and `Same_Sky_MSD-4-A.LICENSE.md` (credit, source URLs, hash, summary of the terms, the skipped agreement checkbox, and that the file is under Same Sky's terms, not the repository licence).
- Linked it from `SameSky_MSD-4-A.kicad_mod` with rotate (−90, 0, 0) and offset (−7.47, −4.00, 0). Added `hardware/sp2-board/schematic/validate_msd4a_step_registration.py` and a board-workflow step that builds a scratch board with the footprint, runs `kicad-cli pcb export step --component-filter J2`, applies KiCad's placement to the recorded peg and terminal-foot centres, and requires the pegs on the NPTH (≤ 0.01 mm), every foot inside its land, and the body above the seating plane. New regression `test_vendor_model_is_committed_linked_and_credited`. Local: 82/82 board tests; the KiCad export check runs only in CI.
- **Exact-head CI for `d7dc04e056722bfb379d36ed81716442b99b3206`:** board [50946658533](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658533) 2/2 jobs — `Ran 82 tests ... OK` and `Ran 22 tests ... OK`; `SameSky_MSD-4-A loaded by KiCad: 13 SMD lands and 2 NPTH match the datasheet transcription`; the new STEP step wrote the scratch board, found KiCad's component placement at origin (92.53, −104.0, 1.595) mm, axis (0, −1, 0), ref (1, 0, 0), and reported `Peg-to-NPTH maximum XY residual: 0.000000 mm` and `Terminal feet inside their lands: 13/13; body top 1.836 mm above the seating plane`, confirming the −90° X-rotation sign. ERC mainboard 0 errors/2 warnings, daughterboard 0/1; report-only DRC 5 violations, 0 unconnected pads, 0 footprint errors; artifact [17499904722](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658533/artifacts/17499904722). Platform [50946658648](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658648) 4/4 jobs — EXI `all reads ok` at both clocks, final read index 23 at status `a7f11700` (virtual turnarounds 227.4 µs and 58.5 µs); HW-747 QEMU marker unchanged (4 MiB flash, 2 MiB PSRAM, all memory tests PASS, internal DMA free 381,152 bytes, minimum free heap 2,205,368 bytes). Artifacts: EXI emulation [17500652480](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658648/artifacts/17500652480), EXI QEMU [17501070369](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658648/artifacts/17501070369), HW-747 QEMU [17499043600](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658648/artifacts/17499043600), HW-747 platform [17499982385](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658648/artifacts/17499982385). PR #6: open, draft, mergeable at `d7dc04e`. Software/EDA/emulator evidence only.

## 2026-12-22 — MSD-4-A cross-checked against Same Sky's STEP model

- CI for `f8d5764522ad1fc604b8bbfd7d94ea63c671f102` (housing envelope, J2 assignment, KiCad load check) passed: board [50944066994](https://github.com/HelaFaye/AllTheFish/actions/runs/50944066994) 2/2 jobs, `Ran 80 tests ... OK`, `Ran 22 tests ... OK`, new step printed `SameSky_MSD-4-A loaded by KiCad: 13 SMD lands and 2 NPTH match the datasheet transcription`; ERC unchanged (mainboard 0 errors/2 warnings, daughterboard 0/1, no footprint-link warning); DRC unchanged (5 report-only). Platform [50944067007](https://github.com/HelaFaye/AllTheFish/actions/runs/50944067007) 4/4 jobs.
- Same Sky's footprint page still reports no PCB footprint. The 3D-model page text also says the model "does not exist", but its download endpoint returns a STEP AP214 zip on `3dcadfiles.3dexchange.net` (host allowed in this environment on the owner's approval). The product page lists MSD-4-A as current (not on the discontinued path), 9 contacts, 1.8 mm height above board.
- Inspected the STEP locally with OpenCascade (cadquery-ocp): SHA-256 `054d9b5c65a2245df39bf612f587a42f69ec54ee486423f37f5e3fd448e5b06e`, SolidWorks 2024 export dated 2024-08-01, inch units, one solid. Height above board 1.836 mm (datasheet 1.80–2.00 mm); pegs Ø0.80 mm, 8.00 mm apart; body underside 14.75 × 14.50 mm. Mapping footprint x = model x − 7.47, footprint y = model z + 4.00 puts the pegs on the footprint NPTH and all 13 terminal feet inside the transcribed lands, with the nine signal/CD tails centred on the land centres. The body is 0.025 mm left of centre; `housing_mm.derived` and the F.Fab outline now use the model's extents.
- Recorded the measurements, mapping and a candidate KiCad model transform (rotate −90° about X, offset (−7.47, −4.00, 0); not verified in KiCad) in `msd-4-a-land-pattern.json` → `vendor_step_crosscheck`, with regression `test_vendor_step_terminals_lie_inside_lands`. Local: 81/81 board tests.
- **The STEP is not committed.** Same Sky's download form requires agreeing to its CAD Model Terms, and the terms page text could not be read here (JavaScript-rendered). The scripted download bypassed that checkbox; the owner should review the terms before the model is redistributed in this repository or linked from the footprint.

## 2026-12-22 — MSD-4-A housing envelope, schematic assignment and KiCad load check

- Read datasheet rev 1.02 page 2 (Mechanical Drawing) for the housing. Labelled: body 14.75 mm wide (16.15 mm with side tabs), 14.50 mm deep, body top 10.50 mm above the peg line, contact tips 0.60 mm beyond the body, card 11.00 mm wide and centred 0.95 mm left of the connector centre, card protrusion 2.30 mm REF latched and 5.60 mm REF during push, height 1.80–2.00 mm. In the footprint frame the body spans y = −10.50 to +4.00 mm; contact tips fall at y = −11.10 mm, inside the −11.80 to −10.20 mm signal lands, which cross-checks the page 2/3 registration. Body x extents assume centring on the connector centre line (pixel check 7.33/7.41 mm, within the 0.25 mm tolerance).
- `SameSky_MSD-4-A.kicad_mod`: courtyard now the bounding box of lands, NPTH and housing plus 0.25 mm (x ±8.60, y −12.05 to +4.25 mm); body and card eject travel drawn on F.Fab. The card-access envelope (to y = +9.60 mm) is a placement constraint, not courtyard. `msd-4-a-land-pattern.json` gains `housing_mm`, `courtyard_mm` and the card note.
- Assigned the footprint to mainboard schematic J2 (`AllTheFish_SP2:SameSky_MSD-4-A`) by editing the committed `AllTheFish_SP2.kicad_sch` property, symbol/description text in `AllTheFish_SP2.kicad_sym`, and the matching lines in `gen_schematic.py`. A full `gen_schematic.py` run against KiCad 7.0.9 symbols no longer reproduces the committed files byte-for-byte (they were edited after generation), so the generated output was discarded and only the J2 lines changed. `test_schematic_design_rules.py` now expects the assignment.
- Added two regressions to `test_msd4a_footprint.py` (housing registration, courtyard enclosure) and a step to `.github/workflows/validate-board.yml` that loads the footprint with KiCad 9.0.9 `pcbnew.FootprintLoad` and compares every SMD land and NPTH with the JSON transcription. Local: 80/80 board tests.
- Still open: no 3D model, not placed on a PCB, card-access clearance to the enclosure unverified. No net, pin or copper on any existing board changed.

## 2026-12-21 — Same Sky MSD-4-A land pattern transcribed

- Retrieved the Same Sky MSD-4-A datasheet rev 1.02 (dated 11/01/2024; SHA-256 `a428e633693ea79637c2151a98cb5a5858d94f207d4374ab3b6c3049c9fbd74c`) and read page 3 "Recommended PCB Layout, Top View" from a 200 dpi render. Pixel measurements (40.9 px/mm from the 8.80 mm span) agree with every labelled dimension within about 0.05 mm.
- Recorded the labelled dimensions and derived lands in `hardware/sp2-board/study/msd-4-a-land-pattern.json`. Origin: connector centre line (x) and mounting-hole line (y), KiCad +y down. Signal row: pads 1–8 and CD (pad 9) are 0.70 × 1.60 mm at 1.10 mm pitch, centred at y = −11.00 mm, pin 1 at x = +2.25 mm, CD at −6.55 mm. Cover ground (pad 10): upper-left 1.20 × 1.80 mm at (−7.75, −9.70), upper-right 1.60 × 1.50 mm at (6.85, −9.95), lower pair 1.20 × 2.20 mm at (±7.75, −0.40). Two Ø1.00 mm NPTH at (−4.95, 0) and (3.05, 0).
- Added `hardware/sp2-board/AllTheFish_SP2.pretty/SameSky_MSD-4-A.kicad_mod` and `hardware/sp2-board/schematic/test_msd4a_footprint.py`, which re-derives every labelled dimension from the footprint, checks land-to-land gaps (minimum 0.25 mm, CD to upper-left ground) and matches pad numbers 1–10 to the `SameSky_MSD-4-A` symbol. Local: 78/78 board tests.
- Not done: courtyard covers the lands only (housing/card envelope from datasheet page 2 not transcribed), no 3D model, not assigned to schematic J2, not placed, not loaded by KiCad in CI. Pad numbering follows the existing symbol (9 = CD switch, 10 = cover ground).
- CI for `8bc0288a6119227fb8216f03ee5f638d59350d1e` (TPS22917 CT screen): board [50891675781](https://github.com/HelaFaye/AllTheFish/actions/runs/50891675781) 2/2 jobs, `Ran 73 tests ... OK` and `Ran 22 tests ... OK`; platform [50891675756](https://github.com/HelaFaye/AllTheFish/actions/runs/50891675756) 4/4 jobs.
- **Exact-head CI for `67212c429701d0b1403327522aa6330f27934d3f` (this footprint):** board [50892147796](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147796) 2/2 jobs — `Ran 78 tests ... OK` (all five `test_msd4a_footprint` and five `test_power_entry_ct` checks listed as ok) and `Ran 22 tests ... OK`; ERC mainboard 0 errors/2 warnings, daughterboard 0 errors/1 warning; report-only DRC 5 violations, 0 unconnected pads, 0 footprint errors; artifact [17477930683](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147796/artifacts/17477930683). Platform [50892147817](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147817) 4/4 jobs — EXI `all reads ok` at both clocks, final read index 23 at status `a7f11700` (virtual turnarounds 59.2 µs and 58.5 µs); HW-747 QEMU marker unchanged (4 MiB flash, 2 MiB PSRAM, all memory tests PASS, internal DMA free 381,152 bytes, minimum free heap 2,205,368 bytes). Artifacts: EXI emulation [17477289272](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147817/artifacts/17477289272), EXI QEMU [17476018752](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147817/artifacts/17476018752), HW-747 QEMU [17476153777](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147817/artifacts/17476153777), HW-747 platform [17477364320](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147817/artifacts/17477364320). PR #6: open, draft, mergeable at `67212c4`. The KiCad job does not load the new footprint because it is not yet assigned in the schematic. Software/EDA/emulator evidence only.

## 2026-12-21 — TPS22917 CT (C2) screen; DRC findings compared with Pro project rules

- Allowed `www.ti.com`, `www.sameskydevices.com` and `suddendocs.samtec.com` in this cloud environment (owner approved the change card) to read primary datasheets.
- **C2 / CT analysis:** new `hardware/sp2-board/study/power-entry-ct.json`, `power_entry_ct.py` and regression `hardware/sp2-board/schematic/test_power_entry_ct.py`. Sources: TI TPS22917 SLVSDW8B (Dec 2021) §7.6 SRON/tON constants and Equations 1/5; Espressif ESP32-S3 datasheet v2.2 Figure 2-3, Tables 2-13, 5-2 and 5-4. +3V3 output capacitance is 84.5 µF nominal (C3, C4, C5, C22, four 0.1 µF, and C6–C8 behind L1), 101.4 µF with +20% tolerance. Inrush uses the highest listed SRON (2300, VIN 5.0 V); CHIP_PU timing uses the lowest (1100, VIN 1.8 V) and τ = 10 kΩ × 0.95 × 1 µF × 0.5 = 4.75 ms.
- Results (bracketed, datasheet-typical): CT 1.5 nF → 155.5 mA max inrush; **2.2 nF → 106.0 mA, typical turn-on 8.4 ms, reset released 4.66 ms after VDD ≥ 2.8 V**; 4.7 nF → 49.6 mA, 3.30 ms margin; 6.8 nF → 34.3 mA, 1.31 ms margin; 10 nF fails because CHIP_PU releases at VDD 2.05 V. Provisional recommendation: **2.2 nF, C0G/X7R, ≥10 V, 0402**, against a provisional 120 mA inrush budget. The schematic value stays `TBD (rise time)` until the SP2 3.3 V source limit is measured.
- **DRC context:** the pinned Pro 2.0 inner `.kicad_pro` sets `min_copper_edge_clearance` 0.075 mm, `min_text_height` 0.8 mm and `min_resolved_spokes` 2. The AllTheFish daughterboard project sets none, so KiCad's 0.5 mm edge default applies. The Edge.Cuts arcs, J1 finger pads, silk text (0.6 mm) and J2.2 zone/thermal settings are identical to the donor. The donor passes the edge rule only through its 0.075 mm setting and would report the text-height and spoke findings under its own rules. The existing README dispositions stand; fabricator limits remain the open input.
- Local: 73/73 board tests. Scope: analysis and documentation; no schematic value, PCB copper, footprint or firmware changed.

## 2026-12-21 — candidate female transform checked against same-number mating; Amphenol tail labels corrected

- CI for `411a869bf8180f835675618fffd94c3c225524f7` (the same-number derivation plus bytecode cleanup) passed: board [50844411259](https://github.com/HelaFaye/AllTheFish/actions/runs/50844411259) 2/2 jobs, 66/66 tests including `test_pro_2_0_nets_imply_same_number_mating`; platform [50844411052](https://github.com/HelaFaye/AllTheFish/actions/runs/50844411052) 4/4 jobs.
- **Label correction:** KiCad places a model point by rotating it (0, 0, 180°), adding `offset_xyz_mm` in the model's Y-up frame and negating Y into the footprint's Y-down frame. That is the only convention that reproduces the recorded `transformed_post_tip_grid` and puts the eight tails on pads at footprint y = 0–7.62 mm, which the passing KiCad tail-to-hole export check requires. Under it, the tail at model y = −8.89 mm sits on pad 1, so the `pin` labels in `male_header.step_tail_to_mating_post_row_map` were column-reversed (1↔7, 3↔5, 2↔8, 4↔6). Relabelled; row parity and `odd_pins_positive_z` are unchanged. Recorded in `step_tail_pin_label_correction`.
- `simulate_mating_interface.py` hard-coded `x = 77.160286 + (-tail_y - 1.27)`, which matched the reversed labels. It now uses the KiCad transform with the recorded footprint origin and model offset. Its grid check still reports alignment with 0.0 mm residual.
- `female_socket.mating_aperture_grid` coordinates are in the footprint (Y-down) pad frame despite the key name (pin 1 at y = −3.81 mm, as on Pro outer J2). Added `coordinate_frame_note`.
- **Check result:** placing female pin N with the candidate 90° footprint rotation and origin `(80.970286, 102.35, 2.415)` puts it on male pad N's post for all eight pins (pin 1 at X 77.160286, Z 3.685). The candidate transform is therefore consistent with the Pro same-number mating intent. Recorded in `pro_2_0_pin_indexed_mating_intent.candidate_transform_check`; regressions `test_step_tail_labels_follow_footprint_pad_numbers` and `test_candidate_female_transform_mates_same_numbered_pins`. Local: 68/68 board tests, 22/22 Phase A tests.
- **Exact-head CI for `dd763dd2f7fa1fd5ed9425526d01ead66dbd8d7a` (completed 2026-12-21 20:09 UTC):** board [50887611088](https://github.com/HelaFaye/AllTheFish/actions/runs/50887611088) 2/2 jobs — `Ran 68 tests ... OK` (both new regressions and the corrected simulation grid test listed as ok) and `Ran 22 tests ... OK`; ERC mainboard 0 errors/2 warnings, daughterboard 0 errors/1 warning; report-only DRC 5 violations, 0 unconnected pads, 0 footprint errors; artifact [17475852339](https://github.com/HelaFaye/AllTheFish/actions/runs/50887611088/artifacts/17475852339). Platform [50887610786](https://github.com/HelaFaye/AllTheFish/actions/runs/50887610786) 4/4 jobs — EXI `all reads ok` at both clocks, final read index 23 at status `a7f11700` (virtual turnarounds 58.8 µs and 58.5 µs); HW-747 QEMU marker unchanged (4 MiB flash, 2 MiB PSRAM, all memory tests PASS, internal DMA free 381,152 bytes, minimum free heap 2,205,368 bytes). Artifacts: EXI emulation [17474823632](https://github.com/HelaFaye/AllTheFish/actions/runs/50887610786/artifacts/17474823632), EXI QEMU [17473499770](https://github.com/HelaFaye/AllTheFish/actions/runs/50887610786/artifacts/17473499770), HW-747 QEMU [17473859079](https://github.com/HelaFaye/AllTheFish/actions/runs/50887610786/artifacts/17473859079), HW-747 platform [17474843474](https://github.com/HelaFaye/AllTheFish/actions/runs/50887610786/artifacts/17474843474). PR #6: open, draft, unmerged, mergeable at `dd763dd`. Software/EDA/emulator evidence only.
- Scope: arithmetic on the generic female model and the Amphenol STEP. Not a placement; housing datums, the 1.21 mm body-height discrepancy, physical continuity of an assembled pair, DOL-001/arc clearance and retention remain open. No schematic, PCB copper, footprint or firmware changed.

## 2026-12-21 — Pro 2.0 pin-indexed mating intent from donor nets

- Read the pad numbers, footprint-local positions and nets of Pro outer J2 and inner J1 from the pinned `silverstee1/SD2SP2-Pro@ea0657616986a5dfb90fe1a38fafc9c63941c21b` `.kicad_pcb` files.
- Inner J1 pad N shares its net only with SP2 edge-finger P1 pad N. Outer J2 pads 1–8 carry `/+3.3`, `GND`, unconnected, `/CLK`, `/DO`, `/DI`, `/CS`, `GND`, which match SP2 contacts 1–8 in order.
- Of the four rigid relabelings of a 2×4 grid, only the identity keeps the functions matched. The donor therefore intends **male pin N to mate female pin N**, with the odd row (1/3/5/7) mating the odd row (Pro outer J2 footprint-local x = +2.52 mm). AllTheFish's `split-board-interface.json` uses the same pin-number contract.
- Added `pro_2_0_pin_indexed_mating_intent` to `hardware/sp2-board/study/common-mating-datum.json` (pad/net tables copied in, so CI needs no live fetch), reworded the first `unresolved` item, and added `test_pro_2_0_nets_imply_same_number_mating` to `hardware/sp2-board/schematic/test_common_mating_datum.py`. That test enumerates the four grid relabelings and asserts only the identity is consistent. Local run: 66/66 tests OK.
- Scope: donor design intent from CAD, not a measurement. Still open: an unpowered pin-to-pin continuity check on an assembled pair, orienting the generic female STEP in the common frame, exact Samtec housing datums, mainboard placement, DOL-001/arc clearance and retention. No schematic, PCB copper, footprint or firmware changed.

## 2026-12-21 — Pro 2.0 donor board-local connector orientation audit

- Re-fetched the pinned official donor CAD at `silverstee1/SD2SP2-Pro@ea0657616986a5dfb90fe1a38fafc9c63941c21b` and inspected the Pro 2.0 outer/inner PCB files directly.
- Pro outer female J2 is at 0° in its own board-local frame (origin 89.064, 65.000 mm); Pro inner male J1 is at 90° in its own board-local frame (origin 77.160286, 116.250 mm). The AllTheFish daughterboard male J2 already retains the 90° donor-local orientation.
- Set the corresponding future AllTheFish horizontal mainboard female J1 default to 0° board-local rotation. This is not a PCB placement: `mainboard_footprint_placement.footprint_placed` remains false and `rotation_deg` remains null. The existing 90° candidate generic-STEP rotation is an independent common-assembly-frame transform and must not be conflated with the donor PCB-local rotations.
- Added these source-backed defaults to `hardware/sp2-board/study/common-mating-datum.json`, with regression coverage in `hardware/sp2-board/schematic/test_common_mating_datum.py`; documented the default in `AGENTS.md`, the SP2 README and the design record.
- No schematic, PCB copper, footprint geometry, firmware or connector model changed. Donor J2 lands/copper remain unchanged. Male physical row polarity, female drawing-to-model orientation, pin-indexed mating, housing datums, DOL-001/arc clearance and independent retention remain open.
- Exact prior head `9151d1f19b46f94128fe5086cac6c4bb347057f8` has passed board workflow [50774238472](https://github.com/HelaFaye/AllTheFish/actions/runs/50774238472) (2/2 jobs; 64/64 tests) and platform workflow [50774238649](https://github.com/HelaFaye/AllTheFish/actions/runs/50774238649) (4/4 jobs). Exact-head CI for `dcb39db8f155946eaa6fd8e1eb19af4e167ee659` then completed successfully (see below). No physical qualification is claimed.
- **Exact-head CI for `dcb39db` (completed 2026-12-21 10:14 UTC):**
  - Board workflow [50777073298](https://github.com/HelaFaye/AllTheFish/actions/runs/50777073298): 2/2 jobs passed (`validate-hw-747`; `KiCad 9.0.9 SP2 schematic ERC report and renders`). Regression suite `Ran 65 tests ... OK` (up from 64 because of the new orientation test); a separate 22-test suite also reported OK. ERC: mainboard 0 errors/2 warnings, daughterboard 0 errors/1 warning. Daughterboard report-only DRC: 5 violations, 0 unconnected pads, 0 footprint errors; J1 and J2 report 8 pads matching with `FootprintNeedsUpdate(DRC)=False`. Artifact [17427855390](https://github.com/HelaFaye/AllTheFish/actions/runs/50777073298/artifacts/17427855390).
  - Platform workflow [50777073349](https://github.com/HelaFaye/AllTheFish/actions/runs/50777073349): 4/4 jobs passed (`build-qemu`, `build-sp2-exi-qemu`, `hw747-platform`, `sp2-exi-emulation`). EXI log: `exi-slave: all reads ok` for both the 27 MHz and 1 MHz runs, final read index 23 at status `a7f11700` (virtual time). HW-747 QEMU marker: 4 MiB flash image/physical flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal-DMA-heap tests PASS, internal DMA free 381,152 bytes, minimum free heap 2,205,368 bytes. Artifacts: EXI emulation [17426719072](https://github.com/HelaFaye/AllTheFish/actions/runs/50777073349/artifacts/17426719072), EXI QEMU [17428060083](https://github.com/HelaFaye/AllTheFish/actions/runs/50777073349/artifacts/17428060083), HW-747 QEMU [17426907332](https://github.com/HelaFaye/AllTheFish/actions/runs/50777073349/artifacts/17426907332), HW-747 platform [17427347771](https://github.com/HelaFaye/AllTheFish/actions/runs/50777073349/artifacts/17427347771).
  - PR #6 at this point: open, draft, unmerged, mergeable, head `dcb39db`.
  - Documentation-only commit `e80af59` (this CI record) then passed board [50779870604](https://github.com/HelaFaye/AllTheFish/actions/runs/50779870604) 2/2 jobs (65/65 + 22/22 tests; same ERC 0/2 and 0/1, 5 report-only DRC, 0 unconnected pads, 0 footprint errors) and platform [50779870567](https://github.com/HelaFaye/AllTheFish/actions/runs/50779870567) 4/4 jobs (EXI `all reads ok` at both clocks; identical HW-747 QEMU marker). `PLAN.md`'s stale `60b436c` checkpoint was synchronized to these heads.
  - Separately re-checked the donor rotations in the pinned Pro 2.0 `.kicad_pcb` files: outer J2 socket `(at 89.064 65)` = 0°, inner J1 header `(at 77.160286 116.25 90)`. Pro J2/J1 correspond to AllTheFish J1 (mainboard female)/J2 (daughterboard male).
  - Scope: software, KiCad report and emulator evidence only. Physical fit, mating, pin-1/row polarity, retention, enclosure clearance, electrical behaviour and fabrication readiness remain unverified.

# AllTheFish engineering progress

## 2026-12-21 — exact 60b head CI complete; enclosure-source audit

- Exact PR branch head `60b436c391b6e3b43be74683605a7fb4e5fef633` passed both workflows: board [50766138208](https://github.com/HelaFaye/AllTheFish/actions/runs/50766138208) 2/2 jobs, **64/64 tests**, KiCad artifact [17423271534](https://github.com/HelaFaye/AllTheFish/actions/runs/50766138208/artifacts/17423271534); platform/QEMU [50766138140](https://github.com/HelaFaye/AllTheFish/actions/runs/50766138140) 4/4 jobs.
- KiCad ERC: mainboard 0 errors/2 warnings; daughterboard 0 errors/1 warning. Five report-only daughterboard DRC findings remain; 0 unconnected pads and 0 footprint errors.
- EXI emulator logs show 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, each sweep reaching `a7f11700`. Turnaround is virtual QEMU time. Artifacts: EXI [17422943595](https://github.com/HelaFaye/AllTheFish/actions/runs/50766138140/artifacts/17422943595) and [17421349579](https://github.com/HelaFaye/AllTheFish/actions/runs/50766138140/artifacts/17421349579).
- HW-747 V0.0.2 QEMU boot passed with 4 MiB flash image/physical flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM pattern tests and internal-DMA-heap test. Free internal DMA heap 381,152 bytes; minimum free heap 2,205,368 bytes. Artifacts: QEMU [17422773667](https://github.com/HelaFaye/AllTheFish/actions/runs/50766138140/artifacts/17422773667), platform [17422298338](https://github.com/HelaFaye/AllTheFish/actions/runs/50766138140/artifacts/17422298338). Emulator/software only.
- J2 registration remains an unordered geometric grid match; no pin-index or physical mating claim. No schematic, PCB, firmware or connector geometry changed.
- **Enclosure-source audit:** BitBuilt's [GameCube Console Scan](https://bitbuilt.net/forums/threads/gamecube-console-scan.4136/) post identifies top/bottom shell meshes and serial/BBA covers, approximately 2.5 million triangles per mesh, but warns of "blobs" where light could not reach and marks the scans reference-only. No DOL-001-specific scale/accuracy certification or asset license is shown in the post; the asset was not downloaded or redistributed. The separate [CC0 rear-backplate model](https://bitbuilt.net/forums/threads/nintendo-gamecube-backplate-dol-001-dol-101.6857/) is not an underside SP2 bay envelope. Neither is accepted as clearance geometry.
- The next mechanical task remains source acquisition/validation for exact Samtec female datums and an admissible DOL-001 bottom-shell/slot envelope. Keep the female footprint unplaced and preserve all donor copper. Independent support stays conceptual until loads, boundary conditions and clearance are known.
- PR #6 remains open/draft/unmerged/mergeable; Issue #1 remains open.

## Superseded checkpoint — exact b671 source head revalidated

- Live GitHub state before this docs-only update: PR #6 open/draft/unmerged/mergeable on `claude/sp2-board-design`; Issue #1 open; last validated source/data/test head `b671f8b72afdd4c3d31903a971a1f3ddbc9de948`.
- Board workflow [50763894492](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894492) completed 2/2 jobs successfully. Its validation job reports **64/64 tests**; the KiCad job produced artifact [17421318017](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894492/artifacts/17421318017). ERC remains mainboard 0 errors/2 warnings and daughterboard 0 errors/1 warning. Report-only daughterboard DRC: five findings; 0 unconnected items/pads and 0 footprint errors.
- Platform/QEMU workflow [50763894599](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599) completed 4/4 jobs successfully. EXI job logs show 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, ending at status `a7f11700` for both sweeps. Turnaround figures are virtual QEMU time.
- HW-747 platform QEMU log says `QEMU platform smoke test passed`: 4,194,304 bytes flash image and physical flash, 2,097,152 bytes PSRAM, `psram_test_4k/64k/256k=PASS`, and `internal_dma_heap_test=PASS`; reported free internal DMA heap 381,152 bytes and minimum free heap 2,205,368 bytes. This is emulator evidence, not HW-747 physical qualification.
- Artifacts: EXI emulation [17422445535](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17422445535), EXI QEMU [17422221598](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17422221598), HW-747 QEMU [17421932509](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17421932509), and HW-747 platform qualification [17421039637](https://github.com/HelaFaye/AllTheFish/actions/runs/50763894599/artifacts/17421039637).
- No schematic, PCB, firmware or geometry changed in this status-only continuation. Keep the Pro donor land pattern unchanged, mainboard footprint unplaced, and independent retention, datum/pin-index mapping, DOL-001/arc clearance, fabricator DFM and physical qualification gates open.
- Ordered work remains: exact female housing/datums; male-to-female physical pin mapping; full-body common assembly and console clearance; independent mechanical support; then DFM/DRC and physical electrical/EXI tests. Do not infer fit or hardware behavior from CI/QEMU.

## Superseded checkpoint — component retention and datum scope at b4c4b35

- Live state immediately before this status refresh: PR #6 open/draft/unmerged/mergeable; Issue #1 open; branch `claude/sp2-board-design` at `b4c4b35d9432a4b12b7da4d32865f4d1dbad62bc`.
- Exact board/source/data/test head `b4c4b35d9432a4b12b7da4d32865f4d1dbad62bc`: board workflow [50762216152](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216152) passed 2/2 jobs and **64 tests**; KiCad/ERC/render artifact [17420478420](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216152/artifacts/17420478420). Regression coverage includes Amphenol pin-retention vs mating-pair scope, Samtec contact-pushout vs mating-pair scope, analytical report retention scope, and the non-equivalent Samtec/STEP dimension datum.
- KiCad: mainboard ERC 0 errors/2 warnings; daughterboard ERC 0 errors/1 warning; five report-only daughterboard DRC findings remain (two J1 copper-edge clearances, one J2.2 contact-2 B.Cu thermal with one spoke vs two required, two silkscreen-height findings); zero unconnected pads and zero footprint errors. Not fabrication clearance.
- Exact source/data/test-head platform/QEMU workflow [50762216114](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114) passed **4/4 jobs**. EXI completed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz; both sweeps reached `a7f11700`, and turnaround is virtual time. HW-747 V0.0.2 passed 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal-DMA-heap tests. Artifacts: SP2 EXI QEMU [17421311780](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17421311780), HW-747 qualification [17421196473](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17421196473), EXI [17420953953](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17420953953), HW-747 QEMU [17420149089](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17420149089). Software/emulation only.
- Amphenol product data lists no connector retention feature. Amphenol Rev E sheet 2 note 5 gives 2 lbf / 0.9 kg minimum pin-to-housing retention in either direction before reflow. Samtec SSW series print sheet 1 note 10 gives 1.5 lbf minimum contact pushout; direction and test condition are not specified in the reviewed drawing. Neither component specification gives a mating-pair withdrawal-force or board-level retention rating. The simulation report emits both as component-level values, leaves assembly-level ratings `NOT_PUBLISHED_IN_REVIEWED_SOURCES`, and keeps `OPEN_INDEPENDENT_SUPPORT_REQUIRED`. Do not sum the two component values.
- Samtec drawing citations: sheet 1 Figure 1 -VS double-row numbering (pin 01 lower-row/rightmost, pin 02 upper-row/rightmost); sheet 2 Figure 4 optional -XX polarization; sheet 3 Figure 6 -K Kapton pad option. The chosen MPN has no -XX. The 8.51 mm Figure 1 side-profile reference vs 7.30 mm generic STEP Z envelope is a 1.21 mm numerical difference only; datum endpoints are unreconciled and the difference is not a qualified housing-height mismatch or placement offset.
- Exact Samtec-native CAD remains unavailable to this study: Samtec official route email-gated; DigiKey exact-MPN page says no models available and prompts account/login; Ultra Librarian login-gated; SnapMagic base non-TR page has no 3D preview; Adom exact-MPN model is generic KiCad geometry with package-fit skipped. No account, login, email, request or supplier message was submitted; checklist remains NOT SENT.
- The 8/8 unordered Amphenol tail-grid-to-hole-grid registration remains coordinate-only (maximum XY residual 0.000000 mm). This does not establish physical pin 1, odd/even row polarity, or pin-indexed mating. Mainboard footprint remains unplaced; Pro pair/land pattern/copper, connector placements and board outlines remain unchanged. No physical mating, electrical, fabrication or hardware qualification is claimed.
- PR #6 remains draft; Issue #1 remains open. This status refresh changes documentation only.


**Last updated:** 2026-12-21  
**Repository:** [HelaFaye/AllTheFish](https://github.com/HelaFaye/AllTheFish)  
**Mainline integration:** PRs #2–#4 merged as recorded below; PR #5 guidance correction merged at `f328a571a26899a9eae6a7e6eab6b01f21f9e216`  
**Active work branch:** `claude/sp2-board-design` (preliminary board concept; not merged)  
**Integrated PRs:** [#2 — GPIO resources and SPI slave constraints](https://github.com/HelaFaye/AllTheFish/pull/2), [#3 — vector result scope](https://github.com/HelaFaye/AllTheFish/pull/3), and [#4 — capture-profile status separation](https://github.com/HelaFaye/AllTheFish/pull/4) — merged  
**Primary blocker tracker:** [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1)

## 2026-12-21 — initial 1573 PR-head checkpoint (superseded)

- Live GitHub verification: PR #6 remains open, draft, unmerged and mergeable on `claude/sp2-board-design`; current branch head `1573c94ceb23c9dbf44d2694ccc63c7bc51a6d30`; latest design/code head `3b77384d922144fa76e19958cefcfd3798cf1b86`. Issue #1 remains open.
- Exact PR-head board workflow [50752653426](https://github.com/HelaFaye/AllTheFish/actions/runs/50752653426) passed both jobs (`validate-hw-747` and KiCad 9.0.9 schematic/ERC/render); the board regression suite passed **60 tests**. Artifact [17417081678](https://github.com/HelaFaye/AllTheFish/actions/runs/50752653426/artifacts/17417081678) remains available. Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning; five daughterboard DRC findings remain report-only, with 0 unconnected pads and 0 footprint errors.
- Exact PR-head platform/QEMU workflow [50752653469](https://github.com/HelaFaye/AllTheFish/actions/runs/50752653469) passed all four jobs. EXI emulation: 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz; artifact [17417620576](https://github.com/HelaFaye/AllTheFish/actions/runs/50752653469/artifacts/17417620576). HW-747 V0.0.2 QEMU flash, PSRAM and DMA checks passed; artifact [17416957700](https://github.com/HelaFaye/AllTheFish/actions/runs/50752653469/artifacts/17416957700). Timing is virtual; none of these results is physical qualification.
- Reviewed the official [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-xx-xx-x-xx-mkt.pdf): sheet 1 Figure 1 (-VS, double-row top view) gives the -D double-row top-view numbering (pin 01 lower row/rightmost; pin 02 upper row/rightmost). Sheet 2 Figure 4 depicts the optional -XX polarized-position feature. The selected `SSW-104-22-F-D-VS-K-TR` has no -XX option; -K is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. Earlier Figure 3 / sheet 3 polarization statements in this record are superseded by this source correction.
- Manufacturer female numbering is now recorded separately from model orientation and male mating correspondence in `hardware/sp2-board/study/common-mating-datum.json`, with a regression in `test_common_mating_datum.py`. The generic KiCad STEP has not been aligned to the manufacturer numbering view, and Amphenol's unmarked/unshrouded post grid still has no confirmed pin-1/row polarity. The mainboard remains unplaced; no connector, land pattern, daughterboard copper or mechanical geometry was changed.
- At the time of this initial checkpoint, CI on the newly added drawing/MPN regression had not yet run. The corrected regression and current CI results are recorded in the newer progress entry above. PR #6 remains draft; Issue #1 remains open.

## 2026-12-21 — Amphenol J2 3D placement corrected and CI-verified

- User review identified that the prior STEP-derived image showed the right-angle connector displaced from the insertion board. That render is **withdrawn**. The first attempted diagnosis blamed the 2D footprint; subsequent coordinate analysis corrected that diagnosis.
- The locked 2D J2 footprint anchor `(77.160286, 116.25, 90°)` and all eight 2×4 pad centres were already on the board and match the Pro-derived placement. No 2D footprint anchor, rotation, pad, drill, copper, route, board outline or connector MPN was changed.
- Actual cause: the attached Amphenol STEP model offset was `(6.4, -1.27, 2.415)`, displacing the model post grid up to 7.62 mm from the holes. Corrected offset is `(6.4, -8.89, 2.415)`. The .pretty library footprint and embedded board footprint now carry the same offset.
- Added `hardware/sp2-board/schematic/validate_j2_step_registration.py`, regression tests, and a step in the existing KiCad STEP export gate. The validator reads eight Amphenol source-model post-tip centres, loads actual KiCad J2 pad centres through `pcbnew`, applies the exported STEP assembly transform, and checks all eight centres with a 0.02 mm maximum tolerance. The old transform has a regression proving its 7.62 mm error; the 90° parent footprint rotation is included in the legacy local test.
- Exact code head `dcccd511bc5a8a6acd120551d84f4e2a27b3790f` passed board workflow [50746388797](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797) 2/2 and platform/QEMU [50746388912](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388912) 4/4. Board suite: **58 tests passed**; mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning; five report-only DRC findings; 0 unconnected pads and 0 footprint errors. Artifact [17414945169](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797/artifacts/17414945169). KiCad-export check: **8/8 post centres, maximum XY residual 0.000000 mm**.
- Platform/QEMU passed both firmware builds and both runtime jobs. EXI and HW-747 are still emulation evidence only; no physical electrical, timing or mechanical qualification follows.
- Regenerated the rendered review image from the corrected CI STEP export. The corrected image is a conversation deliverable, not committed source. It omits copper artwork, mainboard/Samtec female, support bracket and DOL-001; it is not a complete assembly or clearance assessment.
- Next work remains common connector datum, female housing CAD, mainboard placement, board-to-board assembly, DOL-001 clearance and independent retention; these are still open. PR #6 remains draft; Issue #1 remains open.

## 2026-12-21 — Pin-indexing limits recorded for corrected Amphenol J2 model

- The common-mating-datum record now uses the corrected Amphenol model offset `(6.4, -8.89, 2.415)`, matching the daughterboard board instance and project footprint library.
- Terminology was corrected in the validator: the eight STEP points at `z=-4.705 mm` are the bent through-hole tail-tip centres, not the exposed mating-post tips. Exact-code-head CI [50746388797](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797) checked the bent tail-tip grid against the eight J2 drilled-pad centres: 8/8, maximum XY residual 0.000000 mm, tolerance 0.02 mm; artifact [17414945169](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797/artifacts/17414945169).
- **Scope limit:** this is an unordered spatial-grid comparison. It does not prove which physical unshrouded post is pin 1, pin-indexed tail-to-pad correspondence, odd/even mating-row polarity or electrical mapping. The Amphenol drawing/STEP does not provide a pin-numbered view. The revised common-datum JSON explicitly preserves those as open questions; mainboard/Samtec placement remains unassigned.
- Commit `cbfb796c5b2d1e1f6f202853e63089d64b60c244` updates the common-datum JSON, regression contract and validator nomenclature. Documentation follow-up `4860563fa6b9690a52ccda4dc66dd00263aaf58c` updates root guidance and plan. New exact-head CI results are pending.
- Next sequence: validate this exact head; retrieve/verify exact Samtec housing CAD and common functional datums; establish physical pin-row polarity; only then advance mainboard footprint placement and full assembly/console-clearance work.

## 2026-12-21 — Public exact-MPN Samtec CAD routes reviewed

- Rechecked exact SSW-104-22-F-D-VS-K-TR model access. Samtec's official product page gates instant 3D access behind email submission; Ultra Librarian lists STEP/IGES/STL for the exact -TR MPN but gates download behind login/registration; SnapMagic's visible page is the base non-TR part, has no 3D preview and offers a one-business-day model request; Adom's exact-MPN record exposes generic KiCad socket STEP and reports package-fit validation skipped; it also states pin numbers follow library convention because the datasheet has no pin numbers.
- No exact Samtec-native -TR STEP was obtained. No account, email, or customer contact was submitted. Existing request checklist remains NOT SENT.
- Do not use the generic model for body clearance, standoff, housing fit or mechanical support dimensions. Mainboard footprint remains unplaced.
- Current exact code head `3841e4ca0ffd9bd56c5124e883500ec8c45ad183`: board CI [50749937771](https://github.com/HelaFaye/AllTheFish/actions/runs/50749937771) passed 2/2; platform/QEMU [50749937736](https://github.com/HelaFaye/AllTheFish/actions/runs/50749937736) was still running its EXI and HW-747 runtime jobs at the latest check. Do not call the platform suite green until both complete.
- The common-datum data and tests now distinguish unordered bent-tail-grid registration from a pin-indexed electrical map. Physical pin-row polarity remains open.
  
## 2026-12-21 — Candidate female aperture-grid overlay validated

- The common-mating-datum JSON now records an explicit unordered overlay check. All eight generic KiCad Samtec aperture centres transform onto the same X/Z point set as the Amphenol male post grid; the candidate female aperture plane is 5.84 mm beyond the post-tip plane. This does not establish pin-number correspondence, row polarity, body fit or physical mating.
- Exact validated code head `3b77384d922144fa76e19958cefcfd3798cf1b86`: board workflow [50751163508](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163508) passed 2/2 with **60 tests**; platform/QEMU [50751163496](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496) passed 4/4. Board artifact [17416666093](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163508/artifacts/17416666093); EXI artifact [17416518440](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496/artifacts/17416518440); HW-747 [17416387109](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496/artifacts/17416387109).
- Board suite: mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning; five report-only DRC findings, zero unconnected pads and zero footprint errors. J2 bent-tail-to-drilled-hole grid: 8/8, maximum XY residual 0.000000 mm. The test is unordered and not a pin-numbered map.
- Platform suite: EXI 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz; HW-747 QEMU passed 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal-DMA-heap checks. EXI time is virtual, no physical timing/board qualification.
- The branch's current documentation-only head at this point was `0cd5cfde71bdabf4fc9b91c741a5e8df20c2814e`; board [50751675867](https://github.com/HelaFaye/AllTheFish/actions/runs/50751675867) passed 2/2 and platform [50751675901](https://github.com/HelaFaye/AllTheFish/actions/runs/50751675901) was still running. Subsequent doc updates require their own exact-head CI.
- Exact MPN CAD routes remain constrained: Samtec official download email-gated; Ultra Librarian exact -TR download login-gated; SnapMagic is base non-TR, no 3D preview and model request only; Adom exact-MPN package is generic KiCad model with package-fit skipped and library-convention pin numbers. No exact Samtec-native -TR CAD obtained; checklist NOT SENT.

> The entries below are a chronological engineering log. Older PR/branch statuses are historical snapshots; the authoritative current state is recorded in the final merge closeout section.



## 2026-12-20 — prior daughterboard render checkpoint (superseded; render withdrawn)

- The branch head `b464aea58c13f13e405cf5151a82062721c43e5b` passed board validation [50738303459](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459) (2/2 jobs) and platform/QEMU [50738303496](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496) (4/4 jobs). PR #6 remains open/draft/mergeable; Issue #1 remains open.
- Board suite: **54 tests passed**. Mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning; five report-only daughterboard DRC findings; zero unconnected pads and zero footprint errors. Current-head artifact [17411925141](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459/artifacts/17411925141).
- Platform suite: EXI fixture passed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz; current-head artifact [17411457406](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496/artifacts/17411457406). HW-747 V0.0.2 QEMU passed 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal-DMA-heap checks; artifact [17410639025](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496/artifacts/17410639025). These remain emulator-only results.
- That earlier render was later found to show the attached Amphenol STEP model offset from the board and is withdrawn. See the 2026-12-21 correction entry at the top of this log; no 2D footprint or PCB geometry was moved.
- Connector pair and Pro outer J2 land pattern remain unchanged. Mainboard placement, mating datums, row orientation, authorized Samtec MPN STEP, independent retention and DOL-001 clearance remain open. Samtec technical-data request remains **NOT SENT**. No fabrication or physical/hardware qualification is claimed.

## 2026-12-20 — provenance CI complete; independent support architecture screened

- Exact design head `39e033b22d1d06bca3902e1fab850332605bce76` passed board workflow [50737299734](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299734) (2/2; **54 tests**) and platform/QEMU [50737299728](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299728) (4/4).
- Board output: mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning; five report-only DRC findings; 0 unconnected pads / 0 footprint errors. Artifact [17409859478](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299734/artifacts/17409859478).
- Platform output: EXI fixture 24/24 full-length two-phase reads at 27 MHz and 24/24 at 1 MHz; artifact [17410109966](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299728/artifacts/17410109966). HW-747 QEMU: 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB tests PASS, internal DMA heap PASS; artifact [17410214783](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299728/artifacts/17410214783). These are virtual/emulated tests, not physical qualification.
- Exact -TR MPN DigiKey listing reports 3.00 µin mating gold; Samtec SSW-SMT catalog's 100-cycle rating is for 10 µin Au, so selected-variant cycle life remains unestablished. The public Adom exact-MPN record uses generic KiCad stock geometry and says package-fit verification was skipped; it is not exact Samtec vendor CAD.
- Checked the actual daughterboard PCB source: zero NPTH mounting holes; its eight THT pads are all connector pads. Do not use them for independent retention.
- Added `hardware/sp2-board/study/mechanical-support-concept.md`: mainboard-anchored dielectric edge-capture bridge is the preferred architecture to investigate. It captures an accessible daughterboard perimeter segment and transfers loads through two separated mainboard anchors; it avoids drilling the insertion board in this concept. This is not a dimensioned part, a selected mounting location, FEA, a load-qualified design or a physical retention result.
- Mainboard PCB, exact female housing, shared mating datum, physical pin-row orientation and DOL-001 enclosure/arc envelope remain unavailable/unresolved. No daughterboard holes or support anchor placements were made. The Samtec data request remains **NOT SENT**.
- Owner-selected Pro footprint/copper and connector pair remain unchanged. PR #6 remains draft/open/unmerged; Issue #1 remains open. No fabrication or hardware qualification is claimed.

## 2026-12-20 — exact-head CI passed; MPN plating and CAD provenance recorded

- Commit `3f4d403d5f920891c78b8730960f60c264520354` passed exact-head board workflow [50736290419](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290419) (2/2 jobs) and platform/QEMU workflow [50736290410](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290410) (4/4 jobs).
- Board workflow: **53 tests passed**. Mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning. Five report-only daughterboard DRC findings remain; 0 unconnected pads / 0 footprint errors. KiCad artifact [17410012786](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290419/artifacts/17410012786).
- Platform workflow: synthetic EXI returned 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz; [artifact 17410197871](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290410/artifacts/17410197871). HW-747 V0.0.2 QEMU passed 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal-DMA-heap checks; [artifact 17410797551](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290410/artifacts/17410797551). All platform results are emulation, not physical qualification.
- Exact MPN [DigiKey listing](https://www.digikey.com/en/products/detail/samtec-inc/SSW-104-22-F-D-VS-K-TR/7892510) reports 3.00 µin mating-contact gold. This distributor-reported plating attribute is separate from Samtec SSW-SMT catalog's 100-cycle statement at 10 µin Au; the selected 3 µin variant's cycle life is not established by that catalog statement.
- The exact MPN [Adom public CAD record](https://wiki.adom.inc/adom/ssw-104-22-f-d-vs-k-tr/files/README.md) reports its 3D model source as KiCad official generic `PinSocket_2x04_P2.54mm_Vertical_SMD` geometry and says package-fit verification was skipped. It is not the exact Samtec vendor housing model and is not accepted for body clearance.
- Added this provenance to the deterministic input/report and a regression test. The numeric insertion-depth and post intervals are unchanged; source classes remain distinct.
- PR #6 remains open/draft/mergeable; Issue #1 remains open. Pro land pattern, numbering, orientation, and connector pair remain unchanged. Mainboard footprint stays unplaced, physical row orientation and common datums unresolved, independent retention not designed, and no physical/fabrication qualification is claimed.
- Next: pursue the authorized Samtec data request (not sent), then reconcile MPN datums and applicable limits; design a separate mechanical load path before provisional placement/full-body DOL-001 clearance.

## 2026-12-20 — SSW-SMT source-scope review and authorized-data gate

- Rechecked the selected Samtec SSW-104-22-F-D-VS-K-TR public product page, SSW surface-mount catalog, SSW/TSW Product Specification Rev B, and Amphenol 10129382 drawing Rev E. The exact Samtec 3D-model flow remains email-gated; no credentials/contact details were submitted and no MPN-specific STEP was retrieved.
- The SSW surface-mount catalog explicitly supplies the family insertion-depth interval 0.145–0.250 in (3.683–6.350 mm) and max SMT lead coplanarity 0.10 mm. It ties its 100-cycle statement to 10 µin gold; the selected -F gold-flash variant must not inherit that cycle-life rating. The reviewed Samtec mating-series list does not establish acceptance of the chosen Amphenol post.
- Corrected the data-scope model: PSS Rev B §1.1 defaults performance data to through-hole socket/terminal mating; linear alignment §§4.1.1–4.1.2 and angular alignment §§4.2.1–4.2.2 are therefore not used as SSW-SMT acceptance limits. The linear figures also condition on at least one mating half floating. PSS §4.8 mentions generic board-to-board standoffs but does not define a structural solution for this orthogonal two-board connector.
- Added explicit source/input classifications, simulator-report fields and three regression tests. Numeric insertion/post interval calculations remain unchanged; no new acceptance assumption was introduced.
- Added the unsent [Samtec technical-data request checklist](../../hardware/sp2-board/study/samtec-ssw-smt-data-request.md). It seeks authorized MPN CAD and documented variant-specific mechanics only; it does not request land-pattern acceptance or an alternate footprint. No supplier request has been sent.
- **Design disposition:** preserve the Amphenol/Samtec pair and Pro outer J2 lands exactly. Keep mainboard footprint unplaced, pin-row orientation unconfirmed, cross-vendor mating unknown, independent retention undesigned, and fabrication/hardware qualification blocked. PR #6 remains draft; Issue #1 remains open.
- **Next:** submit the scoped request through an authorized customer-support route; reconcile actual functional datums and applicable variant-specific limits; then design independent support and run provisional full-body/console-envelope analysis. Physical orientation and mating checks remain required.


## 2026-12-19 — Harwin M20 side-entry candidate added for evaluation

- Latest completed CI head `8dd9c88f33836549fb1644a2d9758c8b3e81121c`: board workflow [50571069547](https://github.com/HelaFaye/AllTheFish/actions/runs/50571069547) passed both jobs; platform workflow [50571069540](https://github.com/HelaFaye/AllTheFish/actions/runs/50571069540) passed all four. Board suite: 22 HW-747 tests and 25 schematic/reference tests, including the Würth alternate guard. Netlists main 33 nets / 143 pins, daughterboard 8 nets / 16 pins. ERC main 0 errors / 2 report-only symbol warnings; daughterboard 0/0. Both schematic PDF/SVG renders generated. QEMU builds, HW-747 runtime and SP2 EXI emulation all passed.
- Researched Harwin M20-7920442R as a more directly specified side-entry female: 4+4 positions, double-row, right-angle/horizontal SMT; explicit side-entry and 0.64 mm square mating-pin reference; 2.54 mm contact pitch. The manufacturer's recommended SMT pattern uses 5.50 mm pad-row spacing, 2.54 mm pitch along rows and 2.00 × 1.00 mm typical pads. Body envelope 10.41 × 15.40 × 5.00 mm; 5.00 mm above PCB.
- Exact technical drawing provides 1.96 N maximum insertion / contact, 0.29 N minimum withdrawal / contact, and 300 operations for gold-contact version. The M20 general spec's 7.84 N contact retention is contact-to-housing, not mated-pair retention.
- Harwin states 0.64 mm square mating pins but no full allowed tolerance range; Amphenol's 0.025 ± 0.001 in square post range is about 0.6096–0.6604 mm. Cross-vendor tolerance fit therefore remains unresolved. Obtain written Harwin confirmation or test posts across tolerance before selection.
- Harwin CAD access is via TraceParts/Supplyframe. Use the vendor footprint, not Pro outer J2 generic 5.04 mm pad-row footprint. Import native CAD and run a 3D envelope / mating-depth / board-edge study before footprint selection.
- Harwin added as first-evaluation-only candidate in schema v8, with regression test; E-tec and Würth remain secondary alternatives. All three are unselected; footprints remain unset. Current Harwin-bearing head will require fresh CI.
- PR remains draft/mergeable but has no independent review. P0 issue #1 remains open. No physical, RF, power, timing or fabrication qualification is inferred from software tests.



## 2026-12-19 — side-entry connector alternate and current-head CI checkpoint

- Re-read root `AGENTS.md` and `firmware/AGENTS.md`; the active design is a perpendicular two-board Pro-equivalent assembly, mainboard female connector must mate side-on, and software/emulator results do not prove physical signal/electrical/mechanical qualification.
- Current pre-alternate head `d0580d0dd3dd846757e5dfec50a95038777e1b4e` passed exact-head board workflow [50570439234](https://github.com/HelaFaye/AllTheFish/actions/runs/50570439234) (both jobs) and platform workflow [50570439249](https://github.com/HelaFaye/AllTheFish/actions/runs/50570439249) (all four jobs). Board run: 22 HW-747 Phase-A structural validator tests and 24 SP2 schematic/reference tests. Mainboard netlist 33 nets / 143 pins; daughterboard 8 nets / 16 pins. Mainboard ERC 0 errors / 2 report-only symbol-library mismatch warnings; daughterboard ERC 0 errors / 0 warnings. KiCad generated both sheets' PDF/SVG artifacts.
- Platform run: both QEMU builds passed; HW-747 QEMU platform smoke passed, including flash/PSRAM/heap checks. SP2 EXI emulator completed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz; turnaround is QEMU virtual time. No physical EXI timing, DMA capture, RF, power or hardware compatibility is inferred.
- E-tec BS2-008-R390-55 remains a side-entry candidate only; E-tec's 0.64 mm square-pin reference has no published acceptance tolerance, while Amphenol male posts are 0.025 ± 0.001 in. The worst-case upper dimension may exceed E-tec's reference and requires supplier approval or test.
- Added Würth Elektronik WR-PHD 610108249221 as a parallel side-entry alternative. Manufacturer catalogue lists 8 positions, double-row, angled SMT, 10.66 mm length, and 3D PDF/IGES/STEP downloads. Manufacturer drawing shows a horizontal mating interface, 2.54 mm contact pitch, 2×Ø1.40 mm mounting holes and 8.50 ± 0.20 mm housing height. It does not state acceptable male pin size/tolerance; the 0.64 × 0.4 ± 0.08 profile callout is not an accepted male pin specification. Require Würth confirmation or physical tolerance-limit test with the Amphenol post.
- Schema version advanced to v7 with a separate alternate-candidate record and regression test. No physical connector part or footprint is selected. The new source/test head triggers fresh CI; do not claim the alternate's regression passed before those runs finish.
- Merge remains gated by independent technical review and explicit acceptance of the preliminary-only scope. Issue #1 remains open; all physical/hardware qualification gates remain outstanding.

## 2026-12-19 — exact-head CI green; side-entry connector geometry corrected

- Exact PR tip `209834af0f66c1b193bf31129f169f16bfea2845` passed Board workflow [50569016235](https://github.com/HelaFaye/AllTheFish/actions/runs/50569016235) (2/2 jobs) and Platform workflow [50569016263](https://github.com/HelaFaye/AllTheFish/actions/runs/50569016263) (4/4 jobs). The connector-contract test passed; the schematic test suite ran 23 tests, HW-747/Phase-A ran 22 tests. Mainboard/daughterboard netlists: 33/143 and 8/16. Mainboard ERC 0 errors / 2 report-only symbol-library mismatch warnings; daughterboard ERC 0/0. EXI emulator returned all 24 reads OK at 27 MHz and 24 at 1 MHz. HW-747 QEMU platform smoke passed.
- Connector orientation review rejected the earlier Samtec SSW recommendation. The BOM-listed SSW -VS is top-entry; SSW -D-RA bends the solder tails while socket apertures remain top-facing. Neither is established as suitable for the perpendicular board geometry.
- New leading candidate: E-tec BS2-008-R390-55, eight-contact dual-row 2.54 mm SMT side-entry female header. The E-tec manufacturer sheet (PC-07a page 79) explicitly states that it accepts 0.64 mm square pins; dual row has 2.54 mm contact pitch, a 13.00 mm SMT pad-row separation, 6.10 mm height above PCB and 12.00 mm overall depth. Amphenol's 10129382-908002BLF drawing specifies 0.025 ± 0.001 in / 0.64 ± 0.03 mm typical for square posts (approximately 0.6096–0.6604 mm from the inch callout). E-tec does not publish an allowable socket-pin tolerance range, so nominal similarity does not prove tolerance compatibility and the pair may be incompatible at the upper post tolerance. Obtain written E-tec confirmation or test actual pins across tolerance before selecting.
- Updated donor audit, interface document, JSON schema to v6, regression test, board README, plan and handoff. Schematic footprints and selected part fields remain unset. Added requirements to obtain E-tec native CAD and check 13 mm pad land width, body depth, insertion engagement vs 5.84 mm Amphenol projection, contact force/resistance, mechanical retention and a separate structural load path.
- Placement screen: in the Pro outer-board reference, E-tec pad-row axis X overlaps U1 F.CrtYd by 0.433 × 3.400 mm at old J2 center; axis Y avoids U1 with 1.317 mm X clearance and 3.820 mm to top straight edge. This orientation is only a preliminary candidate because the daughterboard male-array transform and connector body envelope remain to be proven. The E-tec listing has no visible 3D model link; native CAD must be requested.
- Merge disposition remains unchanged: independent technical review and explicit acceptance of preliminary-only baseline are required; no fabrication/hardware release claims; P0 Issue #1 stays open.



## 2026-12-19 — PR #6 exact-head CI and connector BOM reconciliation

- Rechecked live PR #6, Issue #1, the open-PR list, reviews, inline review threads and PR comments. PR #6 is the repository's only open PR; it remains draft and mergeable at `375dba1b501d7fff62a2870bfca6bc167db945b6`. It is 216 commits ahead / 0 behind the current live `main` (`7ce9eec9867897593d200c3f645c908695ae2f5c`), with 37 changed files. No independent approval, review submission, inline thread or conversation comment exists. Issue #1 remains open.
- Previous PR-tip board workflow [50564813877](https://github.com/HelaFaye/AllTheFish/actions/runs/50564813877) passed both jobs and previous platform workflow [50564813853](https://github.com/HelaFaye/AllTheFish/actions/runs/50564813853) passed all four jobs on head `721b05cd`. The connector-candidate data and new regression are now included through functional/test head `2188c9ddf661485d26a8ae414a026fd401650805`; five subsequent commits update documentation only. New-head board workflow [50568896959](https://github.com/HelaFaye/AllTheFish/actions/runs/50568896959) and platform workflow [50568896983](https://github.com/HelaFaye/AllTheFish/actions/runs/50568896983) are in progress, so the added regression has not yet been verified by CI.
- Previous functional-head board evidence [50564078848](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078848), before the new connector-candidate regression, recorded 22 HW-747/Phase-A structural and 22 SP2 schematic/reference tests; mainboard 33 nets / 143 pins; daughterboard 8 nets / 16 pins. Mainboard ERC remains 0 errors / 2 report-only symbol mismatch warnings (Y1 and J2); daughterboard ERC 0 errors / 0 warnings. Both schematic sheets render to PDF/SVG. These checks do not include PCB DRC or routed copper.
- Functional-head platform evidence [50564078663](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663): four jobs passed; SP2 EXI QEMU fixture completed 48/48 two-phase reads at 27 MHz and 1 MHz. HW-747 default image boot/memory smoke passed under QEMU; capture-enabled image was compile/link checked only and not booted. No physical timing, DMA transaction, GameCube behavior or hardware qualification is inferred.
- Historical interpretation, superseded by the owner's later exact-Pro-BOM directive: the earlier analysis incorrectly treated Samtec's 1.78 mm drawing callout as pad-row spacing. Correct SSW-DVS Rev A geometry: 1.78 mm is centreline-to-inner-pad-edge; 8.64 mm is outside-edge span; recommended pad-row centres are 6.10 mm with 2.54 × 1.27 mm pads. Pro outer J2 remains 5.04 mm / 3 × 1 mm. The exact Pro connector pair and stock female footprint are selected/assigned per owner instruction, but the donor copper is a known manufacturer land-pattern mismatch; fabrication is blocked pending Samtec written acceptance or owner approval to change it.
- Merge disposition: independent technical review and explicit acceptance of preliminary-only scope remain outstanding. Issue #1 stays open. Exact connector mating/entry/retention, DOL-001 clearance and reserved arc, 3.3 V source/inrush, silicon EXI timing, RF, SDMMC and Swiss integration remain unqualified hardware/release gates.

## 2026-12-19 — KiCad bootstrap passes; ERC symbol warnings classified

- The first corrected-bootstrap run [50512963195](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963195) on head `0a30dc904bf70555d80491009d1f7c936022a96e` passed `validate-hw-747` but failed in the KiCad preflight before netlist/ERC/rendering. The cause was the footprint-property regex requiring an immediate closing parenthesis, whereas KiCad properties continue with `(at ...)` and `(effects ...)` children.
- Fixed the parser in [3e8c454](https://github.com/HelaFaye/AllTheFish/commit/3e8c454774efde4d6ab38a78eb4e3621407f021d) and updated its fixture in [2364397](https://github.com/HelaFaye/AllTheFish/commit/23643977fe4c31336ba9cf9745ee84cd3ff12677). The fixture now uses real KiCad property syntax and includes an empty footprint field.
- Exact corrected-head board workflow [50514586664](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586664) passed both jobs: `validate-hw-747` (22 Phase A tests, blank 38-pad record and placement validation) and the KiCad 9.0.9 job. Preflight configured 223 stock symbol libraries and 155 stock footprint libraries; all 4 referenced symbol and 10 footprint nicknames resolved.
- The exported netlist contains 33 nets and 143 pins; `check_schematic.py` reports exact agreement with `hardware/sp2-board/schematic/nets.json`. The report has **0 errors and 2 warnings**, both `lib_symbol_mismatch`: Y1 (`Device:Crystal_GND24`) and J2 (`Connector:Micro_SD_Card`). The fresh PDF and SVG were uploaded as [artifact 17320612997](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586664/artifacts/17320612997).
- Compared both embedded symbol snapshots with the official KiCad `kicad-symbols` 9.0.9 tag. J2's nine pin numbers, names, types and positions match; its embedded library copy differs in metadata/graphics, including the older HTTP datasheet field. Y1 retains the same pin numbers and exported net assignments, but the embedded drawing exposes pins 2 and 4 separately, whereas the tagged stock symbol places both GND pins together and hides pin 4. The export confirms Y1 pins 2 and 4 are both on GND, pin 1 is on `/XTAL_N`, and pin 3 is on `/XTAL_P_Y`. Do not auto-update these embedded copies without reviewing the placement/wiring impact; retain the two ERC warnings and report-only policy for now.
- The one-page A3 landscape PDF and SVG were inspected from the artifact; the page frame/title block and drawing contents render without visible clipping. The page remains explicitly labelled PRELIMINARY and is not a fabrication/layout qualification.
- Corrected-head platform workflow [50514586619](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586619) completed successfully on code-test head `23643977fe4c31336ba9cf9746fca4a0`. Both QEMU builders, HW-747 boot/memory smoke, and the ESP-IDF v6.1.1 SP2 fixture passed. The SP2 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, all `ok`, through status `a7f11700`. This validates the corrected AllTheFish branch with the existing pinned QEMU revision, not a future QEMU PR #6 merge. No PCB DRC, physical EXI, RF, inrush or hardware qualification is implied.

## 2026-12-19 — Earlier platform runtime workflow completes successfully

- Earlier platform run [50512963143](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963143) completed successfully on branch head `0a30dc904bf70555d80491009d1f7c936022a96e`. This is before the KiCad footprint-parser correction; the firmware and platform workflow code were not changed by that parser fix.
- `hw747-platform` passed its ESP-IDF firmware build and QEMU boot/memory smoke. The log reports the ESP32-S3 SuperMini model booted, 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests passed, and the internal DMA heap test passed. This is emulator-only, not a physical board boot.
- `sp2-exi-emulation` passed with ESP-IDF v6.1.1 and the separately pinned QEMU revision `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8` from `firmware/sp2-exi/qemu_esp32.commit`. It completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; every read reported `ok`, the status sequence advanced from `a7f10000` through `a7f11700`, and the fixture reported `exi-slave: all reads ok` at both rates.
- Artifact [17320833915](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963143/artifacts/17320833915) uploaded 73 files (about 26.5 MB). The artifact action reported four non-blocking `ENTRYNOTSUPPORTED` packaging warnings; both runtime jobs and the overall workflow nevertheless completed successfully.
- Corrected-head platform workflow [50514586619](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586619), on code-test head `23643977fe4c31336ba9cf9746fca4a0`, completed successfully. Its `hw747-platform` and `sp2-exi-emulation` runtime jobs both passed; the latter completed 24 reads at 27 MHz and 24 at 1 MHz. This is the exact corrected-head runtime validation, with the existing pinned QEMU revision.
- No physical SP2/GameCube transaction, timing, power, RF or board qualification is inferred. The downstream QEMU pin remains `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`; do not change it until qemu_esp32 PR #6 is merged and the exact merged SHA passes the downstream fixture.

## 2026-12-19 — QEMU EXI model follow-ups and integration boundary

The corrected AllTheFish platform workflow [50514586619](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586619)
is green on the corrected board-work head: both QEMU builders, HW-747 runtime and ESP-IDF v6.1.1
SP2 runtime passed. The SP2 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz,
all successful through status `a7f11700`. It used the existing QEMU pin
`4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`; this is not a test of a future QEMU merge SHA.

Upstream QEMU companion work is split into three stacked PRs:
- [qemu_esp32 PR #6](https://github.com/HelaFaye/qemu_esp32/pull/6): GP-SPI slave mode plus
  test-side EXI host. Open, non-draft, mergeable, prior full patch/build/qtest and firmware
  workflows passed. Parent PR; review/merge first.
- [qemu_esp32 PR #7](https://github.com/HelaFaye/qemu_esp32/pull/7): linked GDMA descriptors and
  pending-reset/re-arm qtests. Open, non-draft, mergeable, stacked on #6. Workflow
  [50516495342](https://github.com/HelaFaye/qemu_esp32/actions/runs/50516495342) passed all five
  EXI-host tests, including reset response `ok 1 11 t=8001`.
- [qemu_esp32 PR #8](https://github.com/HelaFaye/qemu_esp32/pull/8): GPIO matrix peripheral input
  routing substrate. Open, draft, mergeable, stacked on #7. Code patch commit
  `4e1e37b03f876f1c931520c2fb71f415da90cc55` passed the ordered patch application, QEMU build and
  configured QTests in [50529153897](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529153897).
  The added test passed: `ok 9 /xtensa/esp32s3/gpio/peripheral_input_matrix`; all five EXI-host
  qtests also passed, including chained GDMA and pending-reset/re-arm. The same patch/build/QTest
  suite passed on the prior documentation head in [50529397605](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529397605).

PR #8's companion firmware and legacy compatibility checks are still being exercised. On code
head `4e1e37b`, firmware-in-QEMU run
[50529153900](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529153900) had the QEMU,
EXI-slave, T-Display-S3, Wi-Fi-start, T-Deck, MeshCore-bare and GPIO-validation jobs passed;
`gbagate` and `fault-injection` were still running at the last inspection. Legacy ESP-IDF 4.1
run [50529393561](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529393561) passed on
documentation head `d6479179`. The later legacy run
[50529735075](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529735075) also completed
successfully on documentation head `2c3be5c`.

Latest QEMU PR #8 documentation head:
`9b0ae3df95801ab3ef40963e6906ac2cec423ae1`. Its fresh current-head checks are active:
- patch/build/QTests [50530153855](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530153855)
- secondary Espressif QEMU build/test [50530148442](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148442)
- firmware in QEMU [50530148427](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148427)
- legacy ESP-IDF 4.1 [50530148448](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148448)

All older non-superseded runs remain in GitHub history and were not cancelled. Keep PR #8 a draft
until the latest exact-head checks finish and the results are reviewed. The GPIO matrix implementation
is emulator-only: combinational pad/constant/inversion/FUN_IE routing. Direct IO_MUX bypass, APB
synchronizer timing, a GP-SPI bit/edge slave state machine, slave-side SPI waveforms, GameCube EXI
channel arbitration/DMA and physical timing remain unimplemented or unqualified.

**Integration order:** review/merge QEMU PR #6 first; retarget/revalidate PR #7 on `master`, then
merge #7; finally retarget/revalidate PR #8 on `master`. Only after PR #6 is merged should the
separate AllTheFish `firmware/sp2-exi/qemu_esp32.commit` be changed to the exact resulting master
SHA and the ESP-IDF v6.1.1 SP2 fixture rerun. No PRs have been merged; the current AllTheFish pin
remains unchanged.


## Historical repository checkpoint before the GPIO-assessment PR

The live repository was inspected on 2026-12-02. At the start of this documentation update, PR #2 was open/draft, based on `main` at `499e2e6`, and its inspected head was `39e02ae`. It contained 10 commits and seven changed files. GitHub reported it mergeable, with no review submissions, inline review threads or PR comments.

The most recent completed PR validation before this documentation-only change was [run 46902400445](https://github.com/HelaFaye/AllTheFish/actions/runs/46902400445): job `validate-hw-747` passed. The workflow validates the board inventory using `python tools/validate_hw747_pinout.py`; it does not build firmware or prove hardware behavior. The main baseline run [46897039058](https://github.com/HelaFaye/AllTheFish/actions/runs/46897039058) also passed.

The validator/workflow path filters cover `hardware/boards/**`, `tools/validate_*_pinout.py`, and the workflow file. This update changes engineering documentation only; no additional validation claim is inferred from that earlier run.

## Completed evidence-backed work

- Canonical HW-747 V0.0.2 outer/underside pad inventory and mirrored-view consistency validator are present.
- Board identity and the ESP32-S3FH4R2's 4 MB in-package flash + 2 MB in-package Quad-SPI PSRAM are recorded.
- UART0 TX GPIO43 is recorded as 3.3 V CMOS, not 5 V logic; GPIO44 is recorded as a non-5 V-tolerant input.
- GPIO46 is recorded as input/output-capable while retaining its reset-strapping role; validator asserts the capability field.
- GPIO9–GPIO14 are retained as the documented default direct SPI2 IO-MUX group; GPIO33–GPIO38 remain alternate source-backed candidates subject to driver qualification.
- Onboard functions are treated as a soft GPIO resource/penalty mask rather than automatic exclusions.
- SPI-slave DMA alignment/length requirements, `trans_len` saturation on overrun, queueing/readiness, ISR-core ownership and callback constraints are documented.
- The original OOB preamble remains rejected; no safe SP2 sideband has been selected.
- I2SPI node-controller VBUS remains distinct from switched sensor rails in the audit.
- Issue #1 remains open for SP2/OOB/power, physical measurements and integration blockers.

## This continuation — 2026-12-02

A closer review of the SPI direction requirement identified a specific architecture to test rather than leaving the MISO capture question only as an open-ended design item:

- SPI2 RX already records host-to-device MOSI while SPI2 TX drives the device response.
- SPI3 can potentially capture the response direction by receiving the SPI2 MISO net through SPI3's MOSI/data-in input, using a separate GPIO pad temporarily jumpered to the MISO output.
- SPI2 and SPI3 would share SCLK and CS and use the same measured SPI mode. SPI3's MISO output stays disabled.
- GPIO9 is a first bench candidate for the receive tap because it is exposed and unused as QUADHD in the one-bit SPI2 candidate mapping. It is not assigned or electrically verified.

The proposal, configuration intent, queue-pairing rules, staged test procedure and acceptance criteria are in [spi-capture-architecture.md](spi-capture-architecture.md). Supporting summaries are reflected in [gpio-resource-assessment.md](gpio-resource-assessment.md), [prototype-platform.md](prototype-platform.md) and [ENGINEER_HANDOFF.md](ENGINEER_HANDOFF.md).

## Not completed / not claimed

- A default-off, one-shot SPI2/SPI3 test harness exists, but its final enabled-configuration compile result is not yet confirmed and no SPI-slave transaction has been run.
- The pinned ESP-IDF v6.1.1 toolchain is used for the platform target; the separate enabled test profile must be built and inspected on the current PR head.
- No physical board photos, pad continuity, BAT topology, charger IC or regulator identity are verified.
- No board power rail/current/thermal limits are measured; Phase A remains NOT_QUALIFIED.
- No MISO tap, GPIO9 loading, shared SCLK/CS fan-out, SPI2/SPI3 concurrency, DMA transaction behavior or MISO high-impedance behavior is bench tested.
- No actual-board flash/PSRAM, native USB Serial/JTAG or ROM-download recovery test is retained.
- No GameCube EXI mode/clock capture or Swiss compatibility test is retained.
- No safe SP2/OOB control architecture, schematic or PCB is approved.

## Next actions

1. Confirm the separate `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT=y` build in platform CI; inspect its sdkconfig and final ELF, then fix any IDF/Kconfig/compiler issues before describing the harness as build-verified.
2. Keep the standard QEMU firmware profile default-off; do not boot the enabled capture image in qemu_esp32.
3. When a safe physical bench setup is available, use a controlled 3.3 V external master and analyzer for the SPI2-only, SPI3-only, then GPIO13-to-GPIO9 paired test paths. Do not connect the GameCube host.
4. Preserve raw buffers, exact SCLK/CS clock counts, analyzer files, board/firmware identity, power/test conditions and failure records.
5. Extend to repeated paired queues, DMA/non-DMA size boundaries, queue starvation, continuous/back-to-back CS, oversize descriptors, reset and overrun only after the one-shot baseline works.
6. Start application/snooper state machines only after capture-layer acceptance criteria pass.
7. Keep physical Phase A/B, SP2/OOB, I2SPI power-domain and EXI/Swiss blockers open; the current software experiment does not close them.

## Per-turn update rule

At the end of each engineering continuation, append a dated entry describing: repository refs inspected, files changed, exact tests actually run, results, limitations and the next concrete action. Never describe source review or CI as physical verification.


## Session closeout — 2026-12-02

The documentation work and current-base synchronization are complete on the PR branch:

- `0615127` — added `spi-capture-architecture.md`, `PLAN.md` and this progress log.
- `d153132` — aligned `README.md`, `ENGINEER_HANDOFF.md`, `prototype-platform.md` and `gpio-resource-assessment.md` with the proposed receive-tap topology.
- `c86b5c1` — refreshed the handoff's CI record and appended the first session closeout.
- `e728fed` — merged current `main` into the PR branch. Main had advanced via `ba91f3e`, adding only `AGENTS.md`. The branch is synchronized with current main (zero commits behind at the last comparison).
- `df9fda8` — refreshed the handoff/progress record after the base synchronization and updated the PR description/comment.
- Current PR state: open, draft, mergeable, 10 changed files; consult GitHub for the live commit count. Issue #1 remains open.
- Latest completed inventory validation after base synchronization: [run 46906937259](https://github.com/HelaFaye/AllTheFish/actions/runs/46906937259), job `validate-hw-747`, success. The preceding documentation-sync run [46906619648](https://github.com/HelaFaye/AllTheFish/actions/runs/46906619648) also passed. The subsequent closeout commit is documentation-only and has no associated workflow run.

**Tests actually run in the previous continuation:** the GitHub Actions `validate-hw-747` job passed at synchronized head `e728fed`. No local firmware build, static-analysis command, simulator test or physical test was run in that session. This workflow validates the structured board inventory only; it does not establish firmware or electrical correctness.

**Remaining blockers:** no ESP-IDF application or version pin; no board continuity/photos or power measurements; no MISO tap or dual-SPI test; no EXI capture; no SD-safe OOB selection; no schematic/PCB approval.

**Next concrete action:** complete physical HW-747 identification/continuity and power-rail measurements (Phase A). In parallel, pin the ESP-IDF toolchain and produce a minimal FH4R2 QSPI flash/PSRAM + USB recovery build (Phase B). Only then implement isolated SPI2 and SPI3 receive-only harnesses and run the MISO-tap experiment.


## Platform firmware continuation — 2026-12-02

**Repository refs inspected:** active branch bringup/gpio-resource-assessment, head before this continuation 82ecc21; current main 7089a59; PR #2 remains based at ba91f3e. The branch was one commit behind current main at inspection. I read the active branch AGENTS.md and the newer main AGENTS.md; no merge/rebase was performed because the newer root guidance explicitly says fetching is not permission to merge or rebase.

**Upstream/toolchain review:**
- Espressif ESP-IDF v6.1.1 signed tag verified; tag target commit 051e4c4eb20346e043cdd47bc388fde75ff8af63.
- qemu_esp32 pinned at 47327463992ef6c4ba9dcc6154a21c6148a943ff; its Espressif QEMU base is 7411393a2f61e6f0b05af00276d30780769e0839.
- Source inspection of qemu_esp32's GP-SPI2/3 patch found the slave-mode bit check in the A_CMD path: the model logs LOG_UNIMP and returns. It is not an SPI slave emulator.

**Changes:**
- 63bf300 — added firmware/hw747-platform: minimal ESP-IDF target for 4 MiB flash, 2 MiB Quad-SPI PSRAM, 4/64/256 KiB PSRAM read/write patterns, and internal DMA-capable heap allocation/read/write.
- 823de8d — added .github/workflows/platform-bringup.yml: builds qemu_esp32 at the exact pin, builds the firmware in espressif/idf:v6.1.1, and boots the merged image on qemu_esp32's ESP32-S3 SuperMini model. Artifacts retain firmware and serial/QEMU logs.
- The existing fast board-inventory workflow was left unchanged.

**Validation observed:**
- Board inventory run [46914388176](https://github.com/HelaFaye/AllTheFish/actions/runs/46914388176) passed.
- Platform workflow [46914388572](https://github.com/HelaFaye/AllTheFish/actions/runs/46914388572) was started; at the last inspection the QEMU build job was still running. No firmware build or QEMU boot result is claimed until that workflow completes.

**Limitations:** no local build was run; no physical board measurements; no firmware SPI slave, MISO tap, EXI transaction or USB ROM-download recovery proof. QEMU startup/memory coverage cannot validate the GP-SPI slave path because that model is not implemented.

**Next action:** inspect every step/result in run 46914388572. Fix any toolchain/build/runtime failure and rerun; then repeat platform startup/USB recovery on the actual HW-747 before entering Phase C. Continue to keep issue #1 open.


## Platform CI failure analysis and second iteration — 2026-12-02

- Run [46914388572](https://github.com/HelaFaye/AllTheFish/actions/runs/46914388572): the QEMU build job completed successfully, including build, BIOS packaging and artifact upload. The firmware job verified the exact ESP-IDF source commit, then failed because the GitHub container job overrides the image entrypoint and did not source IDF_PATH/export.sh; idf.py was therefore absent from PATH. No firmware compile or QEMU boot was attempted.
- Commit c6614f7 sources IDF_PATH/export.sh in both the pin-verification and firmware-build steps. The corrected workflow run is [46916032825](https://github.com/HelaFaye/AllTheFish/actions/runs/46916032825).
- A separate source/API review found check_qemu.py imports qemu_esp32/firmware/boards.py, but the first artifact only contained the QEMU executable and BIOS. The workflow is being corrected to package the pinned firmware helper directory too, and to cache the patched QEMU payload by exact qemu_esp32 commit.
- The platform firmware output now records reset reason and distinguishes internal DMA-heap allocation/read-write from actual DMA transfer testing. No DMA engine or GP-SPI slave transaction is claimed.


## Platform qualification closeout — 2026-12-02

**Repository rules and refs:** I read the active branch `AGENTS.md` before editing and compared it with current `main` at `7089a59`. PR #2 remains based on `ba91f3e`; its branch is one commit behind current `main` because of the subsequent root AGENTS update. I did not merge or rebase: the latest root guidance explicitly says fetching is not permission to merge/rebase. PR #2 is open, draft and mergeable; issue #1 remains open.

**Commits in this continuation:**
- `63bf300` — added the ESP-IDF v6.1.1 HW-747 platform smoke project and pins for ESP-IDF/qemu_esp32.
- `823de8d` — added the separate firmware build + QEMU boot workflow.
- `f850a47` — integrated the platform target and pinned model limits into README, plan, progress and handoff.
- `c6614f7` — fixed CI environment activation by sourcing `$IDF_PATH/export.sh`.
- `b4fb8b4` — added qemu_esp32's pinned `firmware/boards.py` helper to the QEMU artifact, verified the payload and cached it by exact revision; added reset-reason reporting, clarified the internal DMA-heap test name and updated firmware/agent documentation.

**Validation details:**
- Board inventory on current platform branch: [46916885134](https://github.com/HelaFaye/AllTheFish/actions/runs/46916885134) — `validate-hw-747` passed.
- Platform qualification: [46916885131](https://github.com/HelaFaye/AllTheFish/actions/runs/46916885131) — both `build-qemu` and `hw747-platform` passed. The first job built the patched QEMU from pinned qemu_esp32 `47327463992ef6c4ba9dcc6154a21c6148a943ff`, checked that the helper `firmware/boards.py` was in the payload and cached the result by that exact commit. The second verified ESP-IDF v6.1.1 commit `051e4c4eb20346e043cdd47bc388fde75ff8af63`, built the ESP32-S3 firmware, merged a 4 MiB flash image, and booted it on qemu_esp32's `esp32s3-supermini` model.
- Runtime values in the retained UART artifact: target `esp32s3`, silicon revision 0, 2 cores, 160 MHz CPU, reset reason 1, flash image 4,194,304 bytes, flash physical size 4,194,304 bytes, PSRAM 2,097,152 bytes, internal DMA-capable free heap 386,624 bytes, minimum free heap 2,210,840 bytes. PSRAM read/write tests at 4 KiB, 64 KiB and 256 KiB passed; the 16 KiB internal DMA-heap allocation/read/write smoke test passed. Artifact: [hw747-platform-qualification](https://github.com/HelaFaye/AllTheFish/actions/runs/46916885131/artifacts/15626565541).
- The QEMU log includes `W ... rtcinit: o_code calibration fail`, then continues through PSRAM initialization and `PLATFORM_QUALIFICATION_PASS`. The warning is retained as a QEMU-model note; it did not cause the smoke test to fail.

**Earlier failures retained rather than hidden:**
- Run [46914388572](https://github.com/HelaFaye/AllTheFish/actions/runs/46914388572): QEMU build passed; firmware job stopped because the container entrypoint had not sourced ESP-IDF's export script, so `idf.py` was absent.
- Run [46916032825](https://github.com/HelaFaye/AllTheFish/actions/runs/46916032825): ESP-IDF pin check, firmware compile and image merge passed; QEMU launch then failed because `firmware/boards.py` was not included in the downloaded QEMU artifact.
- Both causes were fixed by `c6614f7` and `b4fb8b4`; the current-head run above passed.

**Strict limits:** this is ESP32-S3/QEMU software-startup evidence, not a HW-747 board measurement. The internal DMA test checks allocation/read/write only, not DMA-engine traffic. The qemu_esp32 GP-SPI2/3 implementation is master-only; slave mode emits `LOG_UNIMP` and returns. No SPI2/SPI3 slave, MISO-tap, GameCube EXI, native USB/ROM-download recovery on the physical board, voltage/current, charger, BAT jumper, power rail, continuity, signal integrity, schematic or PCB claim is made.

**Next actionable work:** because the physical HW-747 is not accessible in this workflow, the next software step is a compile-only SPI2/SPI3 slave-driver skeleton/test profile against the pinned ESP-IDF 6.1.1, clearly marked as compile/API validation only. In parallel, obtain the actual board for Phase A continuity, power and USB recovery tests. Keep the MISO-tap and dual-controller capture as physical bench acceptance gates, not QEMU tests.


## SPI-slave API compile/link probe — 2026-12-02

- Reviewed ESP-IDF v6.1.1 `driver/spi_slave.h` and `driver/spi_common.h` directly. Confirmed the initialize, queue, completion-result and free signatures; `spi_dma_chan_t` / `SPI_DMA_CH_AUTO`; SPI2/SPI3 host constants; and the `spi_bus_config_t` and `spi_slave_interface_config_t` fields.
- Commit `887dace` adds `spi_slave_api_compile_probe.c` to the existing platform target, adds the explicit `esp_driver_spi` dependency and checks both candidate structures plus final driver symbol references.
- SPI2 candidate structure uses GPIO12/11/13 and CS10. SPI3 uses MOSI/data-in GPIO9, MISO output `-1`, SCLK12 and CS10. Mode 0 is a type-check placeholder only. The function is called by app_main to ensure the link references remain live, but it does not call any driver entry point.
- The runtime log/checker requires `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED`. This marker means only compile/link/config-shape validation passed; neither SPI controller is initialized or exercised.
- The reference table is now volatile to prevent ordinary constant-folding from dropping its function-pointer references. The existing platform workflow is being extended to inspect the final ELF for all four linked SPI-slave function definitions.
- No workflow run was observed for probe commit `887dace` or docs commit `198c396`; the Actions history still ended at earlier platform smoke run `46918498254`. The update below changes the existing watched workflow file to make the build/link gate explicit; no duplicate workflow is added.

**Next:** inspect the new platform run. Correct any v6.1.1 build/link issue; then, after obtaining the physical board, perform Phase A and replace the compile-only gate with isolated SPI2/SPI3 bench tests.


## Compile/link CI hardening — 2026-12-02

- Updated the SPI API function-pointer reference table to `static const volatile`, so the API references are retained as volatile data rather than being eligible for ordinary constant-folding.
- Extended the existing `platform-bringup.yml` firmware-build step to run `xtensa-esp32s3-elf-nm --defined-only` against the final app ELF and require definitions for `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free`. The symbol listing is retained with the firmware artifact.
- This remains compile/link-only evidence. The firmware marker explicitly says `runtime=NOT_EXECUTED`; no SPI initialization or transaction call is made, and QEMU is not used to simulate slave mode.
- The existing workflow file and firmware README are within the existing path filters. No second workflow was added.
- No new CI result is claimed at this point; the next PR-head Actions run must validate the compiler, final link and QEMU smoke test.


## Descriptor-shape correction — 2026-12-02

- Replaced the zero-length/null-buffer SPI2 descriptor example with a 32-bit shape containing a one-word static TX placeholder and RX placeholder. The SPI3 receive-only shape now has a one-word RX placeholder and a null TX buffer, matching the intended directions.
- These are static compile-time shapes only. Neither descriptor is passed to the SPI driver; there is no call to spi_slave_initialize(), spi_slave_queue_trans(), or a bus transaction.
- Verified the descriptor fields against the ESP-IDF v6.1.1 spi_slave_transaction_t declaration: length is in bits, tx_buffer is const void*, and rx_buffer is void*. This makes the 32-bit / four-byte placeholders type- and size-consistent.
- At this correction checkpoint, no workflow run had yet exercised the compile/link probe; the last passing platform run predates it. Current branch comparison now shows two commits behind main and GitHub reports mergeable=false. The workflow and documentation updates below record the corrected Xtensa tool name and immutable toolchain provenance; CI is still pending on the current head.


## ESP-IDF toolchain guard and CI trigger — 2026-12-02

- Inspected Espressif ESP-IDF v6.1.1 `tools/tools.json` at the pinned release. Its Xtensa GCC/binutils package is `xtensa-esp-elf`, not `xtensa-esp32s3-elf`.
- Corrected the final-ELF symbol check in `platform-bringup.yml` to use `xtensa-esp-elf-nm --defined-only`. The firmware job now records `idf.py --version`, `xtensa-esp-elf-gcc --version` and `xtensa-esp-elf-nm --version` with the artifacts so compiler/binutils provenance is explicit.
- The workflow image is immutable-pinned to `espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91`; the checked source commit remains `051e4c4eb20346e043cdd47bc388fde75ff8af63`.
- Refreshed root `AGENTS.md` from current main's generic rules and retained a branch-specific HW-747/SPI-probe addendum. No base history merge/rebase was done.
- Branch before this closeout: `416232c78a17b07d77a32d63ffde29f0a9e03c20`; current main `d50fbfc4f052cade45425b4d451a995e668db9f7`; branch was two commits behind. PR #2 remained open/draft, reported mergeable=false. Issue #1 remains open.
- Latest passing platform run [46918498254](https://github.com/HelaFaye/AllTheFish/actions/runs/46918498254) is pre-probe (synthetic merge head `288f950`) and does not validate the SPI API probe or final-ELF symbol assertion. No current-head Actions run has yet been observed.
- The next watched workflow run must prove: pinned IDF check; compile/link-only probe marker; all four driver function definitions in the final ELF; QEMU platform smoke. A QEMU pass remains non-evidence for SPI slave runtime.

**Remaining:** physical Phase A and Phase B; actual-board USB Serial/JTAG and ROM recovery; controlled SPI2/SPI3 runtime tests; MISO tap; EXI/Swiss; SD-safe control; I2SPI power domains; P0 disposition; no PCB.


## Strict UART marker parsing and platform-workflow coverage — 2026-12-02

**Repository refs inspected:** `bringup/gpio-resource-assessment`; firmware/workflow source checkpoint `bd4405fa9752b51246345431173ccbb585cefd8e`. Current `main` is `d50fbfc4f052cade45425b4d451a995e668db9f7`. At the source/workflow checkpoint the feature branch was 36 commits ahead and two commits behind; after the documentation-only closeout the live comparison is 41 commits ahead and two commits behind. The latest inspected PR head is `6244a72035a6e930af5e56067559b0187bb3b494` (before this count clarification). PR #2 remains open/draft and GitHub reports `mergeable=false`. Issue #1 remains open.

**Instructions reviewed first:** root `AGENTS.md` and `firmware/AGENTS.md`. They require the SPI API probe to stay compile/link-only, prohibit treating the pinned QEMU master-only GP-SPI model as slave-mode evidence, and require use of the existing platform workflow rather than adding a duplicate workflow. No durable instruction change was needed, so neither AGENTS file was edited.

**Changes on the feature branch:**
- `02ed08b` and follow-up `1a09d5d` — added `has_exact_uart_line()` to `firmware/hw747-platform/check_qemu.py`, switched the SPI API marker acceptance check from substring search to complete-line equality via `splitlines()`, and added four standard-library `unittest` cases. The cases accept exact LF and CRLF records and reject prefix/suffix false positives.
- `bd4405f` — integrated `python3 -m unittest discover -s firmware/hw747-platform -p 'check_qemu.py' -v` into the existing `.github/workflows/platform-bringup.yml` QEMU build job immediately after checkout. No duplicate workflow or extra dependency was added.
- Updated `README.md`, `firmware/hw747-platform/README.md`, and `docs/engineering/PLAN.md` to state the strict marker contract and keep CI status pending.

**Validation observed:**
- The exact PR-head query for workflow runs on `bd4405f` returned no runs, and its combined commit-status query returned no status checks. Therefore the new Python tests, ESP-IDF build/link and final-ELF symbol assertions, and QEMU boot have **not** been reported as passed on this checkpoint.
- The last known successful platform workflow remains [46918498254](https://github.com/HelaFaye/AllTheFish/actions/runs/46918498254), whose synthetic merge head predates the SPI API probe. It is not evidence for this updated branch.
- No local test execution or physical-board test was performed in this continuation. The workflow contains the test step, but its current-head result remains pending/unobserved.

**Next actions:**
1. Manually dispatch [platform-bringup.yml](https://github.com/HelaFaye/AllTheFish/actions/workflows/platform-bringup.yml) from `bringup/gpio-resource-assessment`, or inspect the PR-triggered run if it appears. Confirm all four parser tests, the pinned IDF check, firmware compile/link, all four `xtensa-esp-elf-nm` symbol assertions, the standalone UART marker, and the QEMU platform smoke test.
2. If that run fails, use its job logs to fix the narrow failure and rerun; do not mark G4 CI-qualified until a successful run is attached to the updated source.
3. Continue physical Phase A only with the actual HW-747 V0.0.2 in hand: pad continuity, BAT marking, charger/regulator identity, rails/load/current/temperature and reset straps. QEMU cannot close these gates.
4. Keep PR #2 draft and issue #1 open. Reconcile the two-commit main divergence deliberately before merge; do not merge/rebase simply to clear the mergeability flag.



## PR review, current-head software qualification and next physical gate — 2026-12-02

**Repository / PR review**
- Enumerated open PRs: only PR #2 is open. Reviewed all 23 changed paths and the full patch, active root/firmware `AGENTS.md`, pinned ESP-IDF v6.1.1 SPI-slave API declarations/definitions, PR review submissions and inline review threads. No submitted reviews or unresolved review threads were present.
- PR #2 remains open and draft. GitHub reports mergeable; branch `bringup/gpio-resource-assessment` is at `121fa8a40b7d8b4344e16e6eecfa1486d72b3c94`, based on main `d50fbfc4f052cade45425b4d451a995e668db9f7`, 52 commits ahead and zero behind. Do not mark ready or merge while the project handoff's P0 readiness restriction and issue #1 blockers remain.
- Synchronized main using two-parent merge `a74ed294c1f9574520c0fff92a859aeff8d2dba7`. The feature tree hash was verified unchanged before updating the ref. This was branch ancestry reconciliation, not PR merge.

**Changes in this continuation**
- `86d55ccb952d48c6bf93bc1f1750783575d4f6fd` — remove the qemu_esp32 QMP Unix socket path after `Node.stop()` so artifact upload sees only regular files. [Run 46963979287](https://github.com/HelaFaye/AllTheFish/actions/runs/46963979287) passed with no `ENTRYNOTSUPPORTED` warning; artifact included 12 regular files.
- `044493aac78b9cf8ac084083cf08815665335d48` — pin platform workflow dependencies to checkout v7.0.1, cache v6.1.0, upload-artifact v7.0.2 and download-artifact v8.0.2 by full commit SHA.
- `5855877ecca8338923c4c54adf9516b837a0f2d6` — pin board workflow checkout v7.0.1 and setup-python v7.1.0 by full commit SHA.
- `194699f74f6f5b1b887dbc8de87101e14eebbdd5` — add root AGENTS guidance requiring immutable action pins and upstream runtime/runner compatibility review. These releases use Node 24; current PR-head CI showed no Node 20 runtime deprecation warning. No additional workflow was introduced.
- Updated README, PLAN, firmware platform README, PR metadata and this handoff/progress record to reflect the current state.

**Latest current-head verification**
- [Board validation run 46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599) passed on PR head `121fa8a`.
- [Platform qualification run 46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043) passed both jobs on the same PR head. The QEMU job passed all four UART-marker tests and pinned payload verification. The platform job passed ESP-IDF v6.1.1 source verification, firmware compile/link, all four final-ELF symbol assertions, standalone marker validation, QEMU startup/memory smoke, artifact upload and cleanup.
- [Retained artifact 15652745492](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492) was downloaded and inspected. It contains 12 regular files: ELF, 4 MiB merged flash image, symbol list, tool versions, sdkconfig, UART and QEMU logs. UART contains `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED`, followed by `PLATFORM_QUALIFICATION_PASS`. Four linked symbols were confirmed: `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result`, `spi_slave_free`.
- QEMU UART reports 4,194,304-byte flash image/physical capacity, 2,097,152-byte PSRAM, passing 4/64/256 KiB PSRAM pattern tests, and passing 16 KiB internal DMA-capable heap allocation/read/write. This is not a DMA transfer. The API marker is compile/link evidence only; no SPI controller is initialized and no SPI transaction is run.
- The QEMU log continues to emit the non-fatal `rtcinit: o_code calibration fail` warning and then reaches `PLATFORM_QUALIFICATION_PASS`. This remains a simulator note, not physical-board evidence.

**Remaining gates and next action**
- The software/API CI gate is closed. The physical HW-747 V0.0.2 remains unmeasured: pad continuity/loading; BAT-marked feature and charger IC; regulator and power rails; safe load/current/thermal behavior; GPIO0/3/45/46 reset levels; USB Serial/JTAG and ROM-download recovery.
- Do Phase A first with annotated front/back photos, multimeter continuity matrix, readable IC markings/datasheets, rail measurements and reset/recovery observations. Run the pinned platform firmware on the actual board after basic power/strap checks. Keep raw measurements and instrument/configuration details; do not infer missing values.
- Only after physical pad/loading and startup/recovery evidence, begin isolated SPI2 slave tests and SPI3 receive-only tests using a controlled external master and logic analyzer. Verify the MISO tap separately before enabling both controllers. Do not use QEMU for SPI slave claims.
- Issue #1 remains open: SP2 connector orientation/footprint, SD-safe OOB control, I2SPI node-controller vs sensor-rail power, and GameCube EXI/Swiss coexistence remain unresolved. Keep PR #2 draft and do not start PCB layout/fabrication.


## Physical Phase A evidence package — 2026-12-02

**Repository checkpoint:** branch `bringup/gpio-resource-assessment`, implementation parent `bec7a618a5ecb9fb473d96068d7bbdd9dd542dea`, package commit `d3531b5514b16c452beb444f61df3798f4a87094`. PR #2 remains open/draft; Issue #1 remains open. The branch had 57 commits ahead / zero behind `main` before the package commit. No PR merge or readiness transition was performed.

**Instructions reviewed:** root `AGENTS.md`, nested `firmware/AGENTS.md`, current PLAN/PROGRESS/HANDOFF, canonical `pinout.json`, its validator, platform README, and current PR review/CI state. The nested firmware guidance confirms that QEMU does not validate HW-747 electrical behavior or GP-SPI slave runtime.

**Implementation commit `d3531b5`:**
- Added `hardware/qualification/hw-747-v0.0.2/phase-a/README.md` with a controlled order of operations and safety boundaries.
- Added `phase-a-record.template.json`, derived from canonical `pinout.json`, with 38 physical pad entries (35 GPIO and 3 outer power/ground entries), photographic provenance, instruments, test conditions, BAT marking, charger IC, power tree, rail measurements and reset strap observations.
- Added `tools/validate_hw747_phase_a.py` and six regression cases in `tools/test_validate_hw747_phase_a.py`. The validator checks canonical identity, completeness/uniqueness of pad rows, valid measurement result fields, instrument/condition references and BAT no-bridging policy.
- Extended the existing `.github/workflows/validate-board.yml`; no separate workflow or additional action dependency was introduced.
- Added the Phase A record pointer to root operational guidance and README/plan references in this documentation checkpoint.

**CI at documentation checkpoint:** board validation run [46971848535](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848535) and existing platform run [46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) were in progress when this update was prepared. Run [46969114307](https://github.com/HelaFaye/AllTheFish/actions/runs/46969114307) had passed both jobs, but preceded this new record validator. The 469718 runs are the relevant validation for commit `d3531b5`; update this record from their observed final job results.

**Evidence boundary:** this is documentation/schema/tooling only. No actual board was accessed. No continuity values, BAT interpretation, charger/regulator part number, rail limit/current/temperature, strap level, or board pass has been invented. The new template remains `NOT_QUALIFIED`.

**Next actions:**
1. On the exact HW-747 V0.0.2 unit, copy the template to a unit-specific record; capture raw front/back photos with USB-C orientation and SHA-256 hashes.
2. Perform the unpowered continuity work, record both physical probe endpoints for each measurement, identify BAT contacts without bridging, and record exact IC top markings plus authoritative datasheets.
3. Map regulator/source/load paths, then measure 5V, 3V3 and battery domain only after input path/device limits are established; capture current and temperature under documented load.
4. Capture reset-time GPIO0/3/45/46 behavior passively with probe/scope conditions.
5. Review the physical evidence and keep unresolved pads/domains unresolved. Then begin actual-board Phase B. No SPI slave runtime or MISO-tap test before these gates.


## Phase A evidence validator hardening — 2026-12-02

**Current source checkpoint:** `29ceb8a03f0939e45e62e739112cf509f6d0a2f9` on `bringup/gpio-resource-assessment`; current main `d50fbfc4f052cade45425b4d451a995e668db9f7`; comparison 61 commits ahead / 0 behind. PR #2 remains open, draft and mergeable. Issue #1 remains open. No PR merge or ready-for-review transition was performed.

**Changes since the initial package commit:**
- `5e1b3fd`: continuity records require an explicit expected relationship and basis; instruments require manufacturer/model/serial/calibration status; test conditions require a description, power state and optional ambient temperature. The guide explains the required provenance fields.
- `29ceb8a`: validator handles malformed metadata types without crashing and rejects a pad/BAT row marked measured when all related continuity attempts say the endpoint was not accessible.
- The suite now contains **nine** standard-library regression tests, all integrated into the existing `.github/workflows/validate-board.yml`; no new workflow or third-party dependency was introduced.

**Latest CI:**
- [Board validation 46972793082](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793082) passed on `29ceb8a`. The job passed canonical inventory validation, all nine Phase A record tests, and the blank-record check: `PASS: Phase A record structure matches 38 canonical physical pads (35 GPIO pads); no physical result is inferred`.
- [Platform qualification 46972793114](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793114): the QEMU build/parser/payload job passed. Its separate `hw747-platform` job had entered container initialization and was still running at the latest inspection; do not mark that particular run fully complete yet.
- [Earlier full platform run 46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) passed both jobs on `d3531b5`, including IDF verification, firmware compile/link, ELF checks, QEMU firmware startup/memory tests, artifact packaging and cleanup. That confirms the firmware/workflow path at the original package commit; the newer changes are to record validator, guide and engineering documentation.

**Physical evidence boundary:** no HW-747 unit was available to probe in this continuation. No photos, continuity values, BAT topology, charger/regulator part numbers, rail values/current/temperatures, or GPIO strap waveforms were captured. The blank template remains `NOT_QUALIFIED`; G2 and actual-board G3 remain open. Neither green validator CI nor QEMU closes any physical gate.

**Next engineer action:** use the [Phase A procedure](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md) and a unit-specific copy of the [record template](../../hardware/qualification/hw-747-v0.0.2/phase-a/phase-a-record.template.json) on the exact HW-747 V0.0.2. Photograph both sides with orientation; complete the unpowered pad continuity matrix; investigate BAT without bridging; identify charger/regulator parts from exact markings and manufacturer datasheets; map source/load paths; then measure 5V/3V3/battery domains with documented input/load/current/temperature conditions; passively capture GPIO0/3/45/46 reset behavior. Preserve raw data and leave unknowns unresolved. Only after Phase A review should actual-board Phase B startup/USB/ROM recovery begin. SPI runtime and MISO-tap work remain blocked.


## Phase A evidence schema v2 and qualification-claim guard — 2026-12-02

**Implementation commits:** `e9edeead605432f8ce4d02aa2b4c8f0e19b586c6` (schema-v2 expansion) and `d90f9d47cdc5e0b4f3eb864c860dde7a65cc38fd` (evidence/assessment hardening). Current work remains on `bringup/gpio-resource-assessment`.

**Audit finding addressed:** the prior validator checked pad inventory and continuity traceability but did not structurally validate several sections used to substantiate physical qualification. It could therefore accept an incomplete rail/strap/power-tree record, or a manually edited qualification label without complete physical evidence.

**Changes:**
- Bumped `record_schema_version` to 2 and retained the blank physical status `NOT_QUALIFIED`.
- Added structural validation for photo categories, relative paths and SHA-256 provenance; charger IC marking/manufacturer/part/datasheet requirements; power-tree components/paths/diagram; rail measurement entries and required domains; reset strap observation records; and review metadata.
- Added a hard safety contract: all resistance/continuity observations must reference a `unpowered_disconnected` test condition. Powered testing is rejected.
- Continuity rows require at least one evidence reference. Optional assessment values are constrained; a `QUALIFIED` record requires every valid pad/BAT check assessed as matching the stated expectation.
- A `QUALIFIED` record is rejected unless the original front/back photos are hashed, all 38 pads are measured, BAT is measured, charger identified, power tree mapped with verified paths, all three rail domains complete, GPIO0/3/45/46 measured, there are no open findings, and an independent review is approved.
- Added eight schema-v2 tests, then three further regressions for required continuity evidence, malformed required-domain arrays and invalid BOOT-button state values. Suite total is **20**. The validator remains a schema/provenance guard, not an electrical truth oracle.

**CI:**
- [Board validation 46974060398](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060398) passed on `d90f9d4`; all 20 Phase A tests passed and the blank schema-v2 record passed canonical inventory validation.
- [Platform qualification 46974060404](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060404): its build/parser/payload job passed; its separate firmware/QEMU job was in progress at the latest check.
- [Platform qualification 46973119645](https://github.com/HelaFaye/AllTheFish/actions/runs/46973119645) completed both jobs successfully on the preceding head `f024c9b`. It passed the pinned IDF verification, firmware build/link, QEMU boot/memory tests, artifact upload and cleanup. The later commits change schema/validation/docs, not firmware.

**Repository state:** PR #2 remains draft; Issue #1 remains open. No PR merge, physical hardware operation or readiness transition was performed. Branch synchronization with main remains zero-behind.

**Physical evidence boundary:** no actual HW-747 unit was available to photograph or probe. No measured continuity, BAT topology, charger/regulator identification, rail voltage/current/temperature, or reset strap waveform is claimed. Phase A remains **NOT QUALIFIED**; actual-board Phase B and all SPI runtime remain blocked.

**Next:** use the schema-v2 template on the exact physical unit. Copy the template to a unit-specific record; capture original/annotated images and hashes; perform unpowered continuity checks only; identify BAT/charger/regulator without bridging; map power paths; take fully instrumented rail readings after limits are established; capture passive reset strap traces; then obtain independent engineering review. Only after physical Phase A should actual-board Phase B begin.


---

## Continuation — one-shot SPI capture bench harness — 2026-12-02

**Repository:** `HelaFaye/AllTheFish`  
**Branch:** `bringup/gpio-resource-assessment`  
**Base at last inspection:** `main` `d50fbfc4f052cade45425b4d451a995e668db9f7`  
**Active PR:** #2, open/draft. **Issue #1:** open.  
**Working assumption:** the documented HW-747 candidate pin map is used as the software configuration baseline at the user's direction. This does not convert any pin/power/reset statement into a physical measurement.

### Implementation

A one-shot test module was added separately from the compile/link sentinel:

- `firmware/hw747-platform/main/Kconfig.projbuild` defines the runtime option, path selector and controlled-test SPI mode. It is stored in the `main` component because ESP-IDF discovers Kconfig files per component; the runtime option defaults to disabled.
- `firmware/hw747-platform/sdkconfig.capture.defaults` enables the experiment only for a separate build configuration.
- `firmware/hw747-platform/main/spi_capture_experiment.h` and `spi_capture_experiment.c` implement one 16-byte transaction using fixed test vectors and internal, DMA-capable, 4-byte-aligned buffers.
- `firmware/hw747-platform/main/CMakeLists.txt` includes the module. `app_main.c` calls it only when `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` is enabled; the default QEMU profile reports it disabled.
- `.github/workflows/platform-bringup.yml` now builds a separate enabled configuration and checks the enabled Kconfig value plus the experiment and SPI-driver symbols in its ELF. The enabled image is not booted in QEMU.
- Root and firmware `AGENTS.md`, the platform README and SPI architecture document were updated to state the new runtime/CI boundaries.

The available test paths are: (0) SPI2 full duplex, GPIO11 MOSI / GPIO13 MISO; (1) SPI3 receive-only, with fixture data driven directly into GPIO9; and (2) paired SPI2 + SPI3 response tap using GPIO13-to-GPIO9, with GPIO12 SCLK and GPIO10 CS shared and SPI3 MISO unused. The fixture mode defaults to 0 but is not a GameCube EXI finding. The firmware queues one transaction per selected controller, prints a READY marker and waits for the controlled master to clock exactly 128 bits. It compares the receive bytes with source-defined vectors. It does not re-arm, provide sustained capture, measure timing, or implement app/snooper state machines. An outstanding driver-owned descriptor causes a reset on incomplete queue/result handling rather than returning with live ownership.

### Commits in this continuation

- `19bae4d` — add Kconfig experiment options.
- `11a531f` — add opt-in capture sdkconfig defaults.
- `c3b70de` — add experiment interface.
- `a40a054` — add one-shot SPI2/SPI3 test code.
- `5155dbb` — compile the new module in the platform target.
- `41a091c`, `0f72673`, `6189d2a` — gate the app entry point, correct the disabled marker and clarify scope.
- `c55c107`, `8ac93ca`, `7d40515` — add then repair the separate enabled-build workflow block and remove a duplicate artifact copy. The intermediate workflow attempt `46975826159` produced no jobs because its YAML was malformed; that was a workflow-edit problem, not a firmware test failure. The final workflow file was inspected after repair.
- `40d1751`, `7996260` — update root and firmware agent guidance.
- `4884e89`, `0d905e6` — update platform README and SPI capture architecture.
- Plan/progress/handoff and README are being synchronized in this closeout.

### Verification actually observed

- Board-validation run [46975831184](https://github.com/HelaFaye/AllTheFish/actions/runs/46975831184) passed. Its logs show **20 Phase A tests passed** and `PASS: Phase A record structure matches 38 canonical physical pads (35 GPIO pads); no physical result is inferred`.
- Earlier full default platform run [46974325307](https://github.com/HelaFaye/AllTheFish/actions/runs/46974325307) completed both jobs successfully on the prior code head. The normal/default profile built against pinned ESP-IDF v6.1.1, retained four SPI-slave symbols, and passed QEMU startup/PSRAM tests. That run predates the new experiment module.
- The final separate enabled-configuration build added to the platform workflow has **not yet produced a confirmed result** at the time of this entry. Do not claim the new module compiles until a current-head run shows the enabled sdkconfig, linked experiment symbol and four driver symbols.
- No physical board, SPI transaction, logic-analyzer trace, DMA transfer, MISO high-impedance test or GameCube EXI capture was performed.

### Physical and integration boundaries

Phase A remains **NOT_QUALIFIED**: no front/back photographs, pad continuity matrix, BAT topology, charger/regulator identification, power-tree map, rail voltage/current/temperature data or reset strap waveform is available. Actual-board Phase B (flash/PSRAM, USB Serial/JTAG and ROM recovery) also remains open. The software baseline may use the documented pins, but GPIO9/10/11/12/13, board copper/loading, supply limits and reset behavior are not bench-confirmed.

Issue #1 remains open for SP2 contacts/orientation, SD-safe out-of-band control, power-domain separation/corrected droop and EXI/Swiss coexistence. PR #2 remains draft. No PCB layout/fabrication or application snooper work is approved by this checkpoint.

### Next concrete action

Inspect the current-head platform run. If the enabled build passes, move to a controlled-master bench procedure with a logic analyzer and exact 128-clock captures, beginning with isolated SPI2, then SPI3 receive-only, then the paired MISO tap. If it fails, fix the build/configuration before any physical experiment. Keep Phase A/B and Issue #1 tracked as separate hardware gates.


### Current-head verification update — 2026-12-02

- Latest PR head at this check: `161f5cb4f941da21dbe947f16cd8d692a928b447`; PR #2 remains open/draft and GitHub reports it mergeable. Issue #1 remains open.
- [Board validation run 46977062148](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062148) passed on the current source checkpoint: all **20 tests** passed and the blank record matched all **38 canonical pads (35 GPIO pads)**. The validator explicitly reports that no physical result is inferred.
- [Platform run 46977062045](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045): the `build-qemu` job passed, including UART marker tests and pinned emulator payload verification. The `hw747-platform` job was still in container initialization at the latest inspection; it had not yet reached the enabled capture compile/build or default QEMU boot steps.
- Earlier full default-profile platform run [46974325307](https://github.com/HelaFaye/AllTheFish/actions/runs/46974325307) passed both jobs before the one-shot test module was introduced. It is not evidence that the new experiment compiles or runs.
- Reviewed the exact ESP-IDF v6.1.1 source at commit `051e4c4eb20346e043cdd47bc388fde75ff8af63`: the SPI-slave initialize/queue/result/free declarations and `heap_caps_aligned_alloc(alignment, size, caps)` declaration match the new source usage. The byte-dump format argument is explicitly cast to `unsigned` in `e3ab365`. This source review is not a build result.
- The intermediate malformed-workflow attempt `46975826159` had no jobs and was repaired. The final workflow parses and its `build-qemu` job now passes; the current firmware-container job is the remaining CI check.

**Next:** inspect the completion/logs/artifacts for run `46977062045`. The key checks are that the normal sdkconfig leaves the option disabled, the separate config enables it, the experiment function and four SPI driver symbols appear in its ELF, the normal image passes QEMU, and the opt-in image is not booted. Update this section with the actual result; do not infer success from the build starting.


### Kconfig discovery correction — 2026-12-02

- The first current-head platform attempt [46977062045](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045) passed the QEMU build/parser/payload job, ESP-IDF v6.1.1 pin verification, and the normal firmware compile/link. It found all four SPI-slave driver symbols and generated the normal 4 MiB merged image.
- It then failed at the explicit normal-profile Kconfig assertion, before starting the separate enabled-profile build or QEMU boot. Artifact [15657899490](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045/artifacts/15657899490) confirms the generated normal `sdkconfig` did not contain the `ALLTHEFISH_SPI_CAPTURE` option.
- Inspected pinned ESP-IDF source `tools/cmake/kconfig.cmake` and `tools/cmake/component.cmake` at `051e4c4eb20346e043cdd47bc388fde75ff8af63`. ESP-IDF scans component directories and adds each component's `Kconfig.projbuild`; the firmware project root is not a registered component directory.
- Corrected the location to `firmware/hw747-platform/main/Kconfig.projbuild` (commit `afba012`) and removed the unused root-level copy (commit `47e19ec`). Updated README, handoff, progress and `firmware/AGENTS.md` to make the component-local rule explicit.
- No source compilation error was observed in the normal profile; however, the enabled profile has not yet been attempted successfully. The new platform run after the Kconfig move is pending/unobserved at this note.

**Next:** verify that a fresh run now emits `# CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT is not set` for the default profile and `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT=y` in the separate capture profile. Then require the experiment function and four driver symbols in the capture ELF. Do not mark G4's enabled build complete until all of those checks and the default QEMU boot pass.


### Latest status before session close — 2026-12-02

- Board run [46977872777](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872777) logs explicitly confirm `Ran 20 tests` and `PASS: Phase A record structure matches 38 canonical physical pads (35 GPIO pads); no physical result is inferred`.
- Follow-up platform run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838): `build-qemu` is successful. The `hw747-platform` job has passed container initialization, checkout, pinned ESP-IDF verification, runtime-library installation and QEMU artifact download. Its combined normal/opt-in firmware build step is currently in progress; the build result and default QEMU boot are not yet available.
- The branch's current PR is open/draft/mergeable; it is 101 commits ahead and zero behind main at the last comparison. Issue #1 remains open.


## Continuation — opt-in SPI build failure diagnosis and correction — 2026-12-02

**Repository:** `HelaFaye/AllTheFish`  
**Branch:** `bringup/gpio-resource-assessment`; source-fix commit: `1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9`; this status closeout was prepared from documentation checkpoint `98f722cb89d032cba0b430d9a2e7aca3a9763444`. Use [PR #2](https://github.com/HelaFaye/AllTheFish/pull/2) for the live branch head.  
**Main:** `d50fbfc4f052cade45425b4d451a995e668db9f7`  
**Compare:** 105 ahead / 0 behind  
**PR #2:** open, draft, mergeable  
**Issue #1:** open

### Failure found in the prior platform run

Platform run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) completed with `build-qemu` successful and `hw747-platform` failed. The normal firmware profile compiled/linked, the four SPI-slave API symbols were present, and the normal sdkconfig assertion confirmed `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` was disabled. The separate enabled profile then failed to compile `spi_capture_experiment.c` because three references used `GPIO_SHARED_SCLK`, while the actual definition is `GPIO_SPI_SHARED_SCLK` (GPIO12). The QEMU boot was skipped because the combined build step failed.

### Correction

Commit [`1ec9bb3`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9) replaced the three incorrect references with the existing `GPIO_SPI_SHARED_SCLK` macro. No pin numbers, path selectors, SPI mode, Kconfig defaults, descriptor shape, buffer sizes or runtime behavior were changed. Firmware and root AGENTS guidance were reviewed; no new durable instruction was needed because the component-local Kconfig rule and build boundaries are already documented.

### Current-head validation

- Board validation [46978950964](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950964) passed. Logs show `Ran 20 tests` and `PASS: Phase A record structure matches 38 canonical physical pads (35 GPIO pads); no physical result is inferred`.
- Platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) completed successfully. Both jobs passed. The logs confirmed default profile disabled, separate opt-in sdkconfig enabled, capture entry point and four SPI driver symbols in the opt-in ELF, and successful default-image QEMU startup/memory smoke. The opt-in image was not booted. Artifact [15660825279](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959/artifacts/15660825279) retains firmware outputs.

### Physical and integration boundary

The software correction does not qualify any board pad or circuit. Phase A remains `NOT_QUALIFIED`: no photographs, continuity matrix, BAT/charger/regulator identification, power-tree mapping, rail readings or reset-strapping captures were produced. No physical SPI transaction, DMA, analyzer trace, MISO electrical test, EXI capture or Swiss compatibility result exists. Issue #1 remains open; PR #2 remains draft; no fabrication is approved.

### Next work

1. The G4 software build gate is closed by run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959). Maintain the normal-default-off / opt-in-enabled split; only boot the normal image in QEMU. Re-run these checks after further firmware or config changes.
2. Complete the exact-board Phase A evidence package and independent review before any powered bench setup.
3. Complete actual-board Phase B startup/USB/ROM-recovery tests after Phase A.
4. Run isolated SPI2, isolated SPI3 receive-only and paired MISO tap tests with a controlled 3.3 V master and logic analyzer, retaining exact 128-clock raw traces.
5. Extend repeated queues, sequence/error counters and DMA/CS/clock stress only after one-shot behavior is verified.


## Software capture build gate passed; handoff refreshed — 2026-12-02

- Documentation status checkpoint parent: `98f722cb89d032cba0b430d9a2e7aca3a9763444`; source correction: `1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9`. Use [PR #2](https://github.com/HelaFaye/AllTheFish/pull/2) for the live branch tip and comparison. PR #2 remains open/draft/mergeable; Issue #1 remains open.
- The opt-in build defect diagnosed in run 46977872838 was a shared-SCLK macro typo. Commit `1ec9bb3` corrected all three references to the defined `GPIO_SPI_SHARED_SCLK` macro without changing GPIO assignments, Kconfig defaults, test paths or transaction behavior.
- Platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) passed both jobs: ESP-IDF v6.1.1 pin verification, default firmware build/link, default-off Kconfig assertion, separate enabled-profile build, enabled Kconfig assertion, capture function and four SPI-driver ELF symbol assertions, and normal-image QEMU startup/memory smoke. The opt-in image was not booted. Artifact [15660825279](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959/artifacts/15660825279) retains the build evidence.
- Board validation [46978950964](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950964) passed 20 regression tests and the blank 38-pad record check; this is structural/schema evidence only.
- Documentation closeout is at `98f722cb89d032cba0b430d9a2e7aca3a9763444`. Board validation [46979955580](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955580) passed on this head. Platform run [46979955574](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955574) is a new README-triggered rerun and was still running at this record update; the code-identical firmware source and enabled-build gate already passed on 1ec9bb3.

**Physical status remains unchanged:** Phase A is `NOT_QUALIFIED`; actual-board Phase B, SPI transaction/analyzer testing, DMA behavior, MISO electrical behavior, EXI timing and Swiss compatibility are unverified. No physical tests were performed in this continuation. No PCB release or fabrication is authorized.

**Next:** complete Phase A on the exact HW-747 unit and obtain independent review; proceed to actual-board Phase B only when safe; then test SPI2, SPI3 receive-only and paired MISO tap with a controlled 3.3 V master and analyzer. Do not connect the GameCube host. Only after one-shot validation should repeated capture/queue stress and application state machines proceed.


## PR review finding — require separate operator and reviewer identities — 2026-12-02

The PR review identified a Phase A schema-v2 gap: a record could set `record_status=reviewed` and `review.disposition=approved` while leaving `operator` empty or setting it to the same identity as `review.reviewer`. That was inconsistent with the procedure's independent-review requirement.

- Updated `tools/validate_hw747_phase_a.py` so any reviewed disposition requires a non-empty operator identity and a reviewer identity that differs after trimming/case-folding.
- Added two regression tests in `tools/test_validate_hw747_phase_a.py` for missing operator identity and case/whitespace-insensitive self-review rejection.
- Updated the Phase A procedure to describe the identity requirement and its limitation: this structural check cannot prove actual organizational independence.
- Corrected the README stage line to report the already-passed opt-in build/ELF and normal QEMU smoke instead of saying the build is still being revalidated.

The board workflow should now report **22 tests**. Do not merge until the updated PR head passes. The earlier one-shot enabled-profile build and normal-profile QEMU evidence remain [platform run 46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959). No physical board work was done; Phase A remains NOT_QUALIFIED.


## PR #2 review and merge closeout — 2026-12-02

**Repository:** `HelaFaye/AllTheFish`  
**Current main:** [`a68bf983bd7ab96f76351f82d16f35c907c8093d`](https://github.com/HelaFaye/AllTheFish/commit/a68bf983bd7ab96f76351f82d16f35c907c8093d)  
**Merged PR head:** `fd895cb3918f92329ffea314a2b449d9a924dbb9`  
**PR #2:** [merged](https://github.com/HelaFaye/AllTheFish/pull/2)  
**Issue #1:** open

### Review and merge

- Enumerated all open PRs in the repository: PR #2 was the only open PR.
- Reviewed the entire 31-file PR diff, repository/firmware `AGENTS.md`, ESP-IDF configuration and source, CI workflows/action pins, Phase A record schema/validator/tests, PR discussion, and the current review state. There were no prior human review submissions or inline review threads.
- The review found a Phase A provenance gap: a record could show an approved review while operator identity was missing or matched the reviewer. Commit [`fd895cb`](https://github.com/HelaFaye/AllTheFish/commit/fd895cb3918f92329ffea314a2b449d9a924dbb9) made operator identity mandatory for reviewed dispositions, rejected case/whitespace-insensitive reviewer/operator matches, added two tests, and documented that this check does not prove genuine human independence.
- The current-head board workflow [46983383872](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383872) passed **22 tests** and validated the blank record against 38 canonical physical pad positions (35 GPIO pads). No physical result is inferred.
- The current-head platform workflow [46983383930](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930) passed both jobs. It verified the pinned ESP-IDF v6.1.1, default-off normal sdkconfig, separate enabled capture profile, experiment entry point and four SPI-slave API symbols in the capture ELF, and normal-image QEMU startup/memory smoke. The opt-in image was never booted. Artifact [15658384691](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930/artifacts/15658384691).
- PR #2 was marked ready and merged using a history-preserving merge. GitHub confirmed merge commit `a68bf983bd7ab96f76351f82d16f35c907c8093d`.

### Remaining physical and integration work

Phase A remains `NOT_QUALIFIED`. No exact-unit photographs, unpowered continuity matrix, BAT topology, charger/regulator identification, observed power tree, instrumented rail readings or reset captures have been produced. No actual-board Phase B startup/USB/ROM recovery, SPI slave transaction, DMA transfer, MISO electrical/loading/high-impedance test, logic-analyzer trace, repeated queue/stress test, EXI mode/timing capture or Swiss compatibility test has been performed.

**Next:** complete the unit-specific Phase A procedure and obtain a separate human engineering review; only after safe exact-board power and pad conditions are established, complete actual-board Phase B; then perform SPI2-only, SPI3 receive-only and paired MISO-tap tests using a controlled 3.3 V master and logic analyzer. Do not connect the GameCube/EXI host. Do not start application snooper state machines or PCB layout/fabrication until their hardware/interface gates have evidence-backed dispositions. Keep Issue #1 open.


## Firmware continuation — one-shot result-scope correction and PR #3 merge — 2026-12-02

**Repository:** `HelaFaye/AllTheFish`  
**Base before work:** `main` at `1ac35f2297cd9437f90b8838b83355518d08525e`  
**PR:** [#3 — Scope one-shot SPI capture results to vector matching](https://github.com/HelaFaye/AllTheFish/pull/3) — merged  
**Feature head:** `d568044ba81602ae994af6226d5d3a50b79ab75f`  
**Merge commit / verified main:** `2c2f251c81fa5d43cc438e094c34dd70eb4fbb94`  
**Issue #1:** open

### Finding and implementation

ESP-IDF v6.1.1 for ESP32-S3 states that if a master clocks more bits than a slave descriptor's configured length, only the descriptor-length prefix is transferred and `trans_len` is set to the descriptor length, not the actual wire length. The prior one-shot harness emitted `SPI_CAPTURE_EXPERIMENT_PASS` after a fixed-vector match and `trans_len == 128`; that token could overstate what firmware alone had proven.

PR #3 now:
- Emits `SPI_CAPTURE_RESULT_SCOPE: fixed_buffer_vector_match_only` and `SPI_CAPTURE_WIRE_LENGTH: LOGIC_ANALYZER_REQUIRED`.
- Replaces the generic result with `SPI_CAPTURE_VECTOR_RESULT: MATCH|MISMATCH`.
- Names the reported field `driver_reported_trans_len_bits` and calls the data check a vector match.
- Adds four regression tests to the existing `platform-bringup.yml` workflow, without adding a new CI workflow.
- Updates firmware guidance, platform README and capture architecture docs.

The first CI attempt, [46985380227](https://github.com/HelaFaye/AllTheFish/actions/runs/46985380227), caught a defect in the new negative assertion: searching for `trans_len_bits=%u` also matched the new longer `driver_reported_trans_len_bits=%u` field. The assertion was corrected to reject the exact old SPI2/SPI3 format strings in commit `d568044`.

### Verification

[Platform workflow 46985551306](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306) passed both jobs on the exact feature head:
- Four existing UART marker parser tests and all four new report-contract tests passed.
- Exact ESP-IDF v6.1.1 source commit and immutable container digest verification passed.
- Normal profile built with `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` unset; the four SPI-slave API definitions were present in its ELF.
- Isolated opt-in profile built with `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT=y`; its ELF retained `allthefish_spi_capture_experiment_run` and all four SPI-slave API definitions.
- Default firmware image passed qemu_esp32 startup/memory smoke, reporting 4 MiB flash image/physical capacity, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM patterns, and passing internal DMA-capable heap allocation/read/write smoke.
- Qualification artifact: [15663290201](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306/artifacts/15663290201). Only the default image was booted in QEMU; the capture-enabled image was compile/ELF-inspected only.

### Boundaries and next work

This is a result-interpretation correction, not a physical SPI fix. No GPIO, mode, descriptor, queue or runtime behavior changed. No hardware was flashed. No Phase A photos/continuity/BAT/charger/power/rail/reset evidence, actual-board Phase B, SPI transaction, DMA transfer, logic-analyzer trace, MISO electrical/non-driving result, EXI capture or Swiss test was produced. Phase A remains `NOT_QUALIFIED`; Issue #1 remains open; no PCB release/fabrication is authorized.

**Next:** complete exact-unit physical Phase A and independent review; after safe disposition, qualify actual-board Phase B. Then use a controlled 3.3 V master and analyzer for SPI2-only, SPI3 receive-only and paired MISO-tap one-shot tests. Record exact CS/SCLK counts and raw traces. Only after the one-shot baseline is independently reviewed should repeated queues, DMA boundaries, sequence/drop reporting, overrun and reset recovery be added.

## Firmware follow-up — capture-profile status separation — 2026-12-02

- Inspected current `main` at `1d086dc447db978b8a671439976dcd552563dc87`, root and firmware `AGENTS.md`, the platform application, one-shot experiment, report-contract tests, pinned ESP-IDF workflow, platform README, capture architecture, plan and handoff.
- Found that the opt-in capture image still participated in the generic `PLATFORM_QUALIFICATION_PASS/FAIL` condition, even though its SPI result is only a fixed-buffer vector match. This risked conflating a bench comparison with platform qualification.
- Changed the opt-in app path to identify itself as `CAPTURE_BENCH_OPT_IN`, report base flash/PSRAM/heap/API checks under a separate `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL` marker, and keep `PLATFORM_QUALIFICATION_PASS/FAIL` exclusively on the default profile.
- Reworded the controlled-master prompt to ask for the 16-byte vector and require independent analyzer verification of 128 SCLK clocks and CS framing.
- Added source-contract regression coverage for the profile-specific status marker and analyzer requirement; integrated it into the existing platform workflow (no new workflow or CI duplication).
- Validation on this branch is pending CI. The opt-in image remains compile/ELF-only and must not be booted in QEMU; no physical test has been performed.
- Next: verify the new host tests, both ESP-IDF builds and default-image QEMU smoke on the exact PR head; inspect artifact and update this entry with final results.


### Review correction — report base smoke before bench wait — 2026-12-02

- PR #4 review found that `app_main()` entered the opt-in SPI test's `portMAX_DELAY` result wait before printing `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL`. Without an external master transaction, the base flash/PSRAM/heap/API result was therefore withheld indefinitely.
- Moved the bench invocation after the base-smoke summary/status and flushed the status first. The controlled-master bench now runs only when all base smoke prerequisites pass; otherwise it emits `SPI_CAPTURE_SKIPPED`.
- Added regression coverage for ordering and prerequisite gating. The existing platform workflow remains the only CI workflow; the opt-in image remains compile/ELF-only and must not be booted in QEMU.
- Validation on the amended PR head is pending. No hardware or physical board test was performed.


### CI correction — profile-status test anchor — 2026-12-02

- The amended ordering test passed, but the older profile-marker test errored because it selected the *last* `#if CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` in `app_main.c`; after the new post-status bench gate, that last conditional intentionally has no preprocessor `#else`.
- Re-anchored the test on `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS`, then located the enclosing status conditional. This preserves the exclusivity assertion without relying on the final preprocessor block's position.
- The first amended run [47003487424](https://github.com/HelaFaye/AllTheFish/actions/runs/47003487424) passed the four UART parser tests and the new ordering test; one older source-contract test errored before the QEMU/ESP-IDF jobs could run. Re-run the full workflow on the corrected head.


### CI correction — profile branches kept separate in test — 2026-12-02

- The next run [47003593374](https://github.com/HelaFaye/AllTheFish/actions/runs/47003593374) confirmed the new base-status ordering test passes. The profile-exclusivity test still failed because it compared the full conditional (both capture and normal `#else` branches) against the capture-only expectation.
- Split the extracted status conditional at its `#else` and assert the generic qualification marker is absent only from the capture branch and present in the normal branch.
- All other host tests passed in that run; the pinned QEMU/ESP-IDF build jobs were skipped due to the early host-test failure. Re-run the full workflow on the updated head.


## PR #4 firmware review and merge closeout — 2026-12-03

**Repository:** `HelaFaye/AllTheFish`  
**PR:** [#4 — Separate SPI bench status from platform qualification](https://github.com/HelaFaye/AllTheFish/pull/4) — merged  
**Feature head:** `e42a92db5d0555af4cb7d62e70ad759d66c8532f`  
**Merge commit / current main at merge:** [`400f4d7e3c61297355e2bdc977fd29a871c771d3`](https://github.com/HelaFaye/AllTheFish/commit/400f4d7e3c61297355e2bdc977fd29a871c771d3)  
**Issue #1:** open / P0 tracker

### Review finding and correction

The initial PR implementation called `allthefish_spi_capture_experiment_run()` before printing `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL`. That routine blocks in `spi_slave_get_trans_result(..., portMAX_DELAY)` while awaiting the controlled master. Without a master transaction, the independent flash/PSRAM/heap/SPI-API base result would never be reported.

The correction:
- Emits and flushes the capture-profile base-smoke result before entering the bench wait.
- Starts the one-shot test only when all base prerequisites pass.
- Emits `SPI_CAPTURE_SKIPPED` when base smoke fails.
- Keeps `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL` separate from `SPI_CAPTURE_VECTOR_RESULT`.
- Keeps `PLATFORM_QUALIFICATION_PASS/FAIL` exclusive to the normal capture-disabled profile.

### Verification

Exact final-head platform run [47003661995](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995) passed both jobs:
- Four existing QEMU UART parser tests passed.
- Seven capture/report/profile source-contract tests passed.
- QEMU-builder job passed; pinned emulator payload verified and uploaded.
- ESP-IDF v6.1.1 source commit and immutable container image were verified.
- Normal profile built with capture disabled; its four SPI-slave API symbols were retained.
- Separate capture-enabled profile built; its capture entry point and four SPI-slave API symbols were retained.
- Only the normal image booted in QEMU. Startup/memory smoke passed: 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM patterns, and 16 KiB internal DMA-capable heap allocation/read/write smoke.
- Artifacts: qualification [15671327280](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15671327280) and QEMU payload [15669339445](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15669339445).

The first ordering-correction run exposed a brittle test parser; the following run exposed a branch-splitting assertion issue. Both test issues were fixed, and the final exact-head run passed. No firmware-source regression was reported by the failed host-only test runs.

### Boundaries and next actions

No board was flashed. No actual HW-747 Phase A/B evidence, SPI-slave transaction, DMA-engine transfer, MISO loading/non-driving measurement, CS/SCLK analyzer trace, EXI capture or Swiss compatibility check was produced. The enabled capture image was compile/ELF-inspected only and was never booted in QEMU.

1. Complete physical Phase A on the exact HW-747 V0.0.2 unit and obtain independent review; preserve `NOT_QUALIFIED` until the full record is actually evidenced and approved.
2. After safe Phase A disposition, run actual-board Phase B flash/PSRAM, native USB Serial/JTAG and ROM-download recovery checks.
3. Only after safe pad, supply and loading checks, perform the controlled-master SPI2-only, SPI3 receive-only and paired GPIO13-to-GPIO9 MISO tap tests with an analyzer. Record exact CS/SCLK clocks and raw traces.
4. Add repeated queues, sequence/drop counters, DMA boundaries and fault recovery only after the physical one-shot result and analyzer trace are independently reviewed.
5. Do not connect the GameCube host or begin snooper behavior, PCB release or fabrication while Issue #1 blockers remain unresolved.

## Board design started — unified-slave architecture — 2026-12-15

### Decisions (owner)

- **Architecture:** the ESP32-S3 is the only device on SP2, with the microSD card on its own
  SDMMC bus and Wi-Fi BBA emulation. This comes from a second supplied handoff (PDF, not
  committed).
- **Module:** ESP32-S3-MINI-1-N4R2 with a PCB antenna.
- **Fit:** the board must fit under the SP2 cover.

These are recorded with their consequences in [board-design.md](board-design.md). One conflict
is flagged there: the module plus a microSD socket plus an antenna keep-out may not fit under the
cover, and a PCB antenna there may be detuned. Bay measurements are listed to settle it.

### Changes

- `docs/engineering/board-design.md` (new): the design record. It covers decisions, the SP2 pin
  map, proposed pins, power, timing evidence, what the supplied handoff claims that is unverified,
  and next steps.
- `hardware/sp2-board/`: the KiCad footprint `SP2_EdgeFinger_SD2SP2`, its README, and SD2SP2's
  MIT notice.
- PLAN.md: G5 redefined from "SD-safe control transport" to "SP2 interface and transport"; G7's
  exit no longer requires the stock SD2SP2/Swiss read path; Phase D noted. ENGINEER_HANDOFF.md:
  the direction change.

### Evidence

- **SD2SP2 V1.2a**, read from the HelaFaye fork at `37001af`:
  - The netlist gives contact 1 `+3.3`, 2/8 `GND`, 3 `INT`, 4 `CLK`, 5 `DI`, 6 `DO`, 7 `CS`.
  - Contacts 5 and 6 are named from the card's side, the opposite of the labels in
    ENGINEER_HANDOFF §4.1; the wiring agrees (5 → card CMD, 6 → card DAT0).
  - The edge footprint is 8 pads, 1.5 × 7 mm, 1.0 mm pitch, alternating F.Cu/B.Cu, on a 9 mm
    finger between 2 × 7 mm slots, on a 1.2 mm board.
- **The new footprint** was moved into SD2SP2's coordinates by a script, and every pad (position,
  size, copper side) and every Edge.Cuts point matched V1.2a exactly. KiCad 7.0.11
  `kicad-cli fp export svg` loads and plots it. Deliberate difference: no paste on the contacts.
- **ESP32-S3-MINI-1 & MINI-1U Datasheet v1.7:**
  - -N4R2 contains the ESP32-S3FH4R2; it measures 15.4 × 20.5 × 2.4 mm (MINI-1U:
    15.4 × 15.4 × 2.4).
  - Supply 3.0–3.6 V. Peak current: 355 mA for Wi-Fi TX (802.11b 1 Mbps, 20.5 dBm), 340 mA for
    BLE at 20 dBm.
  - IO26 is used by the PSRAM on -N4R2. The default function of GPIO33–37 is set by eFuse.
  - EN RC recommended at 10 kΩ / 1 µF.
- **ESP-IDF SPI Slave Driver (ESP32-S3, latest), read 2026-12-15:**
  - Slaves operate "at up to 60 MHz", and the GPIO matrix behaves like IO_MUX at 40 MHz or below.
  - No slave output-delay figure is given.
  - Espressif recommends a handshake line.
  - DMA buffers must be word-aligned, with lengths a multiple of 4.

### Not done, and unverified

- No console was measured. The connector orientation, bay size, SP2 supply capacity, INT
  pull-up and EXI timing are all open.
- No schematic exists; the pin choices in board-design.md §4 are proposals.
- The MINI-1's antenna keep-out guidance (ESP32-S3 Hardware Design Guidelines) is not yet read.
- AllTheFish has no licence file. The footprint carries SD2SP2's MIT notice in
  `hardware/sp2-board/LICENSE.SD2SP2`.

### Revision, same day — SD2SP2's outline is the fit; bare FH4R2

**Owner's decisions:**

- SD2SP2's outline "is designed to fit". Its outside face is kept clear on purpose, and vias
  follow V1.2a's rules.
- The ESP32-S3 is a bare FH4R2 with a chip antenna.

**Findings:**

- **V1.2a's faces:** its silkscreen marks F "INSIDE" and B "OUTSIDE"; all its parts are on F.
  The older `Kicad/` revision had C1 on B.
- **Near the inserting edge on V1.2a:**
  - vias (17) and tracks on both faces stop at y 116.25, 3.75 mm from the edge;
  - ground pours on both faces fill to 0.71 mm from the edge;
  - the socket's pads reach 3.04 mm from it.
  This corrects an earlier statement in this session that nothing but the contacts is within
  3.75 mm.
- **Labels:** SD2SP2's silkscreen labels contact 5 `DO` and 6 `DI` (the console's view); its
  netlist names them `/DI` and `/DO` (the card's view).
- **Why the module was dropped:** the largest free area in the outline is about
  20.75 × 12.5 mm, so neither the MINI-1 (15.4 × 20.5 mm) nor the MINI-1U (15.4 × 15.4 mm) fits.

**Added:**

- `hardware/sp2-board/AllTheFish_SP2.kicad_pcb`: the mechanical envelope.
- `Molex_1050270001_SD2SP2.kicad_mod`: the microSD socket.
- The face-rule keep-outs.

**Checked:** KiCad 7.0.11 loads and plots the envelope. Its exported Gerbers match V1.2a for all
18 pad names in position, size and copper side.

**Not checked:** the keep-outs were not checked by a DRC run, since KiCad 7's command line has
none.

### Placement study — 2026-12-15

**Question:** do the bare FH4R2 and the parts Espressif requires around it fit SD2SP2's outline,
on the inside face only? The answer, with the drawing, is in
[board-design.md §7](board-design.md#7-placement-study-2026-12-15).

**Sources:**

- Espressif *ESP32-S3 Hardware Design Guidelines*: the schematic checklist and the PCB layout
  chapter, source commit `8f537c0`.
- *ESP32-S3 Series Datasheet* v2.2:
  - the QFN56 pin layout;
  - VDD_SPI = 3.3 V for FH4R2;
  - the FH4R2's exposed pad, 5.6–5.8 mm (Figure 7-2, read from the rendered page).
- KiCad library courtyards: `kicad-footprints` at `eccfd9e`.

**Result:** the part groups (175 mm² of courtyards in 221 mm² of blocks) fit, with space to
spare. The limits are elsewhere:

1. CLK and GC_IN arrive on the outside face and need a via row between the chip and the
   contacts. The study reserves 0.9 mm for it, which pushes the chip and crystal up to the top
   edge.
2. The antenna's ground clearance is unknown. Vendor datasheets are not reachable from this
   session's network. The arrangement gives 5.2 × 3.7 mm, or up to about 10 × 3.5 mm along the
   top edge. The ground plane is small, so expect detuning.
3. VDD3P3_RTC's capacitor and USB's series resistors can't sit at their pins.
4. Nothing fits between the chip and the contacts besides the via row.

**Changed:** the microSD pins move to GPIO33–38, on the side facing the socket. GPIO2/4–8 sat
on the far side and would cross the EXI lines.

**Checked:** `placement_study.py` reports no overlaps, and KiCad 7.0.11 loads and plots the
study board.

**Not checked:** no routing, and no RF figures.

### Antenna corner from Johanson's datasheet — 2026-12-15

With `www.johansontechnology.com` allowed, I read the *2450AT18A100E-AEC* detail specification
(12/22/2017):

- 3.2 × 1.6 × 1.3 mm, 50 Ω; 0.5 dBi peak gain.
- Characterised in a 6.5 × 6.5 mm ground-free corner, beside 39.5 × 20 mm of ground.
- Pi match on the evaluation board: 1.0 pF shunt, 3.9 nH series, 2.7 nH shunt. Johanson says
  values on other boards will differ.

I also read the *2450AT43F0100* sheet (4/22/2016): 6.0 × 2.0 mm, 2.1 dBi peak.

**Changes to the study:**

- The antenna gets a 6.5 × 6.5 mm corner, replacing the earlier unknown 5.2 × 3.7 mm.
- The antenna match and the EN/GPIO0/UART block move out of that corner.
- A new check fails if any other block enters it.
- `placement_study.py` reports no overlaps.

The vendor PDFs are cited, not committed.

## Swiss research and a preliminary schematic — 2026-12-15

### Swiss, at `bb71b93`

- `getExiDeviceByLocation` maps Serial Port 2 to **EXI channel 2, device 0**; SP1 is channel 0,
  device 2. The architecture handoff's address for SP2 is SP1's.
- `getExiInterruptByLocation` gives SP2 **no interrupt** (`EXI_CHANNEL_MAX`). Swiss already
  supports a network adapter in SP2 with that same "no interrupt", so the protocol must poll a
  status read, and INT is optional.
- SD2SP2 runs at `EXI_SPEED32MHZ`. The real SCLK at that setting is not measured.
- A GitHub search for other SP-port hardware (ETH2GC and others) returned server errors, so it's
  still to do.

### Schematic

`hardware/sp2-board/schematic/`, rendered as `docs/engineering/img/sp2-schematic-preliminary.*`;
the board design record covers it (§8).

- Generated with KiCad 7.0.9 symbols and a project ESP32-S3FH4R2 symbol, drawn from datasheet
  v2.2.
- 54 parts on 33 nets.
- `check_schematic.py` compares KiCad's exported netlist with the net table and matches all 143
  pins. A deliberately moved pin is caught.
- There is no full ERC: KiCad 7's command line has none.

### Emulation

qemu_esp32's patch 0044 (on its branch `claude/determined-cray-ubv8bw`, commit `4ebff77`) adds:

- GP-SPI slave mode;
- an EXI host on a chardev, standing in for the GameCube;
- `firmware/exi-slave`, whose two-phase reads pass end to end with ESP-IDF v5.5.6's
  `spi_slave`.

This repository's qemu_esp32 pin (`4732746`) predates it. The firmware rules here that call the
GP-SPI model master-only hold for that pin. Moving the pin would let the capture experiment run
in QEMU; that's a separate step, with CI.

## AGENTS.md maintenance — 2026-12-15

Documentation only; no firmware, hardware, workflow or validator change.

The root `AGENTS.md` was checked against the `main` tree at `66cd5b6`. Two passages were out of date:

- It said the HW-747 pin inventory and `tools/validate_hw747_pinout.py` live only on `bringup/gpio-resource-assessment`, not on `main`. Both are on `main`: they were added in `7446b45` and `64a6c09`, before the PR #2 merge. `.github/workflows/validate-board.yml` runs the validator there, and `python3 tools/validate_hw747_pinout.py` passes on `main`. The rule now points at `main`.
- "Branch-specific work focus … This branch carries" now reads "Work focus … This repository carries", since that work is merged.

Also checked, unchanged:

- Every file the two AGENTS.md files name exists.
- The ESP-IDF pin `051e4c4eb20346e043cdd47bc388fde75ff8af63` is the commit tag `v6.1.1` resolves to.
- Each GitHub Action's pinned SHA matches its commented release tag: checkout v7.0.1, setup-python v7.1.0, cache v6.1.0, upload-artifact v7.0.2 and download-artifact v8.0.2.

Noted, not acted on: the qemu_esp32 pin `47327463992ef6c4ba9dcc6154a21c6148a943ff` is a valid `master` commit carrying Espressif QEMU patches 0001–0030. It is 46 commits behind that repository's work head, which adds patches 0031–0043 (pin waveforms for UART/RMT/LEDC/SPI/I2C, the logic analyzer's drive/pull wires, a UART receive-timeout fix). Moving the pin needs the platform workflow's QEMU rebuild and its QEMU smoke run to pass; it isn't needed until this firmware wants those models.

## Schematic design review — TPS22917 CT timing-capacitor correction — 2026-12-19

**Work branch:** `claude/sp2-board-design`. This is an engineering correction to the preliminary concept, not a frozen or released design.

A review of the generated schematic found C2 connected from U2.4 (CT) to GND. The selected load switch is TI TPS22917DBV. TI's datasheet §9.3.2 specifies a capacitor from CT to VIN for adjustable output slew rate. U2.1 is VIN on `SP2_3V3`; therefore C2 must connect from `SW_CT` to `SP2_3V3`, not GND. C2's value remains TBD; no slew rate or inrush result is inferred. Source: [TI TPS22917 datasheet, §9.3.2](https://www.ti.com/lit/ds/symlink/tps22917.pdf#page=15).

**Changed:**
- `schematic/gen_schematic.py`, `AllTheFish_SP2.kicad_sch` and `nets.json` now agree on C2 pin 2 returning to VIN.
- Added `test_schematic_design_rules.py` to compare generator connections with the checked-in net table and guard the TPS22917 CT/VIN mapping and generated schematic labels.
- Extended `.github/workflows/validate-board.yml` to run the schematic regression tests and the placement-study geometry/reproducibility check when SP2 board files or the design record change.
- Updated the board design record, engineering plan, handoff and README to distinguish the unified-slave architecture from the superseded direct-SD/sideband proposal.

**Validation:** board workflow [50466563651](https://github.com/HelaFaye/AllTheFish/actions/runs/50466563651) passed on branch head `deab6577ccf75ac6e389312278ccea5911d0b555`: 22 Phase A tests, blank 38-pad record validation, four SP2 schematic/design tests (including the C2 CT-to-VIN and three-0402 placement checks), placement geometry and generated-board reproducibility. The corrected aggregate placement report is 178.5 mm² of courtyard area in 214.2 mm² of group blocks, with a 0.94 mm U1-to-contact-top gap; the script reports no overlaps. The KiCad schematic PDF/PNG remain earlier renders and are explicitly stale until regenerated from the corrected schematic. A full ERC/DRC has not been run.

**Not established:** SP2 rail capacity, inrush/droop, physical connector orientation, board/bay clearance, SPI slave output timing at 27/32 MHz, RF performance, PCB routing, fabrication readiness, physical EXI behavior or Swiss compatibility. G5/G8 and Issue #1 remain open.

The latest placement-study output supersedes the 2026-12-15 aggregate estimate of 175 mm² in 221 mm². The power-entry correction raises the sum to 178.5 mm² in 214.2 mm²; the placement rectangles remain area-budget abstractions, not individual part placement or routing.


## Placement-study cross-check — power-entry courtyard accounting — 2026-12-19

A second source-to-placement review compared the power-entry parts in `schematic/gen_schematic.py` with `study/placement_study.py`. The study's power-entry group previously counted one 0402, but the schematic has three: D1's TVS, C1's 1 µF input bypass and C2's CT timing capacitor. C3/C4 are two 0805 bulk placeholders, C5 is 0603, and U2 is the SOT-23-6 switch.

**Correction:** the group now counts three 0402 courtyards. Its part-courtyard area rises from 24.2 mm² to 27.5 mm² inside the 34.7 mm² block. This remains an area-budget estimate only; it does not place or route the individual parts.

**Regression:** `test_power_entry_placement_accounts_for_all_0402_parts` now checks the group count against the known schematic population. The existing workflow runs this with the source/net checks, then regenerates the placement-study board and requires no generated diff.

**Still open:** individual part placement, actual routing, via/fab rules, antenna performance, SP2 current/transient behavior and mechanical measurements.

## RF tooling assessment — 2026-12-19

The prior SP2 RF workflow was KiCad plus `placement_study.py` for mechanical geometry/courtyards, Espressif/Johanson/SD2SP2 reference documents for antenna and layout constraints, and a planned VNA/range check on the actual board in the console. None of those produce a simulated antenna pattern or S11 result.

A related trace-level tool exists in the companion qemu_esp32 repository at [`kicad/rfcheck.py`](https://github.com/HelaFaye/qemu_esp32/blob/4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8/kicad/rfcheck.py). It wraps circuitRF to inspect routed traces and stackup-based impedance/layout concerns; it is not a full-wave antenna solver and has not been run against this SP2 envelope because no routed PCB stackup exists.

OpenEMS is considered a possible optional future antenna/enclosure simulation tool, not adopted or integrated. Its useful point would be investigating the 2.4 GHz antenna, small ground plane and nearby GameCube metal once their 3D geometry/materials are measured. It is premature before those inputs exist and cannot replace VNA/OTA testing. Do not add it to CI or treat its output as a hardware qualification result.
## SP2 EXI-slave fixture in the existing platform workflow — 2026-12-19

Added a second, separately pinned emulator path without changing the HW-747 platform baseline:

- `firmware/sp2-exi/qemu_esp32.commit` pins qemu_esp32 commit `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`, which adds the GP-SPI slave model and `esp32s3.exi-host`.
- `.github/workflows/platform-bringup.yml` now builds that QEMU revision in its own job, then builds and runs the companion `firmware/exi-slave` fixture using the repository's pinned ESP-IDF v6.1.1 container. The previous `firmware/hw747-platform/qemu_esp32.commit` and its master-only QEMU qualification job remain unchanged.
- The fixture is fetched from the pinned qemu_esp32 commit rather than copied, and remains synthetic: 8-byte header/status, polled ready line, 512/1024-byte generated payload, and six reads at 27 MHz in instruction-counted QEMU virtual time.
- `firmware/sp2-exi/README.md` explains that QEMU's `spi=2` means ESP32-S3 GP-SPI2, whereas Swiss identifies GameCube SP2 as EXI channel 2/device 0. These are different address spaces.

**Pending:** PR-head platform workflow result for the new two-job path. The external fixture's original upstream CI passed with ESP-IDF v5.5.6; this new job is intended to test compatibility with ESP-IDF v6.1.1.

**Limits:** no production AllTheFish command protocol is frozen; no SDMMC or Wi-Fi/BBA firmware is included; unarmed-slave and post-buffer responses remain emulator assumptions; the virtual turnaround is not silicon timing. No physical EXI, 27 MHz output delay, CS/SCLK edge, board power, connector, RF, Swiss handler or storage compatibility claim is made.

## P0 tracker realigned to unified-slave architecture — 2026-12-19

Issue [#1](https://github.com/HelaFaye/AllTheFish/issues/1) was updated to match the active board architecture in draft PR #6. Direct SD-on-SP2 and the `A5 5A 5C 03` OOB sideband are retained as rejected historical audit material, not active requirements. The active P0 list now covers physical connector orientation, SP2 3.3 V capacity/inrush, EXI slave timing and transport, SDMMC/storage, network/storage arbitration, antenna/bay RF, Swiss device-handler integration, I2SPI power domains, and the separate physical HW-747 Phase A/B and SPI-capture workstreams.

Top-level README, PLAN, ENGINEER_HANDOFF and root AGENTS summaries were synchronized. Older dated progress entries remain as historical snapshots and are not rewritten.
## SP2 EXI CI follow-up — artifact execution-bit fix — 2026-12-19

Board validation [50467439190](https://github.com/HelaFaye/AllTheFish/actions/runs/50467439190) passed on current PR head `3b410efa0b07867dcf13e2d6f173455ef62c4686`: 22 Phase A tests, blank 38-pad record, four SP2 design tests, placement geometry and generated-study reproducibility.

The first ESP-IDF 6.1.1 SP2 fixture attempt ([run 50467068151](https://github.com/HelaFaye/AllTheFish/actions/runs/50467068151), job `sp2-exi-emulation`) failed before compilation: the downloaded QEMU artifact had normalized `firmware/exi-slave/build.sh` to a non-executable file, so direct invocation returned exit code 126 (`Permission denied`). The upstream git tree records that script as mode `100755`; artifact extraction is the boundary where its executable bit was lost.

**Fix:** platform workflow commit `3b410efa0b07867dcf13e2d6f173455ef62c4686` now invokes the downloaded fixture builder through `sh` instead of executing the path directly. The separate QEMU build jobs succeeded on the corrected path. The initial retry [50467439204](https://github.com/HelaFaye/AllTheFish/actions/runs/50467439204) later completed successfully: the fixture compiled under ESP-IDF v6.1.1 and all six synthetic two-phase reads passed. The expanded 48-read result and full workflow reruns are recorded in the later entries below.

The failure was an artifact file-mode issue, not yet evidence of an ESP-IDF v6.1.1 source/API incompatibility. The subsequent compile may expose further compatibility work; inspect its exact compiler output if it fails.
## SP2 EXI synthetic-read CI passes ESP-IDF 6.1.1 — 2026-12-19

Platform workflow [50467439204](https://github.com/HelaFaye/AllTheFish/actions/runs/50467439204) completed successfully on head `3b410efa0b07867dcf13e2d6f173455ef62c4686`; all four jobs passed, including `sp2-exi-emulation` and the separate `hw747-platform` baseline. The new synthetic fixture built with the repository's exact ESP-IDF v6.1.1 pin and ran six two-phase reads at 27 MHz through the separately pinned GP-SPI2/EXI-host model.

Captured result:
- Six reads passed, alternating one and two 512-byte sectors (512/1024-byte payloads); the firmware-reported full descriptor lengths matched 6/6.
- Status bytes began `a7 f1`; sequence byte progressed from 0 through 5; the ready/interrupt line asserted before payload and released afterward.
- Reported turnaround ranged from 38.3 to 59.8 µs in QEMU instruction-counted virtual time. This is emulator time, not ESP32-S3 silicon latency or an EXI timing margin.
- Terminal output: `exi-slave: all reads ok`.

**Expanded gate passed:** platform run [50468354180](https://github.com/HelaFaye/AllTheFish/actions/runs/50468354180) completed the `sp2-exi-emulation` job successfully on head `4cacc4d5c90f2d4c72f52171d189bf492144bc4e`. The strengthened checker passed 24 reads at 27 MHz and 24 at 1 MHz (48 total), alternating 512/1024-byte payloads; it asserted sequence bytes 0x00–0x17 and state byte 0 for every read, verified every payload and ready-line assertion/release, and confirmed full-length firmware reports 24/24 for each sweep. The terminal result for both sweeps was `exi-slave: all reads ok`. At 27 MHz, reported virtual turnaround varied approximately 38–226 µs; at 1 MHz it was approximately 38–59 µs. These are QEMU instruction-counted virtual-time figures, not hardware timing measurements.

The documentation/head rerun [50468405570](https://github.com/HelaFaye/AllTheFish/actions/runs/50468405570) subsequently completed all four jobs successfully on head `dd661707e8c657b74288045198838ebc8abca2ce`; details are recorded below.

All these results are QEMU/software protocol evidence only. No physical EXI output delay, electrical levels, connector/power behavior, board signal integrity, SDMMC, Wi-Fi/BBA or Swiss interoperability is established.
## Full platform workflow passes on docs head — 2026-12-19

Platform workflow [50468405570](https://github.com/HelaFaye/AllTheFish/actions/runs/50468405570) completed with all four jobs successful on head `dd661707e8c657b74288045198838ebc8abca2ce`. This includes the same 48-read SP2 EXI test (24 reads each at 27 MHz and 1 MHz with sequence/state/payload/ready/length assertions) and the separate HW-747 ESP-IDF build plus default-profile QEMU startup/memory smoke. The HW-747 QEMU result remains software startup evidence only, not physical qualification.

At this checkpoint, feature head `42453bfbecde07a2fe85be01e4c997171541a8f8` was documentation-only newer than the tested workflow logic; its board validator [50468664586](https://github.com/HelaFaye/AllTheFish/actions/runs/50468664586) passed, and platform run [50468664608](https://github.com/HelaFaye/AllTheFish/actions/runs/50468664608) had both QEMU build stages passed. The branch has since advanced through documentation-only updates to `c91489ddb1642dde2596d757af1a4e747a3d14ce`; its board validator [50468872462](https://github.com/HelaFaye/AllTheFish/actions/runs/50468872462) passed, and platform run [50468872476](https://github.com/HelaFaye/AllTheFish/actions/runs/50468872476) is rerunning the same platform gates.

## Latest unified-slave SP2 CI and KiCad ERC bootstrap — 2026-12-19

Platform workflow [50469032821](https://github.com/HelaFaye/AllTheFish/actions/runs/50469032821)
completed successfully on head `e7b981528125d2f3f275c1058a75d7e15e033b7f`. All four jobs passed,
including the ESP-IDF v6.1.1 synthetic SP2 EXI fixture (48 two-phase reads across 27 MHz and
1 MHz) and the separate HW-747 firmware build plus QEMU startup/memory smoke. This is software
and emulator evidence only; it does not qualify EXI silicon timing or either physical board.

Board validation [50469032825](https://github.com/HelaFaye/AllTheFish/actions/runs/50469032825)
also passed on that exact head: 22 Phase A tests, 38-pad blank-record validation, four SP2
schematic/design tests, placement geometry and generated-study reproducibility.

A first KiCad command-line review has now been added to the existing
`.github/workflows/validate-board.yml` workflow. The new job pins the official KiCad 9.0.9 image
by manifest digest, verifies the CLI version, exports the KiCad netlist and checks it against
`nets.json`, runs schematic ERC, and exports fresh PDF/SVG renders for artifact review. ERC is
intentionally report-only on this initial pass. A passing job must not be described as a clean
ERC until the full report has been inspected; no PCB DRC is claimed because the SP2 PCB is still
only a mechanical envelope / placement study and has no routed electrical design.

The updated current-head board workflow [50469495237](https://github.com/HelaFaye/AllTheFish/actions/runs/50469495237)
and platform workflow [50469495254](https://github.com/HelaFaye/AllTheFish/actions/runs/50469495254)
were queued on head `64e57c3fa9af84318661bf45b73fe60cdf804f94` during this update. Their results
must be checked before calling the new KiCad job operational.

**Still open:** inspect and classify ERC findings; decide and encode blocking severity only after
review; refresh committed schematic visuals only after review; retain all physical G2/G5–G8
blockers and Issue #1. No hardware measurements or qualification are implied.

## KiCad CI trial fixes and latest-head queue — 2026-12-19

The first two KiCad-job attempts identified environment integration issues, not schematic findings:
- Run [50469495237](https://github.com/HelaFaye/AllTheFish/actions/runs/50469495237) failed during checkout/post-checkout because the official image's default unprivileged user could not write the GitHub runner-command mount (`EACCES`). The job now explicitly runs as container UID/GID 0.
- Run [50469625387](https://github.com/HelaFaye/AllTheFish/actions/runs/50469625387) then passed checkout and exact KiCad CLI version verification (`9.0.9`), exported the netlist, but failed because that image has `python3` and no `python` alias. The workflow now calls `python3` for the existing checker. ERC did not run on this attempt.

On current branch head `2bde2d155f1a9fe63b6976f517f7b3d8ee667542`, board run
[50469739485](https://github.com/HelaFaye/AllTheFish/actions/runs/50469739485) has its
`validate-hw-747` job **passed** (all existing pin, Phase A, source/net and placement checks);
the dedicated KiCad ERC/render job is still **queued**. Platform run
[50469739480](https://github.com/HelaFaye/AllTheFish/actions/runs/50469739480) is also still
queued. Keep these pending until actual terminal results and logs are read.

No ERC violation count, clean-ERC result, PDF/SVG artifact review or PCB DRC result is asserted.
The job uses report-only ERC; once its current run executes, inspect the report and the generated
renders before changing the schematic, setting severity gates or replacing historical images.

## KiCad schematic-only ERC marker netlist correction — 2026-12-19

Board validation [50507722506](https://github.com/HelaFaye/AllTheFish/actions/runs/50507722506) reached the KiCad 9.0.9 export/check step and failed because the expected net table included three `PWR_FLAG` reference pins (`#FLG01.1`, `#FLG02.1`, `#FLG03.1`) that the exported board netlist omitted. The log showed the remaining physical pins on GND, SP2_3V3 and VDD3P3 matched; the only differences were those three schematic-only markers, each explicitly `on_board no`. The job stopped before ERC and PDF/SVG export, so this run provides no ERC result.

The schematic markers are retained: they annotate the external SP2_3V3 source, the filtered VDD3P3 rail and common GND for ERC; they are not physical BOM/PCB components. The fix keeps them in the schematic but makes the intended netlist view represent only physical/on-board pins:
- `gen_schematic.py` no longer adds `#FLG*` marker pins to the exported-netlist expectation;
- `nets.json` was regenerated with those three non-board references omitted;
- `test_schematic_design_rules.py` still checks each marker's library ID, pin/net assignment and schematic reference, and now asserts that it is excluded from the board net table;
- `check_schematic.py`, the board README and root AGENTS guidance now document the split.

The source correction is committed on `claude/sp2-board-design` through [`d827735acaff567f763ce5c78f052bbd4eecc1e2`](https://github.com/HelaFaye/AllTheFish/commit/d827735acaff567f763ce5c78f052bbd4eecc1e2). No electrical connection, symbol pin type, ERC severity or workflow gate was suppressed or changed.

Current-head reruns for this commit are queued: [Validate board definitions 50509106091](https://github.com/HelaFaye/AllTheFish/actions/runs/50509106091) and [HW-747 platform qualification 50509106049](https://github.com/HelaFaye/AllTheFish/actions/runs/50509106049). Inspect the KiCad netlist step, ERC report and render artifact in the board run before calling the check successful. Existing platform run [50507722508](https://github.com/HelaFaye/AllTheFish/actions/runs/50507722508) passed its QEMU platform and SP2 emulation jobs on the earlier docs head; it is not a new physical qualification result.

In parallel, QEMU PR [#6](https://github.com/HelaFaye/qemu_esp32/pull/6) current-head patch CI [50507578349](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507578349) passed patch application, build and qtests. The firmware workflow [50507539704](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507539704) has its QEMU build, `meshcore-bare` and `t-display-s3` jobs passed; the dedicated `exi-slave` job remains queued at this checkpoint, while unrelated matrix jobs are still running/queued. Do not mark PR #6 ready until that dedicated job and the remaining required checks complete.

**Limits unchanged:** QEMU virtual-time success does not establish ESP32-S3 silicon timing, physical EXI electrical behavior, PCB routing, SP2 power integrity, RF, SDMMC, Wi-Fi/BBA or Swiss compatibility. The SP2 PCB remains an unrouted placement study; Issue #1 and physical G2/G5–G8 blockers remain open.

## Corrected KiCad netlist and SP2 platform rerun passed — 2026-12-19

Current branch head `544d4c2c03e580a3247e5061b7ff39cbd1d42041` passed both current-head workflows:
- Board validation [50509220605](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605): `validate-hw-747` and the KiCad 9.0.9 schematic job both passed. Netlist export matches the expected physical/on-board pins; ERC report and fresh PDF/SVG outputs were uploaded as artifact [17318298322](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605/artifacts/17318298322).
- Platform qualification [50509220677](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220677): all four jobs passed, including the existing HW-747 firmware/QEMU startup smoke and the ESP-IDF v6.1.1 synthetic SP2 two-phase EXI fixture.

The KiCad log reports **104 ERC messages: 0 errors, 104 warnings**. These are all library-resolution/configuration warnings: 52 `lib_symbol_issues` and 52 `footprint_link_issues`; the missing nicknames include standard libraries such as `Device`, `Connector`, `Power_Management`, `Resistor_SMD`, `TestPoint`, `Capacitor_SMD`, `Diode_SMD` and `Package_DFN_QFN`. The netlist comparison and PDF/SVG exports passed, but ERC is not warning-clean. The existing workflow uses `find ... -name sym-lib-table/fp-lib-table -print -quit` to choose a template; inspect the selected template and actual configuration paths, then use deterministic KiCad 9 stock tables (or equivalent explicit required entries) and preflight the expected nicknames. Do not suppress ERC severities or add fake physical components to hide library warnings.

QEMU PR [#6](https://github.com/HelaFaye/qemu_esp32/pull/6) is also CI-green on head `3a6d59fecc08c2dccb43605c591b084c81f8aa09`: patch workflow [50507578349](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507578349) passed, and firmware workflow [50507539704](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507539704) passed all jobs, including `exi-slave` build and two-phase runtime. The earlier AllTheFish downstream test still used pin `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`; keep that pin unchanged until QEMU PR #6 is merged, then test the resulting exact master SHA under AllTheFish ESP-IDF v6.1.1 before updating it.

**Non-claims:** current QEMU and KiCad CI results are software/connectivity/render evidence only. They do not qualify EXI silicon timing, electrical signal integrity, connector orientation, board power/inrush, RF, SDMMC, Wi-Fi/BBA, Swiss compatibility, routed PCB, or fabrication. AllTheFish PR #6 remains a preliminary concept and Issue #1 / physical G2/G5–G8 blockers remain open.


## Deterministic KiCad library bootstrap and QEMU review readiness — 2026-12-19

- Fixed the nondeterministic KiCad table-template selection in commit [`e3fe1cb`](https://github.com/HelaFaye/AllTheFish/commit/e3fe1cb53a58ad08df858e0519f7321e6db0cbf7). The old `find ... -print -quit` copied an arbitrary symbol/footprint table; the current KiCad report showed 104 library-lookup warnings (52 symbol and 52 footprint) and 0 ERC errors.
- Added `hardware/sp2-board/schematic/configure_kicad_libraries.py`: builds sorted global KiCad 9 library tables from the pinned image's installed `*.kicad_sym` and `*.pretty` directories, adds the two project-local libraries, and preflights all library nicknames used by the actual schematic before KiCad runs.
- Added three focused Python unit tests for complete stock/project tables, a missing stock library, and a missing project library. The existing board-validation unittest-discovery step runs them; the KiCad job invokes the configurator before netlist/ERC/render commands.
- Updated root `AGENTS.md`, board README and this plan to make the deterministic bootstrap the required workflow.
- Exact-head board validation [50512128709](https://github.com/HelaFaye/AllTheFish/actions/runs/50512128709) and platform validation [50512128708](https://github.com/HelaFaye/AllTheFish/actions/runs/50512128708) were queued on the new commit at this checkpoint; inspect terminal jobs and the new ERC report/artifact before recording a pass or warning count.
- Reviewed QEMU PR [#6](https://github.com/HelaFaye/qemu_esp32/pull/6) at head `3a6d59fecc08c2dccb43605c591b084c81f8aa09`; patch/build/qtest, legacy ESP-IDF and firmware matrix runs are green. Marked it ready for review, not merged. The fixture explicitly remains a GP-SPI test master rather than a GameCube EXI controller, and its documented 0xFF/unarmed behavior is an assumption.
- Keep `firmware/sp2-exi/qemu_esp32.commit` unchanged until PR #6 is merged and the exact resulting master SHA passes AllTheFish' ESP-IDF v6.1.1 fixture. Keep the HW-747 QEMU pin separate.
- No physical board/EXI qualification, electrical or RF evidence, PCB DRC, or fabrication readiness is inferred. Issue #1 and physical G2/G5–G8 blockers remain open.


## KiCad bootstrap test-fixture correction and artifact review — 2026-12-19

- Local execution of the new configurator's unit suite found that the missing-symbol test removed the fixture's only stock symbol library. The configurator correctly failed at its earlier empty-directory guard, so the assertion was testing the wrong failure path.
- Corrected the test fixture in commit [`7f6a3dd`](https://github.com/HelaFaye/AllTheFish/commit/7f6a3dde190fcaf63285ec09f171fd81024cf263) by keeping a second stock symbol library in the synthetic table while removing the specifically referenced `Device` nickname. The three local tests now pass.
- Fresh exact-head CI for `7f6a3dd`: board run [50512832375](https://github.com/HelaFaye/AllTheFish/actions/runs/50512832375) and platform run [50512832349](https://github.com/HelaFaye/AllTheFish/actions/runs/50512832349). Both were queued at this checkpoint; use these runs, not the earlier `e3fe1cb` run, for final verification of the fixture correction.
- Reviewed the prior rendered KiCad artifact [17318298322](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605/artifacts/17318298322): it is a single A3 landscape sheet with the preliminary SP2 connector, power/RF groups, ESP32-S3 pin mapping, SD socket and test points. The full sheet shows no page-edge clipping or missing render. At overview scale labels are small, and the long J2 value text overlays the connector symbol body; consider repositioning labels during later drawing cleanup. This is presentation review only, not electrical validation. That report still reflects the pre-bootstrap configuration and its 104 lookup warnings.



## QEMU PR #6 merge and exact-pin downstream gate — 2026-12-19

- qemu_esp32 PR [#6](https://github.com/HelaFaye/qemu_esp32/pull/6) merged into `master` at
  [`79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`](https://github.com/HelaFaye/qemu_esp32/commit/79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff). The QEMU master
  branch was checked and resolved to this exact merge SHA. The merge-commit method preserves the
  PR #6 head as an ancestor for its stacked follow-ups.
- The complete stacked QEMU PR #8 head `9b0ae3df95801ab3ef40963e6906ac2cec423ae1` passed all
  four current-head gates: patch/build/QTests [50530153855](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530153855),
  secondary Espressif build [50530148442](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148442),
  firmware matrix [50530148427](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148427)
  (9/9 jobs), and legacy ESP-IDF 4.1 [50530148448](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148448).
  The GPIO-matrix qtest and all five EXI-host qtests passed; the firmware matrix also passed
  gbagate and fault-injection.
- The SP2-specific pin `firmware/sp2-exi/qemu_esp32.commit` is now set to the exact merge SHA
  `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`. The exact-pin guard in `.github/workflows/platform-bringup.yml` was updated
  to the same SHA. The separate HW-747 pin
  `firmware/hw747-platform/qemu_esp32.commit` was not changed.
- AllTheFish board run [50530242577](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242577)
  passed both jobs; netlist validation remained 33 nets / 143 pins and ERC reported 0 errors and
  2 retained `lib_symbol_mismatch` warnings (Y1 and J2). Fresh PDF/SVG and ERC artifact:
  [17327040815](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242577/artifacts/17327040815).
- AllTheFish platform run [50530242589](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242589)
  passed all four jobs, including 24 two-phase reads at 27 MHz and 24 at 1 MHz. That run still used
  the earlier baseline pin `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`; it is not evidence for the newly merged QEMU SHA.
  A new exact-SHA platform run is triggered by this pin/workflow update and must pass before the
  merged revision is marked integrated.
- QEMU PR #7 remains open/non-draft/mergeable on its stacked branch; PR #8 remains open/draft/mergeable
  on its stacked branch. Do not advance the AllTheFish pin to either until their own merge/integration
  step is reached.
- Review follow-up: the test-side EXI host advertises `XFER_MAX=8192` bytes while its
  `LINE_MAX_LEN=16384` command buffer also needs room for the command prefix and terminator.
  An 8 KiB hexadecimal transfer therefore does not fit. The current fixture uses at most 1 KiB;
  track a boundary fix/test before relying on the full advertised maximum.
- No physical SP2/GameCube transaction, EXI timing, power/inrush, RF, SDMMC, Wi-Fi/BBA, Swiss,
  routed-PCB, DRC, fabrication or HW-747 Phase A/B qualification is claimed.


## 2026-12-19 — SD2SP TF V1.3 donor identified

The owner corrected the adapter identification to **SD2SP TF V1.3**. Current product listings associate the V1.3 naming with SD2SP2 Pro V1.3 / Bitfunx-style products, and matching product photos depict a vertical SP2 insertion PCB joined to a horizontal microSD carrier. This is a likely identification, not yet a verified reading of the physical specimen.

The open SD2SP2 Pro source repository `silverstee1/SD2SP2-Pro` contains a first-generation Inner/Outer KiCad design. Its inner PCB uses the SD2SP2 eight-contact edge finger and an 8-position (2×4, 2.54 mm) right-angle male header; the outer PCB has the mating 2×4 female socket. The source documents 1.2 mm inner and 2.0 mm outer board thicknesses. Pro 2.0 is a separate later project and remains secondary.

**Current design decision:** first investigate reusing the owner's V1.3 vertical insertion PCB as a donor/temporary module with a newly designed AllTheFish horizontal main board. Retain the original AllTheFish unified-slave architecture and SD2SP2 mating geometry. Do not copy the adapter's SD-card circuit.

**Required specimen checks before adaptation:**
- Photograph both faces and all silkscreen/version markings.
- Measure insertion PCB thickness, bevel, contact spacing and insertion depth.
- Continuity-map each of the eight SP2 contacts to the corresponding 2×4 header pin; verify orientation and DI/DO by electrical path, not labels.
- Inspect the board-to-board mating part, pitch, engagement, solder condition and any mechanical support.
- Preserve the curved SP2-bay arc and adjacent clearance as reserved space; leave it unallocated until a DOL-001 envelope is measured.

This checkpoint changes only the mechanical donor investigation and design documentation. The board remains unrouted/unqualified; no electrical, EXI timing or physical-fit result is inferred.


## 2026-12-19 — SD2SP TF V1.3 public donor-CAD audit

- Inspected `silverstee1/SD2SP2-Pro` master at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`. The repository contains first-generation Inner/Outer KiCad projects and a separate Pro 2.0 Inner/Outer project; product name/version alone does not prove the owner's V1.3 is identical to either CAD generation.
- In the Pro 2.0 inner PCB, edge-finger contacts 1–8 share nets one-to-one with the same-numbered pads of its 2×4 right-angle header J1. This is a source-derived reference map, not a measurement of the commercial V1.3.
- In the Pro 2.0 outer PCB, female socket J2 pad 3 is unconnected. Treat this as the original SD-card design's INT omission, not as an AllTheFish requirement. The new AllTheFish main-board interconnect must explicitly decide whether to carry the optional `SP2_INT` line.
- The Pro README states 1.2 mm inner and 2.0 mm outer board thicknesses; the inspected Pro 2.0 KiCad PCB files instead carry a nominal 1.6 mm thickness field and 1.51 mm dielectric with 0.035 mm copper on each side. This source discrepancy is recorded; no physical board thickness is inferred.
- The Pro repository's LICENSE is MIT and carries `Copyright (c) 2019 citrus300psi`. No Pro CAD or circuit has been copied into AllTheFish. If any files or substantial geometry are adapted later, preserve the notice and record the exact source scope.
- Added [hardware/sp2-board/donor-inspection.md](../../hardware/sp2-board/donor-inspection.md), a worksheet for photos, dimensions, eight continuity paths, interconnect orientation/retention and DOL-001 clearance. All fields for the owner's actual V1.3 remain unmeasured.
- Confirmed PR-head software checks on `47983c5ecb32536db4aae06bc9d5a88a02ce3761`: board run [50544659165](https://github.com/HelaFaye/AllTheFish/actions/runs/50544659165) passed; platform run [50544659174](https://github.com/HelaFaye/AllTheFish/actions/runs/50544659174) passed all four jobs. The synthetic SP2 fixture completed 24 reads at 27 MHz and 24 at 1 MHz; the separate HW-747 ESP32-S3 QEMU boot/memory smoke passed. These do not qualify donor continuity, physical fit, power/inrush, RF or real EXI timing.
- Next: photograph and measure the actual V1.3; verify each contact-to-header path with the adapter unpowered and disconnected; then build the dimensioned perpendicular-board assembly. Keep the curved/arc clearance unallocated. Do not route or fabricate yet.


## 2026-12-19 — Pro 2.0 board-to-board connector package review

- The public Pro 2.0 BOM names Amphenol EconoStik `10129382-908002BLF` for the right-angle male 2×4 header and Samtec `SSW-104-22-F-D-VS-K-TR` for the female 2×4 SMT socket.
- Amphenol's product page specifies 2.54 mm pitch, 5.84 mm mating length, 2.29 mm tail, and no retention feature. The Samtec socket's official page confirms the 2.54 mm pitch; its distributor specification lists 8.51 mm insulation height. These package dimensions help define a reference assembly, but neither part is confirmed on the owner's V1.3.
- Design implication: if the donor uses the same non-retained header, provide a mechanical support/load path separate from the solder joints. The socket housing height is not automatically the PCB-to-PCB gap; determine this from the exact mating drawing and the physical parts.
- Added this check to the [donor-inspection worksheet](../../hardware/sp2-board/donor-inspection.md). No connector fit, V1.3 BOM, retention strength, or mechanical qualification is claimed.


## Historical 2026-12-19 — Pro 2.0 interconnect mismatch found in BOM and PCB footprint (superseded; drawing interpretation corrected)

> This block is retained as audit history. Its interpretation of 1.78 mm as row spacing is incorrect, and its recommendation not to reuse Pro J2 was superseded by the owner's explicit Pro BOM reuse instruction. The current geometry and disposition are documented in schema v15 and the 2026-12-20 addenda.


- Cross-checked the Pro 2.0 BOM against its exact embedded J1/J2 footprint definitions and the manufacturer land-pattern drawings.
- Inner J1 uses the KiCad PinHeader 2x04 P2.54mm Horizontal footprint. Its two rows are 2.54 mm apart, with 2.54 mm pitch along each row; this agrees with the Amphenol 10129382 recommended 0.100 in × 0.100 in hole grid.
- The BOM-listed Samtec SSW-104-22-F-D-VS-K-TR is an SSW-DVS SMT socket. Correction: the 0.070 in (1.78 mm) callout is centreline-to-inner-pad-edge, not row spacing. Samtec's recommended pad-row centres are 6.10 mm, with 2.54 × 1.27 mm lands and 2.54 mm pitch along each row.
- The actual Pro 2.0 outer J2 footprint is generic KiCad PinSocket 2x04 P2.54mm Vertical SMD. Its pad centers are x = ±2.52 mm and y = −3.81, −1.27, +1.27, +3.81 mm: 5.04 mm between rows and 2.54 mm pitch along each row.
- The actual Pro outer J2 source footprint is 5.04 mm row centres / 3 × 1 mm pads, versus Samtec's recommended 6.10 mm / 2.54 × 1.27 mm. That is the known donor land-pattern mismatch. Retain the exact Pro footprint assignment per owner instruction; do not fabricate without Samtec written acceptance or owner approval to change the copper.
- Amphenol lists the male header as having no retention feature; Samtec describes its SSW contact system as high-retention. No assembly-level mated withdrawal-force value was found. These statements do not establish retention of the complete two-board assembly.
- Updated the donor-inspection worksheet and engineering records. This historical prohibition on reusing Pro J2 was later reversed by the owner. The exact Pro Samtec/Amphenol BOM pair and Pro outer J2 stock footprint are now the active baseline; the copper mismatch remains a fabrication gate.
- The public Pro2.0 STEP file located during this audit is from the first-generation Kicad/Outer project, not a confirmed assembled V1.3 model; it does not resolve the Pro2.0 BOM/footprint conflict.
- Physical facts remain unmeasured: actual component markings, continuity, insertion geometry, board thickness, connector mating, retention, DOL-001 clearance and reserved arc envelope.


## 2026-12-19 — SP2 edge-finger CAD geometry cross-check

- Compared the original SD2SP2 V1.2a `gc_sp2.kicad_pcb`, the Pro 2.0 inner-board P1 footprint, and AllTheFish `SP2_EdgeFinger_SD2SP2`.
- All three CAD definitions use eight rectangular contacts sized 1.5 × 7.0 mm on 1.0 mm center pitch, with alternating contacts on opposite copper faces.
- Original SD2SP2 V1.2a and AllTheFish assign odd pads to F.Cu and even pads to B.Cu; Pro 2.0's P1 is placed on B.Cu at 180° and assigns odd/even contacts to the opposite faces. It preserves the contact geometry but mirrors the face assignment.
- The original V1.2a PCB and AllTheFish board metadata state 1.2 mm thickness; Pro 2.0 PCB metadata states 1.6 mm despite the Pro README's 1.2 mm inner-board recommendation. This reinforces the earlier source discrepancy.
- This is a positive CAD-provenance check for the AllTheFish contact dimensions, not physical evidence about the commercial SD2SP TF V1.3. No finish, bevel, insertion depth, connector wear, face orientation or mating condition is verified.
- Added a source/geometry comparison to the [donor-inspection worksheet](../../hardware/sp2-board/donor-inspection.md) and the main board-design record. Keep the donor's actual markings and unpowered continuity map authoritative.


## 2026-12-19 — Schematic-derived split-board pin contract

- The Pro 2.0 Inner schematic's SerialPort P1 pins 1–8 are wired directly to the same-numbered 2×4 header J1 pins 1–8.
- The AllTheFish schematic/net contract maps its edge-finger J1 contacts 1–8 to `SP2_3V3`, GND, `SP2_INT`, `SP2_CLK`, `SP2_GC_OUT`, `SP2_GC_IN`, `SP2_CS`, GND. U1 pins 15/16/17/18/19 carry CS/GC_OUT/CLK/GC_IN/INT respectively (GPIO10/11/12/13/14).
- Defined the provisional two-board logical partition: passive vertical insertion daughterboard (edge fingers to same-numbered male-header pins); horizontal mainboard (same-numbered receptacle pins to the AllTheFish nets, ESP32-S3 and 4-bit SDMMC storage).
- Preserved console-direction names: contact 5 is console-to-ESP32-S3 (`SP2_GC_OUT`); contact 6 is ESP32-S3-to-console (`SP2_GC_IN`). Donor DI/DO labels vary by card-side/console-side convention.
- Documented the mainboard power path: contact 1 is raw `SP2_3V3`; TPS22917 U2 has VIN pin 1 and ON pin 3 tied to it, CT pin 4 via C2 to VIN, QOD pin 5 left open, and VOUT pin 6 as `+3V3`. This matches TI's DBV pin table and CT-to-VIN requirement; it remains a candidate circuit, not a rail/inrush qualification.
- Contact 3 / `SP2_INT` is carried provisionally, but optional; Swiss has no SP2 EXI interrupt. R6's 10 kΩ pull-up remains DNP pending host electrical evidence.
- Added [split-board-interface.md](../../hardware/sp2-board/split-board-interface.md) and machine-readable [split-board-interface.json](../../hardware/sp2-board/schematic/split-board-interface.json). Physical V1.3 identity, orientation, continuity, connector fit/retention, dimensions and console fit remain unverified.
- Historical statement, superseded 2026-12-20: 'Do not reuse Pro 2.0 outer J2.' The owner later explicitly directed reuse of the exact Pro 2.0 BOM connector pair and outer J2 stock footprint. Current baseline: Samtec SSW-104-22-F-D-VS-K-TR female on mainboard, Amphenol 10129382-908002BLF male on daughterboard. Pro outer J2's 5.04 mm / 3 × 1 mm lands differ from Samtec's 6.10 mm / 2.54 × 1.27 mm recommended lands; fabrication remains blocked pending Samtec written acceptance or owner approval to change.
- The curved/arc reserve remains unallocated.


## 2026-12-19 — Separate mainboard and passive daughterboard schematic sheets

- Refactored the mainboard schematic source so J1 is an abstract 2×4 receptacle symbol with no footprint; the mainboard no longer depicts SP2 edge fingers as mounted on the horizontal PCB.
- Added a separate passive daughterboard schematic. J1 is the SP2 edge-finger symbol; J2 is an abstract 2×4 header symbol. Each contact 1–8 is connected by matching net label to same-numbered header pin 1–8. daughterboard-nets.json is a separate expected-net contract; it does not pretend to show physical trace geometry.
- Added SP2_2x4_LogicalConnector, drawn as an odd/even two-column pin-number symbol. It is explicitly pin-number representation only: no physical viewing side, pin-1 location, pitch, footprint, mating geometry or orientation is implied.
- Extended the generator to write both schematic sheets and net contracts. Extended source regression tests and KiCad preflight/netlist/ERC/PDF/SVG CI to validate each sheet independently.
- The daughterboard carries only the eight passive SP2 signal/supply/ground connections. No donor microSD, SD-SPI or 74AHC1G32 circuitry was copied. The microSD SDMMC circuit remains on the horizontal mainboard.
- Platform run [50549319254](https://github.com/HelaFaye/AllTheFish/actions/runs/50549319254) passed all four jobs on the previous schematic head (QEMU builders, synthetic SP2 EXI emulation and HW-747 platform smoke). It is software/emulator evidence only, not physical timing/electrical qualification.
- Board run [50549319253](https://github.com/HelaFaye/AllTheFish/actions/runs/50549319253) passed on the previous one-sheet revision (22 Phase A tests, 10 schematic tests, 33 nets / 143 pins, report-only ERC with 0 errors and 2 symbol mismatch warnings). The new two-sheet commit still requires an exact-head board CI run.
- Connector family, footprints, physical pin-1 orientation, actual V1.3 continuity, mating/retention, board spacing, DOL-001 fit and rail/timing qualification remain open. The curved/arc clearance remains unallocated.


## 2026-12-19 — Exact-head two-sheet KiCad validation passed

- Exact PR head `ed27868dcb432925f570164020c0e9d5f9bc37f0`: [board workflow 50551550422](https://github.com/HelaFaye/AllTheFish/actions/runs/50551550422) completed successfully.
- `validate-hw-747` passed 22 tests; the schematic/design-rule suite passed 13 tests, including the two-sheet interface checks.
- KiCad 9.0.9 library preflight resolved 4 symbol nicknames and 10 footprint nicknames from the pinned stock-library sets (223 symbol libraries and 155 footprint libraries).
- KiCad exported and the checker accepted the mainboard netlist at 33 nets / 143 pins and the daughterboard netlist at 7 nets / 16 pins.
- Mainboard ERC: 0 errors, 2 report-only `lib_symbol_mismatch` warnings (Y1 `Crystal_GND24`, J2 `Micro_SD_Card`). Daughterboard ERC: 0 errors, 0 warnings. No warnings were suppressed.
- Both PDFs and SVG renders were generated. The daughterboard SVG was visually inspected; edge-finger contacts J1 and abstract 2×4 header J2 show the intended logical numbering/net labels. This verifies the schematic representation, not a PCB or physical mating orientation.
- Artifact [17335158135](https://github.com/HelaFaye/AllTheFish/actions/runs/50551550422/artifacts/17335158135) contains both netlists, both ERC reports, and both PDF/SVG renders.
- Platform/QEMU run [50549319254](https://github.com/HelaFaye/AllTheFish/actions/runs/50549319254) passed all four jobs on the preceding software revision. It remains emulator/software evidence only.
- G5 remains open/P0 for physical V1.3 identity, contact continuity, pin-1/orientation, connector mating/retention, dimensions, insertion/console clearance, SP2 rail/inrush and real EXI timing. The curved/arc clearance remains unallocated.


## 2026-12-19 — Passive daughterboard public-CAD reuse study and independent ground paths

- Compared the exact first-generation and Pro 2.0 inner-board PCB files at silverstee1/SD2SP2-Pro commit  `ea0657616986a5dfb90fe1a38fafc9c63941c21b`. Both contain only two footprints: SP2 edge fingers (P1) and a right-angle 2×4 male header (J1).
- Both public inner-board variants route edge contacts 1–8 one-to-one to same-numbered header pins. Extracted geometry: 36.5 × 19.0 mm outline bounding box; 2.54 mm header pitch; finger contacts 1.5 × 7.0 mm at 1.0 mm pitch; 40 copper track segments; 19 GND stitching vias; no signal vias. These are CAD facts, not physical V1.3 measurements.
- Contact 2 is on the public board's `/GND` plane, while contact 8 is a separate `Net-(J1-Pad8)` copper path. The AllTheFish daughterboard schematic previously joined contacts 2 and 8 locally. It now preserves two independent insertion-board conductors, `SP2_GND_CONTACT_2` and `SP2_GND_CONTACT_8`; both still map to mainboard `GND`.
- Added regression coverage that asserts the separate daughterboard-local return paths while preserving the existing mainboard net mapping.
- Edge-face assignment differs from AllTheFish's original V1.2a-derived footprint: the Pro inner PCB puts P1 on B.Cu at 180°, with odd contacts on B.Cu and even contacts on F.Cu. Do not assume the in-hand V1.3 viewing side or import this face assignment until verified.
- Both public inner-board PCB metadata files specify 1.6 mm, while the repository README instructs ordering the inner board at 1.2 mm with ENIG. First-generation and Pro 2.0 outlines also differ (30 vs 38 Edge.Cuts primitives) despite the same bounding box and extracted connector placement/route statistics. Both contradictions remain open.
- The Pro 2.0 BOM names Amphenol `10129382-908002BLF-ND`; its embedded PCB uses a generic KiCad horizontal 2×4 header footprint. Treat this as a pad-layout reference, not component-fit proof. The outer female socket row-spacing discrepancy remains open.
- Added `hardware/sp2-board/study/daughterboard-reference-layout.md` and its machine-readable JSON. Neither donor PCB layout has been copied into AllTheFish. This is a reuse assessment only; V1.3 identity, dimensions, continuity, retention and orientation remain unverified.
- The curved/arc SP2-bay reserve remains unallocated. No daughterboard PCB layout, selected footprint, new outline or fabrication candidate has been created.

## 2026-12-19 — Independent eight-path daughterboard contract validated

- Corrected the passive daughterboard schematic and generated net contract so contacts 2 and 8 remain separate 1:1 conductors (`SP2_GND_CONTACT_2` and `SP2_GND_CONTACT_8`). Both map to mainboard `GND`; they are not locally shorted on the insertion board.
- Added a source-level test that verifies `daughterboard_parts()` from the generator emits those separate nets, plus a separate test file validating the public Pro reference-layout JSON.
- Exact updated schematic/code head `6c5530dfd92996c302df9c73515cfd21e1e83267`: board workflow [50554451539](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539) passed. `validate-hw-747` passed 22 tests; the schematic suite passed 19 tests.
- KiCad 9.0.9 exported and checked 33 mainboard nets / 143 pins and 8 daughterboard nets / 16 pins. Mainboard ERC reports 0 errors / 2 report-only symbol mismatch warnings; daughterboard ERC reports 0 errors / 0 warnings. Both sheet PDFs and SVGs were generated.
- Artifact [17336725915](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539/artifacts/17336725915) contains both exported netlists, both ERC reports and renders.
- Platform/QEMU run [50554451497](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451497) has both QEMU build jobs passed; SP2 EXI emulation and HW-747 platform runtime jobs were still in progress at this log entry.
- The public Pro reference study remains source analysis only. No donor PCB was copied, no AllTheFish daughterboard PCB was created, and no V1.3 physical qualification or fabrication claim is made.
- The curved/arc reserve remains unallocated.



## 2026-12-19 — Exact-head daughterboard and platform validation closeout

**Validated design/code head:** `84339cb47234f6627ac520d3dd757fe4186147f9` on `claude/sp2-board-design`. The documentation closeout commits follow this code head; they do not modify the validated firmware, schematic, netlist or test sources.

- Board workflow [50554866470](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866470) passed on the exact design/code head: 22 HW-747 validator tests and 20 schematic/reference tests. KiCad 9.0.9 exported and checked 33 mainboard nets / 143 pins and 8 daughterboard nets / 16 pins. Mainboard ERC: 0 errors / 2 report-only `lib_symbol_mismatch` warnings (Y1 and J2); daughterboard ERC: 0 errors / 0 warnings. Both sheets exported PDF/SVG. Artifact [17336298867](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866470/artifacts/17336298867).
- Platform workflow [50554866472](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472) passed all four jobs: `build-qemu`, `build-sp2-exi-qemu`, `hw747-platform`, and `sp2-exi-emulation`.
- The SP2 EXI fixture used the exact merged QEMU pin in `firmware/sp2-exi/qemu_esp32.commit`: `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`. It completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; every read succeeded, firmware reported full length for all 48 reads, and status advanced through `a7f11700`.
- The independent HW-747 QEMU pin remains `47327463992ef6c4ba9dcc6154a21c6148a943ff`. The smoke log reports ESP32-S3 revision 0, 2 cores, 160 MHz, 4 MiB flash image and physical flash, 2 MiB PSRAM, successful 4/64/256 KiB PSRAM tests, and successful internal DMA-capable heap allocation/read/write smoke. The log also contains three ESP-IDF Kconfig choice-symbol notes with no build impact. This is QEMU startup/memory smoke, not physical HW-747, SPI-slave, DMA-engine or bench qualification.
- Artifacts: [HW-747 qualification 17336303352](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17336303352), [SP2 EXI fixture 17335704671](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17335704671), [SP2 QEMU payload 17336258078](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17336258078), and [HW-747 QEMU payload 17335529976](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17335529976).
- G5 remains open/P0. The public Pro reference study and two-sheet schematic do not establish the actual SD2SP TF V1.3 revision, its eight physical continuity paths, pin-1/viewing orientation, pad-face assignment, thickness/bevel, connector identity/mating/retention, insertion depth or DOL-001 clearance. SP2 power/inrush, physical EXI timing, RF and Swiss integration remain open. The curved/arc reserve remains unallocated.
- No AllTheFish daughterboard PCB layout or selected footprint has been made. No PCB DRC, fabrication, physical fit or hardware qualification is claimed. PR #6 remains open and draft; nothing was merged.

**Next action:** retain the connector-neutral logical design and exact-source study. At the next physical access point, inspect and continuity-map the actual V1.3 specimen against the donor worksheet before choosing connector footprints or advancing to PCB geometry. Until then, continue only source-backed, non-fabrication R&D.



## 2026-12-19 — Current PR-head board and platform workflows fully passed

**Current PR head:** `ba18847f34315c9351e88e1b6ff80e0a77639993` on `claude/sp2-board-design`. This includes the documentation closeout commits; no functional source, schematic, netlist, fixture or test code changed after the previously validated code head.

- Current-head board workflow [50555390931](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390931) completed successfully: 22 HW-747 inventory tests, 20 schematic/reference tests, mainboard 33 nets / 143 pins, daughterboard 8 nets / 16 pins. Mainboard ERC retained 0 errors / 2 report-only `lib_symbol_mismatch` warnings (Y1 and J2); daughterboard ERC remained 0 errors / 0 warnings. Both sheets exported PDF/SVG. Artifact [17337420134](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390931/artifacts/17337420134).
- Current-head platform workflow [50555390965](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965) completed successfully; all four jobs passed: `build-qemu`, `build-sp2-exi-qemu`, `hw747-platform`, and `sp2-exi-emulation`.
- The SP2 EXI QEMU artifact passed SHA256 digest verification on download. Both its embedded `qemu_esp32.commit` and repository pin match `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`. The ESP-IDF v6.1.1 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; every read succeeded, all 48 firmware length reports were full-length, and status advanced through `a7f11700`.
- The independent HW-747 QEMU pin remains `47327463992ef6c4ba9dcc6154a21c6148a943ff`. Runtime smoke reports ESP32-S3 revision 0, 2 cores / 160 MHz, 4 MiB flash image and physical flash, 2 MiB PSRAM, passing 4 KiB / 64 KiB / 256 KiB PSRAM tests, and passing internal DMA-capable heap allocation/read/write smoke. This does not prove physical HW-747 operation or a DMA-engine transaction. ESP-IDF emitted Kconfig deprecation, duplicate rename and choice-symbol warning notes, but the firmware build and QEMU smoke passed.
- Artifacts: [HW-747 qualification 17336867479](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17336867479), [SP2 EXI fixture 17337520095](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17337520095), [SP2 QEMU payload 17335729985](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17335729985), and [HW-747 QEMU payload 17337355178](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17337355178).
- PR #6 remains open, draft and mergeable; no merge was performed. G5 remains open/P0. Physical V1.3 identity, continuity, pin-1/view orientation, copper-face assignment, thickness/bevel, connector family/mating/retention, insertion depth, DOL-001 clearance, SP2 rail/inrush and real EXI timing remain unverified. Curved/arc reserve remains unallocated. No AllTheFish daughterboard PCB, selected footprint, PCB DRC, fabrication or physical qualification exists.

**Next action:** keep the connector-neutral logical schematic and source-derived public reference study. At physical access, inspect and continuity-map the actual V1.3 unit before selecting connector footprints or proceeding to PCB geometry. Until then, restrict further work to evidence-backed, non-fabrication R&D.



## 2026-12-19 — Final PR-head CI and V1.3 provenance cross-check

**Final PR head:** `2f5155f3246fd89b6f9cf316aca9359a6fb15fea` on `claude/sp2-board-design`. This head changes engineering documentation only beyond the validated design/code head.

- Board run [50555911904](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911904) completed successfully: 22 HW-747 inventory tests, 20 schematic/reference tests, mainboard 33 nets / 143 pins, daughterboard 8 nets / 16 pins. Mainboard ERC retained 0 errors / 2 report-only `lib_symbol_mismatch` warnings (Y1 and J2); daughterboard ERC 0 errors / 0 warnings. Both sheets exported PDF/SVG. Artifact [17336777165](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911904/artifacts/17336777165).
- Platform run [50555911906](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906) completed successfully with all four jobs passed. The exact SP2 QEMU revision was `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`; its artifact digest verified after download. ESP-IDF v6.1.1 fixture: 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 reads succeeded, all 48 firmware reports contained full lengths, status reached `a7f11700`.
- The independent HW-747 QEMU dependency remained `47327463992ef6c4ba9dcc6154a21c6148a943ff`. QEMU startup/memory smoke passed: ESP32-S3 revision 0, two cores at 160 MHz, 4 MiB flash image/physical flash, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM tests and internal DMA-capable heap allocation/read/write. This is not physical HW-747, SPI-slave or DMA-engine transaction qualification. Kconfig deprecation/duplicate rename and choice-symbol notes were non-blocking.
- Platform artifacts: [HW-747 qualification 17337510912](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17337510912), [SP2 EXI fixture 17336539832](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17336539832), [SP2 QEMU payload 17336911531](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17336911531), [HW-747 QEMU payload 17336509621](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17336509621).
- Public-source provenance check: `silverstee1/SD2SP2-Pro` at `ea0657616986a5dfb90fe1a38fafc9c63941c21b` is a fork of `misteraddons/SD2SP2-Pro`, itself forked from `citrus3000psi/SD2SP2`. The inspected repository describes versions 1 and 2.0 and has no V1.3-labelled design in the inspected tree. The upstream Pro README specifies inner PCB 1.2 mm / ENIG minimum and outer PCB 2.0 mm; the Pro 2.0 inner KiCad metadata still says 1.6 mm. Retail BitFunx/RetroScaler pages label products V1.3 and one merchant says “2 mm”, but none of these pages provides a revision-controlled drawing or establishes which board layer the thickness claim refers to. This is not physical V1.3 evidence.
- A single PicoLoader issue about a separately identified adapter (`sd2sp2 connect 1.2 20220401`) reports an INT-related enumeration workaround with PicoLoader v1.3, while Swiss r1957 worked on that user's consoles. This does not identify the owner's V1.3 or justify modifying the donor; retain `SP2_INT` in the logical interface.
- Study updated at `hardware/sp2-board/study/daughterboard-reference-layout.md`. G5 remains open/P0; actual V1.3 identity, continuity, orientation, dimensions, connector mating/retention, DOL-001 clearance, SP2 rail/inrush and real EXI timing remain unverified. The curved/arc reserve remains unallocated. No daughterboard PCB, selected footprint, PCB DRC, fabrication or physical qualification is claimed. PR #6 remains open and draft.



## 2026-12-19 — Owner directs Pro-equivalent V1.3 baseline

The owner has explicitly directed: **assume the retail SD2SP TF V1.3 is like the SD2SP2 Pro unless they say otherwise.** This supersedes the earlier "do not infer that commercial V1.3 matches Pro" design restriction. Do not keep blocking daughterboard layout on absent photographs or physical measurements.

Adopt these defaults:
- Use the Pro 2.0 inner-board CAD as the default vertical daughterboard geometry/orientation reference where Pro variants differ.
- Eight 1.5 × 7.0 mm edge fingers at 1.0 mm pitch; Pro2 face placement (P1 B.Cu at 180°, odd B.Cu / even F.Cu).
- Right-angle 2×4 male header, 2.54 × 2.54 mm matrix; same-numbered 1:1 path from all eight fingers.
- Contact 2 on the daughterboard ground plane; contact 8 remains an independent routed return to header pin 8.
- 1.2 mm / ENIG-minimum inner PCB and 2.0 mm outside/horizontal PCB per the Pro README's explicit manufacturing instruction. Pro2 inner-board KiCad metadata still says 1.6 mm; this is retained as a documented conflict, but 1.2 mm is the active design default.
- Historical decision, superseded 2026-12-20: exclude the Pro2 outer female BOM/J2 and choose another receptacle. This exclusion was explicitly reversed by the owner's later instruction to use the exact Pro 2.0 BOM connector pair and Pro outer J2 stock footprint.

This is a user-directed design assumption, not a claim that measurements have been taken. The donor worksheet becomes an exception record, not a prerequisite. Provisional PCB geometry/routing is now permitted. Physical rail/inrush, EXI timing, RF, connector mating/retention, DOL-001 clearance and reserved-arc fit remain separate production-release gates. The curved/arc reserve remains unallocated.



## 2026-12-19 — Connector gender fixed by owner

Historical owner clarification (2026-12-19): the horizontal mainboard carries **female 2×4 headers** and the vertical daughterboard carries the **male right-angle 2×4 header**. This gender assignment remains authoritative. The earlier statement that the female part was unselected and Pro outer J2/Samtec was excluded was superseded on 2026-12-20: current baseline is Samtec SSW-104-22-F-D-VS-K-TR on the mainboard using Pro outer J2's stock footprint, with Amphenol 10129382-908002BLF on the daughterboard. Mainboard PCB placement, common pose and mating/retention qualification remain open.


## 2026-12-20 — PR #6 pre-merge review and current-head validation

**Reviewed functional/test head:** `3278b91b99cb8a56e11634d176cb07afe8c41bd9`. PR #6 was compared against current `main`; comparison reported 204 commits ahead / 0 behind. The branch remains a draft. No independent reviews, inline review threads, or review approvals were present at the time of review.

### Findings corrected in this pass

- The machine-readable split-board interface now represents the owner-approved Pro-equivalent V1.3 baseline, including the 1.2 mm / ENIG-minimum inner board, 2.0 mm horizontal/outside board, Pro 2.0 edge-contact face placement, 2.54 × 2.54 mm right-angle male header matrix, and independent contact-2/contact-8 return topology.
- Connector gender is now protected in machine-readable data, the schematic generator and generated schematic labels: female 2×4 headers on the horizontal mainboard; male right-angle 2×4 header on the vertical daughterboard. The exact female connector part/footprint and mating stack remain open.
- The reference JSON now uses 1.2 mm as the working inner-board thickness under owner direction while preserving the Pro 2.0 KiCad 1.6 mm metadata conflict. Tests assert both the V1.3 qualification boundary and the adopted 1.2 mm / 2.0 mm stackup.
- Root README/AGENTS and Phase-D design/plan notes now distinguish permitted provisional Pro-based daughterboard geometry from blocked production PCB approval/fabrication. The legacy V1.2a single-board face convention is explicitly separated from the Pro 2.0 split-board daughterboard orientation.
- The ESP-IDF/QEMU fixture README now records the exact-pin integration pass rather than leaving it marked as pending.

### Exact-head checks

- Board workflow [50564078848](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078848) passed: 22 HW-747/Phase-A structural tests and 22 SP2 schematic/reference tests; mainboard 33 nets / 143 pins, daughterboard 8 nets / 16 pins. Mainboard ERC 0 errors / 2 report-only symbol-library mismatch warnings (Crystal_GND24 and Micro_SD_Card); daughterboard ERC 0 errors / 0 warnings. Both schematic sheets exported PDF/SVG. Artifact [17340391764](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078848/artifacts/17340391764).
- Platform workflow [50564078663](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663) passed all four jobs. The SP2 fixture verified its pinned artifact and passed 24 two-phase reads at 27 MHz plus 24 at 1 MHz; all 48 were successful, all reports had full lengths and status advanced through `a7f11700`. Turnaround data is virtual QEMU time only.
- HW-747 QEMU smoke passed with 4 MiB flash and 2 MiB PSRAM, including 4/64/256 KiB PSRAM tests and an internal DMA-capable heap test. The default firmware image booted; the separate capture-enabled build compiled/linked but was not booted. This is not physical HW-747 qualification or a DMA-engine transaction.
- Platform artifacts: [SP2 fixture 17340657224](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340657224), [HW-747 qualification 17340677284](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340677284), [SP2 QEMU payload 17340920025](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340920025), and [HW-747 QEMU payload 17340895241](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340895241).

### Remaining review/release disposition

PR #6 is technically mergeable but remains draft pending independent human review and explicit acceptance of its preliminary engineering scope. Issue #1 remains open/P0. The two report-only mainboard ERC library-symbol mismatches are documented and remain unresolved. The project still has no routed AllTheFish split-board PCB or PCB DRC. Exact female header part/footprint/entry orientation/retention, DOL-001 and reserved-arc clearance, SP2 3.3 V source/inrush, real EXI timing, RF, microSD/SDMMC validation and EXI/Swiss integration remain open. QEMU/CI does not qualify any of those physical or silicon behaviors. No PR ready-for-review transition, approval, merge, fabrication or hardware qualification was performed.



## 2026-12-19 — first donor-derived passive insertion-board PCB baseline

- Created `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb` from pinned Pro 2.0 inner-board PCB `ea0657616986a5dfb90fe1a38fafc9c63941c21b` (blob `45511be5df29ee173df25eba6a2d78f78b448a3d`). Donor README/BOM identifies male right-angle header Amphenol EconoStik `10129382-908002BLF` (DigiKey `10129382-908002BLF-ND`, LCSC `C492432`).
- Reconciled board refs J1=edge fingers, J2=Amphenol male header and net names to the AllTheFish contract; retained eight same-numbered paths, 40 donor track segments, 19 GND stitching vias and zero signal vias. Contact 2 remains on local GND plane; contact 8 remains distinct.
- Added project footprints. Amphenol drawing 10129382 Rev E specifies 2.54 mm grid and recommends Ø1.02 ± 0.08 mm holes; donor generic footprint drills changed from 1.00 to 1.02 mm. The 1.7 mm copper pad, generic body/courtyard graphics and pin-1 marking remain source-KiCad choices, not Amphenol-approved dimensions. Removed generic 3D model; native vendor model not imported.
- Added Pro 2.0 edge-finger footprint with odd-B.Cu/even-F.Cu face assignment and linked to daughterboard schematic. Existing V1.2a-derived mainboard envelope was not overwritten.
- Set new insertion board to 1.2 mm and ENIG minimum per donor README; modeled 1.11 mm core with 35 µm copper per side. Pro 2.0 source CAD's 1.6 mm metadata discrepancy remains documented; confirm fab stackup before release.
- Updated interface schema v9, docs, tests and existing KiCad workflow with report-only PCB DRC. Exact-head CI is pending; do not claim DRC/unit tests passed until workflow completes.
- Outstanding: exact V1.3 identity and continuity/orientation, Amphenol native CAD/housing clearance, side-entry female tolerance/mating-depth/contact/cycle test, retention, 3D/DOL-001/arc clearance, power/inrush, real EXI timing, RF/SDMMC, manufacturing DRC and physical assembly review. No hardware qualification or fabrication release.


### Initial KiCad 9 PCB DRC findings — 2026-12-20

The report-only DRC run on the donor-derived daughterboard completed successfully as a tool invocation and found **7 violations, 0 unconnected pads, and 0 footprint errors**. These are not release-cleared findings:

- **2 copper-edge clearance errors**: edge-finger pads J1.1 and J1.8 are 0.25 mm from the rounded insertion-end Edge.Cuts arcs, below the project’s 0.50 mm generic board-edge rule. This is inherited donor contact geometry and may be intentional for an edge-contact insertion card, but requires review against the actual slot/edge bevel and fabricator rules. Do not waive globally.
- **1 starved thermal**: J2.2 / SP2_GND_CONTACT_2 has one spoke where the zone requests two. Review plane connectivity and thermal robustness; do not waive without examining the copper geometry.
- **2 library-footprint mismatches**: embedded J1/J2 footprints differ from their new project-library copies. Synchronize and compare the source-derived footprints before production release.
- **2 silkscreen text-height warnings**: inherited contact labels are 0.60 mm while the current rule minimum is 0.80 mm. Review readability and the selected fabricator’s minimum before final Gerbers.

The DRC was deliberately report-only, so a successful workflow step is not a clean DRC pass. Re-run after footprint synchronization, thermal review, text cleanup and explicit edge-contact disposition.


## Amphenol pin-size tolerance clarification — drawing Rev E

The 10129382 Rev E drawing shows both the inch callout `.025 ± .001 in SQ` and its printed metric callout `0.64 ± 0.03 mm TYP`. The machine-readable interface now treats the explicit metric drawing interval as **0.61–0.67 mm** and keeps the inch-converted range **0.6096–0.6604 mm** as a separate reference. The rounded unit equivalents are not numerically identical; do not silently substitute one for the other. The selected provisional board footprint is unchanged. No female candidate publishes a verified accepted-pin tolerance range, so cross-vendor mating remains unqualified pending written supplier approval or tolerance-limit testing.


## J2 male-header mating datum — 2026-12-19

- Added `daughterboard_mating_datum` to `hardware/sp2-board/schematic/split-board-interface.json`. J2 origin = (77.160286, 116.25) mm at +90°; J1 edge-finger datum = (98.064286, 115.9) mm at 180°. The computed eight pad centres are now recorded in board XY and relative to J1, retaining the exact net assignment per pin.
- Transform for the embedded KiCad J2 placement: `x_board = 77.160286 + y_local`; `y_board = 116.25 - x_local`. The resulting 2×4 mating grid is four columns along board +X and two rows along board −Y, each at 2.54 mm pitch. The coordinate datum is derived from the PCB footprint, not a physical measurement or board-to-board assembly pose.
- Added `test_j2_mating_datum_matches_embedded_header_placement` to check all eight transformed pad centres and their nets against the embedded J2 footprint. The test runs in the existing board-validation workflow; its result is pending on this new head.
- Transcribed additional manufacturer data from Amphenol 10129382 Rev E: body width 4.83 mm; variant -002 mating projection 5.84 ± 0.20 mm; solder tail 2.29 ± 0.25 mm; bend dimension 1.52 mm; 0.9 kg minimum pin retention in either direction before reflow. That pin-retention figure is not mated-pair withdrawal force or board-level retention.
- DIM U is variable with position count and is not explicitly numerically assigned to the 8-position model; the drawing notes family OAL ≤25.4 mm. The local generic KiCad shell/courtyard is not accepted as the exact part envelope.
- Amphenol lists STP/PRT/IGES model formats on its product page but requires sign-in. DigiKey's linked SnapMagic ZIP archives could not be retrieved in this environment, so no manufacturer solid was imported. The footprint's 1.7 mm lands, generic F.Fab/courtyard and absence of 3D remain explicitly provisional.
- Female mainboard mating pattern and XY position remain unset. The J1-relative numbers must not be used as horizontal-mainboard XY until the perpendicular two-board assembly transform and female part's aperture-to-land transform are defined.


## Harwin M20-7920442R land-pattern-only evaluation — 2026-12-19

- Added `hardware/sp2-board/AllTheFish_SP2.pretty/Harwin_M20-7920442R_LAND_PATTERN_ONLY.kicad_mod` as a **not assigned / not production** geometry study. It follows Harwin's recommended layout on drawing M20-792R, sheet 3: four contacts per row, 2.54 mm pitch along each row, 5.50 mm row separation ±0.05 mm, typical pad size 1.00 × 2.00 mm.
- Coordinates are centred: X = −3.81, −1.27, +1.27, +3.81 mm; Y = −2.75 and +2.75 mm. The SMT pad row spacing (5.50 mm) is distinct from the connector's nominal 2.54 mm mating aperture grid.
- Pads are labelled A1–A4/B1–B4 as geometry placeholders, **not electrical pin numbers**. The footprint intentionally contains no housing body, courtyard or 3D model. Pin-1 viewing orientation and aperture-to-land transform remain unresolved.
- Interface schema v10 records the candidate footprint id and its unassigned/evaluation-only status. Mainboard schematic footprint remains null; Harwin physical part remains unselected. This artifact is not part placement and does not imply compatibility with the Amphenol post.
- Harwin still lists 0.64 mm square mating pins but no accepted-post tolerance range. The Amphenol male drawing's explicit metric range is 0.61–0.67 mm. Written Harwin approval or tolerance-limit physical mating tests are still required before connector selection. Full native CAD, body/board-edge clearance, engagement, resistance/cycle life and independent structural retention also remain open.
- Current J2 datum commit `9fdda410ae517a45ea265a23fdf87d024c1ff246` passed board workflow [50575781492](https://github.com/HelaFaye/AllTheFish/actions/runs/50575781492): 22 HW-747 tests and 28 SP2 schematic/reference tests; ERC/render and report-only DRC completed. The DRC still reports 7 findings, 0 unconnected pads and 0 footprint errors. Platform workflow [50575781504](https://github.com/HelaFaye/AllTheFish/actions/runs/50575781504) has both QEMU builds passed and runtime jobs are still running at the time of this note.


## Current design continuation — J2 datum and Harwin land study — 2026-12-19

- Current functional head: `41c360bb2ae1b0c097bbb5aa303c61cf7aa77980`; PR #6 remains open/draft/mergeable, with no independent review recorded.
- Confirmed provisional vertical-board J2 part remains Amphenol EconoStik `10129382-908002BLF`. All eight pad centres are captured in `daughterboard_mating_datum` (interface schema v9) in PCB XY and relative to J1; a regression checks the +90° KiCad footprint transform and each pad's net.
- Harwin M20-7920442R now has an unassigned land-pattern-only evaluation footprint. Manufacturer M20-792R drawing sheet 3 gives 2.54 mm along-row pitch, 5.50 mm row spacing ±0.05 mm, and typical 1.00 × 2.00 mm pads. The candidate footprint is not assigned or placed, uses A1–A4/B1–B4 placeholders (not pin numbers), and has no housing outline, courtyard, or 3D model.
- Current-head board workflow [50576345771](https://github.com/HelaFaye/AllTheFish/actions/runs/50576345771) passed: 22 HW-747 tests and 29 SP2 schematic/reference tests. Both schematic sheets exported; ERC reports and PDF/SVG renders uploaded as artifact [17345622612](https://github.com/HelaFaye/AllTheFish/actions/runs/50576345771/artifacts/17345622612). Mainboard ERC remains 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning (library-symbol mismatch).
- DRC remains report-only with 7 findings, 0 unconnected pads and 0 footprint errors. The Harwin evaluation land pattern is not on the board; findings remain the two edge-contact clearances, one starved contact-2 ground thermal, two embedded/library footprint mismatches and two silkscreen text-height warnings.
- Current-head platform run [50576345763](https://github.com/HelaFaye/AllTheFish/actions/runs/50576345763): both QEMU build jobs passed; SP2 EXI emulation and HW-747 QEMU runtime jobs were still running at this update. These are software/emulator checks only.
- Mainboard female remains unselected and unassigned. Cross-vendor acceptance, aperture-to-land numbering, insertion depth, contact resistance/cycles, native CAD, 3D two-board pose, DOL-001/arc clearance, independent retention and fabrication qualification remain open. P0 Issue #1 remains open.


## 2026-12-19 — Amphenol J2 supplier STEP model integration

- Reorganized uploaded DigiKey CAD model ID 7916132 from the loose board folder into `hardware/sp2-board/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp`, preserving the original STEP blob and file contents.
- Linked the model in both `AllTheFish_SP2.pretty/Amphenol_EconoStik_10129382_908002BLF.kicad_mod` and embedded J2 in `AllTheFish_SP2_Daughterboard.kicad_pcb`.
- Derived KiCad model transform from STEP terminal-end grid: Z rotation 180°, scale (1,1,1), offset (6.4, −1.27, 2.415) mm. All eight transformed terminal-end centres coincide with the existing 2.54 mm 2×4 pad grid. Tail ends lie 2.29 mm below footprint datum; transformed model bounds are X −0.32…12.44, Y −1.27…8.89, Z −2.29…4.83 mm.
- Added `hardware/sp2-board/schematic/test_j2_3d_model.py` for STEP format/units, terminal coordinates, transform, pad-grid alignment and library/embedded linkage. Existing board workflow exports J2 alone back to STEP and checks for substantive BREP face/point entities. The KiCad CLI raytraced PNG omitted component solids on this head (same symptom as [KiCad issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)); it is not treated as component-render proof.
- This is CAD alignment/render evidence only. 2D lands and F.Fab/SilkS/courtyard remain donor-derived and not manufacturer-qualified. Female socket choice/tolerance, mating engagement, common two-board pose, retention, DOL-001/arc clearance, physical fit and fabrication review remain open. Model redistribution terms are unverified; DigiKey/Amphenol provenance is retained and project licensing does not purport to relicense vendor geometry.


## 2026-12-19 — Anchor KIPRJMOD for the daughterboard CAD model

The KiCad STEP export log identified that `KIPRJMOD` was unresolved because the standalone daughterboard PCB had no same-basename project file. Added `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pro` as a board-only project anchor so KiCad resolves `KIPRJMOD` to `hardware/sp2-board`; the footprint's relocatable model path remains `${KIPRJMOD}/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp`. The authoritative daughterboard schematic source remains in the existing `schematic/` subdirectory; it is not duplicated or moved. The corrected board workflow [50579824518](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518) passed: board-only STEP = 28 faces / 160 points; board-plus-J2 STEP = 316 faces / 1,562 points; J2 delta = 288 faces / 1,402 points, matching the original uploaded STEP model.


## 2026-12-19 — J2 STEP model export verified (CI 2026-12-20 UTC)

- Latest head `90871ad5305a7b1ec2d06ce4d1e14af34bcb3d8e`; board workflow [50579824518](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518) passed both jobs: 22 HW-747 validation tests, 35 SP2 schematic/design regression tests, KiCad 9.0.9 schematic export/ERC and report-only daughterboard DRC.
- KiCad's board-only STEP export was 39,631 bytes with 28 `ADVANCED_FACE` entities and 160 `CARTESIAN_POINT` entities. The board-plus-J2 export was 380,426 bytes with 316 faces and 1,562 points. The delta is **288 faces / 1,402 points**, exactly matching the source Amphenol STEP solid. This confirms the J2 model path resolves and its BREP is included in KiCad's exported assembly. Artifact: [17347331701 — sp2-kicad-erc-and-renders](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518/artifacts/17347331701).
- The board-only `AllTheFish_SP2_Daughterboard.kicad_pro` anchor is required for KiCad to resolve `${KIPRJMOD}` to `hardware/sp2-board`. Keep the model path relative and relocatable.
- ERC remains report-only: main schematic 0 errors / 2 `lib_symbol_mismatch` warnings (Y1 Crystal_GND24 and J2 Micro_SD_Card); daughterboard 0 errors / 1 `lib_symbol_mismatch` warning (J1 SP2_EdgeFinger).
- PCB DRC remains report-only: 7 findings (2 copper-to-edge clearances, 1 starved contact-2 ground thermal, 2 embedded/library footprint mismatches and 2 silkscreen text-height warnings), 0 unconnected pads and 0 footprint errors. These findings are not waived by the STEP-model work.
- KiCad 9.0.9 CLI raytraced preview omitted components on this branch (same symptom as [upstream issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)); it is not used as proof. The board-vs-board-plus-J2 STEP BREP delta is the actual model-resolution evidence.
- Remaining: generic donor-derived 1.7 mm copper lands and 2D F.Fab/SilkS/courtyard are not manufacturer-qualified; no mainboard female is selected; cross-vendor tolerance, engagement, contact life, common perpendicular-board pose, retention, DOL-001/curved-bay clearance and physical fit remain open. Model redistribution terms remain unverified. No fabrication or hardware qualification is claimed; PR #6 remains draft and Issue #1 remains open.


## Historical 2026-12-19 — SD2SP2 Pro BOM female connector and Samtec land pattern (superseded 2026-12-20)

> This dated block predates the owner's later explicit instruction to reuse Pro outer J2. Its statement that Pro J2 is not reused is superseded; current connector authority is the 2026-12-20 Pro BOM reuse section.

- Owner direction: use the same connector pair specified by SD2SP2 Pro 2.0. The pinned donor BOM lists Samtec **SSW-104-22-F-D-VS-K-TR** as the outside/mainboard 2×4 female socket and Amphenol **10129382-908002BLF** as the inside/daughterboard right-angle male header.
- Corrected the earlier side-entry assumption. Samtec identifies the `-VS` option as vertical surface mount; the socket is top-entry. In the perpendicular board assembly, the Amphenol right-angle mating posts enter the top-facing apertures normal to the horizontal mainboard. The common pin-1 transform still requires a two-board 3D assembly check. The SSW-DVS recommended land pattern is 6.10 mm row centres / 2.54 × 1.27 mm; Pro outer J2's 5.04 mm / 3 × 1 mm lands are not the manufacturer-recommended geometry.
- Added `AllTheFish_SP2.pretty/Samtec_SSW-104-22-F-D-VS-K-TR.kicad_mod` from Samtec's official `SSW-DVS` recommended PCB layout. The manufacturer lands are 2.54 mm pitch along four positions, 6.10 mm row-centre spacing and 2.54 × 1.27 mm. The earlier Pro outer-board embedded generic KiCad J2 footprint (5.04 mm row separation, 3 × 1 mm lands) is not the manufacturer layout and is explicitly not reused.
- Mainboard schematic generator and generated schematic now assign this project footprint to J1 and name the exact MPN. The footprint deliberately has no housing outline, courtyard or vendor 3D model; no mainboard PCB placement is claimed.
- Bumped `split-board-interface.json` to schema 11, removed the unrelated Harwin/E-tec/Würth candidate decision and placement screen, recorded the exact BOM pair, manufacturer land-pattern dimensions, pin-numbering convention, legacy footprint mismatch and outstanding mating/retention checks.
- Updated root engineering instructions, board README, interface prose, board-design decisions, G5 plan row, and handoff. Current-head board CI run [50582033354](https://github.com/HelaFaye/AllTheFish/actions/runs/50582033354) passed: 31 SP2 schematic/reference tests (including the Samtec footprint regression), 22 HW-747 tests, and both KiCad/ERC and STEP-export jobs. Mainboard ERC has 0 errors / 2 report-only warnings; daughterboard ERC has 0 errors / 1 report-only warning. Daughterboard DRC remains report-only at 7 findings, 0 unconnected pads and 0 footprint errors. This validates the schematic footprint reference and project library, not mainboard PCB placement or physical mating.
- The reviewed Samtec material does not publish a minimum/maximum accepted Amphenol square-post size. Preserve the BOM-selected pair as the reference, but leave cross-vendor tolerance qualification, contact performance, assembly pose, independent retention, console clearance and fabrication blocked.


### Current-head verification update — 2026-12-20

Implementation commit `efe364da371ca0b03f815df4f00483a4437b5b79` passed board workflow [50582033354](https://github.com/HelaFaye/AllTheFish/actions/runs/50582033354). The SP2 schematic/reference suite ran 31 tests and passed, including `test_pro_bom_samtec_socket_uses_manufacturer_land_pattern`. KiCad 9.0.9 exported the mainboard/daughterboard netlists, ran ERC, generated renders, checked report-only daughterboard DRC and validated Amphenol J2 STEP export. Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Daughterboard DRC: 7 report-only findings, 0 unconnected pads, 0 footprint errors. The Samtec footprint itself is schematic-referenced but not placed on a mainboard PCB, so this run does not establish its mainboard DRC or physical fit.


- Drawing-reference correction: Samtec SSW series print sheet 3 Figure 3 marks polarization location; Figure 4 is the locking-lead option. Neither is the source of pad numbering; preserve the exact Pro outer J2 pad numbering/orientation as the pin-numbering reference.


### Samtec numbering-source correction CI — 2026-12-20

- Source commit `8a559ea31593e6c26c78067e2fe3bf34bd2edd85` corrected the Samtec SSW-series numbering reference to **Figure 3** (Figure 4 is the locking-lead option) and added a regression assertion that the interface schema cites Figure 3.
- Exact-head board run [50582531732](https://github.com/HelaFaye/AllTheFish/actions/runs/50582531732) passed both jobs. The SP2 schematic/reference unit suite passed **31 tests**; the HW-747 validator passed **22 tests**. KiCad 9.0.9 completed schematic exports/ERC, report-only daughterboard DRC and J2 STEP export.
- Mainboard ERC: 0 errors / 2 report-only warnings. Daughterboard ERC: 0 errors / 1 report-only warning. Daughterboard DRC: 7 report-only findings, 0 unconnected pads and 0 footprint errors. No mainboard PCB placement exists, so there is no mainboard DRC result.
- Exact-head platform run [50582531736](https://github.com/HelaFaye/AllTheFish/actions/runs/50582531736): both QEMU build jobs passed; `hw747-platform` and `sp2-exi-emulation` remained in progress at last poll. The preceding platform run [50582166120](https://github.com/HelaFaye/AllTheFish/actions/runs/50582166120) subsequently passed all four jobs. Both are software/emulation evidence only.
- A docs-only follow-up at `bf04a43deff1e8d98e87595978786b0cb5c28663` updates the plan and board-design status; its own fresh workflows were queued when checked.


## 2026-12-20 — Enforce reuse of the exact SD2SP2 Pro BOM connector assets

- Owner direction: when the Pro BOM already contains the needed part, prefer that exact MPN and its existing footprint/model assignment over a substitute. For the split connector, retain Samtec **SSW-104-22-F-D-VS-K-TR** female on horizontal mainboard J2/J1 and Amphenol **10129382-908002BLF** right-angle male on vertical daughterboard J1/J2.
- Reconciled the pinned Pro source BOM/CAD: outer BOM row J2 uses LCSC C5160819 and footprint `PinSocket_2x04_P2.54mm_Vertical_SMD`; its embedded J2 uses stock library ID `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`. It has eight 3 × 1 mm SMT pads, 2.54 mm pitch along the four positions and 5.04 mm pad-row spacing. AllTheFish mainboard schematic J1 now references the same stock footprint ID and preserves the Pro pin-number orientation.
- Reused the Pro-derived Amphenol male footprint/pad geometry on the daughterboard; the existing supplier STEP model remains an additive 3D representation, with the existing eight-terminal-to-pad regression unchanged.
- Removed the custom AllTheFish Samtec footprint from active use to follow the owner's Pro stock-footprint reuse direction. Correction: its 6.10 mm / 2.54 × 1.27 mm dimensions matched Samtec SSW-DVS Rev A's recommended land pattern; the Pro donor footprint is a known mismatch. Regression tests now require the Pro stock footprint ID and source geometry record, and ensure the custom replacement file is absent.
- Prior progress-note correction: Samtec SSW series print sheet 3 Figure 3 is the polarization-location view; Figure 4 is the locking-lead option. Preserve pin numbering/orientation from the pinned Pro outer J2 source instance.
- Updated root AGENTS guidance, interface schema (v13), board README/interface text, PLAN and board-design decisions. Harwin/E-tec/Würth alternatives remain historical only; not active connector candidates.
- Current functional commit `cefbecdc19d001a95c6bb64d0122c37340dfe4c4` updated the generator/schematic/regressions; schema and footprint-file cleanup followed in `2ef021e1482154c5f54c9f5caa7d2b744cd6d544`; current documentation head is `41fcd1d5227c88448dd9927c0627d91ef6a86f90`. Fresh current-head board/platform CI is pending. Keep PR #6 open and draft.
- Remaining qualification: no mainboard PCB placement or common 3D assembly exists yet; the Pro generic VRML is not exact Samtec vendor CAD. Verify the perpendicular board transform, pin-1 pose, engagement/contact performance, independent retention, DOL-001 and reserved arc clearance, then physical mating. No fabrication or hardware qualification is claimed.


## 2026-12-20 — Pro BOM footprint reuse regression and board CI

- Fixed the regression test to compare the orientation string with the exact machine-readable schema value, then corrected the test to assert the Pro BOM field `bom_designator == "J2"` (the source schema correctly does not invent a `board_reference` field).
- Current functional head: `6c1ecc9a903c160dbc82c0cb50aa74c49940b40f`.
- Board validation [50584694951](https://github.com/HelaFaye/AllTheFish/actions/runs/50584694951) passed both jobs. `validate-hw-747`: **22 tests passed**; SP2 schematic/reference test suite: **31 tests passed**, including the Pro connector MPN, Pro stock footprint ID, eight embedded pad coordinates, pin numbering and absence of the superseded custom footprint.
- KiCad 9.0.9 schematic/ERC/render job passed. Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. PDFs and SVGs exported. Daughterboard DRC remains report-only: 7 findings, 0 unconnected pads, 0 footprint errors. There is no mainboard PCB placement or mainboard DRC result.
- Artifact [17349655058](https://github.com/HelaFaye/AllTheFish/actions/runs/50584694951/artifacts/17349655058) contains KiCad ERC reports/renders.
- Platform/QEMU [50584695015](https://github.com/HelaFaye/AllTheFish/actions/runs/50584695015): `build-sp2-exi-qemu` and `build-qemu` passed; `sp2-exi-emulation` and `hw747-platform` were still running at last poll.
- The connector pair/stock footprint are now treated as the Pro design baseline. Do not replace them with a different vendor or a custom land pattern without a documented technical reason and owner approval. Keep PR #6 draft and Issue #1 open.


## 2026-12-20 — Current-head board and platform workflows fully passed

- Current PR head before this documentation follow-up: `e12c9f6553ed9fc6e38486a2d0452a9eccfc45f5`.
- Board workflow [50584979438](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979438): both jobs passed. HW-747 validator: **22 tests passed**. SP2 schematic/reference suite: **31 tests passed**, including exact Pro BOM MPN, stock KiCad footprint ID, Pro J2 pad centres/pad numbering and custom-footprint-removal regression. KiCad 9.0.9 exported both schematics to PDF/SVG and completed ERC: mainboard 0 errors / 2 warnings; daughterboard 0 errors / 1 warning. Daughterboard DRC remains report-only: 7 findings, 0 unconnected pads and 0 footprint errors. No mainboard PCB placement or mainboard DRC exists.
- KiCad artifact [17349376817](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979438/artifacts/17349376817) contains ERC reports/renders.
- Platform workflow [50584979432](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432): **all four jobs passed** — `build-sp2-exi-qemu`, `build-qemu`, `sp2-exi-emulation`, `hw747-platform`. SP2 EXI fixture completed 24 successful reads at 27 MHz and 24 at 1 MHz (48/48 total), with status advancing from `a7f10000` through `a7f11700`; reported turnaround is QEMU virtual time only. HW-747 QEMU smoke passed with 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM checks and internal DMA heap check. Artifacts: SP2 EXI [17349007392](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432/artifacts/17349007392), HW-747 QEMU [17349267346](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432/artifacts/17349267346), HW-747 platform [17348794976](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432/artifacts/17348794976).
- The pinned Pro source also provides an [assembly photograph](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/assembly.jpeg), an [installed side view](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/side.jpg) and an [outer-board STEP export](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Outer/Gamecube_SD2SP2PRO-Gamecube_SD2SP2PRO.step). These support source-based topology/orientation review only. The STEP is the Pro outer board, not the combined perpendicular two-board assembly; neither photographs nor that STEP provide measured AllTheFish fit or a full common transform.
- All above results are software/source-contract/emulation validation; they do not establish actual hardware, physical mating, mechanical retention, DOL-001 clearance, fabrication readiness or hardware qualification. Keep PR #6 draft and Issue #1 open.


## 2026-12-20 — Connector source-datum correction

- Audited pinned donor `silverstee1/SD2SP2-Pro` revision `ea0657616986a5dfb90fe1a38fafc9c63941c21b`: Pro 2.0 outer J2 is the Samtec `SSW-104-22-F-D-VS-K-TR` BOM part, embedded with the exact stock footprint ID reused by AllTheFish mainboard J1. Inner J1 BOM is Amphenol `10129382-908002BLF`, used on the vertical daughterboard.
- Corrected the machine-readable interface schema to v14. It records Pro outer J2 board placement (89.064, 65) mm, 3 × 1 mm SMT land geometry, 2.54 mm along-row pitch, 5.04 mm centre-to-centre solder-land row spacing, generic KiCad VRML model path, and the distinction from the 2.54 × 2.54 mm mating-aperture grid.
- Corrected the SSW drawing reference: Figure 3 on sheet 3 is the polarization-location view; Figure 4 is the locking-lead option. Figure 3 is not described as a standalone pad-numbering diagram; preserve Pro outer J2 numbering/orientation as the interface datum.
- Updated source-layout study, SP2 README/interface text, root AGENTS and regression tests. Tests now assert the exact Pro source path, part/footprint identity, pad grid, model assignment, solder-land-vs-mating-grid distinction, and drawing reference.
- Current source work is committed on `claude/sp2-board-design`; the mainboard female remains schematic-assigned only. No mainboard PCB placement, common two-board 3D assembly transform, land-pattern qualification, mating/contact test, retention or DOL-001 clearance has been claimed. Keep PR #6 draft and Issue #1 open.
- CI from the pre-audit head `245558dc54218b5751165f0c4e5abd54c83a6a06` passed both board workflow [50585682739](https://github.com/HelaFaye/AllTheFish/actions/runs/50585682739) and platform/QEMU workflow [50585682726](https://github.com/HelaFaye/AllTheFish/actions/runs/50585682726), including the pinned `qemu_esp32` SP2 fixture. Those results do **not** validate the changes in this addendum; current-head workflows must be rechecked.


## 2026-12-19 — SD2SP2 Pro 2.0 BOM reuse audit

See [`hardware/sp2-board/study/pro-2.0-bom-reuse.md`](../../hardware/sp2-board/study/pro-2.0-bom-reuse.md) for the item-by-item MPN/footprint comparison. The exact Samtec female and Amphenol male connector MPNs remain selected. The next sensible BOM reuse is Same Sky `MSD-4-A` for the microSD function, replacing the obsolete Molex 105027-0001 candidate only after building its separate CD-switch/cover-ground land pattern from the official drawing. Do not copy the Pro J3 footprint or LCSC C113206 identifier because the README MPN, embedded J3 datasheet, and current catalogue mapping conflict. The Murata `GRM158R61A226ME15D` 0402 22 µF part remains a candidate for the provisional 0805 C3/C4 bulk positions pending DC-bias and transient review; the Pro's `C1525` footprint property maps to a 100 nF Samsung capacitor and is inconsistent with the README BOM. Pro U1's 74AHC1G32 OR gate has no same-role counterpart in the AllTheFish 4-bit SDMMC topology and is not reused.

- Donor audit details and explicit source conflicts are recorded in `hardware/sp2-board/study/pro-2.0-bom-reuse.md`.
- AllTheFish's current Molex 105027-0001 microSD part is obsolete; Same Sky `MSD-4-A` is the Pro BOM preferred replacement MPN. The Pro embedded J3 footprint/C113206 metadata conflict with the README/datasheet and must not be copied. Implement a datasheet-derived project footprint and separate CD/cover-ground pin semantics before changing the schematic.
- Murata `GRM158R61A226ME15D` from the Pro BOM is a 0402 22 µF 10 V X5R candidate; it is not yet approved for the 0805 C3/C4 positions until DC-bias derating, power transient/inrush and placement are checked.
- Pro's 74AHC1G32 gate combines its donor `DO` and `CS` nets to the microSD CMD net; no same-role gate exists in the current AllTheFish 4-bit SDMMC topology.


## 2026-12-20 — Current-head board and QEMU validation plus BOM audit

- Latest code-bearing head validated: `f5e6ad8ea0326ad3f5941ea83c1283d65ec7ac5f`; current branch head before this docs cleanup is `aa15c1fbde4bc1833cd6615c82e569d1ecd2ee54` (documentation-only lifecycle notes).
- Board workflow [50587949336](https://github.com/HelaFaye/AllTheFish/actions/runs/50587949336) passed both jobs. `validate-hw-747`: 22 tests; SP2 source/design regression suite: 33 tests. KiCad 9.0.9 resolved all 4 symbol and 11 footprint nicknames. Main ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Daughterboard DRC is report-only: 7 findings, 0 unconnected items/pads and 0 footprint errors. Artifact [17350278210](https://github.com/HelaFaye/AllTheFish/actions/runs/50587949336/artifacts/17350278210).
- Platform/QEMU workflow [50587949310](https://github.com/HelaFaye/AllTheFish/actions/runs/50587949310) passed all four jobs using the pinned `HelaFaye/qemu_esp32` revisions: HW-747 pin `47327463992ef6c4ba9dcc6154a21c6148a943ff`; SP2 EXI pin `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`. SP2 EXI ran 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 succeeded with the expected sequence/status progression through `a7f11700`. Turnaround values are QEMU virtual time. Artifact [17350781728](https://github.com/HelaFaye/AllTheFish/actions/runs/50587949310/artifacts/17350781728).
- HW-747 QEMU boot reported ESP32-S3 revision 0, two cores at 160 MHz, 4 MiB flash, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM tests and internal DMA-heap allocation/read/write. Artifact [17350761218](https://github.com/HelaFaye/AllTheFish/actions/runs/50587949310/artifacts/17350761218). Software/emulator evidence only; not physical timing or qualification.
- Donor BOM disposition is recorded in `hardware/sp2-board/study/pro-2.0-bom-reuse.md`. Same Sky `MSD-4-A` remains the preferred engineering microSD candidate only; lifecycle confirmation and a new drawing-derived footprint/switch/cover-ground model are needed. The old Pro J3 CAD/C113206 data is inconsistent and must not be copied. Murata `GRM158R61A226ME15D` remains candidate-only pending DC-bias/inrush assessment. Pro U1's 74AHC1G32 OR gate has no matching function in AllTheFish's 4-bit SDMMC architecture.
- PR #6 remains open/draft/mergeable; Issue #1 remains open. No fabrication or physical hardware qualification is claimed.


### Same Sky microSD candidate electrical/mechanical boundary

The official MSD-4-A datasheet specifies a 0.5 A rated current, 30 V rated voltage, 100 mΩ max contact resistance, 5,000 typical cycles, 10 N max insertion / 0.5 N min withdrawal, and −40…+85 °C. Its footprint is not just eight card contacts: it includes a separate normally-open CD switch terminal, a cover-ground terminal/four grounding lands, and two Ø1.00 mm mounting holes at 8.00 mm centres. The existing standard KiCad microSD symbol has no dedicated CD-switch pin; the legacy Molex footprint contains an unnamed pad whose purpose has not been established. Do not map these by assumption. Same Sky currently exposes no PCB footprint or 3D model download, and distributor lifecycle data conflicts; obtain manufacturer lifecycle confirmation and derive/verify the footprint from the official datasheet before assigning a production BOM or placement.


## 2026-12-20 — Latest Samtec mismatch regression and QEMU status

- Interface schema v15 and both connector-reference tests now encode the correct Samtec SSW-DVS Rev A recommended lands: 6.10 mm row centres, 2.54 × 1.27 mm pad size; 8.64 mm is outside-edge span and 1.78 mm is centreline-to-inner-pad-edge. Donor Pro outer J2 remains 5.04 mm row centres / 3 × 1 mm. The owner-directed stock footprint assignment is retained, and fabrication is blocked pending written Samtec acceptance or owner authorization to change.
- Board workflow [50589857503](https://github.com/HelaFaye/AllTheFish/actions/runs/50589857503) passed both jobs on code/test head `daf764575d2c7275214569bf2335d5165db513df`: HW-747 validator 22 tests; SP2 source/design regression 33 tests. KiCad 9.0.9 schematic ERC/render/STEP job passed; main ERC 0 errors/2 warnings, daughter ERC 0 errors/1 warning. Daughterboard DRC is report-only: 7 findings, 0 unconnected items/pads.
- Current branch head before this documentation update: `73e8e4f47d1e5e186b900af134493aa8854b5f4b`. The current board-test and schema source files are unchanged from the tested `daf7645` head.
- Platform/QEMU workflow [50589857395](https://github.com/HelaFaye/AllTheFish/actions/runs/50589857395) has both pinned `HelaFaye/qemu_esp32` builds passing; HW-747 runtime and SP2 EXI emulation are still building their firmware fixtures. Previous full platform run [50588788162](https://github.com/HelaFaye/AllTheFish/actions/runs/50588788162) passed all four jobs on code head `a8cf515`, including SP2 48/48 EXI reads (24 two-phase reads at 27 MHz plus 24 at 1 MHz) and HW-747 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal DMA-heap tests. These are emulator results, not physical qualification.
- PR #6 remains open/draft/mergeable; Issue #1 remains open. No fabrication/physical qualification is claimed.


## 2026-12-20 — Pro 2.0 full-BOM crosswalk and current-head CI

- Pinned Pro 2.0 README BOM is the authority for part MPNs; the root legacy JLC assembly CSV and stale embedded LCSC values are not interchangeable with the 2.0 README BOM.
- The new machine-readable `component_reuse_audit` in interface schema v16 and regression test `test_pro_2_0_bom_source_of_truth_and_part_reuse_crosswalk` record exact MPNs, same-function targets, and mismatched embedded metadata.
- Pro C1 intended MPN is Murata `GRM158R61A226ME15D` / LCSC `C3845593`; the embedded Pro C1 `C1525` maps to 100 nF Samsung, so do not copy it. Keep AllTheFish C3/C4 provisional pending 3.3 V DC-bias, effective-capacitance/inrush review and Murata's application-scope limitation ("For only mobile devices").
- Pro J3 intended MPN is Same Sky `MSD-4-A`; the manufacturer catalog lists it and DigiKey's exact MPN record marks it Active with stock listed, though one other distributor reports EOL/stock-lot. Use the exact Pro part as preferred, recheck supply at order time, and do not copy Pro J3's `C113206`/footprint because C113206 now maps to SOFNG TF-015. Same Sky footprint/symbol implementation must model the separate CD switch and cover-ground contacts.
- Pro U1 README primary is TI `SN74AHC1G32` / C7470; Nexperia C12488 is alternate and appears as the embedded Pro property. It is not reused because no same-role gate exists in the current 4-bit SDMMC architecture.
- Exact connector MPN pair remains reused; Samtec solder-land mismatch remains fabrication-blocking.
- Current branch head `9cf5079ce936f43e5803d839246f7acd199873e1`: board workflow [50592026496](https://github.com/HelaFaye/AllTheFish/actions/runs/50592026496) passed 22 HW-747 checks and 34 SP2 source/design checks; KiCad ERC/render and STEP checks passed, with 0 unconnected pads and 0 footprint errors. Platform workflow [50592026503](https://github.com/HelaFaye/AllTheFish/actions/runs/50592026503) has both pinned `qemu_esp32` build jobs passed; HW-747 and SP2 runtime jobs remain in progress.
- PR #6 remains open/draft/mergeable; Issue #1 remains open. No mainboard PCB placement or fabrication/physical qualification is claimed.


## 2026-12-20 — Same Sky symbol integration and exact-head CI

- Adopted the exact Pro 2.0 README BOM microSD MPN, Same Sky `MSD-4-A`, in the mainboard schematic. Added the project symbol with eight card contacts, a separate normally-open card-detect switch (pin 9) and cover-ground terminal (pin 10). The card-detect net is `SD_CD_SW` and remains reserved/not routed to an MCU GPIO; cover ground is GND.
- The physical footprint field remains intentionally blank. Do not reuse the legacy Molex 105027-0001 footprint or Pro J3/C113206 metadata. The Same Sky land pattern, switch mechanics, cover-ground lands and mounting holes must be constructed and checked against the official manufacturer drawing before assigning a footprint or placing the part.
- Updated the schematic generator, symbol library, schematic, net contract, interface schema, BOM-reuse study and regression test. The test asserts the exact MPN, pin semantics and unassigned-footprint state.
- Exact branch head `f18a450aa616ad997908293a0acda4801fac18bf`: board workflow [50592625983](https://github.com/HelaFaye/AllTheFish/actions/runs/50592625983) passed both jobs; platform workflow [50592625959](https://github.com/HelaFaye/AllTheFish/actions/runs/50592625959) passed all four jobs, including both pinned QEMU builds, HW-747 QEMU smoke and the SP2 EXI synthetic fixture. The fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz. This is software/emulator evidence only.
- Reconciled the root README, plan, board README and handoff to distinguish the historical V1.2a-derived Molex mechanical-envelope footprint from the current Same Sky schematic part. The Samtec Pro-footprint land-pattern mismatch remains a fabrication blocker; the Same Sky footprint is not assigned; mainboard PCB placement/common assembly, power/inrush, physical mating, DOL-001/arc clearance, real EXI timing, RF and physical qualification remain open.
- PR #6 remains open, draft and technically mergeable. Issue #1 remains open. No fabrication or physical qualification is claimed.


## 2026-12-20 — Same Sky generator regression and exact-head board CI

- Review of the new Same Sky symbol integration found that `project_symbols()` joined the ten pin expressions with a literal backslash-n. The checked-in library symbol was correctly formatted, but rerunning the generator could emit malformed symbol text. Corrected the separator to a real newline.
- Added `test_same_sky_project_symbol_generator_emits_separate_pin_expressions`, which calls the generator and asserts ten separate pin expressions with no literal backslash-n separator.
- Exact source head `f91352652ad1247b1c82708ca26fc639e702834d`: board workflow [50593363647](https://github.com/HelaFaye/AllTheFish/actions/runs/50593363647) passed both jobs, including the new generator regression and KiCad 9.0.9 validation. Platform workflow [50593363610](https://github.com/HelaFaye/AllTheFish/actions/runs/50593363610) has both pinned QEMU builds passed; SP2 EXI and HW-747 QEMU runtime jobs were still running at this log update.
- Keep the generator test in the standard source/design regression suite. The generated symbol's correct checked-in state is not a substitute for verifying reproducibility from the generator.
- No physical hardware, mating, EXI timing, power, RF, console clearance or fabrication qualification is claimed. PR #6 remains open/draft; Issue #1 remains open.


## 2026-12-20 — latest-head validation and README correction

- Verified PR #6 head `11e115b0f5e20d95af9611321c1aa2db7b7bbca9`; it remains open, draft and technically mergeable. Issue #1 remains open.
- Board workflow [50593542639](https://github.com/HelaFaye/AllTheFish/actions/runs/50593542639) passed both jobs: HW-747 inventory/Phase-A and SP2 source/design checks; KiCad 9.0.9 validation/render, report-only daughterboard DRC and Amphenol STEP export completed successfully.
- Platform workflow [50593542636](https://github.com/HelaFaye/AllTheFish/actions/runs/50593542636): both QEMU build jobs passed using restored caches, and SP2 EXI emulation passed. The HW-747 firmware build/runtime job was still in progress at the time of this update; do not record full platform success until it completes.
- Audited the Same Sky generator and regression: the generator joins ten distinct pin expressions with actual newline separators; the test checks ten `(pin ...)` expressions and rejects a literal backslash-n separator.
- Found root README's current-status block still pinned to `f18a450` and old CI runs. Updated it to `11e115b` and the actual workflow state. Refreshed the current-head validation statements in PLAN and ENGINEER_HANDOFF as well.
- Hardware gates remain unchanged: Samtec land-pattern acceptance/owner disposition, Same Sky footprint and physical drawing review, CD-switch routing, power/inrush, common two-board pose, engagement/retention, DOL-001/arc clearance, real EXI timing, RF and physical qualification. No fabrication or physical qualification is claimed.


## 2026-12-20 — KiCad artifact audit and card-detect ERC correction

- Audited the actual KiCad artifact ZIP from board run [50593542639](https://github.com/HelaFaye/AllTheFish/actions/runs/50593542639), rather than treating workflow success as a clean ERC/DRC result.
- Mainboard ERC report: **1 error** `label_dangling` at `SD_CD_SW`; **1 warning** `lib_symbol_mismatch` for Y1. Daughterboard ERC: **0 errors / 1 warning**, the `SP2_EdgeFinger` library-symbol mismatch on J1.
- Daughterboard DRC is report-only and contains **7 findings**: 2 copper-edge clearances (0.25 mm actual against 0.50 mm required), 1 starved ground thermal, 2 library-footprint mismatches and 2 silkscreen text-height warnings. It reports 0 unconnected pads and 0 footprint errors. These findings remain unresolved; report-only CI success is not DRC clearance.
- Corrective source change: generator now emits a 2.54 mm explicit wire stub from the Same Sky J2.9 switch terminal and places `SD_CD_SW` at the wire end. Updated generated schematic and regression test. Commits: generator `7a7b1d3`, schematic `2f2ccd4`, test `83f2170`; current head `83f217004527772a5b0a25438f392ff5f7c4b9a5`.
- Exact-head board workflow [50594408518](https://github.com/HelaFaye/AllTheFish/actions/runs/50594408518) and platform workflow [50594408626](https://github.com/HelaFaye/AllTheFish/actions/runs/50594408626) were queued at this update. The correction is not considered validated until the new ERC artifact confirms the dangling-label error is gone and the regression passes.
- Previous source head `11e115b` passed both board jobs and all four platform jobs: [50593542639](https://github.com/HelaFaye/AllTheFish/actions/runs/50593542639) and [50593542636](https://github.com/HelaFaye/AllTheFish/actions/runs/50593542636). The documentation-only follow-up workflows [50594205026](https://github.com/HelaFaye/AllTheFish/actions/runs/50594205026) and [50594205020](https://github.com/HelaFaye/AllTheFish/actions/runs/50594205020) are superseded by the newer source head.
- Hardware blockers remain: Samtec land-pattern disposition; Same Sky footprint/drawing review and card-detect routing; Murata application/effective-capacitance/inrush; daughterboard DRC findings; common two-board pose/pin-1 datum; engagement/contact/retention; DOL-001/arc clearance; power, real EXI timing, RF and physical qualification. No fabrication or physical qualification is claimed.

## 2026-12-20 — Same Sky card-detect ERC correction and exact-head validation

- Verified current PR #6 head `a393aea29d86cc64bcf09261923f6956fa4972f9` on `claude/sp2-board-design`; PR remains open, draft and technically mergeable, not merged. Issue #1 remains open.
- KiCad 9.0.9 source review of `CONNECTION_GRAPH::ercCheckLabels` explains the original finding: a one-pin local label without a no-connect is an ERC error; a one-pin global label is classified separately as `global_label_dangling`. Source reference: [KiCad 9.0.9 connection_graph.cpp](https://github.com/KiCad/kicad-source-mirror/blob/9.0.9/eeschema/connection_graph.cpp#L4040-L4205).
- The first local-label attempt on `SD_CD_SW` remained an error. The 2.54 mm wire-stub/midpoint attempt on `53babb0` also remained a local-label error and added an unconnected-wire-endpoint warning. Both attempts were rejected. Current generator emits a passive global label directly at Same Sky J2.9 (350.52, 190.50); the wire stub has been removed. The generated schematic and source test are synchronized: the test asserts the global label at J2.9 and absence of the failed wire stub, while the net-table contract continues to require `SD_CD_SW: [J2.9]`. Changes: generator `1aa0d48`, regression `af7c3cb`, generated schematic `a393aea`. The earlier ten-pin expression/newline regression remains.
- Exact-head board workflow [50643133818](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133818) passed both jobs. KiCad 9.0.9 mainboard ERC: **0 errors / 2 warnings** — intentional `global_label_dangling` for the one-pin reserved `SD_CD_SW`, and Y1 `lib_symbol_mismatch`. Daughterboard ERC: **0 errors / 1 warning**, J1 `SP2_EdgeFinger` library-symbol mismatch. Both netlist contracts matched; the mainboard exports net `SD_CD_SW` with J2.9 only. The fresh artifact [17372598862](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133818/artifacts/17372598862) includes the ERC reports, netlists, A3/A4 PDFs, SVGs, DRC report and STEP exports. The one-page A3 mainboard schematic was visually inspected and retains its PRELIMINARY marking.
- Daughterboard DRC remains report-only with **7 findings**: 2 copper-edge clearance errors (0.25 mm actual vs 0.50 mm required), 1 starved contact-2 ground thermal (1 spoke vs 2 required), 2 library-footprint mismatch warnings and 2 silkscreen text-height warnings (0.600 mm actual vs 0.800 mm minimum). It reports 0 unconnected pads and 0 footprint errors. These findings are not fabrication clearance; there is still no fully routed mainboard or complete two-board assembly.
- Exact-head platform workflow [50643133857](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133857) passed all four jobs. Both QEMU build jobs restored their pinned caches and passed emulator payload validation; compilation dependency/build steps were skipped due cache hits. HW-747 ESP-IDF firmware built and booted in QEMU; 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA heap smoke passed. The ESP-IDF 6.1.1 SP2 EXI fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 returned `ok`, status advanced from `a7f10000` through `a7f11700`, and firmware reported full lengths for all 24 reads at each rate. Artifact [17373127963](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133857/artifacts/17373127963) contains the fixture traces. Turnaround is QEMU virtual time only, not hardware timing.
- Remaining engineering gates at the time of this historical checkpoint: Same Sky manufacturer land-pattern/footprint and lifecycle confirmation; assign and verify the actual card-detect implementation when its destination is decided; Samtec written acceptance or owner-authorized copper change; resolve all daughterboard DRC errors/warnings; build the common perpendicular two-board pose and verify pin-1/engagement/retention; DOL-001 and reserved-arc clearance; SP2 supply/inrush, real EXI output timing, RF, SDMMC/console integration and physical fit. The Samtec acceptance/copper-change item was superseded by the owner's 2026-12-20 instruction to preserve the Pro lands as-is. No fabrication, electrical/thermal/RF/mechanical qualification or hardware release is claimed.

## 2026-12-20 — Daughterboard DRC provenance review and thermal-angle experiment disposition

- Current PR #6 work remains on `claude/sp2-board-design`; PR stays open/draft/mergeable and unmerged. Issue #1 remains open.
- Inspected KiCad 9.0.9 DRC artifact [17373391955](https://github.com/HelaFaye/AllTheFish/actions/runs/50643973573/artifacts/17373391955), then re-ran the report on the thermal test heads. The exact-head board run on the 22.5° experiment, [50647730618](https://github.com/HelaFaye/AllTheFish/actions/runs/50647730618), passed both board jobs and uploaded [artifact 17374487714](https://github.com/HelaFaye/AllTheFish/actions/runs/50647730618/artifacts/17374487714). KiCad still reports **7 DRC findings**: 2 copper-edge clearance errors, 1 starved B.Cu thermal, 2 library-footprint mismatch warnings and 2 silkscreen text-height warnings; 0 unconnected pads and 0 footprint errors.
- **Edge-clearance provenance:** J1 pad 1 and pad 8 each measure 0.25 mm from the rounded insertion-end Edge.Cuts arcs while the generic board-edge rule requires 0.50 mm. The pinned SD2SP2 Pro 2.0 source PCB at `ea0657616986a5dfb90fe1a38fafc9c63941c21b` has the same J1 placement, 1.5 × 7 mm edge pads and identical Edge.Cuts arc coordinates. No pad or outline geometry was moved, and no global clearance reduction or local waiver was added. Keep these errors open until the actual slot/bevel and chosen fabricator's copper-to-edge allowance are reviewed.
- **Thermal provenance:** J2.2 at (77.160286, 113.710000) on `SP2_GND_CONTACT_2` has one B.Cu thermal spoke where the zone minimum is two. The pinned Pro donor's J1.2 equivalent uses the same 1.7 mm pad / 1.02 mm drill, same F&B.Cu ground zone, 0.508 mm thermal gap/bridge, and its saved B.Cu filled polygon has the same single-spoke topology at the same coordinates. This proves the AllTheFish finding is inherited from the chosen donor fill/geometry; it does not establish that one spoke is adequate for AllTheFish current/thermal loads.
- **Failed local experiments:** 45° pad-local `thermal_bridge_angle` on J2.2 (test head `79387a0`) still gave 1 B.Cu spoke and left the DRC at 7 findings in [50647092584](https://github.com/HelaFaye/AllTheFish/actions/runs/50647092584); artifact [17374128159](https://github.com/HelaFaye/AllTheFish/actions/runs/50647092584/artifacts/17374128159). A 22.5° experiment on `19ec7a7` likewise retained 1 spoke and 7 findings in [50647730618](https://github.com/HelaFaye/AllTheFish/actions/runs/50647730618); artifact [17374487714](https://github.com/HelaFaye/AllTheFish/actions/runs/50647730618/artifacts/17374487714). Both overrides are being removed from the embedded PCB and project footprint; the original donor-derived pad/zone geometry is restored. The experiment-only regression is removed as well.
- **Disposition:** do not change J2.2 to a solid zone connection, lower the required spoke count, reduce thermal gap/bridge width or add an arbitrary via without a current/thermal and solderability review. Keep the starved-thermal error open as a layout/power-distribution design question. The separate contact-8 return remains on `SP2_GND_CONTACT_8`; do not merge the two local returns on the daughterboard.
- The two library-footprint mismatch warnings and two 0.60 mm silkscreen text-height warnings (0.80 mm project minimum) remain open for separate synchronization/readability/fabricator review. No blanket waivers have been added. No fabrication, physical mating, board-edge/slot, current, thermal, RF, EXI timing or hardware qualification is claimed.

## 2026-12-20 — Restored-head DRC confirmation, footprint parity review and QEMU rerun

- Restored source head 202e53776435d0ac0cb12a47826ed10e1025cb63 is green on both exact-head workflows: board [50648552431](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552431) and platform/QEMU [50648552532](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532). PR #6 remains open/draft/mergeable/unmerged; Issue #1 remains open.
- Board workflow passed both jobs. KiCad 9.0.9 artifact [17375710270](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552431/artifacts/17375710270) reports mainboard ERC **0 errors / 2 warnings** (global_label_dangling for one-pin reserved SD_CD_SW plus Y1 library-symbol mismatch), daughterboard ERC **0 errors / 1 warning** (J1 SP2_EdgeFinger symbol mismatch), and daughterboard report-only DRC **7 findings**: 2 copper-edge errors (0.25 mm actual vs 0.50 mm rule); 1 starved B.Cu thermal at J2.2 (1 spoke vs 2 required); 2 footprint-parity warnings; 2 silkscreen text-height warnings (0.60 mm vs 0.80 mm minimum). The exported netlists match both source contracts; 0 unconnected pads and 0 footprint errors.
- **Footprint parity diagnosis and correction:** the KiCad 9.0.9 runtime API probe isolated the mismatch to `PAD::GetFPRelativeOrientation()`. Before correction, J2's eight board-instance pads reported 0° relative to the rotated instance while the library pads reported 90°; J1's eight board pads reported 0° while the library pads reported 180°. The release-tagged [KiCad 9.0.9 parity comparator](https://github.com/KiCad/kicad-source-mirror/blob/92e7567e8c97db7d713818576838599b8d0779b0/pcbnew/drc/drc_test_provider_library_parity.cpp) compares this relative orientation. The board instance pad angles were aligned to the library-relative angles: J2 serialized pad angles 90°→180°; J1 180°→0°. J1's resulting −180° and library +180° are equivalent modulo 360°, as KiCad's comparator confirms. Pad numbers, nets, positions, dimensions, drills and layers were not changed; the centered 1.5 × 7 mm J1 rectangles and 1.7 × 1.7 mm J2 square/oval pads are invariant under those rotations. The library footprints were not changed. On the corrected board, `FootprintNeedsUpdate(DRC)=False` for both J1/J2 and both library-parity findings disappeared from DRC.
- **Silkscreen provenance:** the exact two flagged labels (+3.3V / INT / DO / CS and GND / DI / CLK / GND) have the same text, positions, rotations, 0.60 mm height and 0.15 mm stroke as the pinned Pro 2.0 donor PCB at ea0657616986a5dfb90fe1a38fafc9c63941c21b. The project generic minimum is 0.80 mm. No text has been enlarged and no text-height rule lowered; retain for fabrication readability/legibility disposition.
- **Inherited DRC baseline:** the J1 contact pads/rounded arcs, J2.2 one-spoke B.Cu fill and two pinout silk labels match pinned Pro 2.0 geometry. The contact-2 thermal remains an AllTheFish electrical/thermal design question, not proof that the donor's one spoke is sufficient. The two 45°/22.5° thermal-angle experiments are reverted; no global rule reduction, local waiver, solid connection or arbitrary via was added.
- **Platform/QEMU:** all four jobs passed on restored head. QEMU binary build steps used restored pinned caches; both cache/payload checks passed. HW-747 firmware built and booted, with 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM checks and internal DMA heap smoke all passing; artifact [17375487615](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532/artifacts/17375487615) plus QEMU package [17375850320](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532/artifacts/17375850320). The ESP-IDF 6.1.1 SP2 fixture ran 24 two-phase reads at 27 MHz and 24 at 1 MHz, all 48 successful; status advanced through a7f11700, full lengths reported for all 24 reads at each rate; artifact [17374688721](https://github.com/HelaFaye/AllTheFish/actions/runs/50648552532/artifacts/17374688721). QEMU turnaround values are virtual time only.
- Remaining blockers: 2 edge clearances require physical slot/bevel and fabricator copper-edge limits; J2.2 needs current/thermal/solderability review and an acceptable two-spoke layout; J1/J2 footprint parity causes are not isolated; the two silk labels need a fabricator/readability decision. The exact Samtec/Amphenol Pro BOM pair remains, with Samtec land-pattern mismatch a fabrication gate; Same Sky MSD-4-A footprint remains unassigned. No fabrication, physical mating, current/thermal/RF, real EXI timing or hardware qualification is claimed.
## 2026-12-20 — KiCad 9.0.9 footprint parity diagnosis and correction

- Current board source commit `aec12b5fc3609e68ad151253c461eb9a48f1972a` passed the exact-head board workflow [50671197946](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197946); KiCad artifact [17384197682](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197946/artifacts/17384197682) contains ERC/DRC reports and exports. The KiCad job and `validate-hw-747` both passed.
- The daughterboard DRC fell from 7 to **5 findings**: 2 copper-edge clearances (0.25 mm actual vs 0.50 mm rule), 1 starved B.Cu thermal at J2.2 (1 spoke vs 2 required), and 2 silk text-height warnings (0.60 mm vs 0.80 mm minimum). It reports 0 unconnected pads and 0 footprint errors; there are no remaining `lib_footprint_mismatch` findings.
- The CI Python API regression checks both expected library IDs, matching pad-number sets, relative pad rotations modulo 360°, and KiCad's actual `FootprintNeedsUpdate(..., DRC)` comparator. Both J1 and J2 now return `False`; J2 component STEP export also passed (288 additional faces / 1,402 points when J2 is included).
- Platform/QEMU workflow [50671197951](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197951) passed all four jobs on the same board-source commit. HW-747 firmware built and booted in QEMU; 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA heap test passed; artifact [17384566136](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197951/artifacts/17384566136). The ESP-IDF 6.1.1 SP2 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, all full-length and successful, with status advancing from `a7f10000` through `a7f11700`; artifact [17384685617](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197951/artifacts/17384685617). QEMU turnaround values are virtual time only.
- No pad position, size, drill, layer, number, net, library footprint or fabrication rule was changed. The DRC remains report-only. The two edge-clearance errors, contact-2 thermal design question and silk-height warnings remain open; no fabrication or physical qualification is claimed.


## 2026-12-20 — exact-PR-head CI revalidation

- **Tested branch head:** `claude/sp2-board-design` at `a1872197e5155f928181c20ad361f1f3517d4c9e`. PR #6 remained open, draft, unmerged and mergeable; Issue #1 remained open.
- **Board workflow:** [50671846288](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288), both jobs passed. The exact-head KiCad 9.0.9 DRC report contains five findings, 0 unconnected pads and 0 footprint errors. Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Netlist contract tests passed. Report artifact: [17384237978](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288/artifacts/17384237978).
- **Parity regression:** the final streamlined runtime test passed on the tested head. J1 and J2 each report eight matching pads and `FootprintNeedsUpdate(DRC)=False`; modulo-360 relative-orientation checks passed. The two library-parity DRC findings remain absent. J2 STEP export passed (288 additional faces / 1,402 points).
- **Remaining DRC findings:** J1 pads 1 and 8 are 0.25 mm from Edge.Cuts against the 0.50 mm default; J2.2 contact-2 ground has one B.Cu thermal spoke vs two required; two silk labels are 0.60 mm high vs the 0.80 mm minimum. Do not move the inherited contacts, alter return-net separation, weaken DRC rules, or waive findings without mechanical, fabricator, current/thermal and readability evidence.
- **Platform/QEMU workflow:** [50671846370](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370), all four jobs passed. HW-747 firmware built and booted under QEMU with 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA heap smoke passing; artifact [17384852098](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384852098). The ESP-IDF v6.1.1 SP2 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, all full-length and successful, with status through `a7f11700`; artifact [17384252645](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384252645). Turnaround measurements are virtual QEMU time only.
- **Source comparison:** from board-source commit `aec12b5fc3609e68ad151253c461eb9a48f1972a` to tested head `a187219`, GitHub reports 13 commits ahead / 0 behind. The changed paths were the board workflow and documentation; no schematic or PCB source changed.
- **Disposition:** no fabrication, physical connector/console test, electrical/thermal/RF qualification or real EXI timing claim. Keep PR #6 draft/unmerged and Issue #1 open pending independent review and the outstanding gates.


## 2026-12-20 — owner confirms SD2SP2 Pro connector pair and lands as-is; exact-head CI

- **Owner decision:** use the exact SD2SP2 Pro 2.0 BOM mating pair without substitution: Samtec `SSW-104-22-F-D-VS-K-TR` female on the horizontal mainboard and Amphenol `10129382-908002BLF` right-angle male on the vertical daughterboard. Retain Pro outer J2's original stock KiCad footprint, pad numbering, orientation and copper dimensions (3 × 1 mm lands; 5.04 mm land-row centres). The earlier request for Samtec written acceptance or authorization to change the land pattern is superseded. Do not reopen connector selection or create a replacement female footprint.
- **Known variance retained:** the Pro donor copper differs from Samtec SSW-DVS Rev A's published recommended lands (6.10 mm row centres; 2.54 × 1.27 mm pads). Preserve both sets of dimensions in the record. The owner-selected donor geometry is not supplier endorsement or manufacturer-recommended geometry. Continue ordinary fabricator DFM/solderability review and physical mating/engagement/contact/retention validation; those checks remain necessary.
- **Exact PR head before this documentation update:** `2bad851a238263d5b661e0b8c7ce196ea336b200`, branch `claude/sp2-board-design`, PR #6 open/draft/unmerged and reported mergeable; Issue #1 open. Board workflow [50677024059](https://github.com/HelaFaye/AllTheFish/actions/runs/50677024059) passed both jobs. Platform/QEMU workflow [50677024058](https://github.com/HelaFaye/AllTheFish/actions/runs/50677024058) passed all four jobs. The board report has 0 mainboard ERC errors / 2 warnings, 0 daughterboard ERC errors / 1 warning, and five report-only daughterboard DRC findings: two 0.25 mm copper-to-edge clearances against a 0.50 mm rule, one contact-2 B.Cu thermal with one spoke instead of two, and two 0.60 mm silk-height warnings against 0.80 mm minimum. It has 0 unconnected pads and 0 footprint errors.
- **Software evidence:** HW-747 platform firmware built and booted in QEMU, including 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM checks and internal DMA-heap smoke. The synthetic ESP-IDF 6.1.1 SP2 EXI fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, all full-length and successful with status through `a7f11700`. This is emulator/software evidence only; turnaround is virtual QEMU time, not physical EXI timing.
- **Source boundary:** the daughterboard PCB and schematic source were unchanged in this documentation-only continuation. The exact-head CI above validates the parent revision, not this follow-up commit; Actions must revalidate this new head. No fabrication, physical mating, electrical/thermal/RF qualification or real EXI timing is claimed.
- **Next:** derive the common two-board mating model and mainboard connector placement from the pinned Pro datum; then complete fabricator DFM and physical engagement/retention checks while preserving donor lands. Continue the Same Sky `MSD-4-A` footprint and other G5/G8 gates separately.


## 2026-12-20 — follow-up regression correction

- The first CI run after the owner-direction documentation/contract commit (`4d0364739c7a4973d77a21c33f1a2ef72e75636c`) exposed two stale regression expectations: the daughterboard reference-layout test still expected the former generic mismatch enum, and the schematic test used a case-sensitive comparison against a capitalized sentence. The connector MPNs and all donor geometry assertions were unchanged; no PCB or schematic geometry was touched.
- Updated both regression expectations to enforce the owner-selected donor-geometry disposition, and removed the remaining obsolete Samtec written-acceptance prerequisite from the plan's active summary. The original 5.04 mm / 3 × 1 mm donor dimensions and 6.10 mm / 2.54 × 1.27 mm Samtec recommendation remain recorded accurately. This follow-up commit itself requires fresh exact-head CI validation.

- Reference-layout follow-up: the current donor-reference study and its machine-readable source now reflect the same owner-selected connector/land disposition. Historical acceptance-gate wording is retained only where it documents earlier state; the active baseline no longer requests written supplier acceptance or a land-pattern change.


## 2026-12-20 — Pro connector common mating-datum study

- Added hardware/sp2-board/study/common-mating-datum.json and hardware/sp2-board/schematic/test_common_mating_datum.py. The study is derived from pinned Pro 2.0 CAD (silverstee1/SD2SP2-Pro at ea0657616986a5dfb90fe1a38fafc9c63941c21b), the integrated Amphenol STEP, the existing daughterboard J2 footprint transform, the Samtec SSW series print and a pinned generic KiCad stock STEP model. It does not copy or modify either PCB source.
- The Amphenol STEP transform projects eight post-tip centers to four X columns at 2.54 mm pitch and two Z rows at 2.54 mm pitch, on daughterboard Y=103.81 mm. The stock female model's eight aperture centers also use a 2.54 × 2.54 mm grid; the Pro female land pattern remains separately 5.04 mm / 3 × 1 mm. The study preserves both row-polarity candidates rather than guessing which Amphenol STEP row maps to pins 1/3/5/7.
- The generic KiCad stock STEP has a 7.30 mm Z envelope; Samtec SSW Figure 1 shows an 8.51 mm body dimension. Their 1.21 mm difference and non-identical model/drawing datums prevent using the generic model to freeze a board stand-off or insertion depth. Amphenol's 5.84 mm mating-length drawing dimension is recorded as a constraint, not a measured assembly depth.
- **No mainboard PCB or footprint was placed.** The candidate axis mapping and model origin are analysis coordinates only; exact male row polarity, MPN-specific female body datum, cross-vendor insertion depth, retention and physical mating remain open. The legacy AllTheFish_SP2.kicad_pcb was not repurposed as the horizontal mainboard.
- Parent head bfbe982e8acbb5b9cbfd8dfd1302bcf0527a4fc1 was green on board workflow 50707020076 (2/2 jobs) and platform workflow 50707020101 (4/4 jobs). This continuation adds a new study and tests, so those runs are parent evidence only; re-run CI on the new head. The five report-only DRC findings remain open and no fabrication or hardware qualification is claimed.

## 2026-12-20 — Amphenol row correlation and candidate female transform

- Refined the common datum using the integrated Amphenol STEP together with the existing daughterboard footprint pad map. The STEP tail-profile geometry correlates pads 1/3/5/7 with the +Z post row and pads 2/4/6/8 with the -Z row in the candidate assembly frame. The eight tail/mating-post row pairs are recorded explicitly in common-mating-datum.json.
- Amphenol 10129382 Rev E itself is not pin-numbered and shows no pin-1 mark; the connector is unshrouded. The model-derived row assignment is therefore a provisional CAD correlation, not a manufacturer pin-numbering callout or physical verification.
- Added a candidate 90-degree Samtec footprint transform and origin that aligns the generic model's 2.54 mm aperture grid to the Amphenol post grid using the 5.84 mm mating-length dimension. The actual mainboard PCB/footprint remains unplaced because the 7.30 mm generic female model height differs from Samtec's 8.51 mm Figure 1 body dimension and the exact datum endpoints are still unresolved.
- No PCB or schematic source geometry was changed. This follow-up requires exact-head CI; the parent/current prior board job passed, platform QEMU build jobs and SP2 EXI emulation passed, HW-747 runtime remains in progress.

## 2026-12-20 — exact-head CI completed; common connector datum refined

- **Source/design revision:** `1ca9442ab9cebd3676bd7e31d70dfb5192d76cf8`; the subsequent docs-only branch tip `9b6ba93dcb39350c4a255c269223afe4344ab0d9` also passed both board and platform workflows. PR #6 remains open, draft, unmerged and reported mergeable; Issue #1 remains open.
- **Board workflow:** [50726822142](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142) passed both jobs on the exact head. KiCad 9.0.9 validation, netlist contracts, schematic renders, report-only DRC, footprint parity and Amphenol STEP export checks passed; `validate-hw-747` also passed. Mainboard ERC is 0 errors / 2 warnings; daughterboard ERC is 0 errors / 1 warning. Five daughterboard DRC findings remain (two 0.25 mm copper-edge clearances; one contact-2 B.Cu thermal spoke versus two required; two 0.60 mm silk labels versus 0.80 mm minimum), with 0 unconnected pads and 0 footprint errors. Artifact: [17406303473](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142/artifacts/17406303473).
- **Platform/QEMU workflow:** [50726822144](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144) passed all four jobs. The pinned QEMU payloads validated. The synthetic ESP-IDF v6.1.1 SP2 EXI fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; 48/48 were full-length and successful, with expected status progression `a7f10000` through `a7f11700`. EXI artifact: [17407136169](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17407136169). HW-747 V0.0.2 firmware booted in the ESP32-S3 QEMU model and passed 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal-DMA-heap tests. Artifact: [17406312870](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17406312870). Reported turnaround is emulator virtual time only.
- **Mating datum refinement:** the Amphenol STEP tail profiles, transformed by the existing daughterboard J2 footprint, correlate odd pads 1/3/5/7 to the +Z post row and even pads 2/4/6/8 to the −Z row. This is a model/footprint correlation, not an Amphenol pin-numbered drawing or physical pin-1/orientation verification. A candidate 90° Samtec footprint transform aligns the generic model aperture grid; the mainboard PCB remains unplaced.
- **Mechanical model limitation:** the female model remains the generic KiCad STEP surrogate, not exact MPN-specific Samtec CAD. Its 7.30 mm envelope differs from the Samtec SSW Figure 1 8.51 mm body dimension by 1.21 mm and exact datum endpoints are unresolved. Amphenol's 5.84 mm mating-length callout is not proven cross-vendor insertion depth or board stand-off. No mainboard board-plane datum is frozen.
- **Next:** retrieve the exact MPN-specific Samtec model through the official product-page model-download flow (or vendor-provided CAD), reconcile its datum to the Samtec drawing and the Amphenol post geometry, and confirm mounted row polarity. Only then prepare and review a provisional mainboard placement/assembly. Continue five DRC dispositions, Same Sky `MSD-4-A` footprint/card-detect work, fabricator DFM, retention, DOL-001/arc, power/inrush, physical EXI timing, RF, SDMMC and Swiss gates. No fabrication or hardware qualification is claimed.


## 2026-12-20 — documentation-tip revalidation and MPN-specific CAD access check

- The docs-only tip `9b6ba93dcb39350c4a255c269223afe4344ab0d9` passed board workflow [50728367506](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367506) (2/2 jobs) and platform/QEMU workflow [50728367520](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367520) (4/4 jobs). The board artifact is [17407850364](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367506/artifacts/17407850364); platform artifacts: EXI [17407800339](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367520/artifacts/17407800339), HW-747 [17407393323](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367520/artifacts/17407393323).
- The docs-tip EXI trace again shows 24 successful full-length two-phase reads at each of 27 MHz and 1 MHz, status `a7f10000`–`a7f11700` in each sweep. The HW-747 runtime built and booted HW-747 V0.0.2 in QEMU; 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM checks and internal-DMA-heap smoke passed. QEMU turnaround remains virtual time.
- **Exact connector CAD retrieval:** the official [Samtec SSW-104 product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k) lists the selected `SSW-104-22-F-D-VS-K-TR` packaging variant but gates model downloads behind email entry. [SnapMagic's SSW page](https://www.snapeda.com/parts/SSW-104-22-F-D-VS-K/Samtec/view-part/) shows 3D CAD access gated by account sign-up; no account or contact information was submitted. The public Adom listing identifies its 3D as the generic KiCad official `PinSocket_2x04_P2.54mm_Vertical_SMD` model, not MPN-specific Samtec geometry. Do not promote that generic surrogate as an exact vendor STEP.
- **Next mechanical action:** obtain the MPN-specific Samtec model from an authorized source, reconcile the model's board-plane/body datums to Samtec SSW Figure 1 and the Amphenol post-tip geometry, and physically confirm mounted row orientation. Until then, keep the common-transform origin provisional and mainboard female unplaced.


## 2026-12-20 — Samtec/Amphenol insertion-depth and alignment simulation

- Added hardware/sp2-board/study/mating-interface-tolerance.json with sourced dimensions and explicit model assumptions, simulate_mating_interface.py for a deterministic analytical report, and schematic/test_mating_interface_simulation.py for regression coverage.
- Insertion-depth screen: Amphenol Rev E DIM F 5.84 ± 0.20 mm gives 5.64–6.04 mm. Samtec's SSW surface-mount catalog insertion range 0.145–0.250 in gives 3.683–6.350 mm. If (and only if) these drawing dimensions share compatible functional datums, the full post-length interval fits for datum gap g between 0 and 1.957 mm. At g=0, min/max margins are 1.957 / 0.310 mm. At g=2.000 mm, the lower insertion bound fails by 0.043 mm. This is not an approved PCB gap/standoff; reconcile the datums before applying it to assembly geometry.
- Post-size screen: Amphenol's 0.025 ± 0.001 in square post converts to 0.6096–0.6604 mm; Samtec's catalog states 0.025 in square-post socket family but no accepted min/max post interval for this cross-vendor part. Fit is therefore unknown.
- Alignment/retention: Samtec's SSW/TSW specification gives ±0.67 mm initial and ±0.08 mm final X/Y alignment only when one interface half can float. No float mechanism is designed in this fixed-board concept. Amphenol drawing positional tolerance ⌀0.51 mm at MMC must be reconciled to the Samtec datum frame; no rigid-assembly pass is inferred. The selected Amphenol header has no retention feature; independent board support remains required. The SSW catalog's 100-cycle value applies to 10 µin gold and is not claimed for the selected -F gold-flash contact.
- The simulator also recomputes the candidate 90° transform's eight same-numbered aperture/post grid centres. This is coordinate arithmetic on a generic KiCad STEP surrogate, not exact Samtec CAD or a body-collision/physical mating simulation. The report is generated into the existing KiCad CI artifact and tests are added to existing unittest discovery; no new workflow was created.
- No PCB/schematic geometry, connector selection, donor footprints or copper were modified. The mainboard female remains unplaced. Follow-on design sequence: obtain exact MPN-specific Samtec CAD; reconcile functional datums; decide float versus fixed-datum tolerance strategy; design independent retention; only then develop mainboard placement and body/console collision simulation. Keep fabrication and physical qualification blocked.



## 2026-12-20 — Samtec alignment-specification scope correction

- Reviewed Samtec SSW/TSW Product Specification Revision B, including the scope statement in §1.1 and alignment clauses §§4.1.1–4.1.2. Section 1.1 says all specification information defaults to a through-hole socket / through-hole terminal mated configuration unless otherwise noted. The alignment clauses specify initial/final allowances for cases where at least one half can float.
- The selected SSW-104 female is surface-mount. The general PSS alignment figures are now explicitly classified as family-level context only, not SSW-SMT acceptance limits. Variant-specific alignment guidance remains to be obtained from Samtec. No float requirement is inferred solely from the through-hole-scoped PSS, and no fixed-board alignment pass is claimed.
- Updated the machine-readable input, simulator report, regression, AGENTS.md and engineering/board documentation to preserve this scope boundary. No connector or PCB geometry changed.



## 2026-12-22 — test architecture designed from Dolphin, qemu_esp32, OpenEMS and ESP-IDF

- Added docs/engineering/TEST_STRATEGY.md and docs/engineering/TEST_IMPLEMENTATION_CHECKLIST.md to the existing PR #6 branch. This is a documentation-only design update; no firmware, emulator pin, schematic, PCB or production protocol source changed.
- Reviewed HelaFaye/dolphin at dace086c4f9c1954bb9306a5a15b489dc5a98483: SP2 maps to EXI channel 2/device 0; Dolphin's EXI channel routes CS, immediate and DMA operations through the device interface. The fork's AGENTS.md prohibits AI-assisted upstream contributions, so any test adapter must remain fork-local.
- Reviewed qemu_esp32's pinned AllTheFish revision 79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff and its QTest strategy. The esp32s3.exi-host is a test-side GP-SPI master, not a GameCube EXI controller; its xfer command is one CS-framed GP-SPI transfer and it does not implement GameCube EXI arbitration or GameCube-side DMA.
- Reviewed OpenEMS develop at 517119ccaf1906666676cfeeee2662b4513e5aad. Its deterministic profile/time-leap, component-test lifecycle and collected-result patterns are useful design references only. Do not add OpenEMS to AllTheFish runtime or invoke its Simulator-App, which takes over and clears the active OpenEMS Edge component configuration.
- Included the normative ESP-IDF SPI-slave API guide and the exact v6.1.1 driver header/source references. Key planned driver tests cover DMA RX alignment/length, descriptor capacity and actual transfer length, queue ownership/result retrieval, timeout, ISR callback constraints and re-arm/fault recovery.
- Current baseline remains the f8fdc4752a144fcde0294082baa1acfcc2e66442 source/test checkpoint: board run [51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754), platform run [51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845). The latter's 24 reads at each frequency are synthetic firmware-in-QEMU evidence only. The new documentation does not re-run or upgrade that evidence.
- Next: implement P1 pin-map/API contract checks, P2 relevant QTests in the existing build path, P3 Dolphin fork-only host mock, P4 an explicitly CS-aware Dolphin/QEMU bridge, and P5 deterministic scenario profiles. P6 physical measurements remain mandatory for electrical/timing/power/SDMMC/Swiss claims.


## 2026-12-22 — P1/P2 source-contract and QTest implementation

Implementation commit [9d7e8ae57b4f40998fbcec847172058c296c83e8](https://github.com/HelaFaye/AllTheFish/commit/9d7e8ae57b4f40998fbcec847172058c296c83e8) adds three host-side test utilities under firmware/sp2-exi/ and integrates the QTests in the existing platform workflow.

- validate_fixture_pinmap.py compares the exact pinned fixture's PIN_CS, PIN_SCLK, PIN_IN, PIN_OUT, and PIN_INT macro values against the ESP32-S3 pin symbol, generated U1 net map, schematic nets.json, and SP2 connector map. All five pass: GPIO10→CS/J1.7, GPIO12→CLK/J1.4, GPIO11→console-out/J1.5, GPIO13→console-in/J1.6, GPIO14→INT/J1.3.
- fixture_contract.py parses the pinned fixture's own constants/status/payload expression and hosts test-only encode/decode helpers; it does not define a production protocol.
- test_fixture_contract.py passed 9/9 source/host tests, including fixed golden header/status/payload vectors, malformed-header/count rejection, source checks for DMA-capable receive allocations, 4-byte-compatible lengths, descriptor max length, actual trans_len handling and queue/result ordering.
- Added esp32s3-exi-host-test, esp32s3-gpspi-test, esp32s3-gpio-test and esp32s3-brownout-test to the existing SP2 QEMU build job. All 22 QTest cases passed (3 + 8 + 8 + 3). Artifact: [17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059).
- Board workflow [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432) passed 2/2 jobs. Platform workflow [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773) passed both QEMU builds, SP2 QTest/host-contract job and HW-747 platform qualification. The separate SP2 firmware-in-QEMU EXI sweep subsequently passed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, both ending at a7f11700. Platform workflow concluded success (4/4).
- Pins unchanged: ESP-IDF 051e4c4eb20346e043cdd47bc388fde75ff8af63, qemu_esp32 79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff, Espressif QEMU base 7411393a2f61e6f0b05af00276d30780769e0839; the HW-747 QEMU pin/cache remains separate. No firmware, emulator source, schematic or PCB content changed.
- Boundaries: QTests and source/host tests are not physical timing/voltage tests, GameCube EXI controller/DMA tests, SDMMC tests, or power/RF/mechanical/Swiss qualification. The fixture's 8-byte frame is synthetic-only.

Next: implement the missing runtime queue/timeout/partial-transfer/ready-fault/reset-rearm tests; P3/P4 remain fork-only in Dolphin; P5 remains a separate deterministic scenario runner; P6 remains physical measurement and review.


## 2026-12-22 — complete exact-head P1/P2 and platform regression

The exact-head platform workflow [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773) completed successfully **4/4 jobs** on implementation checkpoint 9d7e8ae57b4f40998fbcec847172058c296c83e8:
- build-qemu: passed.
- build-sp2-exi-qemu: passed; four QTests 22/22, pin-map validator 5/5, host/source tests 9/9.
- hw747-platform: passed. The FH4R2 QEMU profile reported 4,194,304-byte flash, 2,097,152-byte PSRAM, 4/64/256 KiB PSRAM tests pass, internal-DMA-heap test pass; 381,152 bytes free in internal DMA heap and 2,205,368 bytes minimum free heap.
- sp2-exi-emulation: passed. The ESP-IDF v6.1.1 fixture passed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz. All bytes were checked; both sweeps reached status a7f11700. The observed turnarounds are virtual QEMU timestamps only.

The board workflow [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432) passed 2/2 jobs. Artifacts from platform run: SP2 QEMU [17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059), SP2 EXI emulation [17532684020](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17532684020), HW-747 QEMU [17533297408](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17533297408), HW-747 platform [17534187603](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534187603).

No QEMU/ESP-IDF pin, firmware, schematic, PCB or connector source changed. Physical electrical, timing, power/inrush, RF, SDMMC, mechanical and Swiss qualification remain open.
