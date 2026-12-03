# HW-747 V0.0.2 platform qualification

This is the first ESP-IDF firmware target for the ESP32-S3FH4R2 used on the HW-747 V0.0.2 SuperMini.

## What it checks

- ESP32-S3 target, silicon revision, core count, configured CPU frequency and reset reason.
- Flash image-header size and flash-driver reported physical capacity: both expected to be 4 MiB.
- Quad-SPI PSRAM initialization and reported capacity: expected 2 MiB.
- PSRAM write/read patterns at 4 KiB, 64 KiB and 256 KiB.
- Allocation, write and read from a 16 KiB internal DMA-capable heap block.
- Internal DMA-capable free heap and minimum free heap.
- Compile/link-only references to the ESP-IDF 6.1.1 SPI-slave initialization, queue, result and free APIs.
- Compile-time SPI2 full-duplex descriptor shape with TX and RX placeholders, and SPI3 receive-only descriptor shape with RX only and a null TX buffer.
- SPI2 and SPI3 candidate configuration structures, including SPI3 MISO output set to `-1`.

The internal DMA check is an allocator/read-write smoke test, not a DMA-engine or SPI DMA transaction test. The separate SPI-slave API probe verifies declarations, candidate configuration-structure fields and descriptor direction shapes at compile time; CI uses `xtensa-esp-elf-nm --defined-only` to inspect the default ELF for definitions of `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free`. The QEMU checker requires `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED` as a complete UART line, not a substring. Four `unittest` cases cover exact LF/CRLF lines and reject prefixed/suffixed text. That marker describes the compile/link probe only.

A separate one-shot bench experiment now exists in `main/spi_capture_experiment.c`. It is compiled into the project, but the runtime branch is gated by `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT`, declared in `main/Kconfig.projbuild` and defaulting to `n` in the normal profile. The existing `platform-bringup.yml` workflow builds the normal profile and a separately enabled profile in isolated build/sdkconfig locations; it checks the default-off and opt-in Kconfig values, the experiment function and four SPI-slave API symbols, and retains both ELF/configuration outputs. Only the normal image is booted in QEMU because the pinned GP-SPI model does not implement slave transactions. The first enabled-profile attempt [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) exposed three misspelled shared-SCLK macro references; commit [`1ec9bb3`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9) corrected them. The corrected-head platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) completed successfully. Its logs verify the default-off config, separate enabled config, the capture function and four SPI-slave API symbols in the opt-in ELF, and a successful default-image QEMU boot. The opt-in image was not booted. Retained artifact: [15660825279](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959/artifacts/15660825279).

The experiment is not a protocol driver or application snooper. It arms exactly one 16-byte transaction from a controlled external master and supports three build-time paths through `CONFIG_ALLTHEFISH_SPI_CAPTURE_TEST_PATH`: `0` SPI2 full-duplex (GPIO11 MOSI, GPIO13 MISO); `1` SPI3 receive-only (GPIO9 data-in driven directly by the test fixture); and `2` paired SPI2/SPI3 where a temporary GPIO13-to-GPIO9 jumper lets SPI3 RX sample the SPI2 MISO response. GPIO12 SCLK and GPIO10 CS are shared in the proposed topology; SPI3 MISO stays `-1`. Select fixture mode through `CONFIG_ALLTHEFISH_SPI_CAPTURE_SPI_MODE`; default mode 0 is only a controlled-test default, not a GameCube EXI determination. It prints READY before the fixture clocks exactly 128 bits and compares captured bytes against fixed vectors in the source. A queued descriptor is driver-owned until its result is returned; the one-shot path resets on an incomplete paired queue/result rather than returning with a live descriptor.

No physical run has been performed. The candidate pads, board routing/loading, SCLK/CS fan-out, DMA behavior, MISO non-driving behavior and signal integrity remain unverified. Do not connect a GameCube host. Use only a controlled 3.3 V SPI master after the board's supply and candidate pin safety have been established. This experiment is not a substitute for Phase A/B qualification, a logic-analyzer record or later repeated-transaction/stress tests.

## Pinned software

- ESP-IDF v6.1.1, signed Espressif release tag targeting commit 051e4c4eb20346e043cdd47bc388fde75ff8af63.
- CI image: espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91. The workflow sources IDF_PATH/export.sh and verifies the source checkout commit.
- qemu_esp32 commit: 47327463992ef6c4ba9dcc6154a21c6148a943ff.
- Espressif QEMU source baseline: 7411393a2f61e6f0b05af00276d30780769e0839, pinned in qemu_esp32's patches/espressif-qemu/BASE.

## Build

Run inside the pinned ESP-IDF v6.1.1 container after sourcing `$IDF_PATH/export.sh`:

```sh
idf.py -C firmware/hw747-platform set-target esp32s3
idf.py -C firmware/hw747-platform build
```

The application binary is `firmware/hw747-platform/build/hw747_platform.bin`. The default profile leaves the experiment disabled.

For a separate enabled build, use the normal defaults plus `sdkconfig.capture.defaults` in a fresh build directory. This is a compile-only CI configuration and is not booted:

```sh
CAPTURE_DEFAULTS="$PWD/firmware/hw747-platform/sdkconfig.defaults;$PWD/firmware/hw747-platform/sdkconfig.capture.defaults"
idf.py -C firmware/hw747-platform -B /tmp/hw747-capture-build \
  -D SDKCONFIG=/tmp/hw747-capture-sdkconfig \
  -D "SDKCONFIG_DEFAULTS=$CAPTURE_DEFAULTS" set-target esp32s3
idf.py -C firmware/hw747-platform -B /tmp/hw747-capture-build \
  -D SDKCONFIG=/tmp/hw747-capture-sdkconfig \
  -D "SDKCONFIG_DEFAULTS=$CAPTURE_DEFAULTS" build
```

Do not reuse the normal `build/` or `sdkconfig` for this opt-in build. Retain the enabled ELF and sdkconfig as separate artifacts.

## QEMU scope and limitations

CI boots the actual merged firmware image on qemu_esp32's esp32s3-supermini model. That model represents the ESP32-S3FH4R2 SoC/memory configuration with 4 MiB flash and 2 MiB PSRAM. It is useful for CPU startup, flash identification, PSRAM initialization and memory-allocation smoke tests.

**GP-SPI slave mode is not implemented by the pinned emulator.** In the qemu_esp32 GP-SPI2/3 model patch 0002, the A_CMD path checks the slave-mode bit, emits LOG_UNIMP, and returns. Therefore a passing QEMU run cannot qualify SPI2/SPI3 slave mode, DMA transactions, CS timing, MISO high impedance, the MISO-tap topology or GameCube EXI. Those require a separate implementation/test rig and physical bench evidence.

The SuperMini QEMU model is not an electrical model of the exact HW-747 board. It cannot validate board copper, UART voltage, BAT/charger/regulator circuitry, pad loading, signal integrity, reset straps, USB ROM-download recovery or power sequencing. The current firmware uses UART0 as its initial console; verify native USB Serial/JTAG and ROM recovery separately on the real board.

CI uses the existing platform-bringup workflow and retains the merged image, ELF, sdkconfig, serial logs, QEMU output, linked-symbol listing and toolchain versions. Latest current-head qualification [46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043) passed the four UART-marker parser tests, immutable Node 24 action pins, pinned ESP-IDF v6.1.1 verification, firmware build/link, all four final-ELF SPI-slave symbol assertions, exact standalone UART marker validation and QEMU startup/memory smoke. The retained [QEMU platform artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492) includes `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED`; it does not exercise either SPI controller. Its 12 files include the ELF, merged image, symbol list, UART/QEMU logs, sdkconfig and tool versions. QMP socket cleanup in `check_qemu.py` removed the artifact uploader's unsupported Unix-socket entry; the latest artifact upload has no such warning. The board validator also passed in [46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599).


## Physical HW-747 qualification is separate

The Phase A procedure and unit-specific evidence record are maintained in [the hardware qualification package](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md). The QEMU startup/memory result must not be copied into that record as physical evidence. Before any SPI-slave runtime work, qualify the actual board's pad continuity/loading, BAT and charger/regulator circuitry, power rails and reset straps, followed by actual-board flash/PSRAM and USB Serial/JTAG/ROM-download recovery. The default firmware's API compile/link probe remains `runtime=NOT_EXECUTED`; this marker does not describe the separately compiled, default-off experiment.


## Merged-head qualification — 2026-12-02

PR #2 merged the platform target and one-shot experiment into `main` at [`a68bf983bd7ab96f76351f82d16f35c907c8093d`](https://github.com/HelaFaye/AllTheFish/commit/a68bf983bd7ab96f76351f82d16f35c907c8093d). Exact merged PR-head platform run [46983383930](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930) passed both jobs, including the default-off and enabled-profile build/ELF assertions and normal-image QEMU startup/memory smoke. The opt-in image was not booted. Retained qualification artifact: [15658384691](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930/artifacts/15658384691). The separate board-validation run [46983383872](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383872) passed 22 Phase A schema tests and blank 38-pad record validation. None of these results are physical board qualification or SPI-slave runtime evidence.


## One-shot result interpretation

The opt-in experiment reports `SPI_CAPTURE_VECTOR_RESULT: MATCH` or `MISMATCH`, not a generic experiment-pass marker. A match means only that the returned fixed-size buffer matched the source vector and the driver-reported length equalled the descriptor length. It does **not** prove that the host generated exactly 128 clocks.

ESP-IDF v6.1.1 for ESP32-S3 specifies that when the host clocks more data than the configured descriptor length, only the descriptor-length prefix is transferred and `trans_len` is set to that descriptor length rather than the actual wire length. The firmware therefore emits `SPI_CAPTURE_WIRE_LENGTH: LOGIC_ANALYZER_REQUIRED`. Verify CS framing and the exact SCLK count from a retained analyzer trace before treating a one-shot fixture transaction as valid. See the [ESP-IDF v6.1.1 ESP32-S3 SPI Slave length-mismatch documentation](https://docs.espressif.com/projects/esp-idf/en/v6.1.1/esp32s3/api-reference/peripherals/spi_slave.html#transaction-data-and-master-slave-length-mismatches).


## PR #3 merged report-contract gate — 2026-12-02

PR [#3](https://github.com/HelaFaye/AllTheFish/pull/3) merged at `2c2f251c81fa5d43cc438e094c34dd70eb4fbb94`. Its exact PR-head platform run [46985551306](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306) passed both jobs. The host job passed four existing UART parser tests and four new one-shot reporting contract tests. The ESP-IDF job verified the pinned v6.1.1 source/container, built the normal profile with capture disabled, built the isolated capture-enabled profile and inspected the experiment entry point plus four SPI-slave symbols, then booted only the normal image in QEMU. The normal QEMU memory smoke passed. Artifact: [15663290201](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306/artifacts/15663290201).

The one-shot firmware now reports vector match/mismatch only. It explicitly states that exact wire length requires a logic analyzer because descriptor `trans_len` saturates at the configured capacity for overlong host transfers. The enabled image remains compile/ELF-only and must not be booted in the pinned emulator.

## Capture-profile status markers

The capture-enabled image prints `PLATFORM_PROFILE: CAPTURE_BENCH_OPT_IN`. Its base flash/PSRAM/heap/API checks are reported as `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS` or `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_FAIL` **before** entering the blocking SPI bench wait, and the marker is flushed. The bench runs only when the base checks pass; otherwise firmware emits `SPI_CAPTURE_SKIPPED`. This is intentionally separate from the normal profile's `PLATFORM_QUALIFICATION_PASS/FAIL` marker: a fixed-buffer vector match is not a platform-qualification result, and the capture image is not a QEMU boot target.

The bench prompt asks the controlled master to send the fixed 16-byte vector and explicitly requires the operator to verify 128 SCLK clocks and CS framing with the analyzer. The firmware cannot infer exact wire length from a descriptor-sized `trans_len` when overclocked. The result remains `SPI_CAPTURE_VECTOR_RESULT`, independent of the base smoke result.

## PR #4 merged — capture-profile status separation — 2026-12-03

PR [#4](https://github.com/HelaFaye/AllTheFish/pull/4) merged at [`400f4d7`](https://github.com/HelaFaye/AllTheFish/commit/400f4d7e3c61297355e2bdc977fd29a871c771d3). Exact-head platform run [47003661995](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995) passed both jobs. It passed four UART parser tests and seven capture/profile source-contract tests, verified the pinned ESP-IDF v6.1.1 environment, built the normal/default-off and separate capture-enabled profiles, checked the expected ELF symbols, and booted only the normal image in QEMU. The default QEMU startup/memory smoke passed. Qualification artifact [15671327280](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15671327280); QEMU payload [15669339445](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15669339445).

The capture-enabled profile now prints and flushes `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL` before the potentially blocking bench wait; it runs the fixture only when base checks pass and otherwise emits `SPI_CAPTURE_SKIPPED`. `PLATFORM_QUALIFICATION_PASS/FAIL` remains exclusive to the default profile. The enabled image was not booted in QEMU. No physical board, SPI-slave, DMA transaction, MISO electrical, analyzer, EXI or Swiss result is established.
