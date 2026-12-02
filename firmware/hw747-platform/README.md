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

The internal DMA check is an allocator/read-write smoke test, not a DMA-engine or SPI DMA transaction test. The SPI-slave API probe verifies declarations, candidate configuration-structure fields and descriptor direction shapes at compile time; CI uses `xtensa-esp-elf-nm --defined-only` to inspect the final ELF for definitions of `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free`. The QEMU checker requires `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED` as a complete UART line, not a substring. Four `unittest` cases cover exact LF/CRLF lines and reject prefixed/suffixed text; the existing platform workflow runs them before the QEMU build. CI retains the `idf.py`, GCC and NM version strings with the firmware artifact. It deliberately does not call `spi_slave_initialize()`, queue descriptors, or configure either controller at runtime; it cannot prove a physical SPI route or driver operation. The mode-0 field is a compile-time placeholder, not a chosen GameCube EXI mode. The GPIO13-to-GPIO9 MISO tap remains untested.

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

The application binary is firmware/hw747-platform/build/hw747_platform.bin.

## QEMU scope and limitations

CI boots the actual merged firmware image on qemu_esp32's esp32s3-supermini model. That model represents the ESP32-S3FH4R2 SoC/memory configuration with 4 MiB flash and 2 MiB PSRAM. It is useful for CPU startup, flash identification, PSRAM initialization and memory-allocation smoke tests.

**GP-SPI slave mode is not implemented by the pinned emulator.** In the qemu_esp32 GP-SPI2/3 model patch 0002, the A_CMD path checks the slave-mode bit, emits LOG_UNIMP, and returns. Therefore a passing QEMU run cannot qualify SPI2/SPI3 slave mode, DMA transactions, CS timing, MISO high impedance, the MISO-tap topology or GameCube EXI. Those require a separate implementation/test rig and physical bench evidence.

The SuperMini QEMU model is not an electrical model of the exact HW-747 board. It cannot validate board copper, UART voltage, BAT/charger/regulator circuitry, pad loading, signal integrity, reset straps, USB ROM-download recovery or power sequencing. The current firmware uses UART0 as its initial console; verify native USB Serial/JTAG and ROM recovery separately on the real board.

CI uses the existing platform-bringup workflow and retains the merged image, ELF, sdkconfig, serial logs, QEMU output, linked-symbol listing and toolchain versions. Latest current-head qualification [46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043) passed the four UART-marker parser tests, immutable Node 24 action pins, pinned ESP-IDF v6.1.1 verification, firmware build/link, all four final-ELF SPI-slave symbol assertions, exact standalone UART marker validation and QEMU startup/memory smoke. The retained [QEMU platform artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492) includes `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED`; it does not exercise either SPI controller. Its 12 files include the ELF, merged image, symbol list, UART/QEMU logs, sdkconfig and tool versions. QMP socket cleanup in `check_qemu.py` removed the artifact uploader's unsupported Unix-socket entry; the latest artifact upload has no such warning. The board validator also passed in [46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599).


## Physical HW-747 qualification is separate

The Phase A procedure and unit-specific evidence record are maintained in [the hardware qualification package](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md). The QEMU startup/memory result must not be copied into that record as physical evidence. Before any SPI-slave runtime work, qualify the actual board's pad continuity/loading, BAT and charger/regulator circuitry, power rails and reset straps, followed by actual-board flash/PSRAM and USB Serial/JTAG/ROM-download recovery. The current API probe remains `runtime=NOT_EXECUTED`.
