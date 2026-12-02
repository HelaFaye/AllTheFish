# Agent Instructions

## Working method
- Read this file, the README, contribution/build instructions, and relevant source before editing. Trace the actual call path and data flow; do not infer behavior from filenames or old notes alone.
- Check the current branch, worktree status, diff, remotes, and submodules before changing anything. Preserve existing user edits and uncommitted work; never reset, clean, force-push, or overwrite it to make a task easier.
- Make small, reviewable changes. Prefer short sequential shell commands whose failures remain visible; do not use `set -e`, `exec`, or `exit` to bundle multi-step work.
- Distinguish implemented behavior from plans, guesses, simulation output, and unverified hardware behavior.

## Plans, progress, and handoffs
- For substantial or multi-step work, keep the repository's plan, progress log, and engineering handoff current. Read them before work, update them as decisions or evidence change, and update relevant documents at the end of each work session.
- Record what changed, why, exact verification performed (commands and CI run links when available), results, remaining gaps, and next actionable steps. Do not mark work complete merely because code was written.
- Reuse the existing documentation structure. Create a new plan/progress/handoff document only when the work warrants a durable record; avoid duplicate or stale status documents.

## Verification and claims
- Before claiming success, inspect the diff and run the narrowest relevant tests, then broader build/integration checks affected by the change. Check formatting, generated outputs, and CI results where applicable.
- Add deterministic regression tests for bugs. Prefer fixtures and mocks; do not turn a test into a destructive or live-device operation.
- State exactly what passed, what failed, what was skipped, and what remains unverified. A host test, mock, emulator, or design-rule check is not proof of physical-device behavior.

## Automation and upstream work
- Put repeatable, deterministic checks in CI when practical, extending existing workflows rather than adding redundant jobs.
- When a change fixes an upstream defect or dependency issue, inspect the source project's current implementation and contribution rules. Keep local changes separable, preserve attribution and license notices, and send a focused upstream fix/backport when useful. Do not blindly merge upstream or overwrite project-specific work.

## Project-specific guidance
AllTheFish is an experimental GameCube SP2 storage/coprocessor design using an ESP32-S3 HW-747 V0.0.2 prototype and a possible downstream I2SPI chain. The current stage is feasibility/interface validation, not a fabrication-ready design.

- Start with `docs/engineering/ENGINEER_HANDOFF.md`, `docs/engineering/initial-audit.md`, `docs/engineering/prototype-platform.md`, and issue #1. The handoff and source-backed audit define current blockers; update the handoff and progress record at the end of each work session.
- `hardware/boards/hw-747-v0.0.2/pinout.json` is the canonical board-level pin inventory. Run `python tools/validate_hw747_pinout.py` after any pin inventory change. Read the ESP32-S3 datasheet and Espressif GPIO/IO-MUX documentation, then apply the HW-747 onboard-connection/exclusion mask; silkscreen labels alone do not define all legal peripheral routing.
- Keep silicon capability, board availability, peripheral routing, electrical compatibility, and verified usage as separate facts. Never infer 5 V tolerance, drive strength, current capacity, ADC accuracy, SPI suitability, or connector connectivity from a GPIO number or label.
- Preserve the SD/SP2 protocol and I2SPI semantics. Verify every control-plane proposal cannot be mistaken for an SD command or disturb an active SD transaction. Keep continuously powered node MCUs distinct from individually switched sensor rails.
- Host tests and `qemu_esp32` can validate software/protocol/firmware behavior for supported ESP32-S3 peripherals. They cannot prove board copper routing, UART voltage, signal integrity, SD timing, reset behavior, thermal limits, or safe power sequencing. Measure those on the actual board with appropriate instruments.
- Do not begin production PCB layout or order hardware while P0 connector, out-of-band control, power-domain, and interface blockers remain unresolved. Record source citations and measurements for every electrical decision; simulations and assumptions must be labeled.


## Branch-specific work focus: HW-747 GPIO resource assessment and firmware bring-up

This branch adds the first ESP32-S3 platform/firmware smoke-test scaffold and a source-backed GPIO resource assessment. It advances software and pin-allocation feasibility; it does not implement or validate the proposed dual-direction GameCube SPI capture topology.

- Read `docs/engineering/PLAN.md`, `PROGRESS.md`, `ENGINEER_HANDOFF.md`, `gpio-resource-assessment.md`, `spi-capture-architecture.md`, and `firmware/hw747-platform/README.md` before platform changes.
- Firmware in `firmware/hw747-platform/` is governed by its nested `firmware/AGENTS.md`. Preserve the exact ESP-IDF v6.1.1 and qemu_esp32 pins there; do not duplicate or contradict the nested rules.
- The pinned qemu_esp32 GP-SPI2/3 model is master-only. It cannot validate ESP32-S3 SPI slave operation, DMA, real CS timing, MISO drive/capture, or the proposed SPI2/SPI3 dual-direction observation. Never use its boot result as evidence for those paths.
- Re-run `python tools/validate_hw747_pinout.py` after inventory changes and keep `hardware/boards/hw-747-v0.0.2/pinout.json` authoritative. Distinguish chip pad availability from board continuity, onboard loading, routing, electrical compatibility, and actual tested use.
- Extend `.github/workflows/platform-bringup.yml` for deterministic firmware/validator checks rather than adding duplicate platform workflows. Never flash the physical board from routine CI.
- Keep the original P0 connector/control/power blockers and the proposed capture topology clearly separated. Do not approve PCB layout or claim throughput/stock-boot compatibility until the required physical measurements and GameCube EXI software checks are complete.
