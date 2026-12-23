# AllTheFish — Engineer Handoff


## Current verified state — 2026-12-22 UTC

**Repository:** `HelaFaye/AllTheFish`; branch `claude/sp2-board-design`. Exact-head validated commit: `ab9bce76ca8fac3d3d6d512e15061b02bb119911` (`test: keep SPI runtime markers when the QEMU USB console blips`). The branch also carries another session's SP2 EXI test-strategy commits (`a2093b8`…`9b49526`), merged at `c49696f`.

**Board and schematic validation:** workflow [51057637394](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637394) passed **2/2 jobs, 97/97 regression tests** (including `test_parts_under_the_daughterboard_edge_sit_in_notches`) and the 22-test Phase A suite. Netlists: mainboard 34 nets/144 pins, daughterboard 8 nets/20 pins. ERC: 0 errors (mainboard 2 warnings, daughterboard 1). Daughterboard DRC: 6 report-only findings (unchanged by the C13 notch). Mainboard placement DRC gate: `{'isolated_copper': 2}`, 113 unrouted (report-only); the `DAUGHTERBOARD_EDGE_STRIP_*` rule areas raise nothing. KiCad artifact [17546172676](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637394/artifacts/17546172676).

**Platform/QEMU:** workflow [51057637392](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637392) passed **4/4 jobs**. SP2 EXI emulation: `exi-slave: all reads ok` at 27 MHz and 1 MHz, read 23 status `a7f11700` (virtual-time turnaround 58.5 µs at 1 MHz). The ESP-IDF v6.1.1 SPI-slave runtime test passed on two QEMU boots for the first time: partial-transfer `trans_len` reported `[15, 15]` (ESP-IDF contract 16; 15 is the pinned qemu_esp32 slave model's `DATA_BITLEN` limitation), console reconnect waits/retries `[(1, 0), (0, 0)]`. Artifacts: EXI emulation [17547095981](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637392/artifacts/17547095981), SP2 EXI QEMU [17546074960](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637392/artifacts/17546074960), HW-747 platform qualification [17546427469](https://github.com/HelaFaye/AllTheFish/actions/runs/51057637392/artifacts/17546427469). Emulation evidence only.

**CI history since the 2026-12-21 checkpoint:** board workflow passed on every commit. Platform `sp2-exi-emulation` failed on `9b49526`, `c49696f`, `9142f2d` (`result_B_partial`), `58b17d8` (`ready_line_released`) and `c597395` (lost `DRIVER_REINIT_READY` marker); each failure exposed the next runtime-test bug, all fixed by `ab9bce7` (see PROGRESS). Firmware/test changes after `c49696f` touched only `firmware/sp2-exi/` and the workflow's copy step.

**EXI signal-integrity study (2026-12-23, derived, not measured):** `hardware/sp2-board/study/exi-si/` solves the five EXI nets on the daughterboard (sha256 `8663ddf1…0a61`, as at `93b80e8`) in openEMS with qemu_esp32 `kicad/emsim.py` (`f485860`, branch `claude/kicad-emsim-openems`, no PR). Effective Z0 83–102 Ω, one-way delay 163–276 ps, 1.6–3.1 pF, S21 −0.4 to −0.8 dB at 200 MHz; strongest coupling CS ↔ GC_OUT/GC_IN at −17 to −18 dB at 200 MHz, CLK ≤ −25.5 dB. The console side is an assumed ground bar. `schematic/test_exi_si.py` skips as stale when the daughterboard changes. `pinsim-lines.json` feeds qemu_esp32 `la/pinsim.py`.

**Laptop openEMS benchmark (done 2026-12-23):** the `study/exi-si` reference model (five EXI nets ported, SP2_CLK excited, 1,589,520 cells, 80,745 steps) on the owner's laptop (Ryzen 7 7730U, Radeon gfx90c), openEMS-Project `71dec6f` built from source with stock Release flags:

| Machine / engine | Wall time | max abs dS vs `exi-si.json` |
|---|---|---|
| Container, SSE multithreaded (reference) | 12.6 min | — |
| Laptop, SSE multithreaded (other load present) | 25.2 min | 7e-7 |
| Laptop, AVX2 `cpu` engine (experimental) | **5.0 min** | 1.7e-6 |
| Laptop, GPU (HIP) with `HSA_OVERRIDE_GFX_VERSION=9.0.0` and the plugin built for gfx900 | 9.0 min | 1.3e-6 |

- The GPU engine built for gfx90c aborts in the HIP runtime (xnack check: the agent reports xnack 'any'); `HSA_XNACK=0` does not help. The gfx900 override is unsupported by ROCm, but it ran to completion with a matching result.
- All three engines agree with the container to below the reference's 6-significant-figure rounding.
- A first batch used a one-net model (only SP2_CLK ported): 1,516,086 cells, Z0 90.7 ohm. Benchmarks and solves must use the full five-net command in `study/exi-si/README.md`.
- **Concurrent AVX2 + GPU test (2026-12-23, done):** SP2_CLK on AVX2 alongside SP2_GC_OUT on the GPU took 674 s of wall time; AVX2 alone for both nets took 300 + 316 = 616 s. Concurrent was 9% slower.
  - Throughput: about 276 + 173 MCells/s while both ran (about 450 combined, against about 430 for AVX2 alone). The CPU finished at 494 s and then sat idle while the GPU finished its larger net.
  - The merged result (`emsim --merge`, qemu_esp32 `f856972`) matches `exi-si.json`: CLK and GC_OUT max |ΔS| ≤ 1.7e-6.
  - On this APU, use the AVX2 engine alone. The GPU's alone speed varied between 237 and 293 MCells/s across runs.
  - Split planning per hardware configuration: qemu_esp32 `kicad/emsplan.py` (merged to master by PR [#14](https://github.com/HelaFaye/qemu_esp32/pull/14) at `a69ec8c`; run timing comes from openEMS's own `openEMS_stats.txt`). Runs record their own timing, tagged with `EMSIM_DEVICE` and `EMSIM_ALONGSIDE`. `emsplan.py profile` turns them into per-device speeds and `emsplan.py plan` proposes a split or a single device. For a new machine: time each engine alone on the `exi-si` model, then each pair running together, then plan.
- Recommendation for the larger mainboard solve: the AVX2 `cpu` engine (`OPENEMS_ENGINE=cpu`). The container's Xeon also has AVX2/FMA, but that engine is untested there. Laptop runs go through `allthefish-ems/bench_batch.sh` (guarded by `go`, detached `systemd-run --user`), only after the owner confirms the machine is free.

**P3 Dolphin conformance (2026-12-23, local pass):** HelaFaye/dolphin branch `claude/allthefish-sp2-p3` (`de5a873`, fork only) adds an SP2 test mock (`Dolphin.Core.SerialPort2=15`), a libogc guest and `Tools/AllTheFishSP2Test/run_test.py`. Headless run: PASS, 52 checks. Negative runs fail as expected: no device on SP2, and a guest expecting the wrong pattern. The guest polls, because Dolphin drives channel 2's EXI interrupt from SP1. CI: the `dolphin-sp2-conformance` job in `platform-bringup.yml` (pins in `firmware/sp2-exi/dolphin.json`) passed on `3543974` (run [51398540993](https://github.com/HelaFaye/AllTheFish/actions/runs/51398540993)); P3 is complete. P4 started: contract in `sp2-p4-bridge-contract.md` (proposed); QEMU persistent chip select done as qemu_esp32 patch 0047, merged to master by PR [#15](https://github.com/HelaFaye/qemu_esp32/pull/15) at `8393f72`; protocol v2 is on qemu_esp32 master (PR #16, `98b78b9`), and the Dolphin fork's mock and guest speak it (`01ed19d`; CI passed on `27fab83`). The SP2 fixture pin moved to qemu_esp32 `f42b2da` (v2, patch 0047; CI passed on `0eeeafb`, run [51418913736](https://github.com/HelaFaye/AllTheFish/actions/runs/51418913736)). Open: the ESP-IDF v6.1.1 vs v5.5.6 difference in qemu_esp32's spi-slave contract `align` stage (PROGRESS, 2026-12-23). Details in PROGRESS.

**Open:** qemu_esp32 PRs #12 and #13 are merged; the SP2 fixture pin is `575b64f` and the runtime test requires `trans_len` 16, verified on `685bb68` (platform [51226190140](https://github.com/HelaFaye/AllTheFish/actions/runs/51226190140): `[16, 16]`, 4/4 jobs). The hold-up power path landed at `28e251f`. Mainboard routability study, fifth run (`mainboard/routing_study/route_study.sh`, 2026-12-23): all plane fan-out made, DRC clean including edge clearance, 3 unrouted signal connections left at U1's 0.4 mm-pitch escapes (`SD_CLK_MCU`, `SD_D1`, `SP2_GC_IN`); not a layout. The EXI study needs re-solving after any daughterboard copper change and has no hardware counterpart yet (TDR/VNA).

## Previous verified state — 2026-12-21 UTC (superseded)

**Repository:** `HelaFaye/AllTheFish`; branch `claude/sp2-board-design`. PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6) remains open, draft, unmerged and mergeable; Issue [#1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open. Exact-head validated commit: `f8fdc4752a144fcde0294082baa1acfcc2e66442` (`docs: identify the microSD-slot projection as the mainboard's lower-right section`). Every commit from `08c3749` through `f8fdc47` passed both workflows except `282fec5`, whose board run [50949380983](https://github.com/HelaFaye/AllTheFish/actions/runs/50949380983) failed the new mainboard DRC gate because the mainboard `.kicad_pro` was not yet committed; `cb2850e` fixed it. The `d7dc04e` and earlier checkpoints are superseded.

**Board and schematic validation:** exact-head workflow [51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754) passed **2/2 jobs and 96/96 regression tests**, plus the 22-test Phase A suite. Netlist contracts: mainboard 34 nets/144 pins, daughterboard 8 nets/20 pins (with C101/C102). Mainboard placement DRC gate: only the 2 expected `isolated_copper` plane entries, 113 unrouted connections report-only. MSD-4-A: KiCad load 13 lands + 2 NPTH match; STEP registration 0.000000 mm peg residual, 13/13 feet in lands. J1/J2 footprint parity and the Amphenol tail-grid check (8/8, 0.000000 mm) pass on the KiCad 9 daughterboard file. KiCad/ERC/render/report-only DRC artifact [17523161406](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754/artifacts/17523161406). Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Six daughterboard DRC findings remain report-only: two J1 copper-to-edge clearances (0.25 mm vs 0.50 mm), one-spoke thermals on J2.2 (B.Cu) and J1.2 (F.Cu; the J1.2 one appears whenever KiCad 9 refills the pour), and two 0.60 mm silkscreen-height findings vs 0.80 mm minimum. There are zero unconnected pads and zero footprint errors. This is not fabrication clearance.

**Platform/QEMU:** exact-head workflow [51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845) passed **4/4 jobs**: both QEMU build jobs, SP2 EXI emulation and HW-747 platform qualification. The EXI emulation log reports `exi-slave: all reads ok` for both the 27 MHz and 1 MHz runs, each ending at read index 23 with status `a7f11700` (virtual-time turnarounds 226.4 µs and 58.5 µs); turnaround is virtual QEMU time, not physical timing. HW-747 V0.0.2 QEMU reported `flash_image_bytes=4194304 flash_physical_bytes=4194304 psram_bytes=2097152`, PASS for the 4/64/256 KiB PSRAM tests and the internal-DMA-heap test, `internal_dma_free_bytes=381152` and `minimum_free_heap_bytes=2205368`. Artifacts: KiCad [17523161406](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754/artifacts/17523161406), EXI emulation [17522837239](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522837239), EXI QEMU [17522418993](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522418993), HW-747 QEMU [17521444024](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17521444024), HW-747 platform qualification [17522442516](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522442516). These are software/emulation results, not physical hardware qualification.

- **Pro-derived connector orientation defaults (dcb39db):** re-checked 2026-12-21 against the pinned Pro 2.0 KiCad files at `silverstee1/SD2SP2-Pro@ea0657616986a5dfb90fe1a38fafc9c63941c21b`. Outer board: Pro J2 `PinSocket_2x04_P2.54mm_Vertical_SMD` at `(at 89.064 65)`, i.e. 0°. Inner board: Pro J1 `PinHeader_2x04_P2.54mm_Horizontal` at `(at 77.160286 116.25 90)`. Designators swap between projects: the Pro female J2 corresponds to the future AllTheFish mainboard female J1 (0° board-local default, still unplaced), and the Pro male J1 corresponds to the AllTheFish daughterboard male J2 (already 90°). These are board-local rotations only; the common-frame mating transform, physical pin-1 correspondence and row polarity remain unverified.

- **J2 model registration:** corrected Amphenol STEP offset `(6.4, -8.89, 2.415)`; 8/8 tail-tip-to-drilled-hole grid points match, unordered, maximum XY residual 0.000000 mm. This does not determine physical pin 1, pin-indexed nets or row polarity.
- **Connector retention:** Amphenol's 2 lbf / 0.9 kg is individual pin-to-housing retention before reflow; Samtec's 1.5 lbf is female-contact pushout. Neither is mating-pair withdrawal or board-level retention. Independent support is required.
- **Datums:** Samtec's 8.51 mm side-profile reference and generic STEP 7.30 mm Z envelope differ by 1.21 mm but have unreconciled endpoints. Do not derive a housing error or placement offset.
- **Enclosure sources:** BitBuilt's [GameCube Console Scan](https://bitbuilt.net/forums/threads/gamecube-console-scan.4136/) post lists top/bottom shells and Serial/BBA covers, but warns of scan "blobs", calls the meshes reference-only, and does not show DOL-001-specific accuracy/scale or asset license. It was not downloaded or redistributed. The separate [CC0 backplate model](https://bitbuilt.net/forums/threads/nintendo-gamecube-backplate-dol-001-dol-101.6857/) does not cover the bottom SP2 bay. No acceptable DOL-001 clearance envelope is established.
- **Mechanical concept:** mainboard-anchored dielectric edge-capture bridge remains concept-only; no dimensions, anchors, material, FEA or retention test. Daughterboard has zero NPTH holes; do not repurpose its connector THTs or add holes without verified boundary conditions.
- **Disposition:** preserve Pro 2.0 connector pair and donor lands/copper unchanged; mainboard female footprint remains unplaced. Exact female CAD/datums, physical pin-row mapping, independent support/load cases, DOL-001/arc clearance, fabricator DFM and report-only DRC dispositions remain open. No fabrication or physical qualification is claimed.

- **Pin-indexed mating intent (source-derived, 2026-12-21):** Pro 2.0 nets show male pin N mates female pin N. Inner J1 pad N connects only to SP2 edge-finger pad N; outer J2 pads 1–8 carry +3.3, GND, no-connect, CLK, DO, DI, CS, GND, matching SP2 contacts 1–8 in order. Of the four rigid relabelings of a 2×4 grid, only the identity is consistent, so the male odd row mates the female odd row (Pro outer J2 footprint-local x = +2.52 mm). AllTheFish's pin-number contract already matches. Recorded in `common-mating-datum.json` → `pro_2_0_pin_indexed_mating_intent`, with regression `test_pro_2_0_nets_imply_same_number_mating`. This is donor design intent, not a physical measurement.
- **Candidate transform vs same-number mating (2026-12-21):** with the candidate 90° rotation and origin `(80.970286, 102.35, 2.415)`, female pin N lands on male pad N's post for all eight pins. While checking this, the Amphenol `step_tail_to_mating_post_row_map` pin labels were found column-reversed against footprint pad numbers (KiCad Y-up model frame) and corrected, along with the matching formula in `simulate_mating_interface.py`. Row polarity is unchanged. Arithmetic only, not a placement. Verified in CI on `dd763dd` (board [50887611088](https://github.com/HelaFaye/AllTheFish/actions/runs/50887611088), 68/68).
- **Power-entry CT (C2) screen (2026-12-21):** `hardware/sp2-board/study/power_entry_ct.py` bounds the TPS22917 CT capacitor between inrush into the 101.4 µF (worst-case nominal + 20%) +3V3 capacitance and the ESP32-S3 CHIP_PU requirement (VDD ≥ 2.8 V for ≥ 50 µs before reset release, R1/C20 RC). 2.2 nF gives ≤ 106 mA bracketed inrush and 4.66 ms reset margin; 10 nF fails timing. 2.2 nF C0G/X7R ≥ 10 V is the provisional value; the schematic keeps `TBD` until the SP2 3.3 V source limit is measured.
- **MSD-4-A land pattern (2026-12-21):** project footprint `AllTheFish_SP2:SameSky_MSD-4-A` transcribed from Same Sky datasheet rev 1.02 page 3 (dimensions and derivation in `hardware/sp2-board/study/msd-4-a-land-pattern.json`, regression `test_msd4a_footprint.py`). Housing envelope and card travel (datasheet page 2) added 2026-12-22, courtyard covers lands and housing, assigned to schematic J2, and CI now loads it with KiCad `pcbnew.FootprintLoad` and compares it with the transcription. Cross-checked 2026-12-22 against Same Sky's STEP model: all 13 terminal feet lie inside the lands and the pegs match the holes. The model is committed under Same Sky's CAD data terms on the owner's instruction (`AllTheFish_SP2.3dshapes/Same_Sky_MSD-4-A.LICENSE.md`), linked from the footprint, and its KiCad placement is checked in CI by `validate_msd4a_step_registration.py`; first CI run on `d7dc04e` ([50946658533](https://github.com/HelaFaye/AllTheFish/actions/runs/50946658533)) passed with 0.000000 mm peg residual and 13/13 feet in their lands. Still to do: PCB placement, card-access clearance. Python regression verified in CI on `67212c4` (board [50892147796](https://github.com/HelaFaye/AllTheFish/actions/runs/50892147796), 78/78).
- **Preliminary mainboard placement (2026-12-22):** `hardware/sp2-board/AllTheFish_SP2_Mainboard.kicad_pcb`, generated by `mainboard/gen_mainboard_placement.py` in KiCad 9 `pcbnew`. Pro 2.0 outer outline, 4 layers, 2.0 mm, all 54 parts placed, J1/J2 at the Pro outer J2/J3 positions, nets assigned, unrouted. Antenna in a 6.5 × 6.5 mm no-ground corner per the Johanson evaluation board, feed toward ground (2026-12-22). Autorouting feasibility (Freerouting 1.9.0, 4 signal layers, no planes): 108/113 connections routed, no DRC violations on the routed scratch copy; see `mainboard/ROUTABILITY.md`. Inner planes added 2026-12-22 (GND on In1.Cu, +3V3 on In2.Cu); with them, signal routing leaves 4 connections and plane fan-out vias are still to do. DRC clean apart from unrouted connections; CI fails on new placement violations ([`cb2850e` run](https://github.com/HelaFaye/AllTheFish/actions/runs/50949582229)). Not for fabrication.
- **Component details (2026-12-22):** L1 set to 2.0 nH ±0.1 nH, ≥500 mA from Espressif's reference schematic. D1/D2/crystal candidates, decoupling differences and the still-unknown SP2 3.3 V current limit are in `hardware/sp2-board/study/component-selection.md`. SP2 power risk: 3.3 V passes through ferrite bead FIL22 (reported); ESP32-S3 TX peak is 340 mA per datasheet, ~370–440 mA with SD writes (derived). Cap TX power, avoid overlapping SD writes and TX, and measure on a DOL-001. Owner decision: no 5 V or 12 V supply; SP2 3.3 V only. Bulk capacitance adopted instead: C3/C4 = 2 × 470 µF polymer (7343-20), C2 = 47 nF, C20 = 10 µF; slower power-up (~179 ms rail + 100 ms reset) still to be checked against GameCube boot timing.
- **Daughterboard arc reserve (2026-12-22):** 2.0 mm top-edge keep-out above J2 (`SP2_BAY_ARC_RESERVE_PROVISIONAL`), made by moving three Pro stitching vias and rerouting one `SP2_3V3` stretch (length within 4 % of the Pro's). Outline unchanged until the arc is measured on a DOL-001. Daughterboard DRC now reports 6 findings; the extra J1.2 thermal comes from KiCad 9's zone refill.
- **Two-board assembly (2026-12-22):** `hardware/sp2-board/assembly/` builds a KiCad assembly view and runs an OpenCascade overlap check. Under the provisional mating transform the daughterboard occupies mainboard x 85.45–86.65, y 58.09–94.59; C3, U1 (ESP32-S3) and Y1 collide and must move (placement at `1f0b566`). The generic socket model puts the daughterboard edge 1.35 mm inside the mainboard; Samtec's 8.51 mm body height makes it rest on the board. See `assembly/README.md`. Derived geometry only.
- **Placement rework and notch rule (2026-12-22):** U1, Y1 and the RF network sit behind the daughterboard; parts may sit under the daughterboard top edge only inside a notch at least their maximum height + 0.2 mm deep (J1 under the Pro 0.5 mm step; C13 under a 0.6 mm notch at daughterboard x 92.90–94.95). Enforced by mainboard rule areas `DAUGHTERBOARD_EDGE_STRIP_*` and `test_parts_under_the_daughterboard_edge_sit_in_notches`. Routing pass: 3 unrouted signal connections with Freerouting once the strip keepouts (a KiCad export artifact) are dropped; see `mainboard/ROUTABILITY.md`.
- **Hold-up power path (2026-12-22):** daughterboard U101 (LM66100 input ideal diode, edge contact 1 = `SP2_3V3_RAW`), R101 33 Ω, bank C103–C108 (6 × 330 µF polymer, `SP2_BANK`) and U102 (LM66100) feeding `SP2_3V3`, which still enters the mainboard load switch at header pin 1. Mainboard C4 removed, CT 22 nF (~84 ms typical turn-on). Derived figures in `study/power-entry-ct.json`; component sources in `study/component-selection.md`. Unmeasured: SP2 source limit, inrush, bay clearance for the bank capacitors.
- **Daughterboard bulk and height (2026-12-22):** C101/C102 = 2 × 22 µF 0805 on raw `SP2_3V3`, front face (uncontrolled inrush, console rise rate unknown). Owner assumption: the SP2 panel fits the SD2SP2 Pro daughterboard's height, except the mainboard's own lower-right section under the microSD slot (Pro outer outline, already in the design), whose clearance is taken by the Pro cover.

**Next steps:** obtain exact female manufacturer datums; confirm the Pro-derived same-number mapping with an unpowered pin-to-pin continuity check on an assembled header/socket pair and orient the generic female STEP to it; acquire or create a licensed, scaled, validated DOL-001 lower-shell/slot envelope; build full-body assembly; then dimension independent support from real load cases and close DFM/DRC before physical testing.
> **Samtec drawing-source correction (2026-12-21 UTC):** Official SSW series print sheet 1 Figure 1 (-VS, double-row top view) defines the -D double-row top-view numbering (pin 01 lower row/rightmost; pin 02 upper row/rightmost). Sheet 2 Figure 4 is the optional -XX polarized-position feature. The selected MPN has no -XX; -K is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. The generic KiCad STEP orientation against the drawing and male-to-female pin correspondence remain unverified; see `common-mating-datum.json` and its regression test. This supersedes earlier Figure 3/sheet 3 statements.
>
> **Priority correction — Amphenol J2 model registration and pin-indexing limit (2026-12-21):** The previous render was withdrawn; the J2 2D footprint anchor `(77.160286, 116.25, 90°)`, pads and holes remain on-board. The STEP model offset is corrected to `(6.4, -8.89, 2.415)` in the embedded board instance and .pretty library. The KiCad export gate checks eight **bent THT tail-tip centres** against eight drilled-pad centres as an unordered 2×4 spatial grid. Exact validated run [50746388797](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797): **8/8, max XY residual 0.000000 mm**, artifact [17414945169](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797/artifacts/17414945169); 58 tests and 2/2 board jobs passed. This does **not** identify which unshrouded physical post is pin 1, prove pin-indexed electrical mapping or confirm odd/even mating-row polarity. The Amphenol drawing/STEP has no pin-numbered view; physical orientation is still an open gate. The mainboard footprint remains unplaced. The platform/QEMU run [50746388912](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388912) passed 4/4, but is emulator evidence only.
>
>

> **Latest validated design/code head — candidate mating-grid screen (2026-12-21):** `3b77384d922144fa76e19958cefcfd3798cf1b86` passed board [50751163508](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163508) (2/2, 60 tests) and platform/QEMU [50751163496](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496) (4/4). The new regression compares all eight generic Samtec aperture X/Z centres with the Amphenol post-grid set as an unordered pattern and checks only the candidate 5.84 mm aperture-plane separation. It does not prove pin-number correspondence or physical row polarity. Board artifact [17416666093](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163508/artifacts/17416666093); EXI [17416518440](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496/artifacts/17416518440); HW-747 [17416387109](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496/artifacts/17416387109). EXI passed 24/24 at 27 MHz and 24/24 at 1 MHz (virtual time); HW-747 QEMU passed flash/PSRAM/DMA checks. No physical qualification.
>
> **Superseded exact-head checkpoint at b4c4b35 (2026-12-21 UTC; replaced by the b671f8b checkpoint above):** PR #6 remains open, draft, unmerged and mergeable on `claude/sp2-board-design`; Issue #1 remains open. The latest source/data/test head is `b4c4b35d9432a4b12b7da4d32865f4d1dbad62bc`. It passed board workflow [50762216152](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216152) 2/2 with **64 tests**; artifact [17420478420](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216152/artifacts/17420478420). ERC: mainboard 0 errors/2 warnings; daughterboard 0 errors/1 warning. Five report-only DRC findings remain, with zero unconnected pads and zero footprint errors. The exact source/data/test-head platform workflow [50762216114](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114) passed **4/4**: both QEMU builds, HW-747 runtime and EXI emulation. EXI: 24/24 at 27 MHz and 24/24 at 1 MHz; HW-747 passed 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM and internal-DMA-heap checks. Artifacts: [SP2 EXI QEMU 17421311780](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17421311780), [HW-747 platform 17421196473](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17421196473), [EXI emulation 17420953953](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17420953953), [HW-747 QEMU 17420149089](https://github.com/HelaFaye/AllTheFish/actions/runs/50762216114/artifacts/17420149089). These are software/emulation results, not hardware qualification.
>
> **Exact-MPN CAD access status (2026-12-21):** no exact Samtec-native SSW-104-22-F-D-VS-K-TR housing model has been obtained. The DigiKey model page (ID 7892510) currently says no models are available for this part; Samtec's official route is email-gated; Ultra Librarian requires login; SnapMagic exposes the base non-TR variant only; Adom's exact-MPN package is generic KiCad socket geometry with package-fit skipped. No account, login, email, model request or supplier message was submitted; request checklist remains NOT SENT. See `common-mating-datum.json` and `samtec-ssw-smt-data-request.md`.
>
> **Connector-retention qualification boundary (2026-12-21):** Amphenol's selected header has no product-level retention feature; Rev E note 5's 2 lbf / 0.9 kg minimum is pin-to-housing retention before reflow. Samtec SSW sheet 1 note 10 specifies 1.5 lbf minimum contact pushout; its direction/test conditions are not provided in the reviewed drawing. Neither is a mating-pair withdrawal force or board-level retention rating. The simulation encodes both values independently and leaves assembly-level ratings unpublished; independent structural support is required. See `common-mating-datum.json`, `mating-interface-tolerance.json`, and `mechanical-support-concept.md`.
>
> **Samtec dimensional datum status (2026-12-21):** The sheet 1 Figure 1 8.51 mm side-profile reference and generic KiCad STEP 7.30 mm Z envelope differ by 1.21 mm numerically, but their endpoints are not reconciled. Treat this as an unresolved datum comparison, not a housing-height error or placement offset. Do not derive mainboard position from it.
>
> **Current connector authority (2026-12-20):** Use the exact SD2SP2 Pro 2.0 BOM pair as designed: Samtec `SSW-104-22-F-D-VS-K-TR` female on the horizontal mainboard and Amphenol `10129382-908002BLF` right-angle male on the vertical daughterboard. Mainboard schematic J1 uses Pro outer J2's stock footprint ID `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`; preserve the original 3 × 1 mm / 5.04 mm donor copper, pad numbering and orientation unchanged. Daughterboard J2 retains the Pro-derived male pad geometry and integrated Amphenol STEP model. Harwin/E-tec/Würth notes below are historical only. The donor lands differ from Samtec SSW-DVS Rev A's published 6.10 mm / 2.54 × 1.27 mm recommendation; record this as a variance, not as supplier approval. The owner explicitly directs use of the Pro pair and footprint as-is. No Samtec written-acceptance request or alternate-footprint decision is pending. Complete common placement/pin-1/mating-axis review, ordinary fabricator DFM/solderability, physical engagement/contact and independent retention checks before release. The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected MPN has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. No mainboard PCB placement/common 3D pose or physical mating qualification exists.
>
> **Historical pre-correction render checkpoint (2026-12-20; render withdrawn):** branch head `b464aea58c13f13e405cf5151a82062721c43e5b` passed board workflow [50738303459](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459) (2/2; 54 tests) and platform/QEMU [50738303496](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496) (4/4). Board artifact [17411925141](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459/artifacts/17411925141); EXI [17411457406](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496/artifacts/17411457406); HW-747 [17410639025](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496/artifacts/17410639025). EXI: 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz. HW-747 QEMU flash/PSRAM/DMA checks pass. These are emulation results only.
>
> **Prior daughterboard render:** withdrawn after review found the Amphenol 3D model offset was wrong. Do not reuse artifact 17411925141 for connector-placement presentation. The corrected STEP comes from artifact 17414945169 and passed the eight-post-to-pad registration gate.
>
> **Latest validated mechanical-interface continuation (2026-12-20):** Current source head at the completed validation is `39e033b22d1d06bca3902e1fab850332605bce76`. Board workflow [50737299734](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299734) passed 2/2 jobs with 54 tests; platform/QEMU [50737299728](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299728) passed 4/4, including 48/48 EXI reads and HW-747 flash/PSRAM/DMA smoke. Board artifact [17409859478](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299734/artifacts/17409859478); platform artifacts [17410109966](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299728/artifacts/17410109966) and [17410214783](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299728/artifacts/17410214783). QEMU results are not physical qualification.
>
> **Support direction:** daughterboard PCB source has zero NPTH holes; its eight THTs are connector pins. Study `hardware/sp2-board/study/mechanical-support-concept.md`: preferred architecture to investigate is a mainboard-anchored dielectric edge-capture bridge with two separated mainboard fasteners and no daughterboard holes. This remains concept-only, not dimensioned/placed/FEA/retention-tested. Exact Samtec housing, common datum, physical pin-row orientation and DOL-001 clearance still block placement. Keep Pro connector geometry unchanged. Samtec data request remains **NOT SENT**.
>
> **Historical parent-head validation (superseded by the exact-head checkpoint in PR #6):** branch claude/sp2-board-design, head bfbe982e8acbb5b9cbfd8dfd1302bcf0527a4fc1. Board workflow [50707020076](https://github.com/HelaFaye/AllTheFish/actions/runs/50707020076) passed both jobs, including the KiCad 9.0.9 schematic/netlist/ERC/render/report-only DRC job and validate-hw-747; artifact [17399180556](https://github.com/HelaFaye/AllTheFish/actions/runs/50707020076/artifacts/17399180556). Platform/QEMU workflow [50707020101](https://github.com/HelaFaye/AllTheFish/actions/runs/50707020101) passed all four jobs. ERC counts are mainboard 0 errors / 2 warnings and daughterboard 0 errors / 1 warning. Five report-only daughterboard DRC findings remain: two 0.25 mm J1 copper-to-edge clearances against 0.50 mm, one J2.2 contact-2 B.Cu thermal with one spoke vs two required, and two 0.60 mm silk labels vs 0.80 mm minimum. It reports 0 unconnected pads and 0 footprint errors. The QEMU baseline includes HW-747 memory smoke and 48/48 successful synthetic SP2 EXI two-phase reads; virtual turnaround is not physical timing. The present study/test commit must pass fresh exact-head Actions before being called validated. No fabrication or physical qualification is claimed.
>
> **MicroSD integration:** the mainboard schematic now uses the exact Pro BOM Same Sky `MSD-4-A` symbol: eight card contacts, separate normally-open card-detect switch (pin 9, `SD_CD_SW`, not routed to an MCU GPIO) and cover-ground terminal (pin 10, GND). The physical footprint is intentionally unassigned pending a dimension-checked manufacturer-drawing land pattern. Do not reuse the legacy Molex 105027-0001 footprint or Pro J3/C113206. The Murata `GRM158R61A226ME15D` / C3845593 bulk-cap candidate remains pending effective capacitance at 3.3 V, inrush and its mobile-devices-only application limitation. Pro U1's TI C7470 primary / Nexperia C12488 alternate is not reused because no same-role gate is needed in the 4-bit SDMMC design.
>
> The remainder of this file preserves chronological handoff notes. Older connector decisions are superseded by this current-status block and the newest connector/BOM audit sections.


> **Exact-head continuation and CI (2026-12-20):** PR #6 head `3f4d403d5f920891c78b8730960f60c264520354` passed board workflow [50736290419](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290419) (2/2; 53 tests) and platform workflow [50736290410](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290410) (4/4). Board artifact [17410012786](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290419/artifacts/17410012786); EXI artifact [17410197871](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290410/artifacts/17410197871); HW-747 artifact [17410797551](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290410/artifacts/17410797551). EXI passed 24/24 full-length reads at each of 27 MHz and 1 MHz. HW-747 QEMU passed flash, PSRAM and internal DMA heap checks. No physical qualification is implied.
>
> **Selected-finish / CAD provenance:** DigiKey's exact -TR MPN listing reports 3.00 µin mating gold; Samtec's catalog cycle statement is 100 cycles at 10 µin Au, so cycle life at the selected 3 µin finish remains unestablished. The public Adom exact-MPN page says its STEP is the generic KiCad stock socket model and that package-fit verification was skipped; do not treat it as MPN-specific Samtec housing CAD. The updated simulator reports both source classes separately. The Samtec request checklist remains **NOT SENT**.
>
> **SSW-SMT mechanical-data continuation (2026-12-20):** The SSW surface-mount catalog is the source for the family 0.145–0.250 in insertion interval and 0.10 mm maximum SMT lead coplanarity. Its 100-cycle claim is conditional on 10 µin gold and is not inherited by selected -F gold-flash contacts. PSS Rev B §1.1 defaults to through-hole mating; §§4.1.1–4.1.2 linear and §§4.2.1–4.2.2 angular alignment figures are not SSW-SMT acceptance limits, while the linear figures additionally require one half to float. PSS §4.8 generic standoff guidance does not define retention for the orthogonal boards. The MPN-specific Samtec CAD is still gated by an authorized email/customer-support flow and has not been acquired. A scoped technical-data request checklist exists at hardware/sp2-board/study/samtec-ssw-smt-data-request.md and has **not been sent**; it does not seek land-pattern acceptance/change. Keep the Pro lands unchanged, mainboard footprint unplaced, and independent retention/physical mating gates open. The analytic interval is unchanged and conditional only.
>


**Date:** 2026-12-20  
**Repository:** [HelaFaye/AllTheFish](https://github.com/HelaFaye/AllTheFish)  
**Target prototype:** ESP32-S3 SuperMini HW-747 V0.0.2, SoC ESP32-S3FH4R2  
**Stage:** PRs #2–#5 merged into `main`; HW-747 Phase A evidence tooling and the default-off one-shot SPI2/SPI3 harness are integrated. A separate preliminary unified-slave SP2 board concept, mechanical envelope and un-frozen schematic are on `claude/sp2-board-design`. Physical HW-747/SP2 identification, power, SPI timing and RF qualification remain open; no schematic/PCB is released or physically validated  
**Integrated PRs:** [#2 — GPIO resources and SPI slave constraints](https://github.com/HelaFaye/AllTheFish/pull/2), [#3 — one-shot SPI capture result scope](https://github.com/HelaFaye/AllTheFish/pull/3), [#4 — capture-profile status separation](https://github.com/HelaFaye/AllTheFish/pull/4), and [#5 — repository guidance correction](https://github.com/HelaFaye/AllTheFish/pull/5) — merged  
**Primary tracking issue:** [#1 — P0 interface and power blockers](https://github.com/HelaFaye/AllTheFish/issues/1)

This handoff is intended to let the next engineer continue without relying on chat history. Treat it as the current source of project direction. The initial supplied handoff is not authoritative where it conflicts with this document or cited sources.

> **Direction change, 2026-12-15.** The owner chose the unified-slave architecture from a second supplied handoff (*Unified ESP32-S3 SD Storage & Wireless BBA Bridge via GameCube SP2*): the ESP32-S3 is the only device on SP2, with the microSD card behind it on SDMMC and Wi-Fi BBA emulation. They also chose a bare ESP32-S3FH4R2 with a chip antenna, the HW-747's chip. A module was chosen first but cannot fit SD2SP2's outline, which is the board's fit: components on the inside face only, and no vias within 3.75 mm of the inserting edge. Board design starts in [board-design.md](board-design.md), with KiCad sources in `hardware/sp2-board/`. That makes the SD-safe sideband work (§4.2 below) historical for this board; G5 and G7 in [PLAN.md](PLAN.md) are redefined accordingly. Open P0 items: SP2 3.3 V capacity, ESP32-S3 slave output timing at the EXI clock, and the board's own RF design (no module certification). Swiss's source shows SP2 is EXI channel 2, device 0 (the handoff's channel 0, device 2 is SP1), with no interrupt, so the protocol must poll. A preliminary schematic is in board-design.md §8. qemu_esp32 now models the GP-SPI slave and an EXI host (its patch 0044, after this repository's pin) for emulated protocol tests.


## Historical pre-merge continuation checkpoint — 2026-12-19 (superseded by current status block above)

> The connector candidate disposition in this dated snapshot is obsolete. Harwin/E-tec/Würth are historical only. The current Pro 2.0 Samtec/Amphenol BOM pair, footprint assignment, land/mating datums and validation status are defined in the current-status block at the top of this handoff and in the later 2026-12-20 addenda. Do not act on the old 'No connector is selected' bullet below.

**Repository state:** `HelaFaye/AllTheFish`, branch `claude/sp2-board-design`, PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6), exact head `375dba1b501d7fff62a2870bfca6bc167db945b6`. Live `main` is `7ce9eec9867897593d200c3f645c908695ae2f5c`; comparison is 216 ahead / 0 behind. The PR has 37 changed files, is open/draft/mergeable, and is the only open PR. No independent review/approval, inline review threads or PR comments exist. Preserve the working tree and do not merge or mark ready until the independent review/scope gate is met.

### Exact-head validation

- The previous exact-tip board workflow [50564813877](https://github.com/HelaFaye/AllTheFish/actions/runs/50564813877) passed both jobs on `721b05cd`; the previous platform workflow [50564813853](https://github.com/HelaFaye/AllTheFish/actions/runs/50564813853) passed all four jobs on that same documentation-only tip.
- Current functional/test head is `2188c9ddf661485d26a8ae414a026fd401650805`, which adds a source-contract test for the provisional Samtec/Amphenol candidate geometry and null footprint assignments. Five later commits only update docs. New-head board workflow [50568896959](https://github.com/HelaFaye/AllTheFish/actions/runs/50568896959) and platform workflow [50568896983](https://github.com/HelaFaye/AllTheFish/actions/runs/50568896983) are in progress; do not claim the added test passed until the board run completes. The prior board run [50564078848](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078848) recorded 22 HW-747/Phase-A structural and 22 SP2 schematic/reference tests, 33 nets / 143 pins on the mainboard and 8 nets / 16 pins on the daughterboard. Mainboard ERC remains 0 errors / 2 report-only symbol-library mismatches (Y1 and J2); daughterboard ERC is 0/0. Both sheets render PDF/SVG.
- Platform run [50564078663](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663) passed the four QEMU/build/runtime jobs and the 48-read SP2 EXI synthetic test (24 at 27 MHz, 24 at 1 MHz). HW-747 default QEMU image boot/memory smoke passed. The opt-in capture image was compiled/linked but not booted. These are software/emulation checks, not physical hardware/EXI timing, RF or DMA qualification.

### Connector candidate disposition

The required geometry is a right-angle male 2×4 on the vertical daughterboard and a side-entry female 2×4 on the horizontal mainboard. The female apertures must face the Amphenol male posts arriving parallel to the mainboard plane; a right-angle SMT termination does not itself establish side-entry.

- **First evaluation candidate: Harwin M20-7920442R.** Exact 4+4 (8-contact), double-row, right-angle/horizontal SMT female. Harwin lists Side Entry, 2.54 mm pitch and a 0.64 mm square mating pin. Manufacturer-recommended PCB layout: 5.50 mm pad-row spacing, 2.54 mm pitch along rows, 2.00 × 1.00 mm typical pads. Product page: 10.41 × 15.40 × 5.00 mm overall; 5.00 mm height above PCB. Drawing: 1.96 N max insertion and 0.29 N min withdrawal per contact; 300 mating operations for gold-contact parts. Harwin product page provides TraceParts/Supplyframe CAD access. This is the strongest documented form-factor match to evaluate first, **not selected/approved**.
- **Tolerance gate:** Harwin specifies a 0.64 mm square mating-pin size but does not publish the full allowable pin tolerance range. Amphenol 10129382-908002BLF is 0.025 ± 0.001 in square (about 0.6096–0.6604 mm). Obtain written Harwin confirmation for that exact Amphenol post or perform tolerance-spanning tests. Verify the Amphenol 5.84 mm post projection against Harwin's usable engagement/hard stop. The 7.84 N M20 series contact-retention specification is contact-to-housing retention, not mated-pair withdrawal.
- **Secondary candidate: E-tec BS2-008-R390-55.** Eight-contact dual-row 2.54 mm SMT side-entry; drawing says 0.64 mm square pins, but E-tec does not publish the allowed socket pin tolerance. Pad-row spacing 13.00 mm; 6.10 mm above-board height / 12.00 mm overall depth. Same tolerance proof required. Source reference placement at Pro J2 center: X-axis row arrangement overlaps nearby U1 courtyard by 0.433 × 3.400 mm; rotating the 13 mm pad-row axis 90° clears U1 by 1.317 mm in X and leaves 3.820 mm to upper straight edge. This is 2D only, not DRC or 3D fit.
- **Secondary candidate: Würth WR-PHD 610108249221.** Eight-position double-row right-angle SMT socket; manufacturer mating cross-section shows side-entry; 2.54 mm contact pitch, two Ø1.40 mm mounting holes, 8.50 ± 0.20 mm housing height, 10.66 mm length; official STEP/IGES available. The datasheet does not state an accepted male square-pin size/tolerance; its 0.64 × 0.4 ± 0.08 profile callout is not pin acceptance. Obtain Würth confirmation or test.
- **Rejected for orientation:** Pro BOM-listed Samtec SSW -VS is top-entry; SSW -D-RA bends tails but retains top-facing apertures. Neither is demonstrated as side-entry in this perpendicular board geometry.
- **No connector is selected:** all physical part selections and footprint assignments remain false/unset. Do not reuse the Pro 2.0 generic outer J2 footprint (5.04 mm pad-row spacing). Obtain Harwin CAD first, use its 5.50 mm vendor land pattern, check body/board/component clearance, mating depth, insertion/withdrawal force, contact resistance/cycle life, and an independent structural load path before footprint or placement approval.


### Merge and release gates

1. Obtain an independent technical review and explicit acceptance of PR #6 as a preliminary engineering/software baseline. No approval exists yet.
2. Address review feedback and rerun board/platform checks on any resulting code change.
3. Merge only with the preliminary scope stated explicitly; do not close Issue #1.
4. Keep fabrication/hardware release blocked by unresolved connector mating/retention, DOL-001 and reserved-arc clearance, SP2 source/inrush, real EXI electrical timing/bus contention, RF, SDMMC, power/reset/fault behavior and Swiss integration. No routed AllTheFish daughterboard PCB or PCB DRC exists.

Next code-side task: preserve the candidate-only connector record and tests; no connector footprint assignment or fabricated geometry should be inferred from the present evidence.

## Current continuation checkpoint — 2026-12-19

The preliminary SP2 board concept remains in AllTheFish PR #6 and is not fabrication-ready.
Corrected-head board validation [50514586664](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586664)
passed: 223 stock symbol libraries and 155 footprint libraries were configured, all 4 symbol and
10 footprint nicknames resolved, and exported netlist validation matched 33 nets / 143 pins.
ERC has 0 errors and 2 retained `lib_symbol_mismatch` warnings (Y1
`Device:Crystal_GND24`, J2 `Connector:Micro_SD_Card`). Artifact
[17320612997](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586664/artifacts/17320612997)
contains the report/netlist and A3 PDF/SVG; do not suppress or auto-update those symbols without
review. The PDF is one-page A3 and has no visible clipping; it remains PRELIMINARY. The PCB is an
unrouted mechanical placement study, not a fabricated/routed board.

Corrected-head platform validation [50514586619](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586619)
passed all four jobs: both QEMU builds, HW-747 boot/memory smoke and ESP-IDF v6.1.1 SP2 runtime.
The SP2 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, all successful through
status `a7f11700`, using the existing pin `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`.
The earlier run [50512963143](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963143)
also passed on the pre-parser-fix branch; its artifact packaging logged four non-blocking
unsupported-entry warnings. These results are emulation/software evidence only.

Upstream QEMU stack:
- [PR #6](https://github.com/HelaFaye/qemu_esp32/pull/6): open, non-draft, mergeable, ready for
  review; GP-SPI slave/EXI-host patch/build/qtest and firmware checks previously passed.
- [PR #7](https://github.com/HelaFaye/qemu_esp32/pull/7): open, non-draft, mergeable, stacked on
  #6. Linked GDMA descriptor and pending-reset/re-arm qtests passed in
  [50516495342](https://github.com/HelaFaye/qemu_esp32/actions/runs/50516495342).
- [PR #8](https://github.com/HelaFaye/qemu_esp32/pull/8): open, draft, mergeable, stacked on #7.
  GPIO matrix peripheral input routing code commit `4e1e37b` passed patch application, QEMU build
  and all configured QTests in [50529153897](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529153897).
  The new `/xtensa/esp32s3/gpio/peripheral_input_matrix` case passed, as did all five EXI-host
  tests. The same patch/build/QTest workflow passed on documentation head `d6479179` in
  [50529397605](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529397605).
  The latest PR #8 documentation head is `9b0ae3df95801ab3ef40963e6906ac2cec423ae1`; fresh
  patch/build [50530153855](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530153855),
  secondary Espressif build [50530148442](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148442),
  firmware [50530148427](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148427) and legacy
  ESP-IDF [50530148448](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148448) checks are
  active. Keep #8 draft until the exact-head runs finish and are reviewed.


Keep `firmware/sp2-exi/qemu_esp32.commit` unchanged at
`4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8` until QEMU PR #6 is merged and the exact merge SHA
passes the AllTheFish ESP-IDF v6.1.1 SP2 fixture. Then retarget and revalidate PR #7 on master,
merge it, and finally retarget/revalidate PR #8. No merges or pin changes have been made in this
continuation; active and older non-superseded CI jobs were not cancelled.

No physical EXI timing, power/inrush, RF, connector fit, routed PCB, Swiss compatibility or
fabrication qualification is established by any of these tests.


---

## 1. Project objective

AllTheFish is an experimental GameCube Serial Port 2 (SP2) expansion concept. The proposed system combines:

1. A single ESP32-S3FH4R2 operating as the SPI/EXI slave on GameCube SP2 and exposing a framed command interface.
2. A microSD card behind the ESP32-S3 on its own 4-bit SDMMC bus, with Wi-Fi BBA emulation also carried over SP2.
3. An optional downstream I2SPI v3 chain.

This unified-slave design is not a stock SD2SP2 device. Stock Swiss compatibility is not claimed; the board requires a Swiss device handler. The earlier direct-card-on-SP2 and SD-safe sideband proposal is historical for this architecture.

The immediate objective is **not** to build the complete device. It is to prove the electrical interfaces and control transport, then build a minimal ESP32-S3 prototype that demonstrates independent data and control handling. Do not start production PCB layout while the P0 blockers remain open.

Engineering rules:

- Keep source facts, calculations, proposals and bench measurements distinct.
- Do not invent pin assignments, voltage/current limits or timings.
- Preserve SD-card and I2SPI protocol semantics.
- Every electrical claim must have either a datasheet/schematic source or a documented measurement.
- A QEMU or host-side test is not hardware validation.
- Safe reset and fault state: all chip selects inactive, no push-pull bus contention, downstream node controllers not unintentionally depowered.

## 2. Repository state and existing artifacts

The initial board-inventory baseline was established on main at `499e2e6`. PR #2 merged on 2026-12-02 with history-preserving merge commit [`a68bf983bd7ab96f76351f82d16f35c907c8093d`](https://github.com/HelaFaye/AllTheFish/commit/a68bf983bd7ab96f76351f82d16f35c907c8093d); its merged head was `fd895cb3918f92329ffea314a2b449d9a924dbb9` and contained 31 changed files. The merge integrated the HW-747 GPIO assessment, schema-v2 Phase A qualification record/validator, pinned ESP-IDF/QEMU platform target, non-executing SPI-slave API probe and Kconfig-default-off one-shot SPI2/SPI3 controlled-master harness. Issue #1 remains open; its physical, SP2/OOB/power and EXI/Swiss blockers were not closed by the software merge.

The current engineering workspace contains:

| Path | Purpose |
|---|---|
| `README.md` | Project scope, current status, references and engineering principles |
| `docs/engineering/initial-audit.md` | Audit of the original v1.0 handoff; records interface/protocol/power blockers |
| `docs/engineering/prototype-platform.md` | HW-747 V0.0.2 platform facts, pad inventory, memory and GPIO caveats |
| `docs/engineering/gpio-resource-assessment.md` | ESP32-S3 GPIO matrix/IO-MUX capabilities, board-level pin penalties, and SPI slave driver constraints |
| `docs/engineering/spi-capture-architecture.md` | Proposed dual-direction capture: SPI2 RX records MOSI while SPI3 samples a passive tap of SPI2 MISO |
| `docs/engineering/PLAN.md` | Sequenced engineering gates and conditions that block PCB work |
| `docs/engineering/PROGRESS.md` | Timestamped repository checkpoint, evidence, changes and unresolved work |
| `firmware/hw747-platform/` | Minimal ESP-IDF 6.1.1 platform smoke target; flash/PSRAM and internal DMA-capable heap allocation checks |
| `firmware/hw747-platform/esp-idf.commit` | Exact ESP-IDF release commit pin |
| `firmware/hw747-platform/qemu_esp32.commit` | Exact qemu_esp32 revision used by the platform boot test |
| `firmware/hw747-platform/main/spi_slave_api_compile_probe.c` | Compile/link-only ESP-IDF SPI2/SPI3 slave API and candidate-structure guard; runtime is deliberately not executed |
| `.github/workflows/platform-bringup.yml` | Separate firmware build + QEMU boot workflow; distinct from fast inventory validation |
| `hardware/boards/hw-747-v0.0.2/pinout.json` | Canonical structured board pin inventory |
| `tools/validate_hw747_pinout.py` | Validates the pin inventory and both underside viewing conventions |
| `.github/workflows/validate-board.yml` | Runs the board pin inventory validator in CI |

**Historical baseline CI on prior PR head `121fa8a` (superseded by the latest continuation below):**

- [Board inventory run 46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599) passed `validate-hw-747`.
- [Platform qualification run 46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043) passed both `build-qemu` and `hw747-platform` jobs. The existing workflow ran four UART marker unit tests; verified the immutable ESP-IDF v6.1.1 source pin; built/linked the firmware; found `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free` in the final ELF; validated the standalone UART marker; and booted the merged image on the pinned `esp32s3-supermini` QEMU model.
- The retained [qualification artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492) contains 12 regular files: final ELF, 4 MiB merged flash image, symbol listing, `idf.py`/GCC/NM versions, sdkconfig and serial/QEMU logs. UART reports 4 MiB flash image/physical capacity, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM pattern tests, and a passing 16 KiB internal DMA-capable heap allocation/read/write smoke test. The exact marker is `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED`; no SPI controller is initialized or exercised.
- The SPI API marker was verified as a complete UART line. The four tests accept exact LF/CRLF records and reject prefixed/suffixed substrings.
- The QMP Unix socket left by pinned qemu_esp32 is removed by `check_qemu.py` cleanup. [Follow-up run 46963979287](https://github.com/HelaFaye/AllTheFish/actions/runs/46963979287) passed with 12 regular artifact files and no unsupported-entry warning.
- GitHub Actions dependencies are pinned to Node 24-native action releases by full commit SHA. The migration was verified on the latest head in run `46964902043`; the job logs have no Node 20 deprecation warning.
- The QEMU UART log still emits `rtcinit: o_code calibration fail`, then completes startup and memory qualification. Preserve this as a simulator warning; it is not physical-board evidence.

Treat it as platform startup/memory evidence only.

Run locally after any board inventory change:

```sh
python tools/validate_hw747_pinout.py
```

The validator checks data consistency only. It does not prove copper connectivity, voltage/current capability, charger behavior, or electrical safety.

### GitHub tracking

Issue [#1](https://github.com/HelaFaye/AllTheFish/issues/1) is the P0 blocker tracker. The active design is the unified-slave SP2 architecture: retain blockers for physical connector orientation, SP2 power/inrush, ESP32-S3 EXI timing and protocol, SDMMC/storage, RF, I2SPI power domains, physical HW-747 qualification and Swiss integration. The old direct-SD/OOB sideband proposal is historical and is not an active requirement. Keep the issue open until the active gates have evidence-backed dispositions. The plan and progress log are maintained separately; update them whenever a gate changes.

A minimal platform-only ESP-IDF target exists for the separate HW-747 prototype. A synthetic SPI-slave/EXI emulator fixture now exists under `firmware/sp2-exi/`, but it is not production firmware or a finalized wire protocol. The SP2 schematic and mechanical envelope remain preliminary; no routed PCB, physical connector/power/timing/RF measurements, or actual GameCube/Swiss integration have been qualified.

## 3. Prototype hardware facts

### 3.1 Board identity and memory

Prototype board: **ESP32-S3 SuperMini HW-747 V0.0.2**.

SoC: **ESP32-S3FH4R2**.

Integrated memory, per Espressif:
- 4 MB in-package Quad-SPI flash.
- 2 MB in-package Quad-SPI PSRAM.

Do not describe this as 4 MB PSRAM. Do not configure OPI/Octal PSRAM. Enable QSPI PSRAM in the selected framework and verify it at runtime. Some default development-board profiles leave PSRAM disabled.

References:
- [Espressif ESP32-S3 datasheet](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf)
- [Espressif ESP32-S3 hardware design guidelines — in-package flash/PSRAM](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [ESP32-S3 Super Mini board reference](https://www.espboards.dev/esp32/esp32-s3-super-mini/)

### 3.2 Physical board pin inventory

The canonical map lives in `hardware/boards/hw-747-v0.0.2/pinout.json`. Do not reproduce it independently in code or documents.

Outer castellated pads (component-side view, USB-C at top):

| Left, top → bottom | Right, top → bottom |
|---|---|
| TX / GPIO43 | 5V |
| RX / GPIO44 | GND |
| GPIO1 | 3V3 |
| GPIO2 | GPIO13 |
| GPIO3 | GPIO12 |
| GPIO4 | GPIO11 |
| GPIO5 | GPIO10 |
| GPIO6 | GPIO9 |
| GPIO7 | GPIO8 |

Underside solder pads (back-view, USB-C at top):

| Left inner, top → bottom | Middle, top → bottom | Right inner, top → bottom |
|---|---|---|
| 34 | 38 | 48 |
| 33 | 37 | 47 |
| 21 | 36 | 46 |
| 18 | 35 | 45 |
| 17 |  | 42 |
| 16 |  | 41 |
| 15 |  | 40 |
| 14 |  | 39 |

That is 18 outer pads (15 GPIO plus 5V/GND/3V3) and 20 underside GPIO pads, or 35 unique exposed GPIOs.

**Viewing convention:** when viewed through the board from the component side, looking down with USB-C at top, the underside columns mirror horizontally. The middle column stays in the middle. The machine-readable pinout records both views and CI checks the mirror transform.

### 3.3 Board connections and cautions

- BOOT button: GPIO0 (not an external header pin).
- Reset: EN.
- Native USB: GPIO19 D− and GPIO20 D+ directly to USB-C; not broken out to header pads.
- UART0: GPIO43 TX / GPIO44 RX. GPIO43/UART0_TX is a **3.3 V CMOS logic output**, not 5 V logic. GPIO44/RX is also a 3.3 V-domain input and is **not 5 V tolerant**. The adjacent 5V header is a separate power connection and does not change UART logic levels. Use a 3.3 V UART adapter/receiver; level-shift any 5 V logic UART; never connect a 5 V TTL adapter directly to GPIO44/RX. Reusing GPIO43/44 loses or complicates UART console and serial-download access.
- Onboard WS2812: GPIO48. Treat it as a high-penalty candidate, not a hard exclusion; reclaim it only after LED operation is disabled, isolated, or intentionally shared and the board loading is understood.
- Strapping pins: GPIO0, GPIO3, GPIO45, GPIO46. Preserve reset-time levels. GPIO46 is input/output-capable according to the ESP32-S3 datasheet; it is not input-only. GPIO45 participates in VDD_SPI voltage selection.
- GPIO39–GPIO42 are the default external JTAG pins. Keep them available if external JTAG debug is required.
- B+ and B− are the battery terminal pads on the underside.
- The top-right BAT marking is **not to be treated as a standalone battery terminal**. Board reference material describes a charge-current selection/BOOST jumper (approx. 100 mA to 300 mA for cells above 500 mAh); the user reports a BAT marking in this location on the physical board. Verify continuity with a multimeter before soldering or bridging it. Confirm the exact charger IC marking and its datasheet before relying on its behavior.
- Do not infer 5V/3V3 current limits from the header labels. Measure the board power path and identify the regulator and charger.

### 3.4 Memory pins and SPI mux facts

For FH4R2's in-package Quad-SPI flash/PSRAM:

- GPIO33–GPIO37 are **not** consumed by the in-package Quad-SPI PSRAM. They remain usable unless an off-package Octal-SPI memory device is added.
- Octal memory variants such as ESP32-S3R8/R16V do consume GPIO33–GPIO37 for DQ4–DQ7 and DQS; this does not apply to this FH4R2.
- GPIO26–GPIO32 are memory-interface GPIOs and are not exposed on the HW-747 board.
- GPIO9–GPIO14 are exposed and have alternate IO-MUX functions for general-purpose SPI2/FSPI: GPIO9=FSPIHD, 10=FSPICS0, 11=FSPID, 12=FSPICLK, 13=FSPIQ, 14=FSPIWP. Those labels do not mean they are automatically consumed by the FH4R2's in-package Quad-SPI memory.

The official Espressif schematic checklist is the deciding source for FH4R2 package-memory allocation, not generic SuperMini pinout libraries that collapse QSPI and OPI cases.

## 4. Initial source-backed findings

### 4.1 SP2 connector map

The supplied handoff's SP2 pin table is wrong. Cross-check the SD2SP2 symbol, netlist, schematic export and PCB footprint:

| SP2 contact | SD2SP2 signal | SD2SP2 connection |
|---:|---|---|
| 1 | +3.3 | microSD VDD |
| 2 | GND | Ground |
| 3 | INT | microSD DAT2 |
| 4 | CLK | microSD CLK |
| 5 | DO | microSD CMD |
| 6 | DI | microSD DAT0 |
| 7 | CS | microSD DAT3/CD |
| 8 | GND | Ground |

Sources:
- [SD2SP2 V1.2a schematic export](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.xml)
- [SD2SP2 V1.2a netlist](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.net)
- [SD2SP2 V1.2a KiCad PCB](https://github.com/citrus3000psi/SD2SP2/blob/master/V1.2a/gc_sp2.kicad_pcb)
- [SD2SP2 repository](https://github.com/citrus3000psi/SD2SP2)

The reference edge footprint alternates copper sides. Do not rely on the pin table alone: confirm actual connector insertion orientation, view side, pad order, board thickness, bevel/chamfer and dimensions using the physical SP2 connector and reference PCB. SD2SP2 documents a 1.2 mm board and ENIG as its manufacturing precedent; confirm connector tolerances before adopting those values.

### 4.2 Proposed OOB frame is rejected

The handoff's `A5 5A 5C 03` preamble is not proven SD-safe. SD SPI command-start bytes use the `01xxxxxx` pattern. `0x5A` and `0x5C` fall in that range (CMD26 and CMD28 command-byte values). Making only the first byte look like an ignored/stuff byte does not prevent later bytes being consumed by a selected SD card's command parser.

Do not implement or test this proposed preamble against a console/card as a safe protocol.

The SP2 contact named INT is tied to microSD DAT2 in the SD2SP2 reference. Do not assume it is a free sideband pin. Determine card state, host behavior, electrical levels, and whether DAT2 is driven/biased during initialization and SPI operation before assigning any new use.

Preferred investigation order:
1. Explore whether an independent sideband or hardware isolation/gating method is possible.
2. If proposing byte framing, prove safety for every parser state, packet alignment, truncation, reset, error and retry case against an SD card model.
3. Test on multiple real cards and an instrumented GameCube host only after the model and electrical isolation pass.
4. Never disturb stock SD2SP2 transactions just to deliver an AllTheFish control packet.

### 4.3 I2SPI v3 power model

The supplied I2SPI v3 design distinguishes node-MCU supply from the local switched sensor rail:

- RJ45 VBUS keeps each node controller powered so it can receive I2C commands and answer discovery.
- The node switches its own sensor rail via its high-side sensor-power FET.
- `POWER_ALL (0x03)`, `SET_SENSOR_POWER (0x12)` and `SET_SENSOR_RESET (0x13)` control sensor power/reset; they are not a substitute for powering the node MCU itself.

Do not put the node-controller VBUS behind a gate that is OFF during I2C discovery. Keep optional whole-chain isolation, node MCU VBUS, and sensor rails as separate domains.

Normative references:
- [I2SPI v3 specification](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/docs/I2SPI.md)
- [Shared I2SPI v3 command header](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/src/sensorinterface/ATTinyCSProtocol.h)

### 4.4 I2SPI identify semantics

I2SPI v3 defines `0x20 IDENTIFY`. The host writes the normal three-byte frame; the selected node then answers a separate four-byte I2C read containing magic `0x5C`, protocol version `0x03`, compiled node ID and status.

The handoff's proposed `0x21 IDENTIFY_READ` is not present in the referenced v3 header. Do not present it as an existing v3 operation. If AllTheFish needs a GameCube-facing adapter command, specify it as an AllTheFish transport operation; keep the downstream I2SPI node protocol unchanged unless there is a deliberate, versioned change.

### 4.5 Power reservoir calculation is wrong

The handoff calculates 100 µF droop as 175 mV for a 350 mA, 500 µs load pulse. The ideal capacitor calculation is:

```
ΔV = I × Δt / C
   = 0.35 A × 500 µs / 100 µF
   = 1.75 V
```

That is ten times the stated droop. 1 mF would produce 175 mV ideal droop for those same inputs, before ESR/ESL/source impedance. Rebuild the rail budget from measured current waveforms, source impedance, regulator transient response, inrush and brownout thresholds. Do not select capacitors from the original calculation.

### 4.6 ESP-IDF SPI slave callbacks

ESP-IDF SPI slave transaction callbacks execute in interrupt context. Callback code must remain short and ISR-safe. Do not perform blocking I2C forwarding or arbitrary protocol dispatch from the callback. Use the callback to capture minimal metadata and notify a high-priority task; let a task validate and route complete transactions.

References:
- [ESP-IDF SPI Slave Driver, ESP32-S3](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/spi_slave.html)

### 4.7 Fixed eight-byte snooper descriptor not qualified

The handoff assumes an eight-byte SPI3 DMA descriptor can observe a transaction of any length. That assumption is unproven and unsafe as a length-detection strategy. ESP-IDF documents that if the host clocks beyond the configured descriptor length, `trans_len` is set to the descriptor's configured `length`, not the actual wire length. Use a descriptor larger than the maximum expected transaction and capture CS/SCK independently with a logic analyzer; software descriptor length alone cannot prove where an overrun ended. Test short and long transactions, exact-capacity and overrun cases while CS remains asserted, back-to-back transfers, clock pauses, queue starvation and reset. Also decide whether SPI3 must observe only host MOSI or both bus directions: a standard SPI slave RX path does not also capture the SPI2 slave's MISO output.

### 4.8 GameCube EXI / libogc / Swiss

Current public devkitPro libogc source implements `EXI_Imm`, `EXI_ImmEx`, `EXI_Dma` and `EXI_Transfer`. Generic API source does not show an explicit channel-2 reject in `EXI_Dma`; `EXI_Transfer` performs 32-byte DMA alignment and cache maintenance for suitably large transfers.

This does not prove the exact target toolchain, physical SP2 behavior, transfer timing, lock semantics or game coexistence. The current Swiss `cube/swiss/source/exi.c` helper uses immediate transactions in up-to-four-byte chunks; keep Swiss's internal helper distinct from the generic libogc DMA API.

Sources:
- [devkitPro libogc exi.c](https://github.com/devkitPro/libogc/blob/master/libogc/exi.c)
- [devkitPro libogc exi.h](https://github.com/devkitPro/libogc/blob/master/gc/ogc/exi.h)
- [Swiss EXI source](https://github.com/Extrems/Swiss/blob/master/cube/swiss/source/exi.c)

The original handoff's illustrative API spellings `EXIDma`, `EXILock`, `EXISelect` do not match current public libogc naming unless the engineer introduces wrappers or targets a different library version.

## 5. Ordered engineering plan

Follow this order. Do not skip ahead to PCB layout.

### Phase A — confirm the physical prototype

1. Clone the repo and run the board pinout validator.
2. Photograph the actual HW-747 V0.0.2 front and back with USB-C orientation visible.
3. Confirm continuity of outer and underside GPIO pads against `pinout.json`; record any differences as a new board revision or inventory correction.
4. With no battery connected, use a multimeter to determine what the top-side BAT marking connects to. Do not bridge it.
5. Identify and photograph the charger IC marking. Find its datasheet and confirm charge-current programming and battery path.
6. Identify the 5V input, 3V3 regulator output and ground planes. Measure no-load voltages and regulator temperature under a known safe test load.
7. Record any board-level connections to GPIO48 (WS2812), BOOT/EN, native USB, UART0, and JTAG pads.
8. Record measured supply current at idle, Wi-Fi/BLE radio activity, PSRAM use and SPI stress.

Deliverables: measurement sheet, annotated board photos, charger datasheet and any corrections to `pinout.json`.

### Phase B — toolchain and memory qualification

1. Use the pinned ESP-IDF v6.1.1 release, target commit 051e4c4eb20346e043cdd47bc388fde75ff8af63, verified from Espressif's signed release tag. CI pins `espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91`, sources `$IDF_PATH/export.sh` and checks the source commit. The pinned v6.1.1 manifest names the Xtensa tools `xtensa-esp-elf-gcc` and `xtensa-esp-elf-nm`.
2. The initial target is firmware/hw747-platform. It enables 4 MiB flash and Quad-SPI PSRAM (2 MiB expected, 40 MHz initial setting, auto-detected device type).
3. Runtime output records chip revision, CPU count/frequency, reset reason, flash image/physical sizes, PSRAM size, internal DMA-capable free heap, minimum free heap and read/write test results for 4 KiB, 64 KiB and 256 KiB PSRAM allocations.
4. Build it with:
   ```sh
   idf.py -C firmware/hw747-platform set-target esp32s3
   idf.py -C firmware/hw747-platform build
   ```
5. The separate platform-bringup.yml workflow builds patched QEMU from the pinned qemu_esp32 commit and boots the real merged firmware image on its esp32s3-supermini model.
6. QEMU limitation: at qemu_esp32 commit 47327463992ef6c4ba9dcc6154a21c6148a943ff, the ESP32-S3 GP-SPI2/3 model is master-only. In patch 0002-esp32s3-GP-SPI2-3-masters-with-GDMA-pin-link-to-wire.patch, the A_CMD handler checks the slave-mode bit, logs slave mode with LOG_UNIMP, and returns. QEMU therefore cannot qualify SPI slave DMA, CS timing, MISO behavior or the dual-controller receive tap.
7. The QEMU SuperMini model checks the SoC/firmware/memory software path; it is not the exact HW-747 electrical netlist. The successful run reported 4,194,304-byte flash image and physical flash, 2,097,152-byte PSRAM, chip revision 0, two cores, 160 MHz CPU frequency, reset reason 1, 386,624 bytes free internal DMA heap and 2,210,840 bytes minimum free heap. The 4 KiB, 64 KiB and 256 KiB PSRAM pattern tests and 16 KiB internal DMA-heap allocation/read-write smoke test passed. The internal DMA-heap test is not an actual DMA transfer. QEMU emitted `rtcinit: o_code calibration fail` but continued to `PLATFORM_QUALIFICATION_PASS`; retain this as a simulator warning, not a hardware conclusion. Native USB ROM-download recovery, USB wiring, straps and all power/board measurements remain physical gates.

The QEMU software subgate passes, but the physical portion of Phase B remains open until the actual HW-747 demonstrates repeatable flash/PSRAM startup, USB Serial/JTAG connection, ROM-download recovery and reset/strap behavior. Do not begin SPI slave runtime implementation until that physical startup/recovery gate passes. Never use the master-only QEMU GP-SPI model as an SPI-slave test.


### Phase C — SPI2 and SPI3 proofs

Candidate first mapping for GP-SPI2 uses the IO-MUX pins already exposed on the right outer header:
- SCK: GPIO12 / FSPICLK
- MOSI: GPIO11 / FSPID
- MISO: GPIO13 / FSPIQ
- CS: GPIO10 / FSPICS0

This is a baseline candidate, not a final electrical assignment. It follows ESP-IDF's documented default direct IO-MUX mapping for the SPI slave. GPIO9/14 are additional FSPI signals; GPIO33–GPIO38 remain alternate silicon candidates, not a driver-qualified replacement. Apply the board soft-penalty mask and measure continuity/loading before freezing pins.

**Software/API compile-link gate now added:** `firmware/hw747-platform/main/spi_slave_api_compile_probe.c` compiles the ESP-IDF v6.1.1 `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free` signatures and links those symbols. It defines candidate SPI2 and SPI3 bus/interface structures:
- SPI2 candidate: SCLK=12, MOSI=11, MISO=13, CS=10.
- SPI3 receive tap candidate: MOSI/data-in=GPIO9, MISO output=-1, SCLK=12, CS=10.
- DMA channel symbol: `SPI_DMA_CH_AUTO`; candidate mode field currently 0 only to type-check the struct.
- SPI2 descriptor shape has one-word TX and RX placeholders; SPI3 descriptor shape has RX only and a null TX buffer. These static descriptors are not queued.

The app reports `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED` when this code compiles/links and the candidate structure fields are present. The API reference table is volatile to retain the symbol references, and CI also inspects the final ELF for all four SPI-slave API definitions using `xtensa-esp-elf-nm`. The QEMU log checker now accepts the API marker only when it is an entire UART line. Four standard-library `unittest` cases cover exact LF/CRLF records and reject prefix/suffix substring matches; the existing `platform-bringup.yml` runs them before the QEMU build. The current-head workflow query for source/workflow commit `bd4405f` returned no run and its combined status had no checks, so the parser tests, SPI compile/link gate, ELF-symbol assertions and QEMU boot remain pending/unobserved on this branch. The earlier passing QEMU run predates the probe. **The probe never calls `spi_slave_initialize()`, starts a bus, enables output pins or queues a transaction.** This remains a compile/link/API guard only, not a runtime driver or electrical test. Do not treat mode 0 or GPIO9 as a frozen configuration.

Required physical/firmware qualification remains:

1. Identify actual GameCube EXI mode, clock, CS behavior and bit order from the target source and a logic-analyzer capture.
2. Verify pad continuity and onboard loading on the actual HW-747, including GPIO9 as a possible temporary input tap.
3. SPI2 slave standalone: compare RX against host MOSI and TX against expected response on a controlled external master.
4. SPI3 receive-only standalone: drive a known pattern into its MOSI/data-in input while its MISO output is disabled.
5. Connect the temporary GPIO13-to-GPIO9 MISO tap only after electrical checks; verify the tap does not degrade MISO edges/setup margin.
6. Enable SPI2 and SPI3 concurrently with common SCLK/CS and the same measured SPI mode. Pre-arm paired descriptors and verify SPI2 RX=MOSI and SPI3 RX=MISO.
7. Confirm SPI3 cannot drive the GameCube-facing MISO net, including reset/fault states.
8. Test DMA-disabled short cases, DMA word-aligned cases, exact/oversized descriptors, continuous CS, back-to-back CS, clock pauses, independent queue starvation and reset.
9. Compare both capture buffers with analyzer MOSI/MISO, retain raw logs and invalidate a paired transaction if either controller misses or reorders a descriptor.

Use the detailed [dual-direction capture plan](spi-capture-architecture.md). The qemu_esp32 model pinned for the HW-747 capture target is master-only; its QEMU run must never be used to claim any of the slave-mode tests above. The separate synthetic SP2 EXI emulator fixture is described in §SP2 EXI software emulation checkpoint and remains virtual-only.

DMA/real-time policy:
- Use internal DMA-capable SRAM for initial descriptors and latency-sensitive buffers.
- Keep ISR callbacks bounded and ISR-safe.
- Move completed transaction processing and protocol/I2C dispatch to task context.
- Measure queue depth, re-arm latency, drops and transaction ordering.
- Prefer queued descriptors over repeated blocking single-transaction calls.
- Do not assume a readiness GPIO can be added to the GameCube interface.
- Do not assume PSRAM DMA is suitable until separately measured.

Deliverables: compile/API CI result, minimal hardware slave harness, test matrix, logic-analyzer captures, raw buffers, timing/throughput logs and pass/fail report.


### Phase D — SD-safe out-of-band control feasibility

1. Model SD SPI command parsing and the selected-card state.
2. Reconfirm why `A5 5A 5C 03` is invalid as a safety argument; keep it rejected.
3. Investigate independent sideband choices and hardware gating. Treat SP2 INT/DAT2 as occupied until protocol/electrical evidence says otherwise.
4. Define complete command framing, response framing, timeout, CRC, replay protection, parser reset, retry and power-loss behavior for any AllTheFish-specific transport.
5. Test all legal packets and truncations against the SD-card model.
6. Test on multiple real microSD cards and a real console only after model tests and electrical isolation are accepted.

Deliverables: written transport specification, executable SD-parser tests, real-card test matrix and captures.

### Phase E — I2SPI v3 bridge

1. Keep downstream node controllers powered while the sensor rails are switched independently.
2. Use normative three-byte I2SPI v3 commands and normal four-byte identify reads.
3. Validate one-hot ARM/IDENTIFY, error recovery, POWER_ALL, node power and sensor-rail behavior.
4. Use the optional SPI_READY extension only with nodes that advertise support via status bit 5; sample bit 4 live as the normative spec requires.
5. Do not invent or silently deploy `0x21 IDENTIFY_READ`.
6. Test resets, missing nodes, stale readiness, I2C timeouts and node power faults.

Deliverables: adapter bridge tests, protocol conformance report and power-domain diagram.

### Phase F — GameCube EXI and Swiss compatibility

1. Identify and pin the exact libogc/libogc2 toolchain version.
2. Build a minimal homebrew test for EXI Channel 2 selection, locking, immediate transfers and DMA transfers.
3. Confirm alignment, cache maintenance, transfer size, speed divider and callback semantics on hardware.
4. Capture actual SP2 SCK/MOSI/MISO/CS behavior for each test.
5. Confirm SD2SP2 storage remains readable before and after the AllTheFish transaction path.
6. Test Swiss and normal boot separately; only then test any stock-game coexistence scenarios.
7. Keep failure recovery able to deselect the AllTheFish interface and return the SD card to a known-safe state.

Deliverables: homebrew EXI test application, libogc version note, Swiss test log and raw captures.

### Phase G — schematic and PCB

Only begin after Phases A–F have a written disposition and the P0 items are closed or explicitly redesigned.

- Use the SD2SP2 reference connector symbol/netlist/edge footprint as the geometric source; verify against the physical connector.
- Confirm board thickness, copper side, ENIG, edge bevel and contact wear assumptions with the manufacturer.
- Make the board power tree explicit: SP2 3.3 V, ESP32-S3 board input, 3V3 rail, 5V rail, battery, charger, node-controller VBUS and switched sensor rails.
- Add test points for every power domain, reset, strapping, SPI, SD CS, I2C and strobe.
- Include safe reset pull states and hardware MISO isolation.
- Run ERC/DRC and netlist comparison against the structured pin inventory.
- Include a current/thermal budget with measured peak and steady-state load profiles.
- Do not order boards until independent review signs off the complete schematic, layout, BOM and manufacturing outputs.

## 6. Specific decisions not yet made

Do not silently make these decisions in a schematic or firmware patch:

- Exact AllTheFish control transport and whether INT/DAT2 is usable.
- How control packets are isolated from the microSD transaction.
- Whether ESP32-S3 is powered from SP2 3.3 V, a separate 5 V source, USB, battery or a managed power tree.
- Power budget and safe current limits for the console, board regulator and downstream chain.
- Charge-current jumper behavior on the exact HW-747 V0.0.2 unit.
- Final GPIO assignments for SPI3, I2C, control gates, status and power enables.
- Actual-board USB Serial/JTAG versus UART0 console/recovery behavior; the IDF release and immutable image digest are pinned, but the exact compiler version is being captured as a CI artifact and physical console/recovery remains open.
- Target libogc/libogc2 version and EXI API wrapper strategy.
- Whether external JTAG is required or USB Serial/JTAG is sufficient.

## 7. Useful references

- [AllTheFish repository](https://github.com/HelaFaye/AllTheFish)
- [SD2SP2](https://github.com/citrus3000psi/SD2SP2)
- [Swiss](https://github.com/Extrems/Swiss)
- [qemu_esp32](https://github.com/HelaFaye/qemu_esp32)
- [I2SPI v3 specification](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/docs/I2SPI.md)
- [I2SPI shared protocol header](https://github.com/HelaFaye/SlimeVR-Tracker-ESP/blob/wip/fan-hub-selector-ready/src/sensorinterface/ATTinyCSProtocol.h)
- [ESP32-S3FH4R2 schematic checklist](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- [ESP32-S3 Super Mini board reference](https://www.espboards.dev/esp32/esp32-s3-super-mini/)
- [Espressif ESP32-S3 UART0 hardware setup](https://docs.espressif.com/projects/esp-techpedia/en/latest/esp-friends/get-started/try-firmware/try-firmware-hardware/esp32s3.html)
- [Espressif esptool serial connection guidance](https://docs.espressif.com/projects/esptool/en/release-v4/esp32s3/esptool/serial-connection.html)
- [devkitPro libogc EXI implementation](https://github.com/devkitPro/libogc/blob/master/libogc/exi.c)

---

## 8. First actions for the next engineer

Start here:

```sh
git clone https://github.com/HelaFaye/AllTheFish.git
cd AllTheFish
git fetch origin bringup/gpio-resource-assessment
git switch --track origin/bringup/gpio-resource-assessment
git status -sb
python tools/validate_hw747_pinout.py
```

The software/API CI gate is now closed. The immediate next milestone is **physical Phase A on the exact HW-747 V0.0.2**; do not add SPI runtime code or infer board electrical behavior from QEMU. First gather front/back photos with orientation visible, verify every exposed pad against the canonical `pinout.json`, identify the BAT-marked connection and charger/regulator ICs without bridging anything, measure the 3V3/5V/input/battery domains and rail behavior with a documented setup, and record GPIO0/3/45/46 reset-time levels. Then run the pinned firmware on the actual board and record USB Serial/JTAG, ROM-download recovery, reset and flash/PSRAM startup. Read [gpio-resource-assessment.md](gpio-resource-assessment.md), [spi-capture-architecture.md](spi-capture-architecture.md), and [PLAN.md](PLAN.md) before bench work. Do not begin with the OOB preamble, do not power a downstream I2SPI chain through a switch that removes node-MCU VBUS, and do not create a PCB from the original handoff pin table.

The next checkpoint should contain:
1. Physical pin continuity results and any pinout corrections, with annotated photos.
2. BAT/charger continuity and IC identification notes; no bridging before identification.
3. Power-rail measurements and an updated source/load diagram.
4. The pinned firmware running on the actual HW-747 with flash/PSRAM startup, USB Serial/JTAG console/recovery and reset/strap behavior recorded; the QEMU smoke pass is not a substitute.
5. Isolated SPI2 and SPI3 tests, then the MISO-tap experiment with raw buffers and logic-analyzer captures.
6. CI passing for the inventory validator, platform QEMU smoke and SPI API compile/link + ELF-symbol guard; add host tests for protocol/driver logic before runtime SPI work.

Record each completed gate in [PROGRESS.md](PROGRESS.md), update [PLAN.md](PLAN.md), and keep this handoff synchronized.


## Continuation closeout — strict UART marker validation — 2026-12-02

- Read root `AGENTS.md` and `firmware/AGENTS.md` before making changes. Their current requirements remain satisfied; no instruction-file edit was warranted.
- Updated `firmware/hw747-platform/check_qemu.py` so the SPI API marker must match a complete UART line. Added four unit cases: exact LF, exact CRLF, prefixed substring rejection and suffixed substring rejection.
- Extended the existing `.github/workflows/platform-bringup.yml` job to run those tests before the pinned QEMU build. No standalone workflow or dependency was introduced.
- Firmware/workflow source checkpoint: `bd4405fa9752b51246345431173ccbb585cefd8e`. Documentation was refreshed afterward; these later changes do not alter the firmware or workflow implementation.
- Verification limitation: no Actions run or commit status was returned for `bd4405f`. The last known green platform run `46918498254` predates the compile/link probe, so it cannot close the current G4 software gate. Do not mark the new parser tests, firmware link, four-symbol ELF check or current QEMU boot as passed.
- Current review state at latest inspection: PR #2 open/draft, not mergeable; latest PR head before this documentation clarification was `6244a72035a6e930af5e56067559b0187bb3b494`. The firmware/workflow source checkpoint is `bd4405fa9752b51246345431173ccbb585cefd8e`; later commits are documentation/PR-description updates only. Current `main` is `d50fbfc4f052cade45425b4d451a995e668db9f7`; live comparison showed the feature branch 41 commits ahead and two behind. Issue #1 remains open. No merge/rebase was performed.

**Next engineer action:** manually run the existing [platform-bringup workflow](https://github.com/HelaFaye/AllTheFish/actions/workflows/platform-bringup.yml) on `bringup/gpio-resource-assessment` and inspect both job logs plus the retained `hw747-platform-qualification` artifact. If the run is green, update the CI evidence and then proceed to physical Phase A. Do not proceed to SPI-slave runtime or make hardware claims from QEMU.


## Continuation closeout — PR review, CI qualification and next physical gate — 2026-12-02

- Reviewed the only open PR (#2), all 23 changed paths, the full patch, root and firmware `AGENTS.md`, PR reviews/threads, and pinned ESP-IDF v6.1.1 SPI-slave declarations/definitions. No submitted reviews or unresolved review threads were present. The API/configuration/descriptor probe matches the pinned headers and remains compile/link-only.
- Synchronized `bringup/gpio-resource-assessment` with current `main` using two-parent merge `a74ed294c1f9574520c0fff92a859aeff8d2dba7`; verified that the merge commit's tree is identical to the pre-merge feature tree. Current main is `d50fbfc`; branch is now 52 commits ahead and zero behind. No PR merge was performed. PR #2 remains draft/mergeable; Issue #1 remains open and its P0 blockers remain unresolved.
- `86d55ccb` removes the QMP Unix socket path after QEMU stops, preventing the artifact uploader from encountering an unsupported socket. Run [46963979287](https://github.com/HelaFaye/AllTheFish/actions/runs/46963979287) passed; its 12-file artifact had no socket warning.
- `044493a` and `5855877` upgraded the existing workflows to current Node 24-native actions, pinned by full SHA: checkout v7.0.1, cache v6.1.0, upload-artifact v7.0.2, download-artifact v8.0.2, and setup-python v7.1.0. Root `AGENTS.md` now requires immutable action SHA pins and checking major-version/runtime/runner compatibility. No new workflow was added.
- `194699f` and `README`/plan/firmware documentation closeouts updated the operational guidance. Latest PR head is `121fa8a`; board run [46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599) and platform run [46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043) both passed. Latest firmware artifact: [15652745492](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492). It confirms the exact compile/link-only UART marker, all four linked symbols, 4 MiB flash, 2 MiB PSRAM and memory smoke results. The internal DMA heap test is allocation/read/write only, not a DMA transaction. The QEMU model is not evidence of actual HW-747 electrical behavior or SPI slave operation.
- **Next:** complete physical Phase A and actual-board Phase B startup/USB recovery measurements. Only after candidate-pad continuity/loading and reset behavior are recorded should isolated SPI2/SPI3 bench tests begin. Keep PR #2 draft and issue #1 open; no PCB layout/fabrication until P0 interface and power dispositions exist.


---

## Continuation handoff — Phase A physical evidence package — 2026-12-02

**Current source branch:** `bringup/gpio-resource-assessment`  
**Phase A package commit:** `d3531b5514b16c452beb444f61df3798f4a87094`  
**PR:** [#2](https://github.com/HelaFaye/AllTheFish/pull/2), open/draft.  
**Blocker tracker:** [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1), open.

### Read first

- [Phase A procedure](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md)
- [Phase A record template](../../hardware/qualification/hw-747-v0.0.2/phase-a/phase-a-record.template.json)
- [Canonical physical pad inventory](../../hardware/boards/hw-747-v0.0.2/pinout.json)
- [Engineering plan](PLAN.md) and [progress log](PROGRESS.md)
- Root `AGENTS.md` and `firmware/AGENTS.md`

### What changed

A record template now enumerates 38 physical pad positions from the canonical inventory: all 18 outer pads (including 5V/GND/3V3) and all 20 underside GPIO pads (35 unique GPIOs). It has fields for raw/unmodified and annotated photographs, board identity, instrument models/serials/calibration, test conditions, physical continuity probe endpoints and raw meter readings, BAT-marking observations, charger IC top code/datasheet, regulator/source/load paths, 5V/3V3/battery rail measurements, and reset-time GPIO0/3/45/46 observations.

The validator `tools/validate_hw747_phase_a.py` checks the template/record against `pinout.json`, rejects missing/duplicate or relabelled pads, and checks traceability of entered continuity readings. Nine unit tests are integrated into the existing `validate-board.yml` workflow. The validator does not interpret electrical results, confirm datasheet applicability, set pass/fail limits, or establish hardware correctness.

### Immediate engineer actions

1. On the exact physical HW-747 V0.0.2 unit, copy `phase-a-record.template.json` to a unit-specific file. Never overwrite the template.
2. Capture front/back photographs with USB-C orientation explicit. Keep originals immutable; annotate copies; record SHA-256 hashes.
3. With all power sources disconnected and the board safely discharged, work through every pad. Record the two physical probe points, expected relationship/source, raw DMM display (including OL), resistance when numeric, instrument and test-condition references, timestamp and supporting evidence. Mark inaccessible endpoints unresolved; do not infer connectivity from silkscreen.
4. Investigate the BAT marking with continuity observations only; **do not bridge or solder it**. Identify the charger IC from the exact package marking and manufacturer datasheet, not a presumed LTH7/board-family description.
5. Identify the regulator and source/load paths before powering or loading any unknown rail. Then capture 5V, 3V3 and battery-domain voltage/current/temperature with documented source limits, load and duration.
6. Passively capture GPIO0/3/45/46 reset-time behavior with high-impedance probes; retain raw traces and exact reset/BOOT sequence.
7. Run `python tools/validate_hw747_pinout.py`, `python tools/validate_hw747_phase_a.py --record <unit-record.json>`, and `python -m unittest discover -s tools -p 'test_validate_hw747_phase_a.py' -v`. These are record/inventory checks only; they do not replace bench review.
8. Once Phase A is physically reviewed, continue with actual-board Phase B startup/flash/PSRAM/USB Serial/JTAG/ROM-recovery qualification. Keep SPI runtime and the MISO tap blocked until the relevant Phase A and Phase B gates pass.

### Current verification and limits

Package source commit: `d3531b5514b16c452beb444f61df3798f4a87094`. The new board-validation run [46971848535](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848535) and existing platform run [46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) were in progress at handoff preparation. Inspect their final results before accepting the tooling. Earlier run [46969114307](https://github.com/HelaFaye/AllTheFish/actions/runs/46969114307) passed both jobs but did not include the Phase A validator.

No physical measurement has been taken in this continuation. The board remains **NOT QUALIFIED**. PR #2 remains draft, Issue #1 remains open, and no PCB layout/fabrication or SPI runtime work is authorized by these documentation/tooling changes.


---

## Latest handoff update — provenance hardening and Phase A CI — 2026-12-02

**Current feature head:** `29ceb8a03f0939e45e62e739112cf509f6d0a2f9`  
**Branch relationship:** `bringup/gpio-resource-assessment` is 61 commits ahead / 0 behind `main` (`d50fbfc4f052cade45425b4d451a995e668db9f7`).  
**PR #2:** open, draft, mergeable. **Issue #1:** open. No merge or ready-for-review transition was performed.

### Phase A package state

The qualification package is complete as software scaffolding:
- [Procedure](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md)
- [Blank record template](../../hardware/qualification/hw-747-v0.0.2/phase-a/phase-a-record.template.json)
- `tools/validate_hw747_phase_a.py`
- `tools/test_validate_hw747_phase_a.py`
- Existing [board-validation workflow](../../.github/workflows/validate-board.yml) extended; no separate workflow/action dependency added.

The record carries all 38 physical pad positions: 18 outer castellated (including 5V, GND and 3V3) and 20 underside GPIO pads, plus board identity, image/hash references, instruments, test conditions, BAT marking, charger IC, regulator/power tree, power-rail observations and GPIO0/3/45/46 strap records.

Follow-up provenance hardening requires instrument manufacturer/model/serial/calibration status and condition power-state/description. Every measured continuity row requires two physical probe points, an expected relationship and basis, raw reading, UTC-offset timestamp, and references to the instrument and conditions. An inaccessible endpoint must remain unresolved; it cannot be the only evidence behind a `measured` result.

### CI

- [Board validation 46972793082](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793082): passed on current head. All nine Phase A tests passed; canonical inventory passed; blank record validated against all 38 pads with the explicit message that no physical result was inferred.
- [Platform qualification 46972793114](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793114): QEMU build/parser/payload job passed; the separate firmware/QEMU job was still running at last inspection.
- [Earlier platform qualification 46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520): both jobs passed on initial implementation commit `d3531b5`, including pinned ESP-IDF verification, firmware build/link, ELF symbol assertions, QEMU firmware startup/memory tests and artifact packaging/cleanup.

### Immediate engineer instructions

1. Obtain the exact HW-747 V0.0.2 and copy the blank record to a unit-specific filename. Do not edit the template.
2. Capture unmodified front/back images with USB-C orientation, plus annotated copies and SHA-256 hashes.
3. Unpower and discharge the board before resistance/continuity work. Record all 38 pads; two physical probe endpoints, expected relation/basis, raw DMM display, numeric resistance if available, meter identity/calibration status, test condition and timestamp. Do not infer net continuity from labels. Use unresolved when an endpoint is inaccessible.
4. Trace BAT marking continuity only; never bridge or solder it. Identify the charger from exact package markings and an authoritative manufacturer datasheet; verify surrounding programming components.
5. Identify regulator and input/output paths before powering unknown nodes. Build a source/load diagram. Only then make current-limited rail measurements with known input path, load, duration, voltage, current and temperature.
6. Capture reset strap waveforms passively for GPIO0/3/45/46, including BOOT-button state and EN/reset sequence.
7. Run:
   ```sh
   python tools/validate_hw747_pinout.py
   python tools/validate_hw747_phase_a.py --record <unit-record.json>
   python -m unittest discover -s tools -p 'test_validate_hw747_phase_a.py' -v
   ```
   These commands validate inventory and evidence structure only. Review the actual raw measurements separately.
8. Once Phase A has been measured and reviewed, run physical Phase B on the actual board: flash/PSRAM startup, USB Serial/JTAG, ROM-download recovery and reset/strap behavior. Keep SPI-slave runtime, MISO tap and application snooper logic blocked until the relevant physical gates pass.

**No physical measurements were taken in this work session.** The device remains NOT QUALIFIED. QEMU/SPI compile-link results cannot substitute for physical continuity, power, strap, USB recovery or SPI-slave evidence. Keep PR #2 draft and Issue #1 open; no PCB layout or fabrication.


---

## Continuation handoff — Phase A schema v2 and qualification guard — 2026-12-02

**Current implementation checkpoint:** `d90f9d47cdc5e0b4f3eb864c860dde7a65cc38fd`  
**Branch:** `bringup/gpio-resource-assessment`  
**PR #2:** open/draft. **Issue #1:** open.  
**CI:** board validation [46974060398](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060398) passed all 20 tests on this checkpoint. Platform [46974060404](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060404) passed QEMU build/parser/payload; firmware/QEMU job remained in progress at the last check. The preceding platform [46973119645](https://github.com/HelaFaye/AllTheFish/actions/runs/46973119645) completed both jobs successfully.

### Schema v2 changes

The record schema was bumped to v2 and now structurally covers all required Phase A evidence categories:
- All 38 canonical pad positions and per-check physical probe points, expected relationship, basis, raw reading, instrument/test-condition references, timestamp and evidence reference.
- Original/annotated photo path and SHA-256 validation.
- Instrument model/serial/calibration status and named test conditions.
- BAT observations and no-bridging invariant.
- Charger IC literal top marking, manufacturer, exact part number and datasheet reference.
- Power-tree components/path statuses/diagram.
- 5V, 3V3 and battery-domain rail entries with source, load, voltage/current/temperature, instrument and test-condition context.
- GPIO0/3/45/46 reset observations with BOOT-button state and probe-loading context.
- Independent review metadata and qualification status.

Continuity tests are rejected unless their referenced condition says `unpowered_disconnected`. Every performed continuity check requires an evidence path. For a record to claim `QUALIFIED`, every pad row must be measured and every valid pad/BAT continuity check assessed as matching its stated expectation; the charger must be identified from its marking and datasheet; power-tree paths must be verified; all three rail domains and all four strap pins must have complete observations; original front/back photos must be hashed; no open findings may remain; and an independent reviewer must approve the record.

The validator does not prove that the entered expectations, part identification, or measurements are truthful/correct. A reviewer must compare evidence to the exact board, datasheets and raw captures.

### Verification

- [46974060398](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060398): board inventory validation plus all **20 Phase A tests** passed. The schema-v2 blank template passed the 38-pad canonical-inventory check.
- [46974060404](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060404): QEMU build/parser/payload job passed; separate ESP-IDF firmware/QEMU job was still running at the last check.
- [46973119645](https://github.com/HelaFaye/AllTheFish/actions/runs/46973119645): both platform jobs passed on the immediately preceding firmware/docs head `f024c9b`. Pinned ESP-IDF verification, firmware compile/link, QEMU firmware startup and memory smoke, artifact packaging/cleanup all passed. This does not qualify hardware or SPI-slave runtime.

### Immediate engineer instructions

1. Start from the [Phase A procedure and schema-v2 template](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md). Copy the template to a unit-specific JSON file; never edit the template directly.
2. Capture raw/annotated front/back photos with orientation and SHA-256 hashes. Add BAT and charger closeups.
3. Disconnect USB, external supplies and battery; safely discharge before continuity. Any continuity row must reference a `unpowered_disconnected` condition. Include two distinct physical probe points, expected relationship/basis, raw meter display, numeric resistance where available, instrument ID, test-condition ID, timestamp and evidence path.
4. Investigate the BAT marking without bridging/soldering. Identify charger/regulator ICs from exact package markings and authoritative manufacturer datasheets.
5. Map source/load paths before powering unknown nodes. Then measure 5V, 3V3 and battery domain with recorded source current limit, load, duration, measured voltage/current and component temperature.
6. Capture GPIO0/3/45/46 passively during defined resets. Record BOOT-button state, probe configuration/loading, raw voltage and scope evidence.
7. Run:
   ```sh
   python tools/validate_hw747_pinout.py
   python tools/validate_hw747_phase_a.py --record <unit-record.json>
   python -m unittest discover -s tools -p 'test_validate_hw747_phase_a.py' -v
   ```
8. Review every result against the physical unit and datasheets. Do not mark `QUALIFIED` merely because schema validation passes; the review disposition must be independently approved.
9. After physical Phase A review, proceed to actual-board Phase B startup, flash/PSRAM, USB Serial/JTAG and ROM-download recovery. Keep SPI-slave runtime and MISO-tap work blocked until these gates pass.

**No physical measurements were performed in this continuation.** The unit remains NOT QUALIFIED. Do not merge PR #2, close Issue #1, start application snooper state machines, or begin PCB layout/fabrication on the strength of schema/QEMU evidence.


---

# Next engineer handoff — default-off SPI capture bench harness

> This continuation supersedes older historical handoff text that said not to begin SPI-slave runtime implementation. The user has since authorized software-only progress using the documented pin map as a provisional assumption. The one-shot test code described below is now present; all actual-board electrical and runtime claims remain unverified.

**Date:** 2026-12-02  
**Repository:** `HelaFaye/AllTheFish`  
**Branch:** `bringup/gpio-resource-assessment`  
**PR:** [#2 — Assess ESP32-S3 GPIO resources and SPI slave constraints](https://github.com/HelaFaye/AllTheFish/pull/2), open/draft  
**Blocker tracker:** [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1), open  
**Base/main at last inspection:** `d50fbfc4f052cade45425b4d451a995e668db9f7`  
**Latest software checkpoint:** See the live PR head; this handoff is committed with the documentation closeout.  
**Design assumption:** At the user's direction, use the current HW-747 V0.0.2 documentation and candidate pad map as the provisional software configuration baseline. Do not describe assumed board connections, pad loading, voltage/current limits or reset behavior as bench verified.

## 1. Mission and current stopping point

Continue the software implementation of the SPI capture experiment without waiting for Phase A physical measurements. A separate Kconfig-gated, one-shot SPI test module now exists. It is a controlled-master fixture, not an application protocol implementation, sustained capture engine or GameCube-facing snooper.

The normal firmware profile must remain safe for the existing startup/QEMU qualification path:

- `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` defaults to `n`.
- The ordinary firmware image is the only image booted in QEMU.
- CI builds the opt-in image in a separate build directory and inspects its configuration and ELF; it must not boot that image.
- The compile/link marker `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED` describes only the existing non-executing API sentinel. It does not say that the opt-in one-shot experiment was not compiled or executed.
- Do not connect the GameCube host, SD2SP2 or any live EXI bus to the experiment.

## 2. Relevant source and configuration

Read these files before editing:

- `AGENTS.md` and `firmware/AGENTS.md`
- `firmware/hw747-platform/README.md`
- `firmware/hw747-platform/main/Kconfig.projbuild`
- `firmware/hw747-platform/sdkconfig.defaults`
- `firmware/hw747-platform/sdkconfig.capture.defaults`
- `firmware/hw747-platform/main/app_main.c`
- `firmware/hw747-platform/main/spi_slave_api_compile_probe.c`
- `firmware/hw747-platform/main/spi_capture_experiment.c` and `.h`
- `docs/engineering/spi-capture-architecture.md`
- `docs/engineering/PLAN.md`, `PROGRESS.md`, and this handoff
- `hardware/boards/hw-747-v0.0.2/pinout.json` and `tools/validate_hw747_pinout.py`

Pinned software:

- ESP-IDF v6.1.1, exact commit `051e4c4eb20346e043cdd47bc388fde75ff8af63`.
- Container image `espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91`.
- qemu_esp32 commit `47327463992ef6c4ba9dcc6154a21c6148a943ff`.
- The pinned qemu_esp32 ESP32-S3 GP-SPI2/3 model implements master mode, not slave mode.

Do not update these pins as incidental cleanup. Review upstream changes and patch provenance before proposing an update.

## 3. What the one-shot code does

The test implementation is `firmware/hw747-platform/main/spi_capture_experiment.c`. It allocates internal, DMA-capable, 4-byte-aligned buffers and prepares fixed 16-byte transmit/receive vectors. It initializes only the selected controller(s), queues one 128-bit transaction per selected controller, prints `SPI_CAPTURE_READY`, waits for a controlled external master, prints captured buffers and vector comparisons, then frees the controller(s) and buffers.

Build-time settings:

- `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT=y` enables the runtime path.
- `CONFIG_ALLTHEFISH_SPI_CAPTURE_TEST_PATH`: `0` = SPI2 full duplex; `1` = SPI3 receive-only; `2` = paired SPI2 plus SPI3 response tap.
- `CONFIG_ALLTHEFISH_SPI_CAPTURE_SPI_MODE`: 0–3. Default 0 is only the controlled fixture's initial mode; it is not a determination of the GameCube EXI mode.

Candidate signal map, still **unverified on the physical board**:

| Signal | Pad | Function in the test |
|---|---:|---|
| SPI2 MOSI/data-in | GPIO11 | Receives the controlled master's MOSI pattern |
| SPI2 MISO/data-out | GPIO13 | Drives the known SPI2 TX response |
| Shared SCLK | GPIO12 | Clock into SPI2 and SPI3 |
| Shared CS | GPIO10 | Select into SPI2 and SPI3 |
| SPI3 MOSI/data-in | GPIO9 | Direct fixture input in path 1; passive GPIO13 MISO sense tap in path 2 |
| SPI3 MISO/data-out | `-1` | Must remain unused; SPI3 must never drive the shared response net |

Test paths:

**Path 0 — SPI2 full duplex.** Use GPIO11 for host-to-device test data and GPIO13 for the preloaded device response. GPIO12 and GPIO10 supply SCLK/CS.

**Path 1 — SPI3 receive-only.** Drive the known data pattern directly into GPIO9, with GPIO12 SCLK and GPIO10 CS. This isolates SPI3's RX path; it is not a duplicate of the path-0 GPIO11 signal.

**Path 2 — paired response tap.** SPI2 receives MOSI on GPIO11 and drives its response on GPIO13. A short temporary GPIO13-to-GPIO9 jumper samples the response into SPI3 MOSI/data-in. Share GPIO12 SCLK and GPIO10 CS. SPI2 is the only permitted MISO driver; SPI3 MISO remains unused.

The vectors are defined in the C source. Do not silently change them or test length without updating this handoff and analyzer expectations. The firmware expects exactly 16 bytes (128 SCLK pulses) after READY. The external analyzer, not descriptor metadata alone, must establish the actual clock count and CS framing.

## 4. CI and build verification

The platform workflow is `.github/workflows/platform-bringup.yml`. It uses the existing pinned image and workflow rather than adding another workflow.

Run the normal profile first:

```sh
source "$IDF_PATH/export.sh"
idf.py -C firmware/hw747-platform set-target esp32s3
idf.py -C firmware/hw747-platform build
```

Then build the enabled profile in a clean, separate directory and sdkconfig:

```sh
CAPTURE_DEFAULTS="$PWD/firmware/hw747-platform/sdkconfig.defaults;$PWD/firmware/hw747-platform/sdkconfig.capture.defaults"

idf.py -C firmware/hw747-platform -B /tmp/hw747-capture-build \
  -D SDKCONFIG=/tmp/hw747-capture-sdkconfig \
  -D "SDKCONFIG_DEFAULTS=$CAPTURE_DEFAULTS" set-target esp32s3

idf.py -C firmware/hw747-platform -B /tmp/hw747-capture-build \
  -D SDKCONFIG=/tmp/hw747-capture-sdkconfig \
  -D "SDKCONFIG_DEFAULTS=$CAPTURE_DEFAULTS" build
```

Do not reuse the normal `build/` or `sdkconfig` for the enabled profile. Verify:

1. The normal sdkconfig contains `# CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT is not set`.
2. The capture sdkconfig contains `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT=y`.
3. The final capture ELF defines `allthefish_spi_capture_experiment_run`.
4. The capture ELF retains `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free`.
5. The normal firmware image still boots successfully on the pinned QEMU target and prints the normal platform pass markers.
6. The enabled image is never booted in QEMU.

At the time this handoff was written, the board validator had passed 20 Phase A tests and the schema-v2 blank-record check. The previous default platform/QEMU run passed before the one-shot source was added. The new enabled-profile build had not yet produced a confirmed successful run. Treat that as the immediate CI gate; do not claim the new test harness is build-verified until the current PR head's platform job passes and its artifact is inspected.

## 5. Controlled bench procedure — only after safe setup

Do not perform a bench run simply because the code compiles. Confirm the board is the intended HW-747 V0.0.2, use a safe and known supply, and verify the test pads and logic levels before connection. If this cannot be established, keep work at compile-only stage. Never bridge the BAT marking. Do not inject 5 V onto any GPIO. Do not connect a GameCube, SD2SP2, EXI host or any other live bus.

Use a controlled, 3.3 V logic-compatible SPI master and a logic analyzer. Capture CS, SCLK, MOSI and MISO. Identify instrument, firmware image/hash, sdkconfig, board revision, supply, SPI mode, frequency, test path and exact wiring.

Run the tests in this order:

1. **SPI2 only (path 0).** Build path 0. Connect the controlled master's MOSI to GPIO11, master MISO to GPIO13, SCLK to GPIO12 and CS to GPIO10. Start firmware, wait for `SPI_CAPTURE_READY`, then clock exactly 128 bits. Compare SPI2 RX with the source-defined MOSI vector and observed MISO with the preloaded TX vector.
2. **SPI3 only (path 1).** Build path 1. Drive the known pattern directly onto GPIO9; connect SCLK/CS to GPIO12/GPIO10. Clock exactly 128 bits after READY. Compare SPI3 RX with the expected source vector. Confirm from wiring/pad configuration and analyzer observation that SPI3 MISO does not drive a line.
3. **Paired capture (path 2).** Proceed only after the individual paths work. Add the GPIO13-to-GPIO9 temporary sense jumper. Keep SPI2 as the only MISO driver. Queue both descriptors before READY and run exactly 128 clocks. Compare SPI2 RX with analyzer MOSI and SPI3 RX with analyzer MISO. Retain both raw outputs and the analyzer capture.

Save original analyzer data unchanged. Add plots/annotated views as separate files. Capture at least the first low-frequency test and one higher-frequency condition only after the initial result is clean; increase frequency conservatively. Do not infer a maximum clock from a single passing trace.

A matching vector demonstrates only that one 16-byte transaction was captured under that test condition. It does not establish repeated transaction handling, throughput, queue latency, DMA robustness, CS boundary handling, MISO high impedance under reset/fault, board signal integrity, or GameCube timing.

## 6. Failure handling and follow-up engineering

- If the enabled build fails, first inspect Kconfig symbol visibility, the sdkconfig, CMake source list, pinned IDF headers and linker output. Keep the experiment default-off. Do not work around errors by changing the pinned toolchain without a review.
- If initialization of SPI2 or SPI3 fails, retain the full error code and sdkconfig. Do not silently change a candidate pad.
- If queueing the second controller fails after the first descriptor is queued, the current implementation resets to discard the outstanding driver-owned descriptor. Preserve the boot log and fix queue ownership/recovery before extending the code.
- If one result is missing, out of order or has an unexpected `trans_len`, retain all output and analyzer data. Do not pair it with the next transaction. Verify actual clock count from the analyzer, especially for overrun.
- If the test vector mismatches, first separate wrong mode, bit order, CS framing, GPIO route and signal integrity. Do not change the test vector to make the comparison pass without a documented reason.
- After one-shot path 0/1/2 work, add repeated paired queues with explicit sequence IDs, completion counters, missed-pair/drop counters and well-defined descriptor lifetimes. Then add short non-DMA sizes, DMA-aligned lengths, exact/oversized descriptors, continuous/back-to-back CS, clock pauses, queue starvation and reset/fault recovery.
- Only after the capture layer meets its documented acceptance criteria should application dispatch, protocol decoding or snooper state machines begin.

Do not make the one-shot test a normal boot default. Do not remove the non-executing API sentinel. Do not use qemu_esp32 as a SPI-slave emulator.

## 7. Still-open independent gates

Proceeding with this software harness does not close:

- Physical HW-747 Phase A: photos/orientation; all 38 pad positions; unpowered continuity; BAT topology; charger/regulator identification; power-tree; 5V/3V3/battery domain voltage/current/temperature; GPIO0/3/45/46 reset captures; independent review. The unit remains **NOT_QUALIFIED**.
- Physical Phase B: actual board flash/PSRAM startup, USB Serial/JTAG and ROM-download recovery.
- SP2 connector orientation/footprint against the SD2SP2 reference design.
- Historical/superseded: the direct-SD-on-SP2 OOB transport. Keep `A5 5A 5C 03` rejected; it is not part of the active unified-slave architecture because the microSD card is behind the ESP32-S3 on SDMMC.
- I2SPI v3 power model: node-controller VBUS must remain distinct from switched sensor rails; preserve normative command semantics.
- GameCube EXI/Swiss coexistence, target libogc APIs, timing, cache/DMA and SD2SP2 storage regression.
- Independent hardware review, schematic/PCB release and fabrication approval.

Keep PR #2 draft and Issue #1 open until their blockers have evidence-backed dispositions. The software test harness is progress toward G4; it is not a release or hardware qualification milestone.


### CI status update — 2026-12-02

At the documentation checkpoint head `161f5cb4f941da21dbe947f16cd8d692a928b447`:

- [Board validation 46977062148](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062148) passed all 20 Phase A regression tests and the canonical 38-pad blank-record check.
- [Platform run 46977062045](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045) passed `build-qemu` and its parser/payload checks. The separate `hw747-platform` job was still in container initialization, before the normal firmware build, opt-in profile build, ELF checks and default QEMU boot.
- Earlier default-profile platform run [46974325307](https://github.com/HelaFaye/AllTheFish/actions/runs/46974325307) completed successfully on the pre-experiment code. Do not use it as evidence that this new one-shot source compiles.
- The new source was checked against the pinned ESP-IDF v6.1.1 declarations, including `heap_caps_aligned_alloc`; this is source-level compatibility review only.

The enabled-profile build remains unverified until run 46977062045 (or a later current-head run) completes and its logs/artifact show the enabled Kconfig, experiment symbol and four driver symbols. The normal QEMU profile must remain disabled.


### Kconfig placement failure and correction — 2026-12-02

The first enabled-profile workflow attempt is [46977062045](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045). Its QEMU build/parser/payload job passed; pinned ESP-IDF verification passed; the normal firmware compiled, linked and retained all four SPI-slave API symbols. The job then failed at the explicit check for `# CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT is not set`. The uploaded artifact [15657899490](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045/artifacts/15657899490) contains the default sdkconfig, which omits the new symbol entirely. Thus the root-level Kconfig file had not been discovered; the capture build had not begun.

The pinned IDF source review identified the reason: `tools/cmake/kconfig.cmake` calls `__kconfig_component_init` on registered component directories, and that routine scans each component directory for `Kconfig` and `Kconfig.projbuild`. A file at `firmware/hw747-platform/Kconfig.projbuild` is outside a component and is not collected.

**Correction:** the configuration file now lives at `firmware/hw747-platform/main/Kconfig.projbuild` (commit `afba012`); the unregistered root copy was deleted (commit `47e19ec`). `firmware/AGENTS.md` now records this ESP-IDF-specific placement rule. The next current-head workflow must verify both the default `n` and opt-in `y` sdkconfig values before the enabled-profile ELF checks can pass.


### Follow-up CI after the Kconfig move

- Current follow-up platform run: [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838). The `build-qemu` job passed; its separate firmware job passed container initialization, checkout, pinned ESP-IDF verification, runtime-library installation and QEMU artifact download, and is currently in the combined normal/opt-in firmware build step.
- Board validation [46977872777](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872777) passed all 20 Phase A tests and the 38-pad blank-record check.
- The follow-up run uses the corrected `main/Kconfig.projbuild`; its output still needs to prove default `n`, enabled `y`, capture ELF symbol, four SPI driver symbols, and default-image QEMU smoke. Until then, the enabled harness build remains unverified.


### Final observation for this handoff revision

At the time of this update, run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) has not completed. Its QEMU builder job is successful; its firmware job is actively running the build step. Do not treat the corrected Kconfig or opt-in firmware build as verified until that job completes and its sdkconfig/ELF checks are inspected.


## Latest continuation checkpoint — 2026-12-02

**Branch:** `bringup/gpio-resource-assessment`. This documentation status checkpoint was prepared from `98f722cb89d032cba0b430d9a2e7aca3a9763444`; the SPI source correction is [`1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9). Use [PR #2](https://github.com/HelaFaye/AllTheFish/pull/2) for the live branch head/base comparison. PR #2 remains open/draft/mergeable. Issue #1 remains open. No review submissions or inline review threads were present at the latest review check.

### Source correction and CI evidence

- The completed platform run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) passed the QEMU-builder job. In its firmware job the normal profile compiled/linked, the four SPI-slave symbols were found, and the default-off Kconfig assertion passed. The separate opt-in profile then failed compilation at three references to undefined `GPIO_SHARED_SCLK`; the source defines `GPIO_SPI_SHARED_SCLK`.
- Commit [`1ec9bb3`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9) corrects those three references in `firmware/hw747-platform/main/spi_capture_experiment.c`. No candidate pin number, path selector, SPI mode, Kconfig default, buffer size or queueing behavior was changed.
- Board validation [46978950964](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950964) passed all 20 Phase A regression tests and the blank schema-v2 record check against 38 canonical pad positions. The validator's output says no physical result is inferred.
- Corrected-head platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) completed successfully: both jobs passed. Logs verify the default-off sdkconfig, enabled capture sdkconfig, capture ELF entry point, all four SPI-slave API symbols and normal-image QEMU startup/memory smoke. The opt-in image was not booted. Qualification artifact [15660825279](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959/artifacts/15660825279) retains the outputs. This closes the G4 software-build/normal-QEMU gate, not physical SPI qualification.

### Next engineer actions

1. The corrected-head software gate is closed by run 46978950959. Preserve the profile separation: the normal sdkconfig must keep the experiment disabled; the separate sdkconfig enables it; only the normal image is booted in QEMU. Re-run the workflow after any firmware source/configuration changes and inspect both ELF outputs.
2. On the exact HW-747 V0.0.2 unit, complete the Phase A procedure at `hardware/qualification/hw-747-v0.0.2/phase-a/README.md`. Preserve original front/back photos and hashes; complete the 38-pad continuity matrix only while unpowered and disconnected; identify BAT without bridging; identify charger/regulator ICs from exact markings and authoritative datasheets; map the source/load power tree; record instrumented 5V/3V3/battery-domain voltage, current and temperature; passively capture GPIO0/3/45/46 reset behavior; and obtain independent review. Keep the record `NOT_QUALIFIED` until the evidence and review actually meet the schema.
3. Only after safe board power and candidate-pad/loading conditions are established, perform actual-board Phase B startup, PSRAM, USB Serial/JTAG and ROM-download recovery checks.
4. Then use a controlled 3.3 V SPI master and logic analyzer—not the GameCube host—to run path 0 (SPI2), path 1 (SPI3 receive-only), and path 2 (paired GPIO13-to-GPIO9 tap), in that order. Retain exact 128-clock CS/SCLK/MOSI/MISO traces, firmware hash, sdkconfig, supply and setup metadata.
5. After one-shot results are independently reviewed, extend repeated queues, sequence IDs, missed-pair/drop counters, DMA boundary cases, CS/clock stress and reset/error recovery. Do not start application/snooper state machines before the capture-layer acceptance criteria pass.

### Explicit non-claims

No physical board evidence, SPI transaction, analyzer trace, DMA transfer, MISO high-impedance measurement, tap-loading result, EXI mode/timing capture or Swiss coexistence test has been produced. Phase A remains `NOT_QUALIFIED`; Phase B and Issue #1's SP2/OOB/power/EXI blockers remain open. Keep PR #2 draft. No PCB release or fabrication is authorized.


## Verified software-gate closeout — 2026-12-02

**Current docs head:** `98f722cb89d032cba0b430d9a2e7aca3a9763444`; **SPI source-fix commit:** `1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9`; **main:** `d50fbfc4f052cade45425b4d451a995e668db9f7`; **compare:** 106 ahead / 0 behind. PR #2 stays open/draft/mergeable; Issue #1 stays open.

The corrected-source platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) completed successfully. The default profile retained `# CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT is not set`; the isolated opt-in profile emitted `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT=y`; its ELF retained the capture entry point and four SPI driver symbols; and the default firmware image passed the QEMU startup/PSRAM/memory smoke. The opt-in image was not booted. Artifact: [15660825279](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959/artifacts/15660825279).

Board validation [46978950964](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950964) also passed all 20 schema tests and validated the blank record against 38 canonical physical pad positions. This does not represent physical board qualification. Documentation was refreshed in commit `98f722cb89d032cba0b430d9a2e7aca3a9763444`; board validation [46979955580](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955580) passed on that head. The platform run [46979955574](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955574) is a new README-triggered rerun; the already completed source-fix run 46978950959 remains the specific evidence for G4 software build closure.

**Next engineer:** proceed with actual-board Phase A using the procedure/template. Keep every continuity test unpowered and disconnected; do not bridge BAT. Identify charger/regulator parts and establish the power tree before powered rail tests. Obtain independent review and retain `NOT_QUALIFIED` until complete. Only then proceed to actual-board Phase B and controlled 3.3 V SPI tests (paths 0, 1, then 2) using a logic analyzer. Do not connect the GameCube/EXI host. Subsequent work must measure SPI transactions, MISO loading/non-driving behavior, exact CS/SCLK framing, repeated queue behavior, DMA boundary behavior and fault recovery.

**Non-claims:** no physical board photos/measurements, SPI transactions, logic-analyzer traces, DMA transactions, MISO high-impedance tests, EXI timing or Swiss compatibility have been produced. No PCB release or fabrication is authorized.


## PR review correction — independent-review identity validation — 2026-12-02

The Phase A validator now requires a named operator for every reviewed disposition and rejects a reviewer identity that matches the operator after trimming and case-folding. This closes the previous schema gap where the same recorded person could be both operator and reviewer while the record was marked approved. Two regression tests cover both cases. The procedure now documents that this validates recorded identities only; it cannot prove actual organizational independence. Require a genuinely separate human reviewer and preserve review comments/evidence.

The Phase A regression suite is now 22 tests. Before merging PR #2, inspect the new current-head board validation result. The SPI build/QEMU gate remains separately verified by run 46978950959; the enabled capture firmware remains compile/ELF-only and must not be booted in QEMU.


## Post-merge handoff — 2026-12-02

**Current branch:** `main`  
**Merge commit:** [`a68bf983bd7ab96f76351f82d16f35c907c8093d`](https://github.com/HelaFaye/AllTheFish/commit/a68bf983bd7ab96f76351f82d16f35c907c8093d)  
**Merged PR head:** `fd895cb3918f92329ffea314a2b449d9a924dbb9`  
**PR #2:** merged  
**Issue #1:** open / P0 blocker tracker

### Verified merge-head software state

- Board validation [46983383872](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383872) passed 22 Phase A regression tests and the blank schema-v2 record check against 38 canonical pad positions. The validator explicitly does not infer physical measurements.
- Platform qualification [46983383930](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930) passed both jobs on the merged PR head. It checked the pinned ESP-IDF v6.1.1, normal profile with capture option disabled, separate enabled capture profile, capture ELF entry point and four SPI-slave symbols, and normal-image QEMU startup/memory smoke. Only the default image booted in QEMU; the enabled capture image was compile/ELF-inspected only. Artifact: [15658384691](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930/artifacts/15658384691).
- Phase A's reviewed-record validator requires a recorded operator distinct from the reviewer (case/whitespace insensitive). This checks strings in the record; a genuinely separate human reviewer remains necessary.

### Next engineer actions

1. Start a unit-specific copy of `hardware/qualification/hw-747-v0.0.2/phase-a/phase-a-record.template.json` and follow `hardware/qualification/hw-747-v0.0.2/phase-a/README.md`. Capture orientation-annotated front/back images plus unmodified originals/hashes; complete the 38-pad continuity record only with all power disconnected and the board discharged; never bridge BAT; identify charger/regulator markings and datasheets; map observed power paths; record safe rail measurements and passive GPIO0/3/45/46 reset observations; list unresolved findings; and request a genuinely independent human review.
2. Keep the physical record `NOT_QUALIFIED` until all evidence categories are complete and independently approved. Schema CI is not hardware qualification.
3. After safe Phase A disposition, perform actual-board Phase B flash/PSRAM startup, USB Serial/JTAG and ROM-download recovery. These require the physical unit.
4. Only after safe pad/power conditions are established, run the three controlled SPI fixture paths in order (SPI2 full duplex, SPI3 receive-only, paired GPIO13-to-GPIO9 response tap) with a controlled 3.3 V master and logic analyzer. Preserve raw 128-clock traces, exact wiring, firmware hash, sdkconfig, instrument details and conditions. Do not connect the GameCube/EXI host.
5. Extend repeated queues, sequence/drop counters, DMA boundary cases, CS/clock stress and fault recovery only after one-shot behavior is independently reviewed. Do not start application snooper state machines, PCB layout or fabrication while Issue #1 blockers remain.

**Non-claims:** no photos/continuity measurements, BAT/charger/power-tree/rail/reset evidence, actual-board Phase B, physical SPI transaction, DMA transfer, MISO electrical/load result, analyzer capture, GameCube EXI timing or Swiss compatibility is part of this merge. Issue #1 remains open; no PCB release or fabrication is authorized.


## Firmware continuation handoff — PR #3 merged — 2026-12-02

**Current branch:** `main`  
**Current main at this section:** `2c2f251c81fa5d43cc438e094c34dd70eb4fbb94`  
**PR #3:** [merged](https://github.com/HelaFaye/AllTheFish/pull/3)  
**Feature commit:** `d568044ba81602ae994af6226d5d3a50b79ab75f`  
**CI:** [46985551306](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306), both jobs passed  
**Artifact:** [15663290201](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306/artifacts/15663290201)  
**Issue #1:** open / P0 blocker tracker

### Latest firmware contract

The opt-in one-shot harness no longer reports a generic experiment PASS/FAIL. It emits:
- `SPI_CAPTURE_RESULT_SCOPE: fixed_buffer_vector_match_only`
- `SPI_CAPTURE_WIRE_LENGTH: LOGIC_ANALYZER_REQUIRED`
- `SPI_CAPTURE_VECTOR_RESULT: MATCH|MISMATCH`
- Per-path `driver_reported_trans_len_bits` and vector-match fields

This is necessary because the version-pinned ESP-IDF v6.1.1 ESP32-S3 SPI-slave driver sets `trans_len` to the descriptor's configured length when the host clocks more data than the buffer can hold. A reported 128-bit descriptor length therefore does not prove the host clocked exactly 128 bits. Verify the CS/SCLK edges and full frame with an external logic analyzer.

### Verified software gate

- Run 46985551306 passed the four UART parser tests and four report-contract tests.
- It verified the ESP-IDF v6.1.1 commit and immutable build-container digest.
- The regular/default image built with capture disabled and retained all four SPI-slave API symbols.
- The isolated capture image built with the experiment enabled and retained the experiment entry point and all four SPI-slave API symbols.
- Only the default profile booted in qemu_esp32; QEMU startup/memory smoke passed, including 4 MiB flash, 2 MiB PSRAM, the three PSRAM patterns and internal DMA-capable heap smoke.
- The capture-enabled image was never booted in QEMU. The internal DMA heap smoke is not a DMA transfer test. No SPI-slave runtime, MISO, board-electrical or GameCube compatibility result is established.

The initial run 46985380227 failed only because the new test's negative substring assertion also matched the renamed longer field. The exact old SPI2/SPI3 format strings are now rejected instead; the replacement tests passed in final run 46985551306.

### Next engineer sequence

1. Complete the exact HW-747 V0.0.2 physical Phase A evidence package using the procedure and template under `hardware/qualification/hw-747-v0.0.2/phase-a/`. Keep continuity unpowered/disconnected, do not bridge BAT, identify the charger/regulator from exact markings/datasheets, map power domains, capture the specified rails and straps, and obtain independent human review. Keep `NOT_QUALIFIED` until the record actually satisfies the requirements.
2. After safe Phase A disposition, qualify actual-board Phase B: flash/PSRAM startup, native USB Serial/JTAG and ROM-download recovery.
3. Only after pad/power/loading safety is established, run SPI2-only, SPI3 receive-only and paired GPIO13-to-GPIO9 tap paths with a controlled 3.3 V master. Use an analyzer and preserve exact CS/SCLK clock counts, raw MOSI/MISO, firmware hash, sdkconfig, supply and instrument setup.
4. After the one-shot baseline passes and is independently reviewed, add repeated transaction queues, pairing/sequence/drop reporting, DMA alignment/size boundary tests, oversize-clock detection, starvation, CS framing and reset/error recovery.
5. Do not connect the GameCube/EXI host. Do not begin application snooper behavior, PCB release or fabrication while Issue #1 blockers remain open.

**Non-claims:** no physical board measurements or SPI transactions, DMA-engine transfer, logic-analyzer trace, MISO high-impedance/load result, EXI capture, Swiss coexistence test, schematic sign-off or PCB release was produced by PR #3.

## Firmware continuation handoff — capture-profile status separation — merged — 2026-12-03

**Current branch:** `main`  
**PR #4:** [merged](https://github.com/HelaFaye/AllTheFish/pull/4)  
**Feature head:** `e42a92db5d0555af4cb7d62e70ad759d66c8532f`  
**Merge commit:** [`400f4d7e3c61297355e2bdc977fd29a871c771d3`](https://github.com/HelaFaye/AllTheFish/commit/400f4d7e3c61297355e2bdc977fd29a871c771d3)  
**CI:** [47003661995](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995), both jobs passed  
**Qualification artifact:** [15671327280](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15671327280)  
**Issue #1:** open / P0 blocker tracker

### Latest firmware status contract

The capture-enabled image identifies itself as `PLATFORM_PROFILE: CAPTURE_BENCH_OPT_IN`. It reports base flash/PSRAM/internal-heap/SPI-API qualification as `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL`, before the potentially blocking one-shot bench wait. It flushes that result first. The fixture runs only when the base prerequisites pass; otherwise the firmware emits `SPI_CAPTURE_SKIPPED`.

The capture profile does not emit `PLATFORM_QUALIFICATION_PASS/FAIL`. That marker remains exclusive to the normal, capture-disabled image booted by QEMU. The SPI fixture's `SPI_CAPTURE_VECTOR_RESULT` remains a separate fixed-buffer comparison; exact 128-clock framing still requires the analyzer.

### Verified software gate

- Run 47003661995 passed four existing UART parser tests and seven capture/profile contract tests.
- The pinned ESP-IDF v6.1.1 commit and immutable container digest were verified.
- The default profile built with capture disabled and retained all four SPI-slave API symbols.
- The isolated capture profile built with the option enabled and retained `allthefish_spi_capture_experiment_run` plus all four SPI-slave API symbols.
- Only the default image booted in qemu_esp32. Its startup/memory smoke passed: 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB patterns and the 16 KiB internal DMA-capable heap allocation/read/write check.
- The enabled image was never booted. The internal DMA heap test is not a DMA engine transaction. No SPI-slave runtime or electrical behavior was exercised.

### Next engineer sequence

1. Complete physical Phase A on the exact HW-747 V0.0.2 unit using the checked-in template/procedure. Keep continuity tests unpowered and disconnected; do not bridge BAT; identify the charger/regulator and power tree; record rail and strap evidence; obtain independent human review. Retain `NOT_QUALIFIED` until complete.
2. After safe Phase A disposition, perform actual-board Phase B flash/PSRAM startup, native USB Serial/JTAG and ROM-download recovery.
3. Only after safe pad/power/loading conditions are established, run SPI2-only, SPI3 receive-only and paired GPIO13-to-GPIO9 tap paths with a controlled 3.3 V master and logic analyzer.
4. Add repeated queues, sequence/drop counters, DMA boundary cases and fault recovery only after the physical one-shot baseline and analyzer trace are independently reviewed.
5. Do not connect the GameCube/EXI host, start application snooper behavior, or release/fabricate a PCB while Issue #1 blockers remain.

**Non-claims:** no physical board photos/measurements, SPI transaction, DMA-engine transfer, logic-analyzer trace, MISO electrical/load result, EXI capture or Swiss compatibility was produced.

## Latest board-concept review — 2026-12-19

The preliminary SP2 design work is under draft PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6), branch `claude/sp2-board-design`. The branch was reconciled with current `main` using a two-parent merge commit; it is ahead of `main` and no longer behind it.

Two schematic/placement issues have been corrected on the branch:
- TPS22917 C2 now connects CT to VIN (`SW_CT` to `SP2_3V3`), not to GND; its value remains TBD.
- The placement study now counts all three 0402 power-entry parts (D1, C1 and C2), raising the nominal courtyard sum from 24.2 to 27.5 mm².

The PR's board-validation workflow [50466563651](https://github.com/HelaFaye/AllTheFish/actions/runs/50466563651) passed on head `deab6577ccf75ac6e389312278ccea5911d0b555`, including all 22 Phase A tests, four SP2 source/net/design tests, the placement geometry check and generated-file reproducibility. The latest placement-study aggregate is 178.5 mm² of courtyard area in 214.2 mm² of blocks, with 0.94 mm U1-to-contact-top spacing; these are geometric estimates, not routing. The schematic PDF/PNG are stale after the electrical correction. No KiCad ERC/DRC or physical RF/power/mechanical/EXI test is established.
## SP2 EXI software emulation checkpoint — 2026-12-19

The existing qemu_esp32 work branch has an experimental GP-SPI slave model and `esp32s3.exi-host` at commit `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`. AllTheFish now pins this separately at `firmware/sp2-exi/qemu_esp32.commit`; the pre-existing HW-747 QEMU pin remains unchanged.

The existing platform workflow builds the new emulator separately and runs the companion synthetic `firmware/exi-slave` fixture under the AllTheFish ESP-IDF v6.1.1 container. The fixture tests an 8-byte request/status phase, a polled ready signal, and a synthetic 512/1024-byte payload. It is a compatibility/protocol smoke test only—not production firmware and not a finalized wire protocol.

The initial CI result was pending at this checkpoint; it later passed, as recorded under **Full platform workflow evidence** below. That success establishes only agreement between the QEMU model and sample app under virtual time. It does not prove ESP32-S3 output timing, real EXI electrical behavior, SP2 power, signal integrity, SDMMC operation, Wi-Fi/BBA, Swiss integration, or physical compatibility. The qemu model's unarmed-slave and post-buffer behavior are assumptions, not hardware findings.
## SP2 EXI CI failure triage — 2026-12-19

On [run 50467068151](https://github.com/HelaFaye/AllTheFish/actions/runs/50467068151), the separate SP2 QEMU build completed successfully and the ESP-IDF v6.1.1 fixture job passed pin/container setup and artifact download. The fixture build then failed because the downloaded artifact did not preserve the executable bit on the upstream `firmware/exi-slave/build.sh`; the attempted direct execution returned exit 126. The source git tree has mode `100755`, but the downloaded Actions artifact normalizes it.

The workflow now invokes the script explicitly as `sh .../build.sh` in commit `3b410efa0b07867dcf13e2d6f173455ef62c4686`. Initial board validation [50467439190](https://github.com/HelaFaye/AllTheFish/actions/runs/50467439190) passed, and platform run [50467439204](https://github.com/HelaFaye/AllTheFish/actions/runs/50467439204) subsequently passed all four jobs, including the fixture build and six two-phase reads. The stronger 48-read result is recorded below.

This first failure does not establish a v6.1.1 compiler incompatibility; it happened before the compiler was invoked. Check the retried build output before drawing any compatibility conclusion.
## SP2 EXI QEMU fixture — first ESP-IDF 6.1.1 success and expanded rerun — 2026-12-19

Run [50467439204](https://github.com/HelaFaye/AllTheFish/actions/runs/50467439204) passed all four jobs on `3b410efa0b07867dcf13e2d6f173455ef62c4686`. The separate GP-SPI-slave QEMU build and the existing HW-747 QEMU path passed; the synthetic SP2 fixture compiled in the exact ESP-IDF v6.1.1 image and completed six reads at 27 MHz. Reads alternated 512/1024-byte payloads, status sequence advanced 0–5, ready asserted/released for each transfer, and firmware full-length reports were 6/6. QEMU virtual turnaround was 38.3–59.8 µs. This is not silicon timing.

The expanded CI gate passed the SP2 job on [run 50468354180](https://github.com/HelaFaye/AllTheFish/actions/runs/50468354180), head `4cacc4d5c90f2d4c72f52171d189bf492144bc4e`. It applied the exact-match status sequence/state assertion to the downloaded checker and completed 24 reads at 27 MHz plus 24 reads at 1 MHz. Both sweeps alternated 512/1024-byte payloads, validated sequence 0–23 and state 0, checked payload and ready line, and reported descriptor-length matches 24/24. Virtual turnaround was approximately 38–226 µs at 27 MHz and 38–59 µs at 1 MHz; these values are emulator virtual time, not hardware timing.

The documentation/head rerun [50468405570](https://github.com/HelaFaye/AllTheFish/actions/runs/50468405570) subsequently completed successfully, all four jobs green, on head `dd661707e8c657b74288045198838ebc8abca2ce`.

Even a passing expanded run only validates the synthetic fixture against the emulator implementation. No EXI silicon timing, actual electrical signal, SPI/EXI edge shape, connector, power, SDMMC, Wi-Fi/BBA, GameCube/Swiss compatibility, or physical board behavior is proved.
## Full platform workflow evidence — 2026-12-19

Run [50468405570](https://github.com/HelaFaye/AllTheFish/actions/runs/50468405570) completed successfully on `dd661707e8c657b74288045198838ebc8abca2ce`, all four jobs green. The SP2 emulation job passed the 48-read, two-rate sequence/state/payload/ready/length check under ESP-IDF v6.1.1. The independent HW-747 platform job also passed its firmware build and default-profile QEMU startup/memory smoke. Neither result is physical board qualification or silicon EXI timing.

At this checkpoint, PR head `42453bfbecde07a2fe85be01e4c997171541a8f8` was documentation-only newer than this tested workflow logic; board validation [50468664586](https://github.com/HelaFaye/AllTheFish/actions/runs/50468664586) passed, and platform run [50468664608](https://github.com/HelaFaye/AllTheFish/actions/runs/50468664608) had both QEMU build jobs passed. The branch has since advanced through documentation-only updates to `c91489ddb1642dde2596d757af1a4e747a3d14ce`; its board validation [50468872462](https://github.com/HelaFaye/AllTheFish/actions/runs/50468872462) passed, while platform run [50468872476](https://github.com/HelaFaye/AllTheFish/actions/runs/50468872476) reruns the same firmware/QEMU gates.

## Latest CI handoff — KiCad ERC bootstrap — 2026-12-19

**Repository / branch:** `HelaFaye/AllTheFish`, `claude/sp2-board-design`; PR #6 remains open,
draft and mergeable. Preserve the branch; do not merge or release the board.

**Verified before the KiCad workflow addition:**
- Platform run [50469032821](https://github.com/HelaFaye/AllTheFish/actions/runs/50469032821)
  passed all four jobs on `e7b981528125d2f3f275c1058a75d7e15e033b7f`. The SP2 EXI job exercised
  the synthetic ESP-IDF v6.1.1 fixture over 24 reads at each of 27 MHz and 1 MHz; the separate
  HW-747 QEMU job passed its firmware build and software startup/memory smoke.
- Board validation run [50469032825](https://github.com/HelaFaye/AllTheFish/actions/runs/50469032825)
  passed on the same head: 22 Phase A tests, blank 38-pad record validation, four SP2 schematic
  source/design tests, placement geometry and generated-study reproducibility.
- The above are not physical EXI, connector, power, RF, mechanical, SDMMC, Wi-Fi/BBA or Swiss
  compatibility evidence.

**KiCad CI addition:** `.github/workflows/validate-board.yml` now defines a dedicated job using
the official `kicad/kicad:9.0.9` image pinned to manifest digest
`sha256:cef4a572df1465b98fa63cdac88780e0f8d39f03c5493434802bcd92f62123fb`. It checks the exact
CLI version, exports a KiCad netlist and validates it against `nets.json`, writes the complete
schematic ERC report, and exports fresh PDF/SVG renders as an Actions artifact. The first ERC
pass is report-only. A successful job is not a zero-violation ERC claim; inspect the report
before selecting error/warning thresholds or making ERC a blocking gate. Do not run or claim PCB
DRC on the unrouted mechanical envelope as a design signoff.

**Files updated:** `.github/workflows/validate-board.yml`, `hardware/sp2-board/README.md`,
`AGENTS.md`, `docs/engineering/PLAN.md`, `docs/engineering/PROGRESS.md`, and this handoff.

**Current-head verification queued at handoff update:** board workflow
[50469495237](https://github.com/HelaFaye/AllTheFish/actions/runs/50469495237) and platform
workflow [50469495254](https://github.com/HelaFaye/AllTheFish/actions/runs/50469495254), initially
created for head `64e57c3fa9af84318661bf45b73fe60cdf804f94`. Subsequent documentation commits may
cause additional runs; verify the latest run for the actual PR head before reporting results.

**Next actions:**
1. Poll the latest `Validate board definitions` run and inspect the new `sp2-schematic-erc`
   job, including its exact KiCad version, netlist check, report, exports and artifact.
2. If the container or CLI job fails, inspect the job log and correct the workflow without
   weakening the pin or masking parser/erc findings.
3. Inspect the ERC report, classify real electrical-rule issues versus intentional preliminary
   design states, and make evidence-led schematic fixes. Then decide whether error severities can
   become a blocking gate. Do not apply blanket exclusions or add no-connect/power markers merely
   to silence findings.
4. Keep committed PDF/PNG renders marked stale until current output is reviewed. Keep Issue #1
   and G2/G5–G8 open; no PCB layout/fabrication or GameCube-host test is authorized by CI results.

## KiCad workflow retry status — 2026-12-19

The first KiCad container run failed before checkout completed because the official image's
default unprivileged user could not write the GitHub runner-command mount. The workflow now sets
`container.options: --user 0:0`. The next attempt passed checkout and `kicad-cli version`
(`9.0.9`), exported a netlist, then stopped because the image has no `python` executable alias.
The script invocation is now `python3 hardware/sp2-board/schematic/check_schematic.py ...`.
No ERC findings were produced by either attempt.

Current PR head: `2bde2d155f1a9fe63b6976f517f7b3d8ee667542`.
- Board run [50469739485](https://github.com/HelaFaye/AllTheFish/actions/runs/50469739485):
  `validate-hw-747` is green, including 22 Phase A tests, blank pad-record validation, schematic
  source/net checks and placement-study reproducibility. The KiCad job is still queued.
- Platform run [50469739480](https://github.com/HelaFaye/AllTheFish/actions/runs/50469739480):
  both QEMU-builder jobs are still queued.
- PR #6 remains open, draft and mergeable.

The corrected workflow job is configured to export the netlist, execute report-only ERC, and
render PDF/SVG. Do not call ERC passed or clean until the exact current-head job completes and
the report is inspected. If the report has findings, inspect severity, symbol pin electrical
types, intended open nets, power flags, and no-connect markers before changing the design.
Do not blanket-exclude violations or change electrical pin types just to silence ERC. Keep the
generated artifact, inspect every page of the PDF and SVGs, and refresh checked-in visuals only
after the render is reviewed.

No PCB DRC is claimed: the PCB source is an envelope/placement study without routing. Physical
SP2 connector, supply/inrush, EXI timing, RF, clearances, SDMMC and Swiss gates remain open.

## Continuation handoff — KiCad netlist mismatch corrected; current CI pending — 2026-12-19

**Repository / branch:** `HelaFaye/AllTheFish`, `claude/sp2-board-design`  
**PR:** [#6](https://github.com/HelaFaye/AllTheFish/pull/6), open/draft  
**Source fix:** [`d827735acaff567f763ce5c78f052bbd4eecc1e2`](https://github.com/HelaFaye/AllTheFish/commit/d827735acaff567f763ce5c78f052bbd4eecc1e2)

### Diagnosis and correction

Board run [50507722506](https://github.com/HelaFaye/AllTheFish/actions/runs/50507722506) failed in the KiCad netlist contract step. The exported KiCad 9.0.9 board netlist omitted `#FLG01.1`, `#FLG02.1`, `#FLG03.1` because the three power flags are deliberately `on_board no`. The real pins on GND, SP2_3V3 and VDD3P3 matched the net table. The job exited before ERC and image export; do not infer an ERC result from that run.

The implementation retains the three schematic-only `PWR_FLAG` symbols and their net labels for ERC. The generator and `nets.json` now describe the physical/on-board netlist only; the regression suite checks that the ERC flags remain correctly instantiated and mapped but are excluded from the board netlist. `check_schematic.py`, `hardware/sp2-board/README.md` and root `AGENTS.md` document the contract. No net wiring, electrical pin types, ERC severities or no-connect behavior were weakened.

### Current verification

- [QEMU patch workflow 50507578349](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507578349): passed on QEMU PR #6 current head, including patch application, build and qtests.
- [QEMU firmware workflow 50507539704](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507539704): QEMU build, `meshcore-bare` and `t-display-s3` passed at last inspection. Dedicated `exi-slave` is still queued; other unrelated jobs were in progress or queued. Poll before changing PR draft status.
- [AllTheFish platform run 50507722508](https://github.com/HelaFaye/AllTheFish/actions/runs/50507722508): all listed build and firmware emulation jobs passed on the earlier docs head, including repeated synthetic SP2 EXI reads; this uses the previously pinned emulator revision, not the proposed PR revision.
- Current-head reruns after the source correction are queued: [board 50509106091](https://github.com/HelaFaye/AllTheFish/actions/runs/50509106091), [platform 50509106049](https://github.com/HelaFaye/AllTheFish/actions/runs/50509106049).

### Next actions

1. Poll board run 50509106091. Confirm the netlist comparison passes, inspect all ERC findings, and confirm PDF/SVG exports and artifact upload. Do not set ERC thresholds or declare the schematic electrically signed off merely because the job completes.
2. Poll platform run 50509106049; it must continue to preserve the existing separate HW-747 baseline and the independently pinned SP2 EXI emulator fixture.
3. Poll QEMU `exi-slave` job in run 50507539704. Keep QEMU PR #6 draft until its own fixture and required current-head checks pass.
4. Do not update `firmware/sp2-exi/qemu_esp32.commit` until QEMU PR #6 is merged and the resulting master revision passes the AllTheFish ESP-IDF v6.1.1 fixture.
5. Keep Issue #1 and all physical SP2 connector, supply/inrush, EXI timing/electrical, RF, SDMMC, Swiss and PCB-routing blockers open. The PCB remains a mechanical placement study, not a fabrication-ready design.

## Current verification and next gates — 2026-12-19

**AllTheFish PR:** [#6](https://github.com/HelaFaye/AllTheFish/pull/6), branch `claude/sp2-board-design`, head `544d4c2c03e580a3247e5061b7ff39cbd1d42041`, still draft.

### Passed current-head CI

- Board run [50509220605](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605): both `validate-hw-747` and `sp2-schematic-erc` passed. The corrected on-board netlist contract matches KiCad export. Artifact [17318298322](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605/artifacts/17318298322) includes ERC report, PDF and SVG.
- KiCad 9.0.9 ERC output: 104 messages, **0 errors and 104 warnings**. Exactly 52 symbol-library lookup warnings and 52 footprint-library lookup warnings. Missing entries include `Device`, `Connector`, `Power_Management`, `Resistor_SMD`, `TestPoint`, `Capacitor_SMD`, `Diode_SMD` and `Package_DFN_QFN`. The workflow is still report-only. Do not call this a clean ERC. Fix library-table bootstrap deterministically and retain all design-rule findings.
- Platform run [50509220677](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220677): all four jobs passed, including current branch's ESP-IDF v6.1.1 synthetic SP2 read fixture and separate HW-747 baseline. The SP2 fixture uses the existing pinned QEMU SHA, not the pending upstream PR revision.

### QEMU PR current-head CI

- [QEMU patch workflow 50507578349](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507578349) passed build and qtests.
- [QEMU firmware workflow 50507539704](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507539704) passed all matrix jobs, including the `exi-slave` build and two-phase runtime test.
- Keep AllTheFish `firmware/sp2-exi/qemu_esp32.commit` on `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8` until QEMU PR #6 is merged and the exact resulting master revision passes the AllTheFish v6.1.1 fixture.

### Ordered next work

1. Fix the KiCad CI's stock symbol/footprint library table loading. The current workflow chooses the first `find` result from potentially multiple tables; inspect which file it selects and the table paths KiCad actually reads. Prefer an explicit stock KiCad 9 template path and assert key required nicknames exist before running ERC. Then rerun board CI and confirm the warning count falls without suppressing real ERC findings.
2. Review the generated schematic PDF/SVG from artifact 17318298322, including all sheets/regions, then decide whether the schematic symbols/annotations need presentation changes. The current artifact exists but has not been visually reviewed in this handoff.
3. QEMU PR #6 has green current-head CI; it can move to ready-for-review after the patch diff is reviewed. Do not auto-merge without review.
4. After merge, fetch the exact new qemu_esp32 master SHA, update only the separate `firmware/sp2-exi/qemu_esp32.commit`, and rerun AllTheFish platform CI against it. Leave the HW-747 QEMU pin untouched.
5. The next small upstream emulator contribution should expand transfer-abort/reset recovery and GDMA descriptor boundary/partial-transfer qtests; then add GP-SPI slave CS/SCLK/MOSI/MISO waveform visibility in the logic analyzer. Keep each PR small and source-backed.
6. Keep physical AllTheFish blockers open: console connector orientation, 3.3 V supply/inrush, EXI I/O timing and electrical loading, SDMMC, RF, Swiss integration, and routed PCB/DRC. QEMU cannot resolve these.


## Continuation — deterministic KiCad library bootstrap; QEMU PR ready for review — 2026-12-19

**AllTheFish repository:** `HelaFaye/AllTheFish`, branch `claude/sp2-board-design`  
**PR:** [#6](https://github.com/HelaFaye/AllTheFish/pull/6), open/draft at this checkpoint  
**Commit:** [`e3fe1cb53a58ad08df858e0519f7321e6db0cbf7`](https://github.com/HelaFaye/AllTheFish/commit/e3fe1cb53a58ad08df858e0519f7321e6db0cbf7)

### KiCad diagnosis and source change

The prior KiCad 9.0.9 report from run [50509220605](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605) contained 104 warnings and 0 errors. The job log showed these were missing stock library nicknames, not 104 separate schematic or electrical findings. The prior workflow selected the first matching `sym-lib-table` and `fp-lib-table` found anywhere under `/usr/share/kicad`, so the chosen templates were not deterministic and did not populate the referenced stock libraries.

Commit `e3fe1cb`:
- Adds `hardware/sp2-board/schematic/configure_kicad_libraries.py`, which generates complete sorted global tables from the pinned KiCad image's installed stock directories, includes the SP2 project symbol and footprint libraries, and fails before KiCad if any referenced nickname is absent.
- Adds `test_configure_kicad_libraries.py` with three unit tests covering table generation and missing-library/project-library failures.
- Replaces the arbitrary `find`-based workflow step with the configurator and updates `AGENTS.md`, `hardware/sp2-board/README.md`, and `docs/engineering/PLAN.md`.
- Does not change schematic connectivity, ERC severity, symbol electrical types, or physical BOM/PCB markers. ERC remains report-only.

### CI state at handoff

- Board validation [50512128709](https://github.com/HelaFaye/AllTheFish/actions/runs/50512128709) and platform validation [50512128708](https://github.com/HelaFaye/AllTheFish/actions/runs/50512128708) were queued on the exact new head at the time this section was written. Poll all jobs, inspect the configurator preflight output and new ERC report, and record the warning/error counts only after examining the artifact.
- Previous board pass [50509220605](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605) established netlist match, PDF/SVG export, but 104 library warnings; artifact [17318298322](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605/artifacts/17318298322).
- Previous platform pass [50509220677](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220677) passed all four jobs, including the ESP-IDF v6.1.1 synthetic two-phase SP2 fixture, on the prior documentation head.

### QEMU upstream PR

[HelaFaye/qemu_esp32 PR #6](https://github.com/HelaFaye/qemu_esp32/pull/6) is now **ready for review**, open and unmerged, at `3a6d59fecc08c2dccb43605c591b084c81f8aa09`. Its current-head patch workflow [50507578349](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507578349), legacy ESP-IDF run [50507539637](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507539637), QEMU patch push run [50507539686](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507539686), and firmware matrix [50507539704](https://github.com/HelaFaye/qemu_esp32/actions/runs/50507539704) all passed, including the `exi-slave` build and synthetic two-phase reads.

Review scope: ESP32-S3 GP-SPI slave behavior plus a test-side GP-SPI master and QEMU qtests/ESP-IDF fixture. The test master does not emulate GameCube EXI channel arbitration, address decode, EXI DMA, console-side interrupt behavior or the physical bus. Unarmed-response and 0xFF fill assumptions are not TRM guarantees. QEMU timing is virtual time, not silicon MISO timing.

### Next work

1. Confirm current-head board/platform CI, review the new ERC report and fresh PDF/SVG, and update this handoff with actual results.
2. Do not merge QEMU PR #6 without review. After a merge, fetch the exact new master SHA and run AllTheFish' ESP-IDF v6.1.1 fixture on that revision before updating only `firmware/sp2-exi/qemu_esp32.commit`; leave the separate HW-747 pin untouched.
3. Next upstream emulator PR should add aborted-transfer/reset-during-transaction recovery tests and GDMA descriptor-boundary/partial-transfer coverage. Add logic-analyzer visibility of GP-SPI slave CS/SCLK/MOSI/MISO separately after the state/descriptor cases are robust.
4. Keep connector orientation, SP2 3.3 V supply/inrush, EXI electrical/timing, RF, SDMMC, Swiss integration, routed PCB and DRC as physical/open gates. The SP2 PCB is still an envelope/placement study, not a fabrication-ready design.


## Follow-up — fixture correction, old render review, and current CI — 2026-12-19

**Current code commit:** [`7f6a3dde190fcaf63285ec09f171fd81024cf263`](https://github.com/HelaFaye/AllTheFish/commit/7f6a3dde190fcaf63285ec09f171fd81024cf263)

The missing-stock-library unit test originally removed the only test symbol library. This correctly triggered the configurator's "no *.kicad_sym libraries found" guard before the targeted missing-nickname check. The fixture was corrected to retain a second mock stock library while removing the referenced `Device` library. All three configurator unit tests pass locally.

Fresh PR-head runs:
- Board validation [50512832375](https://github.com/HelaFaye/AllTheFish/actions/runs/50512832375), including both `validate-hw-747` and `sp2-schematic-erc`.
- Platform validation [50512832349](https://github.com/HelaFaye/AllTheFish/actions/runs/50512832349), including the HW-747 and separate SP2 EXI QEMU builds.
Both were queued when this note was written. Poll these exact runs and inspect the new ERC output/artifact after completion.

The previous render artifact [17318298322](https://github.com/HelaFaye/AllTheFish/actions/runs/50509220605/artifacts/17318298322) was downloaded and reviewed. It contains one A3 landscape sheet. At full-page scale the schematic is visible with no page-edge clipping or missing render. The component labels are small at overview scale, and J2's long value string sits over the connector symbol body; consider adjusting value placement during later presentation cleanup. This is not an electrical review or physical qualification. The associated ERC report remains the old pre-bootstrap result (104 missing-library warnings, 0 errors).

Do not declare the new KiCad preflight or ERC result clean until run 50512832375 completes and the exact new report is inspected. Keep ERC report-only and retain all physical blockers.



## Handoff — after qemu_esp32 PR #6 merge — 2026-12-19

### Current branch and pin

- AllTheFish work branch: `claude/sp2-board-design`, previously at
  `4ca74805aee71fc7f8d9da2ad0ecdefc1eed3ce4`; this handoff/pin update is committed on top of it.
- qemu_esp32 PR [#6](https://github.com/HelaFaye/qemu_esp32/pull/6) is merged to `master` with
  merge commit [`79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`](https://github.com/HelaFaye/qemu_esp32/commit/79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff).
  QEMU `master` was verified at that exact SHA.
- `firmware/sp2-exi/qemu_esp32.commit` now contains `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`.
  `.github/workflows/platform-bringup.yml` verifies that exact value. The separate
  `firmware/hw747-platform/qemu_esp32.commit` was not changed.
- The exact-SHA AllTheFish platform gate is the immediate active gate. The previous
  [50530242589](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242589) pass is baseline
  evidence only; it used `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`, not the merged QEMU revision.

### Verified CI and artifacts

- QEMU PR #8 current cumulative head `9b0ae3df95801ab3ef40963e6906ac2cec423ae1` passed:
  - patch/build/QTests [50530153855](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530153855)
  - secondary Espressif build/test [50530148442](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148442)
  - firmware matrix [50530148427](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148427), 9/9 jobs
  - legacy ESP-IDF 4.1 [50530148448](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148448)
- The GPIO-matrix qtest passed as `/xtensa/esp32s3/gpio/peripheral_input_matrix`; all five EXI-host tests passed, including chained GDMA and soft-reset/re-arm.
- AllTheFish board run [50530242577](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242577) passed. ERC: 0 errors, 2 retained `lib_symbol_mismatch` warnings (Y1, J2); netlist: 33 nets / 143 pins. Artifact [17327040815](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242577/artifacts/17327040815).
- AllTheFish platform run [50530242589](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242589) passed all four jobs on the earlier pin `4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`; it completed 24 two-phase reads at 27 MHz and 24 at 1 MHz. Do not attribute that run to the merged SHA.
- Issue [#1](https://github.com/HelaFaye/AllTheFish/issues/1) now distinguishes the old pinned-baseline pass from the merged-revision gate. No physical blocker was closed.

### QEMU PR state

- [PR #6](https://github.com/HelaFaye/qemu_esp32/pull/6): merged at `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`.
- [PR #7](https://github.com/HelaFaye/qemu_esp32/pull/7): open, non-draft, mergeable, still based on `feat/esp32s3-gpspi-slave-exi-host`; head `961b87a2aef4af36e889a736dbf95d5b27f541de`.
- [PR #8](https://github.com/HelaFaye/qemu_esp32/pull/8): open, draft, mergeable, still based on `test/esp32s3-gpspi-reset-gdma-chains`; head `9b0ae3df95801ab3ef40963e6906ac2cec423ae1`.
- Keep the order #6 (done) → retarget/revalidate/merge #7 → retarget/revalidate/merge #8. Merge commits preserve the original stacked ancestry; avoid force-pushing/re-writing the shared branches. Before each integration, inspect the effective PR diff after changing its base to `master`.

### Review follow-up and non-claims

The test-side EXI host currently declares `XFER_MAX=8192` while `LINE_MAX_LEN=16384` also needs space for the `xfer <hz> ` prefix and terminator. A full 8 KiB hex payload cannot fit. The current AllTheFish fixture uses at most 1 KiB, so the passing fixture is unaffected; add a focused boundary test/fix before relying on the advertised maximum.

No physical EXI timing, console compatibility, SP2 power/inrush, connector fit, RF, SDMMC, Wi-Fi/BBA, Swiss integration, routed PCB, PCB DRC, fabrication, or HW-747 Phase A/B qualification is claimed. Do not connect the GameCube host or treat emulator turnaround as silicon timing.

### Next actions

1. Find the AllTheFish platform run triggered by this pin/workflow commit. Confirm the fetched QEMU payload SHA equals `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`, inspect both 27 MHz and 1 MHz fixture results, and require all jobs to pass.
2. After that exact-SHA gate passes, retarget PR #7 to `master`. Verify that the effective diff contains only patch 0045 / linked-GDMA and reset tests, run the updated-base workflows, then merge using a merge commit.
3. Retarget PR #8 to `master` after #7 merges. Verify its effective diff is only the GPIO-matrix follow-up, rerun the exact-base checks, and only then mark it ready for review/merge.
4. Update the AllTheFish pin again only after a later QEMU PR is merged and its exact resulting SHA is explicitly validated with the ESP-IDF v6.1.1 SP2 fixture.


## Handoff — SD2SP TF V1.3 donor inspection — 2026-12-19

The owner identifies the adapter in hand as **SD2SP TF V1.3**. It is likely the SD2SP2 Pro V1.3 / Bitfunx-style two-board adapter, not the single-board SD2SP2 Nano. Product photographs show the general right-angle arrangement. The actual specimen has not yet been independently inspected, so treat that identification as provisional.

### Proposed reuse strategy

Investigate reusing the owner's vertical SP2 insertion PCB as a donor/temporary module and build a new AllTheFish horizontal main PCB around it. Keep the AllTheFish unified-slave architecture and SD2SP2-derived mating geometry. Do not copy the donor's direct-SD electrical circuit. The SD2SP2 Pro 2.0 CAD is secondary reference only if the actual V1.3 specimen differs.

The public `silverstee1/SD2SP2-Pro` source includes first-generation Inner/Outer KiCad boards:
- inner PCB: 1.2 mm specified, SD2SP2 edge fingers and a 2×4 2.54 mm right-angle male header;
- outer PCB: 2.0 mm specified, microSD circuit and mating 2×4 female socket.
This source is a useful mechanical reference, but do not assume that the in-hand V1.3 specimen exactly matches those files.

### Required physical inspection

1. Photograph both faces, all version markings and the assembled right-angle interconnect.
2. Measure the vertical board thickness/bevel, edge contacts, insertion depth, and 2×4 header pitch/orientation.
3. Continuity-map all eight edge contacts to the eight header pins on the actual specimen. Resolve the donor CAD's SD-centric DI/DO names against AllTheFish's console-direction names before designing the new main-board socket.
4. Check the header/socket engagement and mechanical support. Avoid making solder joints carry insertion loads without a separate retention path.
5. Keep the curved SP2-bay arc and adjacent clearance reserved for possible future use; do not place components, tracks or board material there until the full 3D envelope is measured in a DOL-001.

Do not modify the donor board or fabricate an adapter as a substitute for inspection. No new board geometry, electrical claims, EXI timing evidence or fabrication approval is implied by this handoff.


## R&D update — SD2SP TF V1.3 public donor-CAD audit — 2026-12-19

**Current AllTheFish branch/head before this documentation update:** `claude/sp2-board-design` /
`47983c5ecb32536db4aae06bc9d5a88a02ce3761`. PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6)
remains open and draft; this work is research/documentation only. Do not merge as a consequence of this update.

### Source-backed findings

- Public reference reviewed: [silverstee1/SD2SP2-Pro](https://github.com/silverstee1/SD2SP2-Pro)
  at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`. It holds both first-generation and Pro 2.0
  Inner/Outer KiCad projects, plus a Pro 2.0 assembly STEP model.
- The inspected Pro 2.0 inner PCB maps each SP2 edge contact pad 1–8 directly to the same-numbered
  2×4 right-angle header J1 pad. Use this as a provisional continuity worksheet only.
- The Pro 2.0 outer J2 female socket leaves position 3 unconnected. That reflects its direct-SD
  circuit; do not copy this omission without separately deciding AllTheFish `SP2_INT` handling.
- README mechanical specs (1.2 mm inner / 2.0 mm outer) conflict with the Pro 2.0 KiCad files'
  nominal 1.6 mm thickness field / 1.51 mm dielectric stackup. Require measurements from the
  owner's actual V1.3; no thickness or connector-height assumption is approved.
- The public repository LICENSE is MIT, `Copyright (c) 2019 citrus300psi`. No Pro CAD or circuit
  files were copied. Preserve attribution if substantial source geometry is ever adapted.

### Current evidence and caveats

- The owner identifies the physical product as `SD2SP TF V1.3`; its exact PCB revision is not
  proven to equal Pro 1.x or Pro 2.0 source files.
- The eight same-numbered contact/header connections are CAD-derived, not physically measured.
- [Board validation 50544659165](https://github.com/HelaFaye/AllTheFish/actions/runs/50544659165)
  and [platform validation 50544659174](https://github.com/HelaFaye/AllTheFish/actions/runs/50544659174)
  passed on prior PR head `47983c5...`. Platform fixture: 24 two-phase reads at 27 MHz and
  24 at 1 MHz; separate HW-747 QEMU boot/memory smoke also passed. These are emulated software
  results only.
- Board is still an unrouted concept. No physical continuity, connector fit, DOL-001 clearance,
  power/inrush, RF, EXI silicon timing, Swiss integration, PCB DRC, or fabrication result exists.

### Ordered next work

1. Use [hardware/sp2-board/donor-inspection.md](../../hardware/sp2-board/donor-inspection.md)
   to photograph both board faces and the edge-on assembly; capture markings and pin-1 orientation.
2. With the adapter unpowered and disconnected, continuity-map all eight edge contacts to the
   2×4 header and check for unintended shorts. Record raw meter displays and probe points.
3. Measure insertion PCB and carrier thickness, finger/bevel/insertion geometry, header pitch,
   connector engagement, board angle and the complete assembly envelope.
4. Measure the DOL-001 bay, including the reserved curved/arc volume. Keep that volume unallocated
   for possible future use.
5. Only after those data exist, model the two perpendicular PCBs and choose whether to retain the
   donor's right-angle interconnect. Keep AllTheFish's original unified-slave circuit architecture;
   do not copy the donor's SD-card circuit.


## Additional R&D — Pro 2.0 interconnect component package — 2026-12-19

The Pro 2.0 BOM names the Amphenol EconoStik `10129382-908002BLF` right-angle male header and
Samtec `SSW-104-22-F-D-VS-K-TR` female socket. Amphenol's official page lists a 5.84 mm mating
length, 2.29 mm tail and no retention feature. Samtec's official product page confirms the 2.54 mm
pitch; the distributor listing reports 8.51 mm insulator height. These are Pro 2.0 BOM references,
not confirmed V1.3 donor components.

**Mechanical consequence:** if this header is used, connector engagement alone is not a proven
retention strategy. The horizontal main board needs an independent support/load path so insertion
and extraction forces are not borne only by the header/socket solder joints. Do not equate the
socket housing height with the assembled board separation; use the exact part drawing and
measure the physical mating stack.

Reference: [Amphenol EconoStik](https://www.amphenol-cs.com/product/10129382908002blf.html),
[Samtec SSW](https://www.samtec.com/products/ssw-104-22-f-d-vs-k),
and [distributor dimensions](https://www.digikey.com/en/products/detail/samtec-inc/SSW-104-22-F-D-VS-K-TR/7892510).
No part on the in-hand V1.3 has been identified, and no retention or mechanical test has been run.


## Historical R&D correction — Pro 2.0 BOM / J2 land-pattern conflict — 2026-12-19 (superseded; drawing interpretation corrected 2026-12-20)

> Retained for traceability. This section incorrectly called 1.78 mm the pad-row spacing and advised against Pro outer J2. In the Samtec SSW-DVS drawing, 1.78 mm is centreline-to-inner-pad-edge, 8.64 mm is outside-edge span, and the recommended row-centre spacing is 6.10 mm. The current owner-directed Pro footprint decision is recorded at the top of this handoff.


A second interconnect check supersedes any prior suggestion that the Pro 2.0 BOM-listed female
socket is a straightforward match for the embedded J2 footprint.

- Pro 2.0 inner J1's KiCad generic 2×4 header footprint has 2.54 mm row spacing and 2.54 mm pitch.
  This agrees with the Amphenol 10129382 recommended 0.100 in square hole matrix.
- The Samtec SSW-104-22-F-D-VS-K-TR is an SSW-DVS SMT socket. The 0.070 in (1.78 mm) callout is centreline-to-inner-pad-edge, not pad-row spacing. Samtec's recommended pad-row centres are 6.10 mm, with 2.54 × 1.27 mm lands and 2.54 mm pitch along each row.
- Pro 2.0 outer J2 actually embeds generic KiCad
  PinSocket_2x04_P2.54mm_Vertical_SMD; its pad centers are x ±2.52 mm and y
  −3.81/−1.27/+1.27/+3.81 mm, so its rows are 5.04 mm apart.
- The recommended Samtec land pattern (6.10 mm row centres / 2.54 × 1.27 mm) and the actual Pro J2 footprint (5.04 mm / 3 × 1 mm) conflict. Treat this as a known donor land-pattern mismatch, not proof that the retail V1.3 is defective. The exact Pro connector MPN pair and footprint assignment remain selected per owner instruction.
- Samtec describes the SSW contact system as high-retention; Amphenol lists no retention feature
  for its male header. No mated assembly withdrawal-force value or assembly retention result was
  established.

The Pro 2.0 public CAD remains useful for the concept and provisional edge-contact/header net
mapping, but it is not a trustworthy drop-in interconnect design as currently documented. The
owner's SD2SP TF V1.3 may use different parts and is not implicated by this source discrepancy.

**Next action:** photograph the V1.3 connector body and markings; inspect actual pad/lead geometry;
then measure and continuity-map the donor itself. Do not draft the new main-board socket footprint
from Pro 2.0 J2. Keep the curved arc reserve untouched.


## R&D follow-up — SP2 edge-finger geometry cross-check — 2026-12-19

Positive reference finding: original SD2SP2 V1.2a, Pro 2.0 inner-board P1 and the current
AllTheFish `SP2_EdgeFinger_SD2SP2` footprint all encode eight 1.5 × 7.0 mm contact lands
at 1.0 mm pitch, alternating on opposite copper faces. Original V1.2a / AllTheFish assign odd
pads to F.Cu and even pads to B.Cu; Pro 2.0 uses the same dimensions but its P1 sits on B.Cu
at 180°, reversing the face assignment. Original V1.2a and AllTheFish specify 1.2 mm board
thickness; Pro 2.0 board metadata says 1.6 mm while its README recommends 1.2 mm.

This supports retaining the original contact geometry in AllTheFish. It does not establish that
the in-hand SD2SP TF V1.3 uses the same copper layout, face orientation, board thickness or
surface finish. Use the actual donor's markings, photos and unpowered continuity measurements
before confirming which side faces inside/outside or adapting the header.

The connector BOM/footprint conflict documented above remains unresolved; do not use Pro 2.0's
outer J2 as the new main-board footprint.


## R&D update — schematic-derived split-board contract — 2026-12-19

**Logical pin numbering is now specified without assuming physical measurements.**

- Pro 2.0 Inner schematic: donor SerialPort P1 pins 1–8 wire directly to 2×4 male-header J1 pins 1–8 in numerical order.
- AllTheFish schematic/net contract: current edge-finger J1 pins 1–8 are `SP2_3V3`, GND, `SP2_INT`, `SP2_CLK`, `SP2_GC_OUT`, `SP2_GC_IN`, `SP2_CS`, GND. MCU endpoints: U1 pin 15 GPIO10 CS; pin 16 GPIO11 GC_OUT; pin 17 GPIO12 CLK; pin 18 GPIO13 GC_IN; pin 19 GPIO14 INT.
- This defines a provisional passive daughterboard: each edge finger connects to the same-numbered pin of its right-angle male header. The mainboard's matched female socket routes the same pin numbers to the AllTheFish main circuit.
- Contact 1 carries raw `SP2_3V3` to the mainboard load-switch input. U2 TPS22917DBV has VIN1 / ON3 on raw SP2_3V3, CT4 via C2 to VIN, QOD5 open, and VOUT6 on `+3V3`. This matches TI's DBV pin table/CT wiring; it is not a power qualification.
- Contact 3 INT is kept in the logical contract but remains optional; R6 10 kΩ pull-up is DNP and Swiss offers no SP2 interrupt. Firmware must work by polling.
- Keep the donor's microSD/SD-SPI/OR-gate circuit out of the daughterboard. The AllTheFish mainboard's microSD is behind the ESP32-S3 on 4-bit SDMMC.
- Canonical documents: [split-board-interface.md](../../hardware/sp2-board/split-board-interface.md) and [split-board-interface.json](../../hardware/sp2-board/schematic/split-board-interface.json).

The contract is **schematic-derived only**. The retail V1.3 may differ from Pro 2.0. Still unverified: physical contact-to-header continuity, pin-1 location/viewing side, copper-face orientation, component identity, connector row pitch/mating axis, retention, board separation, finger dimensions, console fit, SP2 supply/inrush, and real EXI timing. Do not fabricate or select the new female socket from Pro 2.0 J2.


## Two-sheet SP2 schematic continuation — 2026-12-19

The logical interface is now represented by separate schematic sheets instead of showing the SP2 edge-finger symbol mounted on the mainboard.

- Mainboard: hardware/sp2-board/schematic/AllTheFish_SP2.kicad_sch uses an abstract 2×4 receptacle symbol for J1. Pin numbers 1–8 retain their AllTheFish net assignments; J1 has no selected footprint.
- Daughterboard: hardware/sp2-board/schematic/AllTheFish_SP2_Daughterboard.kicad_sch shows the SP2 edge finger as J1 and an abstract same-numbered 2×4 header as J2. daughterboard-nets.json is its separate expected-net contract and records one-to-one J1-to-J2 pin nodes. It is not a routed layout and does not specify trace geometry.
- Generator: hardware/sp2-board/schematic/gen_schematic.py writes both schematic sheets, the project symbol library, and both netlist JSON files.
- CI: validate-board.yml preflights both sheets, exports both KiCad netlists, compares each with its own JSON contract, and produces report-only ERC plus PDF/SVG artifacts for each.
- The abstract connector's odd/even two-column pin-numbering is only a logical symbol convention. It does not specify which side is viewed, physical pin-1 location, pitch, row spacing, connector type, mating direction or footprint.
- The daughterboard remains passive copper topology. Do not add donor microSD/SD-SPI/OR-gate circuits. The horizontal mainboard retains ESP32-S3 as sole SP2 EXI device and microSD on 4-bit SDMMC.
- Exact-head board run [50551550422](https://github.com/HelaFaye/AllTheFish/actions/runs/50551550422) passed on `ed27868dcb432925f570164020c0e9d5f9bc37f0`: 22 hardware-validator tests, 13 schematic/design-rule tests, mainboard 33 nets / 143 pins, daughterboard 7 nets / 16 pins, and PDF/SVG exports for both sheets.
- Mainboard ERC is report-only with 0 errors / 2 existing `lib_symbol_mismatch` warnings (Y1 and J2); daughterboard ERC is 0 errors / 0 warnings. Artifact [17335158135](https://github.com/HelaFaye/AllTheFish/actions/runs/50551550422/artifacts/17335158135) contains both exported netlists, ERC reports, PDFs and SVGs. Both schematic renderings were inspected; no physical orientation is asserted.
- Platform run [50549319254](https://github.com/HelaFaye/AllTheFish/actions/runs/50549319254) passed all four software/emulator jobs on the previous software head. Keep its scope limited to software/emulation evidence.
- Keep PR #6 draft. Continue with connector-neutral schematic development; do not select a footprint or release/merge a PCB until separately qualified.
- Physical V1.3 identity, pin-1 orientation, eight continuity paths, connector family/mating/retention, board thickness/bevel, mechanical support, reserved arc, SP2 rail/inrush, EXI timing, RF and Swiss compatibility all remain unverified.


## Passive daughterboard reuse reference and topology correction — 2026-12-19

The public SD2SP2 Pro first-generation and Pro 2.0 inner-board PCB files were inspected at commit `ea0657616986a5dfb90fe1a38fafc9c63941c21b`. Each is a passive two-footprint inner board: an SP2 edge-finger set and a right-angle 2×4 through-hole male header. Both files route each edge contact to the same-numbered header pin. The extracted outline bounding box is 36.5 × 19.0 mm, with 2.54 mm header pitch, 1.5 × 7.0 mm finger pads at 1.0 mm pitch, 40 track segments and 19 GND stitching vias; there are no signal vias.

**Important topology correction:** the public inner PCB keeps contact 2 on its `/GND` plane and contact 8 on a separate `Net-(J1-Pad8)` path. The AllTheFish daughterboard schematic previously shorted those returns together. It now preserves two independent insertion-board conductors, `SP2_GND_CONTACT_2` and `SP2_GND_CONTACT_8`. Both remain `GND` on the horizontal mainboard. The test suite now asserts this.

The public board places P1 on B.Cu at 180° (odd pads B.Cu, even pads F.Cu), opposite to the current AllTheFish V1.2a-derived footprint convention. Both source PCBs say 1.6 mm in board metadata, while the project's README recommends a 1.2 mm inner board. First-generation and Pro 2.0 outline primitive counts differ (30 vs 38). These are reasons to inspect the actual V1.3; do not copy or manufacture from either source. Full source-derived metrics and route-layer table: `hardware/sp2-board/study/daughterboard-reference-layout.md`.

Keep PR #6 draft. No daughterboard PCB layout has been made or selected. Physical V1.3 identity, continuity, finger thickness/bevel, pin-1 side, retention, connector fit, DOL-001 clearance, SP2 current/inrush and real EXI timing remain open. Keep the curved/arc reserve unallocated.

## Daughterboard reference study and separate ground-return validation — 2026-12-19

- Public source inspected: silverstee1/SD2SP2-Pro commit `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, first-generation and Pro 2.0 inner PCB files. Full metric and provenance record: `hardware/sp2-board/study/daughterboard-reference-layout.md` and `.json`.
- Both public inner-board PCBs show two footprints (edge fingers + right-angle 2×4 male header), eight 1:1 contact-to-header paths, 40 copper track segments, 19 GND vias, no signal vias, and 36.5 × 19.0 mm extracted outline bounds. First-generation and Pro 2.0 outline primitive counts/GND-zone layers differ.
- Contact 2 is on the public source GND plane; contact 8 has its own routed net. AllTheFish now preserves separate daughterboard-local nets `SP2_GND_CONTACT_2` and `SP2_GND_CONTACT_8`; both land on mainboard GND.
- Stackup and orientation remain source discrepancies: PCB metadata says 1.6 mm while README recommends 1.2 mm; Pro edge-finger odd/even face assignment is opposite the AllTheFish V1.2a-derived baseline. Do not copy these values/faces without physical V1.3 proof.
- Exact code head `6c5530dfd92996c302df9c73515cfd21e1e83267` passed board run [50554451539](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539): 22 HW-747 tests, 19 schematic/reference tests, mainboard 33/143, daughterboard 8/16, main ERC 0 errors / 2 warnings and daughter ERC 0/0. Artifact [17336725915](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539/artifacts/17336725915).
- Platform run [50554451497](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451497) has both QEMU builders passed; runtime jobs were in progress when this handoff entry was written.
- No physical V1.3 identity, continuity, orientation, retention, DOL-001 clearance, power/inrush, EXI timing or fabrication fit is established. Keep PR #6 draft and the curved/arc reserve unallocated.



## Handoff closeout — exact-head split-board validation — 2026-12-19

**Current working branch:** `claude/sp2-board-design`.  
**Validated design/code head:** `84339cb47234f6627ac520d3dd757fe4186147f9`.  
**PR:** [#6](https://github.com/HelaFaye/AllTheFish/pull/6), open, draft, mergeable at the time of the validation; no merge performed. Documentation-only closeout commits follow the validated code head.

### Exact-head results

- Board validation [50554866470](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866470) passed: 22 HW-747 validator tests and 20 schematic/reference tests. KiCad 9.0.9 checked 33 mainboard nets / 143 pins and 8 daughterboard nets / 16 pins. Mainboard ERC has 0 errors and 2 report-only `lib_symbol_mismatch` warnings (Y1 and J2); daughterboard ERC has 0 errors and 0 warnings. Both schematic sheets exported PDF/SVG. Artifact [17336298867](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866470/artifacts/17336298867).
- Platform validation [50554866472](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472) passed all four jobs: both QEMU builders, HW-747 platform smoke, and SP2 EXI emulation.
- The SP2 fixture was checked against the pinned companion revision `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff` in `firmware/sp2-exi/qemu_esp32.commit`. It completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 reads passed, all 48 firmware reports contained the full length, and status progressed through `a7f11700`.
- The separate HW-747 QEMU dependency remains pinned at `47327463992ef6c4ba9dcc6154a21c6148a943ff`. QEMU smoke reported ESP32-S3 revision 0, two cores at 160 MHz, 4 MiB flash image / physical flash, 2 MiB PSRAM, passing 4 KiB, 64 KiB and 256 KiB PSRAM tests, and passing internal DMA-capable heap allocation/read/write. This does not test a DMA-engine transaction, SPI-slave runtime, or physical HW-747 behavior. Three ESP-IDF Kconfig choice-symbol notes were emitted; build and QEMU smoke succeeded.
- Platform artifacts: [HW-747 qualification 17336303352](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17336303352), [SP2 EXI fixture 17335704671](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17335704671), [SP2 QEMU payload 17336258078](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17336258078), [HW-747 QEMU payload 17335529976](https://github.com/HelaFaye/AllTheFish/actions/runs/50554866472/artifacts/17335529976).

### Current design boundary

- The passive daughterboard remains an eight-path schematic/net-contract only. Contacts 2 and 8 are separate daughterboard-local conductors and meet mainboard GND only on the horizontal mainboard.
- Public Pro first-generation / Pro 2.0 inner-board CAD remains a cited geometry/topology reference, not a copied layout or proof that the in-hand retail `SD2SP TF V1.3` uses the same PCB, connector, thickness, face assignment or pin orientation.
- The Pro 2.0 BOM/outer-socket footprint row-spacing conflict remains unresolved. Do not copy that female footprint or infer its connector compatibility.
- No AllTheFish daughterboard PCB, connector footprint selection, routed copper, PCB DRC, fabrication output, physical fit or hardware qualification exists. Keep PR #6 in draft.
- Keep the curved/arc-shaped SP2-bay reserve unallocated. G5 remains open/P0 for actual V1.3 identity, eight-path continuity, orientation, mechanical dimensions and retention, DOL-001 clearance, SP2 rail/inrush and real EXI timing.

### Ordered next steps

1. Keep the two-sheet schematic and split-net contract as the logical source of truth; retain the independent contact-2/contact-8 daughterboard return paths.
2. When the actual V1.3 unit is accessible, document both faces, markings, orientation and connector body; perform unpowered continuity mapping of all eight contacts to the header and measure the insertion/header stack.
3. Resolve physical pin-1/viewing side, copper-face assignment, connector family/pitch/row spacing, mating axis, retention/load path, board thickness/bevel and insertion depth from the specimen and manufacturer drawings.
4. Measure the complete DOL-001 assembly envelope, including the reserved arc, before selecting any PCB outline or placement.
5. Only then evaluate a routed daughterboard or footprint reuse. Do not import a public donor layout, reuse Pro 2.0 J2, add donor SD-SPI circuitry, or make fabrication claims from schematic or QEMU results.

No physical measurements are currently available in this handoff. The CI evidence above does not close the physical gates.



## Current PR-head workflow closeout — 2026-12-19

The documentation-updated PR head `ba18847f34315c9351e88e1b6ff80e0a77639993` has passed both board and platform workflows:

- [Board validation 50555390931](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390931): 22 HW-747 inventory tests and 20 schematic/reference tests passed. The mainboard netlist is 33 nets / 143 pins; daughterboard is 8 nets / 16 pins. Mainboard ERC retains 2 report-only symbol mismatch warnings (Y1 and J2) with 0 errors; daughterboard ERC has 0 messages. PDFs/SVGs for both sheets were exported. Artifact [17337420134](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390931/artifacts/17337420134).
- [Platform validation 50555390965](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965): all four jobs passed, including both QEMU builders, the ESP-IDF v6.1.1 synthetic SP2 EXI fixture and the separate HW-747 QEMU platform smoke.
- SP2 QEMU artifact SHA256 matched the expected artifact digest. The embedded and repository-pinned emulator commit both matched `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`. The fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; 48/48 reads and 48/48 full-length firmware reports passed, status reaching `a7f11700`.
- HW-747 QEMU pin remained `47327463992ef6c4ba9dcc6154a21c6148a943ff`. Its smoke reported ESP32-S3 revision 0, 2 cores at 160 MHz, 4 MiB flash image/physical flash, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM tests and passing internal DMA-capable heap allocation/read/write smoke. This remains a QEMU test only, not a physical board or DMA-engine transaction result. Kconfig deprecation/duplicate rename and choice-symbol notes were emitted but did not fail the build or smoke.
- Artifacts: [HW-747 qualification 17336867479](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17336867479), [SP2 EXI fixture 17337520095](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17337520095), [SP2 QEMU payload 17335729985](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17335729985), and [HW-747 QEMU payload 17337355178](https://github.com/HelaFaye/AllTheFish/actions/runs/50555390965/artifacts/17337355178).

The PR remains open/draft. The current successful CI does not close G5 or permit hardware-release claims. No actual V1.3 continuity, dimensions, pin-1 orientation, connector fit/retention, DOL-001 clearance, SP2 rail/inrush or real EXI timing have been measured. The curved/arc reserve remains unallocated. No routed daughterboard PCB, footprint selection, PCB DRC or fabrication package exists.



## Final PR-head validation and SD2SP2 V1.3 provenance addendum — 2026-12-19

**Current branch/head:** `claude/sp2-board-design` / `2f5155f3246fd89b6f9cf316aca9359a6fb15fea`.  
**PR #6:** open, draft, mergeable; no merge performed.

### Validation on the final head

- Board workflow [50555911904](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911904) passed both jobs: 22 HW-747 inventory tests and 20 schematic/reference tests. Mainboard 33 nets / 143 pins; daughterboard 8 nets / 16 pins. Mainboard ERC 0 errors / 2 report-only Y1/J2 symbol mismatch warnings; daughterboard ERC 0 errors / 0 warnings. Artifact [17336777165](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911904/artifacts/17336777165).
- Platform workflow [50555911906](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906) passed all four jobs. SP2 QEMU pin `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`: artifact digest verified; 24 two-phase reads at 27 MHz and 24 at 1 MHz, all 48 successful with full-length reports and final status `a7f11700`.
- HW-747 QEMU pin remained `47327463992ef6c4ba9dcc6154a21c6148a943ff`. Smoke: ESP32-S3 rev 0, 2 cores / 160 MHz, 4 MiB flash image and physical flash, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM and internal DMA-capable heap allocation/read/write. QEMU only; no physical-board qualification or DMA-engine transaction. Kconfig warning/deprecation notes did not fail the run.
- Artifacts: [HW-747 qualification 17337510912](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17337510912), [SP2 EXI fixture 17336539832](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17336539832), [SP2 QEMU payload 17336911531](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17336911531), [HW-747 QEMU payload 17336509621](https://github.com/HelaFaye/AllTheFish/actions/runs/50555911906/artifacts/17336509621).

### Donor provenance clarification

The public source chain is `silverstee1/SD2SP2-Pro` → `misteraddons/SD2SP2-Pro` → `citrus3000psi/SD2SP2`. The inspected silverstee1 master tree is described as first-generation / Pro 2.0 and has no V1.3-labelled project. The Pro README calls for a 1.2 mm ENIG inner PCB and a 2.0 mm outer PCB; the Pro 2.0 inner KiCad metadata says 1.6 mm. Retail V1.3 listings use BitFunx / RetroScaler naming and one listing uses an ambiguous “2 mm” claim, but no revision-controlled technical drawing or confirmed match to the owner's specimen was found. Do not infer the insertion board is 2.0 mm or assume public Pro 1.x / 2.0 CAD matches the V1.3.

A single PicoLoader issue reports an INT-related enumeration workaround on a separately identified `sd2sp2 connect 1.2 20220401` adapter. This is anecdotal and specific to a PicoLoader scenario; do not modify the owner's board based on it. Keep the AllTheFish `SP2_INT` contact in the logical mapping.

Sources: [silverstee1 CAD revision](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b), [misteraddons Pro README](https://github.com/misteraddons/SD2SP2-Pro/blob/master/README.md), [BitFunx listing](https://www.alibitress.com/item/1005004139606792), [Sears/Servitae listing](https://www.sears.com.mx/producto/5024922/lector-adaptador-sd-gamecube-ngc-nintendo-sd2sp2-pro-v1-3), and [PicoLoader issue #4](https://github.com/makeo/PicoLoader/issues/4).

### Gate status and next work

G5 remains open/P0. Physical V1.3 identity, eight-path continuity, pin-1/viewing side, edge-face assignment, thickness/bevel, connector identity/mating/retention, insertion depth, DOL-001 clearance, SP2 power/inrush and real EXI timing remain open. The curved/arc reserve remains unallocated. No AllTheFish daughterboard PCB, footprint selection, routed copper, PCB DRC, fabrication package or physical qualification exists. The next physical step remains inspection and unpowered continuity/dimension measurement of the exact specimen before any connector selection or PCB geometry.



## Owner-approved V1.3 / Pro-equivalence default — 2026-12-19

The owner has directed: **assume SD2SP TF V1.3 is like the SD2SP2 Pro unless they say otherwise.** This is now the controlling assumption for all subsequent design work. Do not repeatedly ask for V1.3 photographs or caliper measurements before continuing daughterboard layout.

Use Pro 2.0 inner-board CAD as the baseline where Pro variants differ:
- eight 1.5 × 7.0 mm edge contacts at 1.0 mm pitch;
- Pro 2.0 P1 placement on B.Cu at 180°, odd contacts B.Cu and even contacts F.Cu;
- right-angle male 2×4 header on a 2.54 × 2.54 mm matrix (reference pads 1.7 mm / 1.0 mm drill);
- 1:1 same-numbered pass-through paths;
- contact 2 in the GND plane and contact 8 routed independently;
- 1.2 mm / ENIG-minimum insertion PCB and 2.0 mm horizontal/outside PCB, following the Pro README's explicit manufacturing instruction.

Resolve the Pro internal stackup conflict by using the README's explicit order specification as the provisional design value (1.2 mm inner); retain the Pro 2.0 KiCad metadata's 1.6 mm field as a recorded discrepancy. Historical instruction superseded 2026-12-20: the owner directed reuse of Pro outer J2 and the exact Samtec/Amphenol BOM pair. Keep that assignment and pad numbering, but fabrication is blocked until Samtec confirms Pro's 5.04 mm / 3 × 1 mm copper is acceptable, or the owner authorizes using Samtec's recommended 6.10 mm / 2.54 × 1.27 mm pattern.

This owner-approved assumption enables the Pro-based passive daughterboard layout to proceed. It is not physical specimen measurement and does not close SP2 rail/inrush, EXI timing, RF, mainboard connector retention, DOL-001 clearance or reserved-arc clearance. Keep the curved/arc reserve unallocated. The donor worksheet is now for logging any owner-supplied override or later measured discrepancy, not a blocker to provisional design.



## Owner connector-gender clarification — 2026-12-19

The owner confirms: the **mainboard has female headers** and the **connector/daughterboard board has male headers**. This gender assignment is fixed. The exact Pro BOM pair is now selected: Samtec SSW-104-22-F-D-VS-K-TR female on the mainboard using Pro outer J2's stock footprint ID, and Amphenol 10129382-908002BLF right-angle male on the daughterboard. The earlier instruction to avoid Pro outer J2 is superseded. Its 5.04 mm / 3 × 1 mm copper differs from Samtec's recommended 6.10 mm / 2.54 × 1.27 mm land pattern; retain Pro footprint per owner direction but block fabrication pending Samtec written acceptance or owner authorization to change it. Production release also remains gated by mating/retention, power/inrush, EXI timing, RF and DOL-001/arc clearance.


## Pre-merge review handoff — 2026-12-20

> Historical review snapshot: connector statements below that say the female part is unselected or prohibit Pro outer J2 reuse are superseded by the current-status block at the top and the land-pattern addendum. Do not act on those dated recommendations.

**Last reviewed functional/test head:** `3278b91b99cb8a56e11634d176cb07afe8c41bd9`. The later progress/plan/handoff-only commits do not change firmware, schematic, netlist, generator, workflow or tests. PR #6 targets `main`, is open/draft, and is technically mergeable. Comparison to current main was 204 commits ahead / 0 behind at review time. No independent review submission or inline review thread was present. No approval, ready-for-review transition or merge was performed.

### Review corrections

1. Updated machine-readable interface and reference JSON to include the owner-approved Pro-equivalence baseline, working stackup, Pro 2.0 inner-board orientation and fixed connector genders.
2. Historical state at that review: connector gender was fixed, while female MPN/land pattern were still open. Superseded on 2026-12-20 by the exact Pro 2.0 BOM pair and Pro outer J2 stock footprint assignment. The copper pattern is now a known Samtec recommendation mismatch; see current-status block and land-pattern acceptance gate at the top of this handoff.
3. Added regression tests for connector gender and the 1.2 mm inner / 2.0 mm outer Pro working stackup. The first refreshed run caught a phrase-level assertion failure because the status string lacked the expected substring “not a V1.3 qualification”; the wording was corrected and the final run passed.
4. Clarified legacy V1.2a single-board envelope versus Pro 2.0 split-board contact face placement. The eventual daughterboard PCB must implement Pro P1 on B.Cu at 180° (odd B.Cu, even F.Cu); no routed daughterboard exists yet.
5. Corrected stale blanket restrictions so provisional Pro-based geometry work may proceed but production PCB approval/fabrication remains gated. Refreshed the pinned QEMU fixture's README status with exact-pass evidence.

### Final validation on functional/test head

- Board [50564078848](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078848) passed all jobs: 22 HW-747/Phase-A structural tests; 22 schematic/reference tests; 33 nets / 143 pins mainboard; 8 nets / 16 pins daughterboard. Mainboard ERC: zero errors and two report-only `lib_symbol_mismatch` warnings (Crystal_GND24, Micro_SD_Card); daughterboard ERC: zero errors/warnings. Artifact [17340391764](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078848/artifacts/17340391764).
- Platform [50564078663](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663) passed all four jobs. SP2 EXI: 24 two-phase reads at 27 MHz plus 24 at 1 MHz, all successful, full-length reports, status `a7f10000` through `a7f11700`; QEMU virtual turnaround only. HW-747 QEMU: default image built/booted; 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA-capable heap test passed. Separate capture-enabled firmware compiled/linked but was not booted.
- Artifacts: [SP2 fixture 17340657224](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340657224), [HW-747 qualification 17340677284](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340677284), [SP2 QEMU 17340920025](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340920025), [HW-747 QEMU 17340895241](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663/artifacts/17340895241).

### Remaining blockers and reviewer guidance

- Exact mainboard female 2×4 connector part/footprint/land pattern, board-entry orientation, mating height/depth, retention and structural support.
- Actual DOL-001 clearance, full split-board 3D assembly and reserved curved/arc envelope.
- SP2 3.3 V rail/source impedance/current/inrush; real ESP32-S3 EXI timing and bus contention; RF antenna/matching; microSD SDMMC qualification; Swiss/EXI integration; full power/reset/fault behavior.
- Mainboard ERC retains two report-only library-symbol mismatches. Do not present the report as zero-violation ERC.
- No routed daughterboard/mainboard PCB, PCB DRC, production BOM, manufacturing package, physical fit, electrical bench test or hardware qualification exists.

**Disposition:** acceptable for independent review and, if reviewers explicitly accept the preliminary scope, a documentation/schematic/test/emulator baseline merge. Keep PR #6 draft until independent review and scope acceptance. Do not close P0 issue #1; do not infer fabrication readiness or hardware qualification from these CI results.



## 2026-12-19 — preliminary donor-header insertion-board continuation

**Active branch:** `claude/sp2-board-design`; PR #6. First-pass passive insertion-board PCB: `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb`, derived from `silverstee1/SD2SP2-Pro` Pro 2.0 inner PCB at `ea0657616986a5dfb90fe1a38fafc9c63941c21b` (source board blob `45511be5df29ee173df25eba6a2d78f78b448a3d`). Source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` notice.

- J1 = SP2 edge fingers; eight 1.5 × 7 mm contacts at 1 mm pitch, Pro 2.0 odd B.Cu/even F.Cu. Place on B.Cu at 180°.
- J2 = donor BOM's Amphenol EconoStik `10129382-908002BLF` male right-angle 2×4, 2.54 mm grid. Amphenol drawing Rev E recommends Ø1.02 ± 0.08 mm finished holes; board uses 1.02 mm nominal. The 1.7 mm copper pads and generic body/courtyard lines remain inherited KiCad choices, not manufacturer-approved; generic 3D model removed, native STEP not imported.
- Retained 40 tracks and 19 ground stitching vias; no signal vias. Same-numbered contact/header map J1.1→J2.1 through J1.8→J2.8. Contact 2 on local GND plane; contact 8 remains independent until mainboard.
- New insertion PCB is 1.2 mm / ENIG minimum per donor README; modeled 1.11 mm core with 35 µm copper per side. Pro source CAD's 1.6 mm thickness field remains a source discrepancy. Confirm fab stackup/finish.
- Mainboard female 2×4 receptacle remains unselected. Harwin M20-7920442R remains evaluation-only. No cross-vendor mating proof.
- New artifacts: `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb`, `AllTheFish_SP2.pretty/Amphenol_EconoStik_10129382_908002BLF.kicad_mod`, `AllTheFish_SP2.pretty/SP2_EdgeFinger_Pro2.kicad_mod`. Regression tests and existing KiCad job updated with report-only PCB DRC; inspect exact-head run before claiming pass.

Outstanding: retail V1.3 identity/continuity/face/thickness; Amphenol native housing/3D model; insertion depth; side-entry female tolerance/depth/contact resistance/life; independent retention; 3D and DOL-001 plus reserved arc clearance; power/inrush; real EXI timing/contention; RF; SDMMC; physical/manufacturing review. No fabrication release or hardware qualification.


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


## 2026-12-19 handoff — Amphenol J2 STEP model integrated

**Repository/branch:** `HelaFaye/AllTheFish`, `claude/sp2-board-design`; draft PR #6 remains open and should remain draft pending independent engineering review. Source upload commit: `c9a8a349abbf52381a5842c6a8485807f8c099b2`; the original uploaded STEP blob is preserved at the reorganized library path.

### Changes in this continuation

- Model path: `hardware/sp2-board/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp` (DigiKey CAD model 7916132 for Amphenol EconoStik 10129382-908002BLF).
- Added same model link and transform to the project footprint and embedded J2 footprint: rotation (0,0,180)°, unit scale, offset (6.4, −1.27, 2.415) mm.
- Added `hardware/sp2-board/schematic/test_j2_3d_model.py`; extended existing KiCad 9 board-validation workflow to export J2 alone through KiCad STEP export and assert the output contains substantive BREP geometry. Existing report-only DRC remains report-only. The CLI raytraced PNG omitted components on this head (matching [KiCad issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)) and is not used as verification.
- STEP tail-end grid maps to the existing eight drilled J2 pad centres; transformed model bounds are X −0.32…12.44 mm, Y −1.27…8.89 mm, Z −2.29…4.83 mm. This is a source-CAD coordinate alignment, not a measured assembly transform.

### Evidence limits and next work

The 1.7 mm copper pads and 2D body/courtyard graphics remain generic donor-derived geometry. Horizontal mainboard female remains unselected; there is no accepted-pin tolerance proof, female aperture-to-land transform, insertion-depth/force/contact-resistance/cycle test, common perpendicular-board assembly pose, independent retention, measured DOL-001/arc clearance, physical fit test or fabrication release. Model DigiKey/Amphenol provenance is recorded, but redistribution terms have not been independently established; do not treat vendor geometry as relicensed by the project's own licence.

**Next:** inspect the KiCad render artifact and report; then proceed to a two-board study only after female connector and its native CAD are selected. Keep PR #6 draft and Issue #1 open.


## 2026-12-19 continuation — KIPRJMOD project anchor

The first J2-only KiCad STEP export identified the path issue: KiCad reported `File not found: ${KIPRJMOD}/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp` because the standalone board directory lacked a same-basename KiCad project file. Added `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pro` as a board-only project settings anchor. The following export no longer reports a missing `${KIPRJMOD}` file and logs `Adding component J2`; however, KiCad rejected the `--no-board-body` component-only assembly. The corrected workflow [50579824518](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518) passed: board-only STEP = 28 faces / 160 points; board-plus-J2 STEP = 316 faces / 1,562 points; J2 delta = 288 faces / 1,402 points, matching the source Amphenol solid. The schematic source remains in `hardware/sp2-board/schematic/` and is not duplicated.


## 2026-12-19 — J2 STEP model export verified (CI 2026-12-20 UTC)

- Latest head `90871ad5305a7b1ec2d06ce4d1e14af34bcb3d8e`; board workflow [50579824518](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518) passed both jobs: 22 HW-747 validation tests, 35 SP2 schematic/design regression tests, KiCad 9.0.9 schematic export/ERC and report-only daughterboard DRC.
- KiCad's board-only STEP export was 39,631 bytes with 28 `ADVANCED_FACE` entities and 160 `CARTESIAN_POINT` entities. The board-plus-J2 export was 380,426 bytes with 316 faces and 1,562 points. The delta is **288 faces / 1,402 points**, exactly matching the source Amphenol STEP solid. This confirms the J2 model path resolves and its BREP is included in KiCad's exported assembly. Artifact: [17347331701 — sp2-kicad-erc-and-renders](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518/artifacts/17347331701).
- The board-only `AllTheFish_SP2_Daughterboard.kicad_pro` anchor is required for KiCad to resolve `${KIPRJMOD}` to `hardware/sp2-board`. Keep the model path relative and relocatable.
- ERC remains report-only: main schematic 0 errors / 2 `lib_symbol_mismatch` warnings (Y1 Crystal_GND24 and J2 Micro_SD_Card); daughterboard 0 errors / 1 `lib_symbol_mismatch` warning (J1 SP2_EdgeFinger).
- PCB DRC remains report-only: 7 findings (2 copper-to-edge clearances, 1 starved contact-2 ground thermal, 2 embedded/library footprint mismatches and 2 silkscreen text-height warnings), 0 unconnected pads and 0 footprint errors. These findings are not waived by the STEP-model work.
- KiCad 9.0.9 CLI raytraced preview omitted components on this branch (same symptom as [upstream issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)); it is not used as proof. The board-vs-board-plus-J2 STEP BREP delta is the actual model-resolution evidence.
- Remaining: generic donor-derived 1.7 mm copper lands and 2D F.Fab/SilkS/courtyard are not manufacturer-qualified; no mainboard female is selected; cross-vendor tolerance, engagement, contact life, common perpendicular-board pose, retention, DOL-001/curved-bay clearance and physical fit remain open. Model redistribution terms remain unverified. No fabrication or hardware qualification is claimed; PR #6 remains draft and Issue #1 remains open.


## 2026-12-19 handoff — Pro BOM Samtec female connector implemented as land pattern

**Repository/branch:** `HelaFaye/AllTheFish`, `claude/sp2-board-design`; PR #6 remains open/draft. Parent head before this continuation: `f45cda6929505e8c6aeaa19f0f40501348e9d56a`.

### Changes in this continuation

- Adopted the exact SD2SP2 Pro 2.0 BOM pair: mainboard/outside female Samtec `SSW-104-22-F-D-VS-K-TR`; daughterboard/inside male Amphenol `10129382-908002BLF`.
- Reconciled the board geometry with Samtec's official SSW-DVS recommended land drawing. The 1.78 mm callout is centreline-to-inner-pad-edge, not row spacing; 8.64 mm is outside-edge span. The recommended land pattern has 6.10 mm row-centre separation, 2.54 mm pitch along each row and 2.54 × 1.27 mm pads. This differs from Pro outer J2's 5.04 mm / 3 × 1 mm copper, which remains assigned per owner instruction but is not manufacturer-qualified.
- Added `hardware/sp2-board/AllTheFish_SP2.pretty/Samtec_SSW-104-22-F-D-VS-K-TR.kicad_mod` as a copper-land-pattern-only footprint. It intentionally has no housing outline, courtyard, vendor STEP model or exact assembly pose.
- Updated `gen_schematic.py` and generated mainboard schematic J1 to use the selected Samtec MPN and custom footprint property. This is a schematic assignment only; there is still no mainboard PCB placement.
- Corrected root `AGENTS.md`, board README/interface spec, machine-readable interface schema (v11), board-design record and G5 plan row. Removed the side-entry Harwin/E-tec/Würth candidate decision from the current interface schema. The legacy Harwin evaluation file remains unassigned and is not an active option.

### Evidence and remaining work

- Manufacturer documentation: Samtec SSW product/series print and SSW-DVS recommended land pattern; Amphenol 10129382 Rev E male post drawing. The Pro pinned README/BOM names both exact MPNs.
- No manufacturer 3D STEP for the Samtec part has been imported. No generic KiCad socket solid is represented as exact vendor geometry.
- Samtec's reviewed print does not establish an accepted minimum/maximum Amphenol post tolerance; obtain written confirmation or perform controlled tolerance-limit mating tests. Confirm pin-1 pose and complete board-to-board transform in a common 3D assembly, then verify engagement, insertion/withdrawal force, contact resistance/cycles, clearances and independent structural retention.
- No physical donor verification, mainboard PCB placement, DOL-001 clearance, fabrication approval or hardware qualification is claimed. Keep PR #6 draft and Issue #1 open.


### CI result for the connector implementation commit

- Implementation commit `efe364da371ca0b03f815df4f00483a4437b5b79` — board workflow [50582033354](https://github.com/HelaFaye/AllTheFish/actions/runs/50582033354) completed successfully.
- SP2 schematic/reference tests: **31 passed**, including the new Samtec footprint/MPN/pad geometry regression.
- HW-747 record validator: **22 passed**.
- KiCad 9.0.9 schematic/ERC and export job: passed. Mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning. Both are report-only findings, not hidden.
- Existing daughterboard PCB DRC: 7 report-only findings, 0 unconnected pads, 0 footprint errors. The unplaced mainboard Samtec footprint is not covered by this DRC.
- Platform QEMU workflow [50582033362](https://github.com/HelaFaye/AllTheFish/actions/runs/50582033362) had both build jobs passed; platform runtime and SP2 emulation were still running at last observation. No platform success is claimed yet.


- Drawing reference correction: Samtec double-row pin numbering is in sheet 1 Figure 1 (-VS, double-row top view); the optional -XX polarized-position feature is sheet 2 Figure 4. Corrected the schema/interface prose and added a test assertion; no pad coordinates or electrical nets changed.


### Current validation on connector-source correction

- The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected MPN has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. Corrected the schema/prose and added the Figure 3 source-reference regression.
- Board run [50582531732](https://github.com/HelaFaye/AllTheFish/actions/runs/50582531732) passed; 31 SP2 schematic/reference tests and 22 HW-747 record tests passed. Mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning; existing daughterboard DRC 7 report-only findings, 0 unconnected pads, 0 footprint errors.
- Platform run [50582531736](https://github.com/HelaFaye/AllTheFish/actions/runs/50582531736) had both build jobs pass; HW-747 platform and SP2 EXI runtime jobs were still running at last check. The preceding exact-head platform run [50582166120](https://github.com/HelaFaye/AllTheFish/actions/runs/50582166120) passed all four jobs.


## 2026-12-20 handoff correction — reuse Pro connector MPNs and source footprints

**Current branch:** `claude/sp2-board-design`, PR #6 remains open/draft. Documentation head at this handoff entry: `41fcd1d5227c88448dd9927c0627d91ef6a86f90`.

- Preserve the exact SD2SP2 Pro 2.0 BOM connector pair; do not substitute a different female connector:
  - Mainboard female: Samtec `SSW-104-22-F-D-VS-K-TR`, Pro outer BOM J2 / LCSC C5160819.
  - Daughterboard male: Amphenol `10129382-908002BLF`, Pro inner BOM J1 / LCSC C492432.
- Reuse Pro outer J2 stock footprint ID `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD` as directed. Its pads are 3 × 1 mm, 2.54 mm along-row pitch and 5.04 mm row spacing. The removed custom 6.10 mm / 2.54 × 1.27 mm study footprint matched Samtec SSW-DVS Rev A; it was removed to follow Pro footprint reuse, not because it was dimensionally wrong. Written Samtec acceptance of Pro's donor lands or owner authorization to change them is required before fabrication.
- Mainboard logical J1 schematic now references the Pro stock footprint. The mainboard PCB is not placed yet.
- Daughterboard keeps the Pro-derived male header hole/pad geometry and the supplier-provided Amphenol STEP model. The source design's stock male-header footprint remains the geometry baseline.
- Correction to the earlier drawing reference: The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected MPN has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. Preserve Pro outer J2 numbering and board orientation.
- Current CI is pending on this new connector-reuse head. Prior successful board/QEMU runs only validate their own earlier commits; do not carry their pass status onto this head.
- Remaining: create common two-board 3D assembly from the Pro datum; verify pin-1, insertion/engagement, contact resistance/force/cycles, separate structural retention, console clearances and actual physical mating. The Pro's generic KiCad VRML is not a manufacturer STEP model. Keep PR #6 draft; no production/fabrication qualification.



## 2026-12-20 handoff update — Pro footprint reuse CI

- Current functional head: `6c1ecc9a903c160dbc82c0cb50aa74c49940b40f`.
- Board workflow [50584694951](https://github.com/HelaFaye/AllTheFish/actions/runs/50584694951) passed both jobs: 22 HW-747 checks and 31 SP2 schematic/reference tests. The connector regression verifies the exact Pro BOM MPNs, stock KiCad footprint ID, the source J2 pad-number/coordinate data, and absence of the superseded custom footprint.
- KiCad 9.0.9: mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning; reports and PDFs/SVGs exported. Existing daughterboard DRC is report-only: 7 findings, 0 unconnected pads and 0 footprint errors. No mainboard PCB placement exists.
- Platform run [50584695015](https://github.com/HelaFaye/AllTheFish/actions/runs/50584695015): both QEMU builds passed; EXI emulation and HW-747 runtime were still in progress at the last poll.
- This verifies source-contract/tests and schematic library references only. No mainboard PCB, full assembly model, physical mating, mechanical retention, console fit, fabrication or hardware qualification is claimed.


## 2026-12-20 current-head verification and Pro assembly references

**Verified head:** `e12c9f6553ed9fc6e38486a2d0452a9eccfc45f5`.

- Board workflow [50584979438](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979438) passed: 22 HW-747 tests; 31 SP2 schematic/reference tests including Pro BOM footprint-reuse regression; KiCad 9.0.9 schematic/ERC/PDF/SVG passed. Mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning. Report-only daughterboard DRC: 7 findings, 0 unconnected pads, 0 footprint errors. No mainboard PCB placement/DRC.
- Platform workflow [50584979432](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432) passed all four jobs. SP2 EXI emulation: 24 reads at 27 MHz and 24 at 1 MHz, 48/48 successful; timing is QEMU virtual time. HW-747 QEMU smoke: 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM checks and internal DMA heap test passed.
- Current artifacts: board ERC/renders [17349376817](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979438/artifacts/17349376817); EXI emulation [17349007392](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432/artifacts/17349007392); HW-747 QEMU image [17349267346](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432/artifacts/17349267346); HW-747 platform [17348794976](https://github.com/HelaFaye/AllTheFish/actions/runs/50584979432/artifacts/17348794976).
- Pinned Pro visual/mechanical sources: [assembly photograph](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/assembly.jpeg) and [installed side view](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/side.jpg) provide qualitative orientation/console context. [Outer-board STEP export](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Outer/Gamecube_SD2SP2PRO-Gamecube_SD2SP2PRO.step) is only the Pro outer-board assembly reference, not a combined two-board STEP. They do not establish AllTheFish measurements, full 3D alignment or physical clearance. Pro repository license is MIT; no source binary/CAD asset has been copied into AllTheFish.
- Remaining: no mainboard PCB placement or common two-board AllTheFish 3D assembly, pin-1 transform, physical mating, engagement/contact performance, independent retention or DOL-001/arc clearance. Keep PR #6 draft; no fabrication/hardware qualification.


## 2026-12-20 handoff — exact Pro connector pair and source datums

**Repository/branch:** `HelaFaye/AllTheFish`, `claude/sp2-board-design`; PR #6 remains open/draft; Issue #1 remains open. The owner directed use of the exact SD2SP2 Pro 2.0 BOM connector parts and existing footprint/model assignments.

### Selected donor parts and current implementation

- Mainboard female: Samtec `SSW-104-22-F-D-VS-K-TR`, Pro 2.0 outer J2, LCSC C5160819. Mainboard schematic J1 uses `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`, matching the stock library ID embedded on Pro outer J2. No mainboard PCB placement yet.
- Daughterboard male: Amphenol `10129382-908002BLF`, Pro 2.0 inner J1, LCSC C492432. AllTheFish daughterboard J2 retains the Pro-derived pad layout and supplier-distributed STEP integration.
- Pinned donor revision: `silverstee1/SD2SP2-Pro@ea0657616986a5dfb90fe1a38fafc9c63941c21b`; source Pro 2.0 outer/inner PCB paths are recorded in `hardware/sp2-board/schematic/split-board-interface.json`.

### Female land and mating datums — do not conflate

The Pro outer J2 instance is at (89.064, 65) mm, rotation 0°, with eight 3 × 1 mm SMT pads. Their row centres are 5.04 mm apart. This is the **solder-land row spacing** in the embedded KiCad footprint, not the Samtec socket's mating-aperture row pitch. The SSW double-row mating grid is 2.54 × 2.54 mm. The donor copper pattern is retained per owner direction but requires review against Samtec's [SSW-DVS recommended PCB layout](https://suddendocs.samtec.com/prints/ssw-dvs.pdf) before fabrication. The assigned Pro model path is the generic KiCad VRML `PinSocket_2x04_P2.54mm_Vertical_SMD.wrl`, not exact Samtec vendor CAD.

The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected MPN has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. Preserve pin-numbering/orientation from Pro outer J2. Do not claim Figure 4 is a pin-number diagram.

### Changes in this continuation

- Schema v14 updates `hardware/sp2-board/schematic/split-board-interface.json` with the correct source file paths, female board origin/orientation, MPN/footprint, solder-land centres, model assignment, separate mating-grid pitch, and explicit remaining land-pattern review.
- `test_schematic_design_rules.py` and `test_daughterboard_reference_layout.py` regress the Pro BOM identity, model/footprint reuse, source placement, pad data, land-vs-mating-grid semantics and SSW drawing reference.
- Updated `hardware/sp2-board/study/daughterboard-reference-layout.md`, board README, split-board interface, engineering design record/plan/progress, and root AGENTS to remove stale statements that the female remained unselected or that the Pro outer J2 was excluded.

### Next steps / boundaries

1. Re-run both existing workflows on the actual updated branch head; inspect logs/artifacts and do not carry forward the earlier `245558dc` results as current-head evidence.
2. Review the inherited Pro SMT lands against Samtec's SSW-DVS drawing; keep donor copper untouched until discrepancies are understood and owner-approved.
3. Build a common two-board 3D assembly from a grounded pin-1/polarization datum; the two boards' individual KiCad coordinate systems cannot be combined directly.
4. Check engagement depth, post acceptance, contact resistance/force/cycles, independent retention, component clearance and DOL-001/curved-arc envelope.
5. Keep physical qualification, real EXI timing, power/inrush, RF and Swiss compatibility separate from software/QEMU/EDA evidence. No fabrication/production release is authorized.


## 2026-12-19 handoff — donor BOM reuse beyond connectors

The item-by-item disposition is in `hardware/sp2-board/study/pro-2.0-bom-reuse.md`. Preserve the already selected Samtec `SSW-104-22-F-D-VS-K-TR` and Amphenol `10129382-908002BLF` pair. The Pro README's Same Sky `MSD-4-A` MPN is the preferred microSD replacement for the current AllTheFish Molex 105027-0001 (obsolete), but do not reuse Pro J3's embedded footprint/C113206 metadata: the embedded datasheet points to Würth 693072010801 and current C113206 catalogue maps to SOFNG TF-015. Same Sky's datasheet calls for a separate CD switch and cover ground; make a project footprint/symbol from the manufacturer's recommended PCB layout before changing the schematic. Murata `GRM158R61A226ME15D` is a candidate for the provisional 22 µF bulk positions only after 0402 DC-bias/inrush assessment; the Pro README MPN conflicts with its board C1 `C1525` property (current LCSC mapping is 100 nF Samsung). The Pro 74AHC1G32 OR gate is donor-specific DO/CS-to-CMD logic and is not needed by the AllTheFish 4-bit SDMMC path.

Next: complete the Same Sky mechanical footprint and explicit switch/ground symbol; regression-test pin mapping, pitch, pad geometry and 3D envelope; then review whether the AllTheFish microSD connector can be placed in the available mainboard volume. Keep the obsolete Molex footprint only as historical evidence until the Same Sky replacement is validated. Do not mark the mainboard or microSD footprint as fabrication-ready.


**MicroSD supply caveat:** Same Sky `MSD-4-A` is the Pro 2.0 README MPN and the preferred functional candidate, but its lifecycle is not settled. Same Sky's catalogue lists it; Ecco reports supplier discontinuation and Future Electronics shows stock but no factory stock. Seek written manufacturer lifecycle/replenishment confirmation before locking the part. The datasheet pinout/land pattern can guide a project-owned evaluation footprint, but no final placement or production BOM decision should precede lifecycle and fit confirmation.


### Same Sky MSD-4-A microSD implementation boundary

The Pro BOM's Same Sky `MSD-4-A` candidate is not a footprint drop-in. The official datasheet calls out 8 card-signal contacts, a distinct normally-open CD switch terminal, and a cover-ground terminal; recommended land pattern has nine signal/switch lands, four cover-ground lands and two Ø1.00 mm mounting holes at 8.00 mm centres. Electrical limits: 0.5 A rated current, 30 V, 100 mΩ max contact resistance, 5,000 typical cycles, 10 N max insertion and 0.5 N min withdrawal, −40…+85 °C. Current generic `Connector:Micro_SD_Card` symbol has only pins 1–8 plus SHIELD, and the inherited Molex footprint's unnamed contact is not identified. Do not treat that unnamed contact as Same Sky CD. The manufacturer's online CAD resource links currently return no PCB footprint or 3D model; derive a provisional project evaluation footprint from the official drawing after Same Sky confirms lifecycle/replenishment. Keep it unplaced/unassigned until the drawing dimensions and actual switch mapping are verified.


### Samtec land-pattern acceptance gate

Samtec SSW-DVS Rev A recommends 6.10 mm between solder-pad row centres with 2.54 × 1.27 mm pads. The 8.64 mm callout is outside-edge span and 1.78 mm is centreline-to-inner-pad-edge. Pro outer J2 is 5.04 mm / 3 × 1 mm. Keep Pro footprint assignment for design-source consistency, but do not fabricate without written Samtec acceptance or explicit owner approval to change copper.


### Pro 2.0 BOM authority — current crosswalk

The pinned README's Pro 2.0 BOM is authoritative for MPNs. The legacy root-level JLC assembly CSV and embedded PCB LCSC properties can be stale: C1's intended Murata GRM158R61A226ME15D / C3845593 is not embedded C1525 (100 nF Samsung); J3's intended Same Sky MSD-4-A is not the part currently mapped to C113206 (SOFNG TF-015); U1's intended TI C7470 is not the embedded Nexperia C12488 alternate. Exact Pro MPNs should be preferred for same-function AllTheFish parts, with explicit qualification gates recorded before adoption.

## 2026-12-20 — Current exact-head continuation

- **Branch/head:** `claude/sp2-board-design` at `a393aea29d86cc64bcf09261923f6956fa4972f9`. PR #6 is open, draft, technically mergeable, and not merged; Issue #1 remains open.
- **Card-detect representation:** Same Sky J2 pin 9 is intentionally reserved on `SD_CD_SW`, with no MCU GPIO assignment. KiCad 9.0.9's rule source confirms local labels on one-pin nets are errors; global labels on one-pin nets produce the distinct `global_label_dangling` warning. The generator now emits passive global label `SD_CD_SW` at J2.9, not a local label or wire stub. The netlist contract still maps the named net to J2.9 only. Source: [KiCad 9.0.9 connection_graph.cpp](https://github.com/KiCad/kicad-source-mirror/blob/9.0.9/eeschema/connection_graph.cpp#L4040-L4205). Commits: `1aa0d48` generator, `af7c3cb` regression, `a393aea` generated schematic.
- **Board CI:** [50643133818](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133818) passed both jobs. ERC report artifact [17372598862](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133818/artifacts/17372598862): mainboard 0 errors / 2 warnings (expected one-pin `SD_CD_SW` global-label warning and Y1 symbol mismatch); daughterboard 0 errors / 1 J1 symbol mismatch warning. Netlist checks passed. Daughterboard DRC has 7 report-only findings (three error-severity findings: two edge-clearance violations and one starved thermal; four warnings: two footprint mismatches and two text-height violations). It has 0 unconnected pads and 0 footprint errors.
- **Platform CI:** [50643133857](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133857) passed all four jobs. HW-747 firmware compiled and booted in QEMU, with flash/PSRAM/internal DMA heap smoke passing. SP2 EXI fixture compiled under ESP-IDF v6.1.1 and ran 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 succeeded and full-length reports/status sequence were checked. SP2 artifact [17373127963](https://github.com/HelaFaye/AllTheFish/actions/runs/50643133857/artifacts/17373127963). QEMU turnaround figures are virtual time only.
- **Next actions:** maintain the exact Pro 2.0 connector pair and donor footprints but keep Samtec's land-pattern discrepancy a fabrication gate; dimension-check and lifecycle-check Same Sky's land pattern before footprint assignment; decide actual card-detect routing without inventing connectivity; resolve daughterboard DRC error/warning findings; create and inspect the common perpendicular board assembly; verify mating, engagement, retention, DOL-001/arc clearance, power/inrush, real EXI timing, RF and physical fit. Keep PR #6 draft pending independent review and preliminary-scope acceptance.
- **Explicit boundary:** there is no placed Same Sky footprint, no completed mainboard PCB, no routed complete two-board assembly, no physical console test and no fabrication/production/hardware qualification. CI/QEMU/EDA results do not cover those gates.

## 2026-12-20 — KiCad 9.0.9 footprint-parity correction

- **Branch and board source:** `claude/sp2-board-design`; board-source commit `aec12b5fc3609e68ad151253c461eb9a48f1972a`. PR #6 remains open/draft/mergeable/unmerged; Issue #1 remains open.
- **Root cause:** the KiCad 9.0.9 runtime parity probe compared each board pad's footprint-relative rotation to its library counterpart. Before correction, J2's board-instance pads were 0° relative to the rotated instance while its library pads were 90°; J1's board pads were 0° while its library pads were 180°. The authoritative release-tagged comparator source is [KiCad 9.0.9 `drc_test_provider_library_parity.cpp`](https://github.com/KiCad/kicad-source-mirror/blob/92e7567e8c97db7d713818576838599b8d0779b0/pcbnew/drc/drc_test_provider_library_parity.cpp).
- **Correction:** aligned all eight embedded J2 board-pad angle values from 90° to 180° and all eight embedded J1 values from 180° to 0°, making the board-instance relative angles match the library modulo 360°. The J1 API represents the equivalent 180° value as −180°; KiCad's own comparator returns false for mismatch. No project-library footprint was changed.
- **Geometry/electrical boundary:** only the angle values changed. J1 pads remain centered 1.5 × 7 mm rectangles; J2 pads remain centered 1.7 × 1.7 mm square/oval shapes. Pad positions, sizes, drills, layers, numbering and net assignments are unchanged. The change does not alter either pad's 2D outline.
- **Verification:** exact-head board workflow [50671197946](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197946) passed both jobs. Artifact [17384197682](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197946/artifacts/17384197682). The KiCad 9.0.9 report now contains **5 findings**, down from 7: two 0.25 mm copper-edge errors, one J2.2 B.Cu starved thermal (1 spoke vs 2), and two silkscreen text-height warnings (0.60 mm vs 0.80 mm). It has 0 unconnected pads, 0 footprint errors, and no `lib_footprint_mismatch` findings. The Python regression verifies expected J1/J2 library IDs, identical pad-number sets, equivalent relative rotations modulo 360°, and `FootprintNeedsUpdate(DRC)=False` for both. J2 STEP model export passed with a 288-face / 1,402-point delta.
- **Platform/QEMU:** [workflow 50671197951](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197951) passed all four jobs on the same board-source commit. HW-747 flash/PSRAM/internal-DMA smoke passed; artifact [17384566136](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197951/artifacts/17384566136). SP2 EXI emulation completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, all 48 full-length and successful, status through a7f11700; artifact [17384685617](https://github.com/HelaFaye/AllTheFish/actions/runs/50671197951/artifacts/17384685617). Emulator turnaround values are virtual time only.
- **Remaining blockers:** keep both copper-edge violations, the contact-2 thermal and both silk-height warnings open pending actual mechanical/fabricator/electrical review. Do not weaken global DRC rules, add waivers, or alter contact-2/contact-8 return separation. DRC remains report-only and the design is not for fabrication. The Samtec Pro-land-pattern acceptance gate, Same Sky microSD footprint/lifecycle work, complete mainboard placement, common two-board assembly and physical qualification also remain open.


## 2026-12-20 — exact-PR-head CI revalidation and continuation handoff

- **Repository state:** branch `claude/sp2-board-design`, tested head `a1872197e5155f928181c20ad361f1f3517d4c9e`; PR #6 open, draft, unmerged and reported mergeable; Issue #1 open. No local worktree was used for this verification; GitHub branch files, Actions jobs and job logs were inspected directly.
- **Board CI:** [run 50671846288](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288) passed both jobs on the tested head. The KiCad 9.0.9 job's netlist, ERC, schematic-render, DRC-report, parity-regression and J2 STEP-export steps passed. Mainboard ERC is 0 errors / 2 warnings; daughterboard ERC is 0 errors / 1 warning. Daughterboard report-only DRC is five findings: two J1 copper-edge errors (0.25 mm actual vs 0.50 mm rule), one J2.2 contact-2 B.Cu thermal with one spoke vs two required, and two 0.60 mm silk-height warnings vs 0.80 mm minimum. It reports 0 unconnected pads and 0 footprint errors. Artifact: [17384237978](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288/artifacts/17384237978).
- **Final parity regression:** J1 `AllTheFish_SP2:SP2_EdgeFinger_Pro2` and J2 `AllTheFish_SP2:Amphenol_EconoStik_10129382_908002BLF` both have the expected eight pad numbers; relative rotations match modulo 360°; KiCad Python reports `FootprintNeedsUpdate(DRC)=False` for both. This verifies the streamlined regression code added after the original expanded diagnostic probe.
- **Platform/QEMU CI:** [run 50671846370](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370) passed all four jobs. HW-747 firmware was rebuilt and booted in QEMU; the 4 MiB flash image, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA heap smoke all passed. Artifact: [17384852098](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384852098). The ESP-IDF v6.1.1 synthetic SP2 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 reads were full-length and successful, status advanced from `a7f10000` through `a7f11700`. Artifact: [17384252645](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384252645). Turnaround values are virtual QEMU time only.
- **PCB source boundary:** board-source commit remains `aec12b5fc3609e68ad151253c461eb9a48f1972a`. GitHub comparison to tested head `a187219` shows 13 commits ahead / 0 behind; only `.github/workflows/validate-board.yml` and documentation paths changed. No board-source changes occurred after the validated PCB correction.
- **Next steps:** continue with evidence-gathering for the physical slot/bevel and fabricator copper-edge specification; evaluate J2.2 contact-2 current/thermal/solderability and a legitimate two-spoke layout without shorting contact 2 to contact 8; obtain fabricator/readability disposition for the silk; complete Samtec land-pattern acceptance or obtain owner approval for a footprint change; dimension-check the Same Sky `MSD-4-A` footprint; complete common two-board placement/assembly and the remaining power, RF, EXI/Swiss, and physical-console gates. Do not fabricate, mark the PR ready, weaken DRC or treat QEMU as hardware qualification.


## 2026-12-20 handoff update — preserve the SD2SP2 Pro connector pair and donor lands

**Current branch:** `claude/sp2-board-design`. Before this docs-only continuation, PR #6 head was `2bad851a238263d5b661e0b8c7ce196ea336b200`; PR #6 was open, draft, unmerged and reported mergeable. Issue #1 remains open.

- **Controlling owner decision:** retain the exact SD2SP2 Pro 2.0 BOM pair and source footprint geometry as-is: Samtec `SSW-104-22-F-D-VS-K-TR` plus Amphenol `10129382-908002BLF`; Pro outer J2 stock footprint, 3 × 1 mm lands, 5.04 mm land-row spacing, pad numbering and orientation are fixed. No Samtec written-acceptance request or land-pattern redesign is required.
- **Engineering qualification remains separate:** the difference from Samtec SSW-DVS Rev A recommended lands (6.10 mm / 2.54 × 1.27 mm) remains documented. Do not describe the Pro pattern as Samtec-recommended or supplier-approved. Perform normal fabricator DFM/solderability review and physical engagement, contact performance, tolerance, insertion/withdrawal and retention validation before release. Mainboard PCB placement and the common two-board assembly model are still absent.
- **Exact-head CI before this update:** board run [50677024059](https://github.com/HelaFaye/AllTheFish/actions/runs/50677024059) passed both jobs; platform/QEMU run [50677024058](https://github.com/HelaFaye/AllTheFish/actions/runs/50677024058) passed all four. Five report-only daughterboard DRC findings remain (two 0.25 mm edge clearances, one contact-2 thermal spoke, two 0.60 mm silk labels); mainboard ERC 0 errors / 2 warnings and daughterboard ERC 0 errors / 1 warning. No unconnected pads or footprint errors were reported.
- **Software evidence:** HW-747 QEMU boot/memory smoke and the synthetic SP2 EXI fixture passed. The fixture completed 24 full-length two-phase reads at 27 MHz and 24 at 1 MHz. This does not prove physical EXI timing, electrical margins or GameCube/Swiss compatibility.
- **Ordered continuation:** (1) create the common two-board Pro-datum 3D mating model; (2) use that transform to place the female on the mainboard and establish pin-1/polarization; (3) complete normal fabricator DFM and the existing five DRC dispositions without weakening rules or altering contact returns; (4) validate physical engagement/contact/retention; (5) continue the Same Sky `MSD-4-A` footprint and remaining G5/G8 gates. Do not treat this handoff or CI as fabrication or hardware qualification.


## 2026-12-20 handoff update — provisional common mating datum

**Current branch:** claude/sp2-board-design; immediately preceding verified head bfbe982e8acbb5b9cbfd8dfd1302bcf0527a4fc1. PR #6 remains open/draft/unmerged; Issue #1 remains open.

- **Authoritative connector choice:** exact SD2SP2 Pro 2.0 BOM pair: Samtec SSW-104-22-F-D-VS-K-TR female on horizontal mainboard and Amphenol 10129382-908002BLF male right-angle header on vertical daughterboard. Retain Pro outer J2's stock footprint, 3 × 1 mm / 5.04 mm donor copper, numbering and orientation unchanged. The 5.04 mm lands versus Samtec's 6.10 mm / 2.54 × 1.27 mm recommendation remain a known owner-selected variance; no supplier-acceptance request or footprint change is required. This is not Samtec approval. Normal fabricator DFM/solderability and physical engagement/contact/retention remain release checks.
- **New study:** hardware/sp2-board/study/common-mating-datum.json derives the male post-tip grid from the selected Amphenol STEP and the female aperture grid from a pinned generic KiCad stock STEP surrogate. Four columns and two rows are spaced at 2.54 mm. The file records the candidate right-handed model-axis mapping and two possible pin-row polarity assignments; it does not select one as fact.
- **Critical limitation:** the generic KiCad female model's 7.30 mm Z envelope differs from Samtec SSW Figure 1's 8.51 mm body dimension by 1.21 mm. These may use different datum endpoints. Amphenol's 5.84 mm mating-length dimension is not a measured cross-vendor insertion depth. Resolve those dimensions and the Amphenol pin-number-to-Z-row mapping before assigning a mainboard footprint or board stand-off.
- **Source boundary:** no PCB, schematic, or mainboard placement geometry was changed. AllTheFish_SP2.kicad_pcb remains the legacy single-board envelope and was not repurposed. The study's candidate model origin is not a mainboard footprint coordinate.
- **Parent CI:** board [50707020076](https://github.com/HelaFaye/AllTheFish/actions/runs/50707020076) passed 2/2 jobs and platform/QEMU [50707020101](https://github.com/HelaFaye/AllTheFish/actions/runs/50707020101) passed 4/4 jobs on the parent bfbe982; current continuation requires fresh exact-head CI. Keep PR #6 draft and Issue #1 open. No fabrication or physical mating, electrical, timing, power, RF or hardware qualification is claimed.

**Ordered next steps:** correlate Amphenol post-tip row/pin numbering; reconcile the Samtec body-height print with the generic model datums; only then finalize the common pin-1 transform and a provisional mainboard placement; afterward perform physical mating/contact/retention and normal fabricator DFM/DRC reviews.

- **Row-correlation refinement:** the integrated Amphenol STEP and daughterboard footprint pad map provide a provisional assignment of odd pads 1/3/5/7 to the +Z mating-post row and even pads 2/4/6/8 to -Z. Amphenol Rev E is not pin-numbered and has no pin-1 mark, so verify the mounted physical header orientation against the Samtec socket before release.
- **Candidate female transform:** a provisional 90-degree Samtec footprint transform aligns the 2.54 mm aperture grid and uses the 5.84 mm mating-length constraint. The model-origin Y value is not fit-qualified: generic KiCad female STEP envelope is 7.30 mm versus Samtec's 8.51 mm Figure 1 body dimension, with datum endpoints not reconciled. No mainboard footprint was placed.

## 2026-12-20 handoff update — exact-head board and platform CI green

**Repository/PR:** `HelaFaye/AllTheFish`, branch `claude/sp2-board-design`. Source/design head `1ca9442ab9cebd3676bd7e31d70dfb5192d76cf8` was tested by the exact-head workflows; its documentation-only follow-up `9b6ba93dcb39350c4a255c269223afe4344ab0d9` also passed both workflows. PR #6 is open, draft, unmerged and reported mergeable. Issue #1 remains open. This handoff update is documentation-only; it does not change the PCB or schematic geometry.

- **Exact-head board CI:** [50726822142](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142), 2/2 jobs passed. Mainboard ERC 0 errors / 2 warnings; daughterboard ERC 0 errors / 1 warning. Report-only daughterboard DRC: five findings (J1.1/J1.8 copper-edge at 0.25 mm vs 0.50 mm rule; J2.2 contact-2 B.Cu thermal one spoke vs two; two 0.60 mm silk labels vs 0.80 mm minimum), 0 unconnected pads and 0 footprint errors. Artifact: [17406303473](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142/artifacts/17406303473).
- **Exact-head platform CI:** [50726822144](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144), 4/4 jobs passed. EXI synthetic firmware completed 24 two-phase reads at each of 27 MHz and 1 MHz, 48/48 full-length successful; artifact [17407136169](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17407136169). HW-747 V0.0.2 firmware booted in QEMU and passed 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA heap check; artifact [17406312870](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17406312870). Turnaround timings are virtual QEMU time, not physical timing.
- **Current connector baseline:** keep Samtec `SSW-104-22-F-D-VS-K-TR` and Amphenol `10129382-908002BLF`; preserve the exact Pro outer J2 stock footprint, pad numbering/orientation and 3 × 1 mm / 5.04 mm donor lands as directed by the owner. Samtec's 6.10 mm / 2.54 × 1.27 mm SSW-DVS Rev A recommendation remains a documented variance. No supplier-acceptance request or alternate land pattern is required, and the donor lands are not thereby Samtec-approved.
- **Row mapping:** the integrated Amphenol STEP tail-profile transform and daughterboard pad map provisionally correlate odd pads 1/3/5/7 with +Z and even pads 2/4/6/8 with −Z in the study frame. Rev E has no pin-numbered view or pin-1 mark; confirm the mounted physical header orientation. Do not describe the model result as a manufacturer pinout.
- **Female datum:** candidate 90° Samtec footprint transform is analysis only. The generic KiCad stock STEP is not MPN-specific Samtec CAD; 7.30 mm model envelope versus 8.51 mm Samtec Figure 1 body dimension leaves a 1.21 mm datum discrepancy. Amphenol 5.84 mm mating length is not independently verified cross-vendor insertion depth. Mainboard PCB footprint remains unplaced; no standoff, board-plane Y or insertion depth is frozen.
- **Next steps:** obtain exact MPN-specific Samtec CAD through its email-gated [official product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k) or another authorized source (SnapMagic's [matching part page](https://www.snapeda.com/parts/SSW-104-22-F-D-VS-K/Samtec/view-part/) requires account sign-up); reconcile body/datum endpoints and the physical pin-row orientation; then create/review a provisional mainboard footprint placement and common two-board assembly. Preserve all unverified gates: cross-vendor engagement/contact/retention, independent support, DOL-001/arc clearance, fabricator DFM/solderability and five DRC dispositions, Same Sky `MSD-4-A`, power/inrush, real EXI timing, RF, SDMMC and Swiss compatibility. Do not fabricate or mark ready for release on CI evidence alone.


## 2026-12-20 handoff update — conditional mating-interface analytical screen

Branch/ref at start: claude/sp2-board-design, parent 0a156161ed81d5475301716a69c5f9a41d54855d. This continuation adds a deterministic study and CI regression/report; it does not alter PCB, schematic or selected connector geometry.

- New source input: hardware/sp2-board/study/mating-interface-tolerance.json.
- New simulator: hardware/sp2-board/study/simulate_mating_interface.py.
- New test: hardware/sp2-board/schematic/test_mating_interface_simulation.py; it is discovered by the existing test command in .github/workflows/validate-board.yml.
- Conditional insertion-depth result: Amphenol 10129382 Rev E DIM F 5.84 ± 0.20 mm gives 5.64–6.04 mm. Samtec SSW surface-mount catalog insertion range 0.145–0.250 in gives 3.683–6.350 mm. If drawing datums were common, the worst-case interval fits for datum gap g between 0 and 1.957 mm. At zero gap, margin is 1.957 mm at the minimum and 0.310 mm at the maximum; at 2 mm the low end is 0.043 mm short. The functional datums are not reconciled; this is not a selected board gap or insertion depth.
- Post size: Amphenol 0.025 ± 0.001 in square gives 0.6096–0.6604 mm. Samtec family nominal is 0.025 in square, but the reviewed catalog does not state the accepted range for this cross-vendor post. Do not claim fit.
- Alignment: Samtec SSW/TSW alignment tolerances (initial ±0.67 mm; final ±0.08 mm per X/Y) require at least one connector half to float. This is not designed or demonstrated in the current assembly. The Amphenol ⌀0.51 mm true-position tolerance at MMC uses a datum frame not reconciled to the Samtec limits. Do not claim a rigid-board alignment pass.
- Retention/cycles: Amphenol product data states no retention feature. Independent structural support/retention is required. Samtec's 100-cycle catalog datum refers to 10 µin gold; do not apply it to the selected -F gold-flash option.
- Grid regression: the 90° candidate transform is recomputed over the eight same-numbered aperture/post centres and checked for residual; this verifies the study's coordinate mapping only. The female CAD remains generic KiCad geometry; no exact MPN body collision, fixed board-plane, console clearance, contact-force/resistance or lifecycle simulation exists.
- CI integration: the test is within the existing validate-board.yml unittest discovery; the existing KiCad artifact now also receives mating-interface-tolerance-report.json. No redundant workflow or new board source geometry is introduced.
- Next steps: obtain MPN-specific Samtec CAD by an authorized route, reconcile functional datums, choose a float-compliant interface or establish a rigid tolerance stack, design independent retention, then advance to provisional mainboard placement/full-body collision analysis. Keep the Pro donor lands unchanged.



## Specification scope correction — Samtec SSW/TSW alignment data

Samtec SSW/TSW PSS Revision B §1.1 explicitly defaults the specification to a through-hole socket / through-hole terminal mated configuration unless otherwise noted. Its §§4.1.1–4.1.2 initial/final alignment clauses describe applications where one connector half is free to float. The selected SSW-104-22-F-D-VS-K-TR is an SMT socket, so those figures are retained as family-level context only and not used as SSW-SMT acceptance limits. Obtain exact variant-specific guidance from Samtec before applying an alignment tolerance or requiring a float arrangement. This correction supersedes broad interpretations of the alignment limits in earlier notes. Source: https://suddendocs.samtec.com/productspecs/tsw-ssw.pdf.



> **Exact Samtec CAD access (2026-12-21):** no exact MPN-native STEP has been obtained. Official Samtec instant downloads require email submission; Ultra Librarian's exact -TR download route requires login/registration; SnapMagic's visible page is for the base non-TR part, has no 3D preview and offers a one-business-day model request; Adom's exact-MPN STEP is generic KiCad geometry with package-fit validation skipped. No account or email was supplied and no request was sent. See the unsent checklist. Keep mainboard placement and full-body clearance blocked.


> **Current aperture-grid screen (2026-12-21):** a new common-datum regression computes all eight generic female model aperture centres in the candidate common frame and compares them against the male post-grid X/Z set as an **unordered** pattern. It protects the 2.54 mm grid and candidate 5.84 mm axial separation only; it deliberately does not pair the aperture pins with physical unshrouded Amphenol pins. Mainboard footprint remains unplaced. Exact Samtec MPN-native housing CAD remains unavailable through checked public routes: Samtec is email-gated, Ultra Librarian requires login, SnapMagic is the base non-`-TR` page with request-only 3D model, Adom is a generic KiCad model with package-fit validation skipped. No request was sent.


## 2026-12-22 handoff update — cross-repository test strategy

**Branch/ref before this documentation change:** claude/sp2-board-design, parent 1f0b56680129fdab413f527368cb473024b8d1aa. PR #6 remains open/draft; this change is documentation-only.

- New authoritative design: [TEST_STRATEGY.md](TEST_STRATEGY.md). Ordered implementation gates: [TEST_IMPLEMENTATION_CHECKLIST.md](TEST_IMPLEMENTATION_CHECKLIST.md).
- Existing AllTheFish source/test checkpoint: f8fdc4752a144fcde0294082baa1acfcc2e66442. Board CI [51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754) passed 2/2 jobs and 96/96 regressions plus the 22-test Phase A suite; platform CI [51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845) passed 4/4 jobs. SP2 synthetic firmware-in-QEMU ran 24 reads each at 27 MHz and 1 MHz. These runs predate this documentation-only update.
- Exact firmware/emulator baseline remains ESP-IDF v6.1.1 commit 051e4c4eb20346e043cdd47bc388fde75ff8af63 and separate SP2 QEMU commit 79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff. Do not alter the HW-747 QEMU pin/cache as part of SP2 test work.
- Dolphin source audit: SP2 is EXI channel 2/device 0; the channel calls the device interface for chip-select, immediate transfers and DMA. Build the first host test around a fork-only mock SP2 device and a small GameCube test guest. A future QEMU bridge must explicitly preserve CS/session framing and distinguish GameCube EXI DMA from ESP32 GDMA.
- QEMU boundary: esp32s3.exi-host is a GP-SPI master test device, not a GameCube EXI controller. It does not model GameCube channel arbitration or DMA. Its per-command xfer operation is one CS-framed GP-SPI transfer.
- OpenEMS boundary: reuse deterministic scenario profiles, time-stepped test cases and collected result patterns only. No OpenEMS runtime or test dependency is proposed; do not run Simulator-App for this task because its documented behavior replaces/deletes OpenEMS Edge component configurations.
- ESP-IDF driver-test requirements include 4-byte RX DMA alignment and length, configured maximum transfer size, actual descriptor trans_len, buffer ownership until result retrieval, queue-full/timeout, ISR callback restrictions and recovery/re-arm cases.
- No physical qualification is claimed. Actual SP2 timing/voltage, rail droop/inrush, 4-bit SDMMC, RF, mechanical fit and Swiss compatibility remain hardware/product gates.
- **Next owner/engineer actions:** implement P1 and P2 in AllTheFish CI using the existing platform workflow; implement P3/P4 only in the HelaFaye Dolphin fork; add P5 scenario files/runner after the event/telemetry schema is agreed; plan P6 on the actual board with controlled 3.3 V instrumentation and the project's physical safety gates.


## 2026-12-22 — P1/P2 CI implementation handoff

**Implementation checkpoint:** [9d7e8ae57b4f40998fbcec847172058c296c83e8](https://github.com/HelaFaye/AllTheFish/commit/9d7e8ae57b4f40998fbcec847172058c296c83e8) on claude/sp2-board-design, PR #6.

### Completed and verified

- Added firmware/sp2-exi/fixture_contract.py, test_fixture_contract.py and validate_fixture_pinmap.py.
- The pin validator follows the actual pinned QEMU fixture GPIO macros through the AllTheFish ESP32-S3 symbol, generated U1 pin/net assignments, nets.json and SP2 connector contacts. All five mappings pass (CS GPIO10, SCLK GPIO12, GC_OUT GPIO11, GC_IN GPIO13, INT GPIO14).
- Host/source-contract tests passed 9/9. They cover a golden 8-byte read header, count/LBA validation, fixed status signature/sequence/state/reserved bytes, fixed payload vectors, DMA-capable receive-buffer allocation and multiple-of-four sizes, descriptor sizing/length fields, and queued descriptor retrieval ordering. They do not simulate the ESP-IDF queue-full/timeout/ISR/recovery behavior.
- The existing build-sp2-exi-qemu workflow now builds and runs four QTests: EXI-host 3/3, GP-SPI 8/8, GPIO 8/8 and brown-out 3/3 (22/22 total). Build/run logs and source/pin manifest are retained in [artifact 17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059).
- Board workflow [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432) passed 2/2. Platform workflow [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773) passed both QEMU build jobs, the SP2 QTest/host-contract job, and the HW-747 platform job. The firmware-in-QEMU repeated-read job passed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, both ending at a7f11700. The platform workflow concluded success (4/4 jobs).
- No QEMU or ESP-IDF pin change: ESP-IDF 051e4c4eb20346e043cdd47bc388fde75ff8af63, qemu_esp32 79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff, Espressif QEMU base 7411393a2f61e6f0b05af00276d30780769e0839. HW-747 and SP2 QEMU build caches remain independent.
- No firmware or QEMU source, schematic, PCB or connector changes were made. No real hardware was accessed.

### Remaining work

1. Add real runtime tests for queue-full/timeout, delayed completion and buffer ownership, truncated/partial headers and payloads, missing/stuck ready, and reset/re-arm. Static source pattern checks are not substitutes.
2. P3: add a deterministic SP2 mock device and guest through real EXI channel 2/device 0 only in HelaFaye/dolphin; upstream remains prohibited for AI-assisted contributions.
3. P4: implement the Dolphin↔QEMU bridge only after an explicit persistent-CS/session contract is specified; distinguish EXI DMA from ESP32 GDMA.
4. P5: add deterministic scenario profiles/result schema without OpenEMS as dependency or runtime.
5. P6: physical continuity/electrical/timing/power/inrush/4-bit SDMMC/Swiss/RF/mechanical qualification remains separate and cannot be replaced by emulator results.


### Full exact-head platform result

The P1/P2 implementation checkpoint 9d7e8ae57b4f40998fbcec847172058c296c83e8 has complete exact-head CI:
- Board workflow [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432): 2/2 jobs passed.
- Platform workflow [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773): 4/4 jobs passed.
- SP2 QEMU job: 22/22 QTest cases, 5/5 pin mappings and 9/9 host/source-contract tests passed. Artifact [17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059).
- SP2 firmware-in-QEMU emulation: 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, payload byte checks and status/ready sequencing passed; both sweeps ended at a7f11700. Artifact [17532684020](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17532684020).
- HW-747 platform: 4/4 KiB, 64 KiB and 256 KiB PSRAM tests and internal DMA heap test passed, with 4 MiB flash and 2 MiB PSRAM reported. Artifact [17534187603](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534187603).

The EXI read turnaround is virtual QEMU time. This does not validate a physical GameCube interface, actual ESP32 DMA timing, real 4-bit SDMMC, rail/inrush, RF, mechanical fit or Swiss compatibility. Runtime queue-full/timeout, delayed descriptor completion, partial-transfer, ready-line fault and reset/re-arm tests remain the next firmware test task.
