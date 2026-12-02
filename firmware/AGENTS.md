# Firmware-specific agent guidance

These instructions inherit the repository root AGENTS.md.

- Read the HW-747 platform target README, sdkconfig defaults and project source before changing firmware configuration.
- The platform smoke target is pinned to ESP-IDF v6.1.1 commit 051e4c4eb20346e043cdd47bc388fde75ff8af63 and immutable image digest sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91. Keep the container image reference and exact source commit check synchronized.
- qemu_esp32 is pinned in hw747-platform/qemu_esp32.commit. Keep any cached QEMU binary keyed by that exact revision; preserve the patched Espressif QEMU base commit in CI artifacts.
- The pinned ESP32-S3 GP-SPI2/3 model only implements master transactions. Slave mode is explicitly unimplemented in the A_CMD path. Never use this model to claim SPI slave, DMA, CS, MISO or dual-controller capture behavior.
- QEMU SuperMini results are SoC/software evidence only. They do not prove HW-747 copper, pad voltage/loading, straps, USB ROM recovery, power circuitry or timing.
- The internal DMA-capable heap smoke test is not a DMA transfer test. The SPI2/SPI3 API probe is compile/link-only, does not initialize a bus or queue transactions, and does not verify pins or SPI slave runtime. CI inspects the final ELF with `xtensa-esp-elf-nm` for the four referenced SPI-slave API definitions; retain compiler/binutils version output. Keep DMA and SPI slave claims scoped to the exact operation tested.
- Keep the README, plan, progress log and handoff synchronized when CI, toolchain pins or physical gates change. Update this nested AGENTS.md when the firmware test boundary or toolchain changes.
- Do not flash physical hardware from routine CI. Keep failed-run logs and build artifacts for triage.
