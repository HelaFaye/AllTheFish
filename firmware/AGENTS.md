# Firmware-specific agent guidance

These instructions inherit the repository root AGENTS.md.

- Read the HW-747 platform target README, sdkconfig defaults and project source before changing firmware configuration.
- The platform smoke target is pinned to ESP-IDF v6.1.1 commit 051e4c4eb20346e043cdd47bc388fde75ff8af63. Keep the container tag and exact source commit check synchronized.
- qemu_esp32 is pinned in hw747-platform/qemu_esp32.commit. Keep any cached QEMU binary keyed by that exact revision; preserve the patched Espressif QEMU base commit in CI artifacts.
- The pinned ESP32-S3 GP-SPI2/3 model only implements master transactions. Slave mode is explicitly unimplemented in the A_CMD path. Never use this model to claim SPI slave, DMA, CS, MISO or dual-controller capture behavior.
- QEMU SuperMini results are SoC/software evidence only. They do not prove HW-747 copper, pad voltage/loading, straps, USB ROM recovery, power circuitry or timing.
- The internal DMA-capable heap smoke test is not a DMA transfer test. The SPI2/SPI3 API probe is compile/link-only, does not initialize a bus or queue transactions, and does not verify pins or SPI slave runtime. CI also inspects the final ELF for the four referenced SPI-slave API definitions. Keep DMA and SPI slave claims scoped to the exact operation tested.
- Do not flash physical hardware from routine CI. Keep failed-run logs and build artifacts for triage.
