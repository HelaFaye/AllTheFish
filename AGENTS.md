# AGENTS.md

These shared rules apply throughout this repository. More-specific nested AGENTS.md files add or specialize rules for their subtree. Follow the repository's CONTRIBUTING, security, build, and test documentation too.

## 1. Understand the actual repository state
- Read this file, README, relevant architecture/design docs, contribution/build/test instructions, and the source involved. Trace call paths, data flow, ownership, and external contracts before editing.
- Inspect active branch, tracking/upstream refs, recent commits, status, staged/unstaged diffs, untracked/generated files, remotes, and submodules. Do not assume the default branch is active.
- Preserve user/other contributors' work. Never reset, clean, force-checkout, force-push, or overwrite changes for convenience. Fetching is not permission to merge or rebase.
- Verify actual source revisions, dependency pins, target architecture, board/device/game revision, and runtime configuration. Treat old notes, names, summaries, and third-party claims as leads, not proof.

## 2. Make small, evidence-led changes
- Prefer the smallest fix for a demonstrated problem. Follow existing architecture, APIs, naming, formatting, resource, timing, and compatibility constraints; avoid speculative abstractions and unrelated cleanup.
- Do not invent measurements, pinouts, register meanings, protocol behavior, supported versions, or performance results. Label facts, measurements, derived values, estimates, hypotheses, and plans distinctly.
- Before changing APIs, wire/file formats, binary layouts, persistent data, or cross-repository contracts, identify consumers and compatibility/migration consequences.
- Add focused regression coverage for confirmed bugs. Keep unrelated refactors separate.

## 3. Plans, progress, and handoffs
- For substantial work, read the existing plan, progress/status log, decisions, and handoff first. Continue the existing record; do not create competing documents.
- Update plans when scope, priority, dependencies, or sequence change. Update progress as evidence arrives. At the end of each work session/turn that advances the project, update the relevant progress and handoff.
- Record date, changes/rationale, exact files/commits, commands and CI run links, observed results, unresolved questions, and what remains unverified.
- A handoff must work without chat history: branch/ref and commit, worktree caveats, authoritative docs, verified facts, failed/blocked checks, artifacts/logs, risks, and ordered next steps.
- Do not create tracking docs for trivial edits. Keep README, roadmap, issues, plan, progress, and handoff status consistent.

## 4. Verify the actual target
- Identify target architecture, OS, toolchain, SDK/framework, board/device revision, runtime, and configuration. Run narrow tests first, then broader affected build/integration checks.
- Inspect output and exit status. Run applicable format, lint, static analysis, sanitizer, unit/integration, packaging, generated-file, and diff/whitespace checks.
- Use the most accurate emulator for the actual target/peripherals; prioritize fidelity over raw speed, then optimize runtime. Prefer running the real target firmware/software image over host-only approximations when supported.
- For ESP32 firmware, use qemu_esp32 for ESP32-S3/C5 checks when its SoC/board/peripheral models cover the path. Preserve chip differences; one variant's model does not prove another.
- For GBA behavior, use mGBA or another validated GBA emulator. For other non-x86 targets, select an emulator that models that actual architecture/peripherals.
- A host build, x86 CI, mock, simulator, emulator, static analysis, or ERC/DRC pass proves only what that method covers. Use physical hardware for electrical, analog, RF, thermal, acoustic, mechanical, sensor, or timing claims not faithfully modeled.
- Report exactly what passed, failed, was skipped, and remains unverified. Compilation alone does not prove runtime, compatibility, safety, or performance.

## 5. Integrate CI into existing workflows
- Before adding a workflow, inspect .github/workflows, triggers, jobs, matrices, permissions, and reusable workflows.
- Pin third-party GitHub Actions in `uses:` to verified full commit SHAs and retain an inline upstream release tag comment. Before upgrading a major version, inspect release/migration notes, runtime (Node.js), minimum runner version, and input/artifact compatibility.
- When an existing workflow has the right trigger and purpose, add the check as a step, job, matrix entry, or reusable-workflow call. Do not duplicate triggers or repeat setup/build/test work in a separate workflow.
- Add a separate workflow only for a genuinely distinct trigger, permission boundary, schedule, runtime/isolation need, or lifecycle that materially benefits from separation; document why.
- Add deterministic regression tests and CI for reproducible defects. Use fixtures/mocks for external services/hardware; routine CI must not depend on live endpoints or destructive device operations.
- For non-x86 targets, use an appropriate emulator, cross-toolchain, container, or correctly configured self-hosted runner. Keep hardware and long performance runs separate from fast regression gates.
- Verify the workflow on the actual PR/branch head and inspect logs/artifacts. A workflow file or queued job is not a passing test.

## 6. Review upstream and dependencies regularly
Applies to forks and to copied/vendored code, submodules, patches, generated code, and material dependencies.
- At least monthly while an integration is active, and before releases/major integration work, check authoritative upstream commits, supported branches, tags/releases, changelogs, compatibility notes, security advisories, and fixes for known local issues.
- When touching an upstream-derived component, check again; compare the exact local pin/vendor/submodule revision with the relevant upstream revision. Verify the real source repository and fork parent.
- Record date, upstream repository and exact refs/versions inspected, relevant changes, and whether adopted/deferred/rejected with reason. Use existing dependency/plan/progress/handoff docs; add a tracker only when useful.
- Do not blindly merge or update to latest. Preserve local adaptations and patch provenance; review diffs and API/ABI changes; adopt focused, reversible updates. Explain intentional pins and unvalidated newer versions.
- After updates, run relevant upstream tests and this repository's integration/regression checks. Recheck licensing, attribution, and security.
- Contribute generally useful fixes to the owning upstream project when appropriate. Record issues/PRs/commits and local backports; avoid unexplained private divergence.

## 7. Provenance, safety, terminal and Git discipline
- Retain provenance for technical claims: source/path/commit, datasheet revision/page, firmware/model hash, tool version, setup, reproducible command, units, and uncertainty.
- Separate raw observations from interpretation. Preserve negative results and contradictions; resolve or label them unresolved.
- Do not commit credentials, private keys, proprietary firmware/BIOS, copyrighted ROMs/assets, private device data, or excluded generated files. Prefer synthetic fixtures and documented local inputs.
- Default physical/destructive operations to read-only/simulation. Require explicit authorization for flashing, writes, calibration, high-current or irreversible actions; record target, operation, safe state, and recovery path.
- Prefer short sequential terminal commands with visible output. Avoid opaque multi-step shell chains; do not use `set -e`, `exec`, or `exit` to conceal/bundle failures. Verify command paths, capitalization, options, branch names, and tool versions. Never force-push shared history.
- Review the final diff, status, generated files, and test results before reporting.

## 8. Keep AGENTS.md current as the project evolves
- Treat this file as a living set of operational instructions, not a one-time policy snapshot. When work reveals a durable project-specific rule, corrected path or command, new build/test entry point, changed dependency/upstream relationship, emulator limitation, hardware constraint, recurring failure, security boundary, or useful workflow preference, assess whether AGENTS.md should be updated.
- Update the narrowest applicable AGENTS.md in the same workstream/session once the change is verified. Put subtree-specific rules in the relevant nested file; put repository-wide rules at the root. Do not duplicate a rule across files when inheritance already covers it.
- Keep instructions evidence-based and actionable. Prefer a concise rule and a pointer to the authoritative design/procedure document over copying large explanations or volatile status into AGENTS.md.
- Remove or revise obsolete, contradicted, overly broad, or disproven instructions when new evidence supersedes them. Check the rest of the file and relevant nested guidance for conflicts before editing.
- Do not add one-off task notes, guesses, personal commentary, or temporary debugging steps. Record transient findings in progress/handoff docs instead.
- Verify referenced files, commands, workflow names, branch names, and dependency versions against the current tree before recording them. At the end of substantial work, include any AGENTS.md maintenance in the diff review and handoff/progress note.

## Project-specific rules

AllTheFish is an experimental GameCube SP2 storage/coprocessor design using an ESP32-S3 HW-747 V0.0.2 prototype and a possible downstream I2SPI chain. The current stage is feasibility/interface validation, not a fabrication-ready design.

- Start with `docs/engineering/ENGINEER_HANDOFF.md`, `docs/engineering/initial-audit.md`, `docs/engineering/prototype-platform.md`, and issue #1. The handoff and source-backed audit define current blockers; update the handoff and progress record at the end of each work session.
- The canonical HW-747 board pin inventory is `hardware/boards/hw-747-v0.0.2/pinout.json` on `main`. Treat it as authoritative and run `python tools/validate_hw747_pinout.py` after changes; `.github/workflows/validate-board.yml` runs the same validator. Inspect the actual tree on other branches. Read the ESP32-S3 datasheet and Espressif GPIO/IO-MUX documentation, then apply the board-level onboard-connection/exclusion mask; silkscreen labels alone do not define all legal peripheral routing.
- Keep silicon capability, board availability, peripheral routing, electrical compatibility, and verified usage as separate facts. Never infer 5 V tolerance, drive strength, current capacity, ADC accuracy, SPI suitability, or connector connectivity from a GPIO number or label.
- The current SP2 board direction is the unified-slave architecture in `docs/engineering/board-design.md`: the ESP32-S3 is the only SP2 device; microSD is behind it on SDMMC. The earlier direct-SD-on-SP2/SD-safe-sideband proposal is historical, not the active board protocol. Preserve the physical SP2 contact map and GameCube EXI semantics; Swiss maps SP2 to EXI channel 2/device 0 and provides no SP2 interrupt, so firmware must poll. Preserve microSD SDMMC and I2SPI v3 semantics; keep continuously powered downstream node MCUs distinct from individually switched sensor rails.
- Host tests and `qemu_esp32` can validate software/protocol/firmware behavior for supported ESP32-S3 peripherals. They cannot prove board copper routing, UART voltage, signal integrity, SD timing, reset behavior, thermal limits, or safe power sequencing. Measure those on the actual board with appropriate instruments.
- The preliminary SP2 schematic is checked with the official KiCad CLI container pinned by digest in `.github/workflows/validate-board.yml`. The CI job generates global symbol/footprint tables from that image's installed stock-library directories using `hardware/sp2-board/schematic/configure_kicad_libraries.py` and preflights every library nickname referenced by the schematic; do not substitute an arbitrary table template. ERC initially runs report-only so findings can be reviewed; do not describe a green report-generation job as zero-violation ERC or electrical signoff. The netlist contract covers physical/on-board component pins; schematic-only ERC source markers (`PWR_FLAG`, `on_board no`) must remain connected for ERC but must not be added to the exported board-netlist expectation. The SP2 PCB remains a mechanical envelope/placement study, not a routed board; do not infer PCB DRC or manufacturability from it.
- The intended SP2 assembly has a separate thin vertical insertion/daughterboard carrying the SP2 edge contacts and a horizontal main electronics PCB at 90 degrees. The owner identifies the donor in hand as `SD2SP TF V1.3`, likely an SD2SP2 Pro V1.3 two-board type rather than Nano. Investigate reusing its vertical insertion PCB before recreating it, but verify the actual specimen and all eight contact-to-2×4-header continuity paths before adapting it. The Pro CAD uses SD-card-oriented DI/DO labels; map signals by physical continuity against AllTheFish's console-direction naming.
- Preserve the curved/arc-shaped SP2-bay feature and adjacent clearance as an unallocated reserve; do not place parts, routing or board material there until its three-dimensional envelope is measured on a DOL-001.
- Keep the original AllTheFish architecture and SD2SP2-derived mating geometry as the baseline. Use [split-board-interface.md](hardware/sp2-board/split-board-interface.md) and `hardware/sp2-board/schematic/split-board-interface.json` for the provisional schematic-derived logical pin contract; use the versioned [donor-inspection worksheet](hardware/sp2-board/donor-inspection.md) for actual-unit evidence. Schematic mapping is not physical continuity or connector-orientation proof. Use the versioned [donor-inspection worksheet](hardware/sp2-board/donor-inspection.md) when comparing the in-hand SD2SP TF V1.3 with public SD2SP2 Pro CAD. Never infer that a commercial V1.3 matches Pro 1.x or Pro 2.0 files; reconcile connector BOM entries against both the embedded PCB footprint and the manufacturer's recommended land pattern, and record source-revision discrepancies (including the apparent Pro 2.0 BOM/footprint row-spacing conflict and published thickness versus CAD stackup conflict). Verify actual component markings, eight contact-to-header paths and dimensions. Do not copy the donor's SD-card circuit or unverified layout; do not inherit its outer-board INT no-connect automatically.
- Record physical HW-747 Phase A work using `hardware/qualification/hw-747-v0.0.2/phase-a/README.md` and a unit-specific copy of `phase-a-record.template.json`. Run `python tools/validate_hw747_phase_a.py --record <record.json>`; schema v2 checks the 38-pad inventory, photo hashes/paths, unpowered continuity conditions, instrument/test-condition provenance, charger/power-tree/rail/strap record structure, and independent-review prerequisites. Continuity tests must use an `unpowered_disconnected` condition. A `QUALIFIED` label requires complete evidence and an approved human review, but the validator is not a hardware pass and cannot determine electrical correctness or safe limits. Preserve raw evidence and never promote unmeasured fields to verified.
- Do not begin production PCB layout or order hardware while SP2 connector orientation, SP2 3.3 V supply/inrush, ESP32-S3 EXI-slave output timing, RF design, console mechanical clearance, or EXI/Swiss compatibility remain unresolved. Record source citations and measurements for every electrical decision; simulations and assumptions must be labeled.

## Upstream/dependency scope

Relevant sources include SD2SP2 references, Espressif ESP32-S3 datasheets/ESP-IDF, qemu_esp32, and sibling I2SPI firmware/hardware specifications. Track each source revision and keep hardware evidence distinct from emulation.

## Work focus: HW-747 firmware qualification and unified-slave SP2 board

The repository contains two distinct hardware workstreams. `firmware/hw747-platform/` is a prototype-platform startup/memory target and default-off SPI2/SPI3 bench harness for the HW-747 SuperMini; it is not the custom SP2 board. `hardware/sp2-board/` is a preliminary custom GameCube SP2 board concept using a bare ESP32-S3FH4R2 as the sole EXI slave, with microSD behind it on SDMMC. The latter's mechanical envelope and schematic are not fabrication-ready and are governed by `docs/engineering/board-design.md` and G5–G8 in `docs/engineering/PLAN.md`.

- Read `docs/engineering/PLAN.md`, `PROGRESS.md`, `ENGINEER_HANDOFF.md`, `board-design.md`, `gpio-resource-assessment.md`, `spi-capture-architecture.md`, `hardware/sp2-board/README.md` and `firmware/hw747-platform/README.md` before relevant hardware/firmware changes.
- Firmware under `firmware/hw747-platform/` is governed by `firmware/AGENTS.md`. Keep the ESP-IDF v6.1.1 source and immutable container image pins, qemu_esp32 commit pin, CI provenance and compile/link-only scope synchronized there.
- The compile/link probe must remain non-executing: it may type-check SPI2/SPI3 configuration and retain driver symbols, but must not initialize controllers or queue transfers in CI/QEMU. Its marker must remain `runtime=NOT_EXECUTED`.
- `firmware/hw747-platform/main/spi_capture_experiment.c` is a separate one-shot bench experiment. `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` defaults off; path 0 tests SPI2 full-duplex, path 1 tests SPI3 receive-only on GPIO9, and path 2 pairs SPI2 with the GPIO13-to-GPIO9 response tap. The configured SPI mode is only for the controlled test master, not a GameCube EXI mode claim.
- CI may compile an explicitly enabled capture configuration in a separate build directory, but must never boot it in QEMU or enable it in the default firmware image. The qemu_esp32 revision pinned by `firmware/hw747-platform/qemu_esp32.commit` is master-only for GP-SPI and cannot exercise the slave experiment. The merged GP-SPI slave/EXI-host model is exercised separately through `firmware/sp2-exi/qemu_esp32.commit` and the ESP-IDF v6.1.1 fixture in `platform-bringup.yml`; keep that pin and its exact-revision assertion synchronized, and do not change the HW-747 pin as a side effect. Treat the SP2 emulator result as software/protocol coverage only, never electrical or timing qualification.
- Run the opt-in experiment only with a controlled 3.3 V external master after appropriate board safety checks; never connect the GameCube host, and do not treat a compile pass or test-vector match as board, signal-integrity, timing, DMA-stress or protocol qualification.
- The qemu_esp32 revision pinned by `firmware/hw747-platform/qemu_esp32.commit` is master-only; never use that target's QEMU boot result as SPI-slave, DMA, CS, MISO, or dual-direction capture evidence. The separate `firmware/sp2-exi/` test pin and workflow exercise a synthetic GP-SPI-slave/EXI-host fixture and remain virtual software/protocol evidence only.
- Extend `.github/workflows/platform-bringup.yml` and `.github/workflows/validate-board.yml` when they already cover the relevant checks; do not create redundant workflows or flash physical hardware in CI.
- Keep unified-slave SP2 connector/power/EXI timing, SDMMC/storage, RF, I2SPI power-domain, and physical HW-747 blockers separate from software/emulator evidence. The old direct-SD/OOB proposal is historical and is not an active requirement. Do not approve PCB layout or claim throughput/stock-boot compatibility before the required physical measurements and EXI/Swiss checks pass.
