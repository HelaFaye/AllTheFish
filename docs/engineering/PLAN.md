# AllTheFish engineering plan

**Last updated:** 2026-12-21  
**Stage:** Source-backed feasibility and interface qualification  
**Primary blocker tracker:** [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1)  
**Integrated PRs:** [#2](https://github.com/HelaFaye/AllTheFish/pull/2), [#3](https://github.com/HelaFaye/AllTheFish/pull/3), [#4](https://github.com/HelaFaye/AllTheFish/pull/4) and [#5](https://github.com/HelaFaye/AllTheFish/pull/5) — all merged; latest merge commit `f328a571a26899a9eae6a7e6eab6b01f21f9e216`

This is the sequenced plan. The [engineer handoff](ENGINEER_HANDOFF.md) contains implementation detail; [PROGRESS.md](PROGRESS.md) records verified changes and current evidence. A checked box means the stated engineering deliverable exists, not that hardware is validated unless the gate explicitly says so.

## Exact validated checkpoint — 2026-12-21 UTC

PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6) remains **open, draft, unmerged and mergeable**; [Issue #1](https://github.com/HelaFaye/AllTheFish/issues/1) remains open. Latest source/data/test head and exact-head validated commit: `f8fdc4752a144fcde0294082baa1acfcc2e66442`. Since `d7dc04e` it adds the preliminary mainboard placement with inner planes, the antenna corner, polymer bulk on +3V3, the daughterboard arc reserve and bulk capacitors, and the Pro cover envelope. It passed board [51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754) (2/2 jobs, 96/96 tests) and platform [51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845) (4/4 jobs). The `d7dc04e`, `67212c4`, `dd763dd`, `f81f504`, `dcb39db`, `e80af59`, `41cdd1d`, `60b436c` and `9151d1f` checkpoints are superseded.

**Board and schematic validation:** `f8fdc47` board workflow [51001226754](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754) passed **2/2 jobs and 96/96 regression tests**, plus the 22-test Phase A suite, the mainboard placement DRC gate and the MSD-4-A footprint/STEP checks. KiCad/ERC/render/report-only DRC artifact [17523161406](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226754/artifacts/17523161406). Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Six daughterboard DRC findings remain report-only: two J1 copper-to-edge clearances (0.25 mm vs 0.50 mm), one-spoke thermals on J2.2 (B.Cu) and J1.2 (F.Cu; the J1.2 one appears whenever KiCad 9 refills the pour), and two 0.60 mm silkscreen-height findings vs 0.80 mm minimum. There are zero unconnected pads and zero footprint errors. This is not fabrication clearance.

**Platform/QEMU:** `f8fdc47` platform workflow [51001226845](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845) passed **4/4 jobs**: both QEMU build jobs, SP2 EXI emulation and HW-747 platform qualification. EXI logs report `exi-slave: all reads ok` for both the 27 MHz and 1 MHz runs, each ending at read index 23 with status `a7f11700`; turnaround is virtual QEMU time, not physical timing. HW-747 V0.0.2 QEMU reported 4,194,304-byte flash image/physical flash, 2,097,152-byte PSRAM, PASS for 4/64/256 KiB PSRAM tests and internal-DMA-heap test; internal DMA free 381,152 bytes and minimum free heap 2,205,368 bytes. Artifacts: EXI emulation [17522837239](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522837239), EXI QEMU [17522418993](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522418993), HW-747 QEMU [17521444024](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17521444024), HW-747 platform qualification [17522442516](https://github.com/HelaFaye/AllTheFish/actions/runs/51001226845/artifacts/17522442516). These are software/emulation results, not physical hardware qualification.

**Pro-derived connector orientation defaults:** pinned Pro 2.0 (`silverstee1/SD2SP2-Pro@ea0657616986a5dfb90fe1a38fafc9c63941c21b`) outer female J2 is at 0° and inner male J1 at 90°, each in its own board-local frame. These map to the future AllTheFish mainboard female J1 (0° default, still unplaced) and the existing daughterboard male J2 (90°). The common-frame mating transform, physical pin-1 correspondence and row polarity remain unverified.

**Connector geometry and pin correspondence:** Amphenol J2 STEP offset is `(6.4, -8.89, 2.415)`; eight bent THT tail-tip centres match eight drilled-hole centres as an unordered 2×4 grid (8/8, max XY residual 0.000000 mm). This does not identify physical pin 1, establish pin-indexed electrical correspondence or confirm row polarity. The mainboard female footprint remains unplaced.

**Retention/datum status:** Amphenol 2 lbf pin-to-housing retention and Samtec 1.5 lbf female-contact pushout are component properties, not a mating-pair or board retention rating; both assembly-level ratings remain unpublished. Independent mechanical retention is mandatory. The Samtec 8.51 mm reference and generic STEP 7.30 mm Z envelope differ by 1.21 mm numerically; endpoints remain unreconciled and no placement offset may be derived from that difference.

**DOL-001 envelope source review:** the BitBuilt [GameCube Console Scan](https://bitbuilt.net/forums/threads/gamecube-console-scan.4136/) post describes top/bottom shells and Serial/BBA covers, but warns that its roughly 2.5-million-triangle-per-mesh scans have inaccessible-light "blobs" and are reference-only. It does not establish DOL-001-specific dimensional accuracy/scale or show a license for the scan asset; we have not downloaded or redistributed it. The separate [CC0 DOL-001/DOL-101 backplate model](https://bitbuilt.net/forums/threads/nintendo-gamecube-backplate-dol-001-dol-101.6857/) concerns the rear backplate, not the underside SP2 bay. Neither closes DOL-001/arc clearance. Require controlled dimensions or a locally validated, scaled enclosure model plus physical fit review.

**Release blockers and next steps:** exact MPN-native female CAD/datums, physical confirmation of the Pro-derived same-number pin mapping (male pin N ↔ female pin N; see `common-mating-datum.json` → `pro_2_0_pin_indexed_mating_intent`), common full-body assembly, admissible DOL-001 envelope, independent support dimensions/loads, fabricator DFM/solderability and five report-only DRC dispositions remain open. Preserve Pro geometry unchanged; keep the female unplaced. Continue in order: exact female datum → continuity check of the same-number pin mapping → full assembly/console clearance → support loads and dimensions → DFM/DRC → physical electrical/EXI tests. No fabrication or hardware qualification is claimed.
## Current connector baseline — SD2SP2 Pro 2.0 BOM — 2026-12-20

The active connector reference pair is the exact SD2SP2 Pro 2.0 BOM pair: **Amphenol 10129382-908002BLF right-angle male 2×4** on the vertical daughterboard and **Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female 2×4** on the horizontal mainboard. This supersedes all earlier Harwin, E-tec, Würth and side-entry candidate work recorded below; those sections remain historical only. Owner direction is explicit: use the Pro pair and original Pro outer J2 footprint/copper geometry as-is; do not seek Samtec written acceptance or redesign the land pattern.

Mainboard schematic J1 uses the exact stock footprint ID embedded on Pro outer J2: `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`. The pinned Pro J2 instance uses eight 3 × 1 mm SMT solder lands, 2.54 mm along-row pitch and 5.04 mm centre-to-centre spacing between the two solder-land rows. **That 5.04 mm value is not the socket mating-aperture row pitch**: the Samtec mating grid is 2.54 × 2.54 mm. Preserve the Pro donor lands per owner direction, but note the known mismatch: Samtec SSW-DVS Rev A recommends 6.10 mm row centres / 2.54 × 1.27 mm pads; Pro outer J2 is 5.04 mm / 3 × 1 mm. The 8.64 mm callout is outside-edge span; 1.78 mm is centreline-to-inner-pad-edge. The temporary 6.10 mm / 2.54 × 1.27 mm study footprint matched Samtec's recommended pattern; it was removed from active use solely to follow the Pro-footprint reuse instruction. The connector-pair decision is fixed per owner direction; no Samtec written-acceptance request or footprint-change prerequisite is pending. Overall fabrication remains blocked by uncompleted mainboard placement, common two-board assembly, fabricator DFM/solderability, physical mating/retention and other electrical/DRC qualification gates.

The temporary custom footprint has been removed. The Pro's generic KiCad VRML model is the inherited 3D reference, not exact Samtec vendor STEP. The Pro lands (5.04 mm row centres / 3 × 1 mm pads) differ from Samtec SSW-DVS Rev A's published recommendation (6.10 mm / 2.54 × 1.27 mm); retain both dimensions as a design variance. Per owner direction, preserve the Pro footprint and copper unchanged. No supplier-acceptance request or alternate-footprint decision is pending, and this does not imply Samtec approval. Mainboard PCB placement and common two-board 3D assembly remain absent. Complete pin-1/mating-axis review, ordinary fabricator DFM/solderability, physical engagement/contact performance, independent retention, DOL-001/arc clearance, power/inrush, EXI timing, RF and other physical gates before release. Do not claim manufacturing or hardware qualification.

Exact PR-head validation — branch `claude/sp2-board-design`, tested head `a1872197e5155f928181c20ad361f1f3517d4c9e`:

- **Board workflow:** [50671846288](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288) passed both jobs. The KiCad 9.0.9 job generated both netlists, ERC reports and schematic renders; netlist contracts passed. Mainboard ERC is 0 errors / 2 warnings; daughterboard ERC is 0 errors / 1 warning. The daughterboard report-only DRC has **5 findings**: two J1 copper-to-Edge.Cuts violations (0.25 mm actual vs 0.50 mm rule), one J2.2 `SP2_GND_CONTACT_2` B.Cu starved thermal (1 spoke vs 2 required), and two 0.60 mm silkscreen-height warnings (0.80 mm minimum). It reports 0 unconnected pads and 0 footprint errors. No library-footprint mismatch remains. [KiCad report/render artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288/artifacts/17384237978).
- **Footprint regression:** the current streamlined KiCad Python step passed. J1 (`SP2_EdgeFinger_Pro2`) and J2 (`Amphenol_EconoStik_10129382_908002BLF`) each have the expected eight pad numbers, matching footprint-relative rotations modulo 360°, and `FootprintNeedsUpdate(DRC)=False`. The J2 STEP export check passed (288-face / 1,402-point geometry delta).
- **Platform/QEMU workflow:** [50671846370](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370) passed all four jobs. HW-747 firmware built and booted in QEMU; 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA heap smoke passed. The ESP-IDF v6.1.1 SP2 EXI fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 completed at full length, with status advancing through `a7f11700`. Turnaround values are QEMU virtual time, not physical timing. [HW-747 platform artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384852098) · [SP2 EXI artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384252645).
- **Source boundary:** the daughterboard PCB source remains `aec12b5fc3609e68ad151253c461eb9a48f1972a`. The 13 commits from that source commit through tested head `a187219` changed the board-validation workflow and engineering documentation only; no PCB source file changed. DRC remains report-only and is not fabrication clearance. Keep the five findings and all connector, mechanical, electrical, RF, EXI-timing and physical-qualification gates open. Keep PR #6 draft and Issue #1 open; no fabrication or hardware qualification is claimed.
## Current Samtec SSW-SMT mechanical-data and independent-support gate — 2026-12-20

Public CAD-access review (2026-12-21): the official Samtec exact-variant model route is email-gated; DigiKey's exact-MPN model page (ID 7892510) currently says no models are available for this part; Ultra Librarian lists STEP/IGES/STL for the exact -TR MPN but requires login; SnapMagic's visible page is for the base non-TR part, has no 3D preview and offers a model request; Adom's exact-MPN STEP is generic KiCad geometry with package-fit skipped. No exact Samtec-native housing STEP was obtained or requested, and no email, model request, account, login or download was submitted. Keep the model request NOT SENT and do not use a generic STEP for body clearance or to freeze mainboard position.

The Amphenol J2 model offset recorded here is `(6.4, -8.89, 2.415)`. Exact-head CI on code head `dcccd511bc5a8a6acd120551d84f4e2a27b3790f` checked eight native bent tail-tip centres against eight drilled pad centres after KiCad STEP export (8/8, 0.000000 mm maximum XY residual). This is an unordered spatial-grid check, not a pin-number map. Amphenol's unshrouded part/drawing does not identify a pin-1 mark; preserve pin-number identity and odd/even mating-row polarity as open gates. The candidate Samtec transform must not become a placed mainboard footprint until model-to-drawing orientation, physical male row polarity and exact housing datum are established. Design/code head `3b77384d922144fa76e19958cefcfd3798cf1b86` passed board CI [50751163508](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163508) (2/2, 60 tests) and platform/QEMU [50751163496](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496) (4/4). Documentation-only PR head `1573c94ceb23c9dbf44d2694ccc63c7bc51a6d30` also passed board CI [50752653426](https://github.com/HelaFaye/AllTheFish/actions/runs/50752653426) (2/2) and platform/QEMU [50752653469](https://github.com/HelaFaye/AllTheFish/actions/runs/50752653469) (4/4).


The prior Amphenol STEP render was withdrawn after review showed the J2 solid displaced from the daughterboard pad grid. The 2D footprint anchor `(77.160286, 116.25, 90°)` was already correct. The error was the model offset; changing `(6.4, -1.27, 2.415)` to `(6.4, -8.89, 2.415)` corrected only the 3D model. The KiCad export validator now reports 8/8 post tips aligned to the actual J2 pad centres with maximum XY residual 0.000000 mm. The corrected code head passed board 2/2 (58 tests) and platform/QEMU 4/4: [board 50746388797](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797), [platform 50746388912](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388912), [STEP artifact 17414945169](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797/artifacts/17414945169). This is geometric registration evidence only, not pin-number orientation, housing fit, mating, contact performance or physical qualification.

The public SSW surface-mount catalog provides the 0.145–0.250 in insertion range and 0.10 mm maximum SMT lead coplanarity. DigiKey's exact -TR MPN listing separately reports 3.00 µin mating-contact gold; the catalog's 100-cycle rating is associated with 10 µin Au and does not establish cycle life for the selected 3 µin variant. The public exact-MPN Adom CAD record identifies its model as generic KiCad socket geometry and skips package-fit verification; it is not exact Samtec housing CAD.

PSS Revision B §1.1 defaults to through-hole socket/terminal mating unless otherwise noted; §§4.1.1–4.1.2 linear and §§4.2.1–4.2.2 angular alignment material is not an SSW-SMT acceptance specification for this assembly. PSS §4.8 generic board-to-board standoff guidance does not define the required load path for the perpendicular boards.

Current-head validation: `b464aea58c13f13e405cf5151a82062721c43e5b` passed board workflow [50738303459](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459) (54 tests, 2/2 jobs) and platform/QEMU [50738303496](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496) (4/4 jobs). EXI runtime passed 48/48 full-length reads at 27 MHz and 1 MHz; HW-747 V0.0.2 QEMU passed flash, PSRAM and internal-DMA-heap checks. These are emulation results, not physical qualification. See [PROGRESS.md](PROGRESS.md) for artifacts and DRC/ERC status.

A source-derived render was produced from the current-head CI export [17411925141](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459/artifacts/17411925141), specifically `AllTheFish_SP2_Daughterboard_board_plus_J2.step`. It shows only the current daughterboard PCB body and placed Amphenol J2 model. It does not include copper artwork, the mainboard PCB, Samtec female, support bridge or console enclosure. It is a geometry review view only, not an assembled mating/clearance result.

The daughterboard PCB has zero NPTH mounting holes; its eight THT pads are the Amphenol connector and must not be repurposed as fasteners. The mainboard PCB and support anchors remain unplaced. A [mainboard-anchored dielectric edge-capture bridge](../../hardware/sp2-board/study/mechanical-support-concept.md) is the preferred support architecture to investigate because it can avoid adding daughterboard holes. This is concept only: no selected edge segment, bracket dimensions, fastener locations, material, load case, FEA or retention test exists. Exact housing geometry, mating datum, board transform and DOL-001 shell/arc clearance must precede placement or dimensioning.

The next gate is an authorized request to Samtec Customer Engineering Support for exact MPN-specific 3D CAD, functional datums, variant-specific alignment/engagement/contact-life and mechanical-support information. The request is recorded but not sent in [samtec-ssw-smt-data-request.md](../../hardware/sp2-board/study/samtec-ssw-smt-data-request.md). It does not request approval of, or a change to, the owner-selected Pro footprint/copper. Keep the mainboard footprint unplaced, do not infer cross-vendor mating acceptance, and design independent mechanical retention. Only after actual MPN datums, applicable alignment/engagement data and physical row polarity are established may the provisional transform advance to placement and full-body clearance. PR #6 stays draft; Issue #1 and all physical release gates remain open.

## Historical connector candidate study — Harwin M20 side-entry (superseded 2026-12-20)

> Historical research only. Harwin, E-tec and Würth were not selected; the current required baseline is the exact Pro 2.0 Samtec/Amphenol BOM pair above. The candidate details below are retained for traceability and are not active alternatives.

- Current tested PR tip before this research entry: `8dd9c88f33836549fb1644a2d9758c8b3e81121c`. Exact-head board [50571069547](https://github.com/HelaFaye/AllTheFish/actions/runs/50571069547) passed both jobs; exact-head platform [50571069540](https://github.com/HelaFaye/AllTheFish/actions/runs/50571069540) passed all four jobs. The board validator logged 22 HW-747 tests and 25 schematic/reference tests, including the Würth alternate regression. Netlists 33/143 and 8/16; mainboard ERC 0 errors / 2 report-only symbol warnings; daughterboard ERC 0/0. Platform/QEMU builds, HW-747 runtime and SP2 EXI emulation passed.
- Harwin M20-7920442R is now the best-documented form-factor candidate to evaluate first: exact 4+4 (eight-contact), double-row, side-entry, horizontal/right-angle SMT female; 2.54 mm pitch; product page specifies a 0.64 mm square mating pin. Manufacturer drawing shows 5.50 mm recommended SMT pad-row spacing, 2.54 mm pitch along each row and 2.00 × 1.00 mm typical pads. Product page gives 5.00 mm height above PCB and 10.41 × 15.40 × 5.00 mm envelope.
- Harwin's exact drawing states 1.96 N max insertion force per contact, 0.29 N min withdrawal force per contact and 300 mating operations for gold-contact parts. The general M20 series specification's 7.84 N contact retention is contact-to-housing retention, not mated-pair withdrawal.
- Harwin does not publish the full accepted pin tolerance range. Amphenol 10129382-908002BLF remains 0.025 ± 0.001 in square (about 0.6096–0.6604 mm); nominal similarity to 0.64 mm does not prove fit. Written Harwin confirmation or tolerance-spanning physical mating tests are required.
- Harwin exposes CAD/ECAD via TraceParts and a Supplyframe viewer; obtain the model, use the 5.50 mm vendor land pattern, verify the 5.84 mm Amphenol post projection against socket engagement, and perform 3D board clearance. Do not reuse Pro outer J2 generic footprint (5.04 mm).
- E-tec BS2-008-R390-55 and Würth WR-PHD 610108249221 remain secondary candidates. Neither has published full Amphenol-compatible pin tolerance acceptance. No female connector selected and no footprints assigned.
- Added Harwin as the first evaluation candidate in schema v8 with a regression test. This is a new code-bearing change and requires fresh board/platform CI before its test is considered passed.
- Merge disposition unchanged: independent review and explicit acceptance of preliminary-only scope; Issue #1 stays open; all hardware/fabrication release gates remain open.

## Historical connector-orientation correction (superseded 2026-12-20)

- PR head at the start of this connector correction: `209834af0f66c1b193bf31129f169f16bfea2845`; open, draft, technically mergeable, 37 files, 217 commits ahead / 0 behind live `main`. It is the repository's only open PR. No independent review approval, inline thread or PR conversation comment exists.
- Exact-head Board workflow [50569016235](https://github.com/HelaFaye/AllTheFish/actions/runs/50569016235) passed both jobs. Functional validation logged 22 HW-747 tests and 23 SP2 schematic/reference tests, including the connector regression. KiCad netlists remain 33 nets / 143 pins (mainboard) and 8 nets / 16 pins (daughterboard); mainboard ERC 0 errors / 2 report-only warnings, daughterboard ERC 0 errors / 0 warnings.
- Exact-head Platform workflow [50569016263](https://github.com/HelaFaye/AllTheFish/actions/runs/50569016263) passed all four jobs. The QEMU EXI job reported all reads OK at both 27 MHz and 1 MHz (24 reads each); HW-747 QEMU platform smoke passed. These are emulation/software results only.
- Connector orientation correction: a perpendicular daughterboard's right-angle male posts project parallel to the horizontal mainboard, so the mainboard receptacle requires side-entry sockets. Samtec SSW-104-22-F-D-VS-K-TR is top-entry; SSW -D-RA bends its tails but retains top-facing socket apertures. Neither is a demonstrated side-entry candidate. E-tec BS2-008-R390-55 is a true 2×4 dual-row side-entry SMT candidate; its manufacturer drawing says it accepts 0.64 mm square posts, has 2.54 mm contact pitch, 13.00 mm SMT pad-row spacing and 6.10 mm height above board. The nominal grid and 0.635 mm post size are close to Amphenol 10129382-908002BLF, but Amphenol specifies 0.025 ± 0.001 in (0.64 ± 0.03 mm typical) while E-tec publishes no allowable socket-pin tolerance range beyond saying it accepts 0.64 mm square pins. The inch callout's upper indication is 0.6604 mm; tolerance fit is not proven and may disqualify this pair unless E-tec confirms it. Cross-vendor mating and insertion depth also remain unverified. Keep footprints unset.
- A source-reference pad/courtyard overlay was added for E-tec at the Pro 2.0 outer J2 center. With the 13 mm pad-row axis aligned to old J2, the pads intrude 0.433 × 3.400 mm into U1's courtyard; rotating the row axis 90° clears U1 by 1.317 mm in X and leaves 3.820 mm to the board's straight upper edge. Carry the rotated case into the assembly study only if the daughterboard's 2×4 male array can be rotated consistently with the SP2-finger transform. This is not DRC or 3D fit. E-tec's product-family table lists a 3D/IGES/STEP column but no visible download for this series; request the native model and verify the 12 mm body depth / 6.1 mm height and the Amphenol 5.84 mm projection against usable engagement before footprint assignment.
- Parallel alternate: Würth WR-PHD 610108249221 is an 8-position dual-row right-angle SMT socket with a horizontal mating interface and official STEP/IGES CAD. The drawing shows two Ø1.40 mm mounting holes and 8.50 mm housing height, but does not state the accepted square male-pin tolerance; do not treat its 0.64 × 0.4 mm profile callout as pin acceptance. Compare its STEP model with E-tec and obtain Würth confirmation for the Amphenol 0.025 ± 0.001 in post before selection.
- Added this as a non-selected JSON alternate and regression test; current functional-head schematic tests will increase from 24 to 25 pending new-head CI.
- Merge remains blocked on independent technical review and explicit acceptance of the preliminary-only scope. Keep Issue #1 open; this correction does not alter hardware qualification scope.

## Historical PR checkpoint and connector-candidate assessment (superseded 2026-12-20)

- PR [#6](https://github.com/HelaFaye/AllTheFish/pull/6) is open, draft and technically mergeable on `claude/sp2-board-design` at head `375dba1b501d7fff62a2870bfca6bc167db945b6`. Against live `main` (`7ce9eec9867897593d200c3f645c908695ae2f5c`), GitHub comparison reports 216 commits ahead / 0 behind. The PR changes 37 files. There are no independent reviews, approvals, inline review threads or PR conversation comments. The repository has no other open PRs.
- Previous fully green PR-tip board validation [50564813877](https://github.com/HelaFaye/AllTheFish/actions/runs/50564813877) passed both jobs on `721b05cd`; previous fully green platform validation [50564813853](https://github.com/HelaFaye/AllTheFish/actions/runs/50564813853) passed all four jobs on that same documentation-only tip. The new connector regression is part of functional/test head `2188c9d`; its current-head board workflow [50568896959](https://github.com/HelaFaye/AllTheFish/actions/runs/50568896959) is in progress and current-head platform workflow [50568896983](https://github.com/HelaFaye/AllTheFish/actions/runs/50568896983) is in progress. Do not call the new regression passed until those runs complete. The current functional/test head is `2188c9ddf661485d26a8ae414a026fd401650805`, which adds the connector-candidate geometry regression to the previously passing code. The five commits after it update the board README, PLAN, PROGRESS, ENGINEER_HANDOFF and root README only.
- The prior functional-head board run [50564078848](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078848), before the new connector-candidate regression, reports 22 HW-747/Phase-A structural tests and 22 SP2 schematic/reference tests passed. Mainboard netlist: 33 nets / 143 pins; daughterboard: 8 nets / 16 pins. Mainboard ERC has 0 errors / 2 report-only `lib_symbol_mismatch` warnings (crystal Y1 and microSD J2); daughterboard ERC has 0 errors / 0 warnings. Both schematic sheets export PDF/SVG. This is not PCB DRC or electrical sign-off.
- Platform functional-head run [50564078663](https://github.com/HelaFaye/AllTheFish/actions/runs/50564078663) passed all four jobs. Its pinned QEMU/ESP-IDF fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, 48/48 successful with full-length reports and the expected status sequence. Turnaround is QEMU virtual time only. The default HW-747 QEMU image booted and passed memory smoke; a separate capture-enabled image compiled/linked but was not booted.
- Historical connector-source audit (superseded by owner-selected Pro footprint assignment): the Pro BOM pair is Samtec SSW-104-22-F-D-VS-K-TR female and Amphenol 10129382-908002BLF male. Nominal mating grid is 2.54 × 2.54 mm. Samtec SSW-DVS Rev A recommends 6.10 mm pad-row centres / 2.54 × 1.27 mm pads; Pro outer J2 uses 5.04 mm / 3 × 1 mm. The 1.78 mm drawing callout is centreline-to-inner-pad-edge, not row spacing. The former custom land-only footprint represented Samtec's published pattern correctly but is not active because the owner directed reuse of Pro's stock footprint. The earlier supplier-acceptance/footprint-change gate is superseded by the 2026-12-20 owner decision: preserve the donor lands as-is, with no written Samtec acceptance request. This is not supplier approval; ordinary fabricator DFM/solderability, physical mating/contact and retention checks remain required. Overall fabrication remains blocked by the other unresolved placement, assembly, DRC, electrical and mechanical gates.
- **Merge gate:** keep PR #6 draft until an independent reviewer approves the preliminary engineering/software baseline and explicitly accepts that P0 issue #1 remains open. The electrical, mechanical, RF, SDMMC and Swiss gates are production/hardware-release blockers, not conditions that should be falsely claimed complete by a software-baseline merge. If accepted and merged at that limited scope, keep Issue #1 open and retain all non-qualification labels/disclaimers. Do not claim fabrication readiness or hardware qualification.

## Owner-approved V1.3 / Pro design baseline — 2026-12-19

Unless the owner says otherwise, treat SD2SP TF V1.3 as equivalent to SD2SP2 Pro for design planning. Prefer exact components and footprint/model assignments already present in the pinned Pro BOM/CAD when they fit the required function. Use the Pro 2.0 inner-board geometry as the daughterboard baseline and the Pro README manufacturing callout (1.2 mm inner / ENIG minimum, 2.0 mm outer/mainboard) as the working stackup. Preserve the Pro 2.0 1.6 mm KiCad metadata discrepancy. The required connector pair is exactly Amphenol 10129382-908002BLF male and Samtec SSW-104-22-F-D-VS-K-TR female; reuse the Pro male-header footprint/pad layout and the stock female footprint `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`. Do not replace these with unrelated connector series/custom land patterns absent a documented reason and owner approval. Electrical, mating, retention, console-clearance and production qualification remain separate gates; keep curved/arc reserve unallocated.

## Latest exact-head board and platform validation — 2026-12-20

Latest validated source/design head: `1ca9442ab9cebd3676bd7e31d70dfb5192d76cf8`. The following documentation-only tip `9b6ba93dcb39350c4a255c269223afe4344ab0d9` also passed board and platform/QEMU workflows (runs 50728367506 and 50728367520). No PCB, schematic or firmware implementation files changed in that follow-up.

- **Board validation:** [workflow 50726822142](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142) passed 2/2 jobs on this exact head: KiCad 9.0.9 schematic/netlist/ERC/render/report-only DRC and `validate-hw-747`. Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Daughterboard DRC remains report-only with five findings: two J1 copper-to-Edge.Cuts clearances (0.25 mm actual vs 0.50 mm rule), one J2.2 `SP2_GND_CONTACT_2` B.Cu thermal with one spoke vs two required, and two 0.60 mm silk-height warnings vs 0.80 mm minimum. It reports 0 unconnected pads and 0 footprint errors. [Artifact 17406303473](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142/artifacts/17406303473). DRC is not fabrication clearance.
- **Platform/QEMU validation:** [workflow 50726822144](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144) passed all four jobs. Both pinned QEMU payloads validated. The ESP-IDF v6.1.1 SP2 EXI fixture ran 24 two-phase reads at 27 MHz and 24 at 1 MHz; all 48 were full-length and successful, with status `a7f10000` through `a7f11700`. [EXI artifact 17407136169](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17407136169). HW-747 V0.0.2 firmware booted under the ESP32-S3 QEMU model; 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM checks and internal-DMA-heap smoke all passed. [HW-747 artifact 17406312870](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17406312870). EXI turnaround is virtual QEMU time only.
- **Scope boundary:** these are software/emulation and schematic/EDA checks; they do not prove physical EXI timing, electrical margins, console fit, RF, connector engagement or hardware qualification. The five DRC findings remain unresolved. PR #6 stays draft and Issue #1 stays open.

## Provisional common mating datum — 2026-12-20

The [common mating-datum study](../../hardware/sp2-board/study/common-mating-datum.json) derives the Amphenol post-tip grid from the selected component STEP and applies the existing daughterboard footprint pad map. In the candidate frame, daughterboard pads 1/3/5/7 correlate to the +Z post row and pads 2/4/6/8 to the −Z row. This is a STEP/footprint-derived candidate only: Amphenol Rev E has no pin-numbered view or pin-1 mark, so the mounted physical orientation must still be checked.

The generic KiCad stock STEP surrogate for the Samtec footprint has the matching 2.54 × 2.54 mm aperture grid. Its 7.30 mm model envelope differs from Samtec SSW Figure 1's 8.51 mm body dimension by 1.21 mm; endpoint datums have not been reconciled. Amphenol's 5.84 mm mating-length dimension is a drawing constraint, not a measured cross-vendor insertion depth or board-to-board standoff. The study records a candidate 90° female footprint transform but does not place a footprint on a mainboard PCB. No mainboard board-plane Y datum, standoff or insertion depth is frozen, and no complete two-board 3D assembly exists.

The [Samtec SSW-104 product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k) lists the selected `SSW-104-22-F-D-VS-K-TR` ordering variant and offers 3D-model access through an email-entry form; the [SnapMagic part page](https://www.snapeda.com/parts/SSW-104-22-F-D-VS-K/Samtec/view-part/) exposes downloads only after account sign-up. No exact MPN-specific Samtec STEP has yet been retrieved or checked into this repository. Do not substitute the generic KiCad surrogate for exact vendor CAD. Continue with exact MPN-specific housing-datum retrieval/reconciliation, then verify the physical male-row orientation and cross-vendor engagement before mainboard placement. Preserve the owner-selected Pro copper/footprint unchanged; no Samtec written-acceptance request or land-pattern change is required. This does not imply supplier approval.

## 2026-12-20 — conditional connector insertion-depth and alignment screen

The deterministic mating-interface screen, with source inputs in hardware/sp2-board/study/mating-interface-tolerance.json, adds a reproducible analytical check without changing the owner-selected Pro pair, footprint or copper.

- Amphenol 10129382 Rev E DIM F is 5.84 ± 0.20 mm, or 5.64–6.04 mm. Samtec's SSW surface-mount catalog lists a 0.145–0.250 in (3.683–6.350 mm) insertion-depth window. Under the explicitly conditional assumption that these dimensions share compatible functional datums, the worst-case overlap allows a non-negative datum-gap parameter g from 0 to 1.957 mm. At g=0, insertion-depth margins are 1.957 mm to the minimum and 0.310 mm to the maximum; at g=2.000 mm the minimum is missed by 0.043 mm.
- This interval is not a board gap or stand-off recommendation. The Amphenol DIM-F origin and Samtec insertion-depth functional datums are not reconciled. The generic KiCad STEP female model remains a grid surrogate and cannot establish that datum.
- Amphenol's 0.025 ± 0.001 in post width converts to 0.6096–0.6604 mm. Samtec describes the SSW family as a 0.025 in square-post socket, but the reviewed catalog does not publish an accepted min/max interval for this cross-vendor Amphenol post. Post-size fit therefore remains unknown, not a calculated pass.
- Samtec's SSW/TSW product specification states initial ±0.67 mm and final ±0.08 mm X/Y alignment only when at least one half of the interface can float. The present fixed-board concept has no demonstrated float mechanism, and Amphenol's ⌀0.51 mm positional tolerance at MMC uses a datum frame not reconciled to Samtec's. Do not infer rigid-assembly compliance. The Amphenol header has no retention feature; independent support/retention remains open.
- The candidate 90° grid transform is independently recomputed across all eight same-numbered aperture/post centres; this checks coordinate arithmetic only. No body collision, board-plane stack, contact force, resistance, mating-cycle life or console-envelope simulation is claimed. The selected SSW -F gold-flash option must not inherit the catalog's 100-cycle value associated with 10 µin gold.
- The new regression runs under existing validate-board.yml schematic test discovery, and the same workflow writes mating-interface-tolerance-report.json into the KiCad report artifact. This is a report-only analytical gate, not hardware/DFM qualification.

Next design gate: obtain the exact Samtec MPN CAD through an authorized source, reconcile functional housing/aperture datums, then either design a compliant mating float or complete a fixed-board tolerance stack. Only after those inputs and physical row orientation are established should the candidate transform advance to a mainboard PCB placement and full-body/console collision study. Preserve the Pro footprint and copper unchanged.

## KiCad schematic validation bootstrap — 2026-12-19

The existing board-validation workflow now has a separate SP2 schematic job using the official
`kicad/kicad:9.0.9` image pinned by manifest digest. It verifies the CLI version, generates complete global symbol/footprint library tables from
the pinned image's stock-library directories, and preflights every library nickname referenced
by the schematic. It then exports the KiCad netlist and checks it against
`hardware/sp2-board/schematic/nets.json`, runs ERC, exports a fresh PDF and SVG, and uploads
those files plus the report. ERC is initially **report-only**:
inspect the full result and classify findings before setting blocking severity thresholds. A
green job at this stage means the tool ran and artifacts were generated, not that ERC is clean.

The first corrected-bootstrap CI attempt, [50512963195](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963195),
passed `validate-hw-747` but failed library preflight because the footprint-property regex did not
allow KiCad's trailing `(at ...)` and `(effects ...)` nodes. The parser and fixture were corrected
in commits `3e8c454774efde4d6ab38a78eb4e3621407f021d` and
`23643977fe4c31336ba9cf9745ee84cd3ff12677`.

Corrected-head board run [50514586664](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586664)
passed both board jobs. Its library preflight resolved 223 stock symbol libraries, 155 stock
footprint libraries, 4 symbol nicknames and 10 footprint nicknames. Netlist export/check passed
(33 nets, 143 pins). ERC found 0 errors and 2 `lib_symbol_mismatch` warnings (Y1
`Device:Crystal_GND24`; J2 `Connector:Micro_SD_Card`). The report, netlist and fresh A3
PDF/SVG are in [artifact 17320612997](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586664/artifacts/17320612997).
The differences have been compared with the official KiCad 9.0.9 symbol tag: J2's pin mapping
matches, while Y1's embedded copy uses a different visible arrangement for its two GND pins.
These are retained as review warnings rather than suppressed or auto-updated. ERC remains
report-only pending schematic-owner disposition. Corrected-head platform run [50514586619](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586619) has now completed successfully: both QEMU builders, HW-747 runtime and SP2 EXI runtime passed. The SP2 fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz with ESP-IDF v6.1.1 and the existing QEMU pin. The earlier run [50512963143](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963143) also passed, but it was on the pre-parser-fix head.
No PCB DRC is claimed. The checked-in PCB is only a mechanical envelope / placement study, not a
routed electrical design. G8 and physical release remain blocked by Issue #1 and the outstanding
connector, power/inrush, EXI timing, RF and mechanical evidence.



## 2026-12-19 — Platform runtime evidence and corrected-head gate

The older platform run [50512963143](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963143)
completed successfully on pre-parser-fix head `0a30dc904bf70555d80491009d1f7c936022a96e`.
The HW-747 firmware built and passed its ESP32-S3 model boot/memory smoke; the SP2 fixture
passed 24 two-phase reads at 27 MHz and 24 at 1 MHz using the previous QEMU pin
`4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`. The exact corrected-head platform run
[50514586619](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586619) completed green
on all four jobs, including HW-747 boot/memory smoke and the ESP-IDF v6.1.1 SP2 fixture (24 reads
at 27 MHz and 24 at 1 MHz) using the existing QEMU pin. Do not change the downstream emulator pin
until qemu_esp32 PR #6 is merged and the exact merge SHA passes the corrected-head fixture.
The older pass is useful integration evidence but does not qualify the new QEMU PR revision.
Artifact-zip packaging emitted four non-blocking unsupported-entry warnings despite successful
runtime jobs; artifact [17320833915](https://github.com/HelaFaye/AllTheFish/actions/runs/50512963143/artifacts/17320833915).

## 2026-12-19 — QEMU companion-model integration order

The corrected AllTheFish platform gate [50514586619](https://github.com/HelaFaye/AllTheFish/actions/runs/50514586619)
passed both emulator builders, HW-747 runtime and ESP-IDF v6.1.1 SP2 runtime (24 two-phase reads
at 27 MHz and 24 at 1 MHz). It still uses QEMU pin
`4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`, not the pending upstream PR revision.

Upstream PRs are stacked; integrate in this order:
1. [qemu_esp32 PR #6](https://github.com/HelaFaye/qemu_esp32/pull/6) — GP-SPI slave and byte-framed
   EXI test host; open, non-draft, mergeable, prior patch/build/qtest and firmware gates passed.
2. [qemu_esp32 PR #7](https://github.com/HelaFaye/qemu_esp32/pull/7) — linked GDMA and pending-reset
   recovery tests; open, non-draft, mergeable, stacked on #6; [50516495342](https://github.com/HelaFaye/qemu_esp32/actions/runs/50516495342)
   passed all EXI-host qtests.
3. [qemu_esp32 PR #8](https://github.com/HelaFaye/qemu_esp32/pull/8) — GPIO matrix peripheral input
   routing; open draft, stacked on #7. Patch/build/QTests passed on code commit `4e1e37b` in
   [50529153897](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529153897), including
   `/xtensa/esp32s3/gpio/peripheral_input_matrix` and all five EXI-host tests. The same gate passed
   on documentation head `d6479179` in [50529397605](https://github.com/HelaFaye/qemu_esp32/actions/runs/50529397605).
   Companion firmware and legacy compatibility jobs were still running on earlier heads.

The latest PR #8 documentation head is `9b0ae3df95801ab3ef40963e6906ac2cec423ae1`. Its exact-head
CI is in progress: patch/build/QTests [50530153855](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530153855),
secondary Espressif build/test [50530148442](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148442),
firmware [50530148427](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148427), legacy ESP-IDF
4.1 [50530148448](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148448). Keep PR #8 draft
until those current-head workflows finish and are reviewed.

Do not change `firmware/sp2-exi/qemu_esp32.commit` yet. After PR #6 merge, set it to the exact
resulting master SHA and rerun the downstream v6.1.1 SP2 fixture. Then retarget/revalidate PR #7
on master, merge it, and finally retarget/revalidate PR #8. No physical GameCube EXI timing or
hardware qualification follows from these software checks.


## Firmware report-scope hardening — 2026-12-02

- PR [#3](https://github.com/HelaFaye/AllTheFish/pull/3) merged at [`2c2f251c81fa5d43cc438e094c34dd70eb4fbb94`](https://github.com/HelaFaye/AllTheFish/commit/2c2f251c81fa5d43cc438e094c34dd70eb4fbb94), from PR head `d568044ba81602ae994af6226d5d3a50b79ab75f`.
- The one-shot SPI2/SPI3 output no longer emits a generic `SPI_CAPTURE_EXPERIMENT_PASS`. It emits `SPI_CAPTURE_VECTOR_RESULT: MATCH|MISMATCH`, explicitly labels the result as fixed-buffer vector matching, renames the length field to `driver_reported_trans_len_bits`, and emits `SPI_CAPTURE_WIRE_LENGTH: LOGIC_ANALYZER_REQUIRED`.
- This corrects an important driver-reporting ambiguity: ESP-IDF v6.1.1 for ESP32-S3 specifies that an overlong master transfer is truncated at the descriptor capacity and `trans_len` reports that capacity, not actual wire length. A 128-bit reported length cannot establish exactly 128 SCLK cycles; retain an analyzer trace for CS/SCLK framing.
- The existing platform workflow gained four source-contract regression tests. On exact PR head, [run 46985551306](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306) passed both jobs: four UART parser tests, four report-contract tests, pinned IDF 6.1.1 verification, normal default-off build, capture-enabled isolated build/ELF symbol assertions, and normal-image QEMU startup/memory smoke. The opt-in image was not booted. Artifact [15663290201](https://github.com/HelaFaye/AllTheFish/actions/runs/46985551306/artifacts/15663290201).
- No GPIO mapping, mode, descriptor size, queue lifetime or runtime scheduling changed. No board was flashed and no physical SPI/DMA transaction was run.

## Merge and final verification closeout — 2026-12-02

- PR [#2](https://github.com/HelaFaye/AllTheFish/pull/2) merged into `main` on 2026-12-02 with merge commit [`a68bf983bd7ab96f76351f82d16f35c907c8093d`](https://github.com/HelaFaye/AllTheFish/commit/a68bf983bd7ab96f76351f82d16f35c907c8093d); merged PR head was `fd895cb3918f92329ffea314a2b449d9a924dbb9`. This integrates the branch's GPIO assessment, Phase A schema-v2 tooling, pinned platform/QEMU workflow and one-shot SPI capture harness.
- Exact merged-head board validation [46983383872](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383872) passed 22 tests and the blank-record/canonical 38-pad check.
- Exact merged-head platform qualification [46983383930](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930) passed both jobs. The default profile remained experiment-disabled; the isolated capture profile enabled the experiment and retained the capture entry point plus all four SPI-slave API symbols; the normal image passed QEMU startup/memory smoke. The opt-in image was not booted. Artifact [15658384691](https://github.com/HelaFaye/AllTheFish/actions/runs/46983383930/artifacts/15658384691).
- Phase A's validator now rejects a reviewed disposition if the operator is missing or the reviewer matches the operator after trimming/case-folding. The two new regression cases are included in the 22-test result. This checks the recorded identities but does not establish real-world independence by itself.
- Issue #1 remains **open**. The board remains `NOT_QUALIFIED`; no physical Phase A/B work, SPI-slave transaction, DMA transaction, MISO electrical test, analyzer trace, EXI capture or Swiss compatibility result is included in this merge.

## Historical pre-merge implementation checkpoint — 2026-12-02

- This status update was prepared from the documentation checkpoint `98f722cb89d032cba0b430d9a2e7aca3a9763444`; the SPI source-fix commit is `1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9`. Use [PR #2](https://github.com/HelaFaye/AllTheFish/pull/2) for the live branch tip and ahead/behind comparison. PR #2 is open/draft/mergeable; Issue #1 remains open.
- Board validation [46978950964](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950964) passed all 20 schema-v2 tests and validated the blank record against all 38 canonical pads. No physical results are inferred.
- Platform run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) passed its QEMU-builder job, normal-profile build/link, four SPI-slave symbol checks and the normal-profile default-off Kconfig assertion. The enabled-profile build then failed because three source references used undefined `GPIO_SHARED_SCLK` instead of the declared `GPIO_SPI_SHARED_SCLK`.
- Corrected the three references in commit [`1ec9bb3`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9). No signal assignment, Kconfig default, test path or runtime behavior was changed.
- Corrected-head platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) completed successfully. It verified the default Kconfig option is unset, the separate capture profile sets it to `y`, and the capture ELF defines `allthefish_spi_capture_experiment_run` plus `spi_slave_initialize`, `spi_slave_queue_trans`, `spi_slave_get_trans_result` and `spi_slave_free`. The normal image passed the pinned QEMU startup/memory smoke. The enabled image was compile/ELF-checked only, not booted. Artifact [15660825279](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959/artifacts/15660825279) contains the firmware outputs.
- Hardware boundary: Phase A remains `NOT_QUALIFIED`; no actual-board measurements or SPI transactions were performed. Keep the controlled-master test blocked until the exact board, power source, candidate pads and loading are independently checked.

## Project gates

| Gate | Status | Exit condition |
|---|---|---|
| G0 — Correct the source handoff and board inventory | **Source/documentation baseline complete** | Canonical pin inventory and validator pass; initial handoff's direct-SD/OOB contradictions are retained as historical audit findings, with the active unified-slave design governed by G5/G7 |
| G1 — ESP32-S3 GPIO resource assessment | **Documented and merged in PR #2** | Source-backed silicon capabilities, board penalties and reset caveats documented; exact hardware pad use still measured separately |
| G2 — Physical HW-747 identification | **Open / blocking — procedure and record scaffold added; no physical measurements** | Annotated front/back photos; pad continuity; BAT marking/charger IC identification; regulator and rail measurements; reset-state readings |
| G3 — Toolchain and memory bring-up | **Pinned firmware build + QEMU smoke pass; physical gate open** | CI builds ESP-IDF 6.1.1 and boots the image on qemu_esp32; actual HW-747 QSPI flash/PSRAM startup and native USB/ROM recovery measured repeatably |
| G4 — SPI2/SPI3 dual-direction capture | **Default-off one-shot harness; vector-only result scope and capture-profile status separation merged; enabled-profile build/ELF and normal-profile QEMU smoke passed; no board runtime or bench proof** | Default firmware remains QEMU-safe; enabled test build links; then controlled-master SPI2/SPI3 tests and analyzer captures prove both directions, correct pairing, non-driving SPI3 MISO and timing/queue margins |
| G5 — SP2 interface and transport | **Open / P0 — Pro-equivalent V1.3 baseline and exact Pro 2.0 connector pair/footprints owner-selected; physical assembly and electrical release gates pending** ([interface spec](../../hardware/sp2-board/split-board-interface.md)) | Mainboard J1 is Samtec SSW-104-22-F-D-VS-K-TR female using Pro outer J2's stock footprint ID `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD` and original 3 × 1 mm / 5.04 mm solder-land geometry; daughterboard J2 is Amphenol 10129382-908002BLF right-angle male with Pro-derived through-hole geometry and supplier STEP integration. The donor lands differ from Samtec SSW-DVS Rev A's published recommendation; owner direction is to retain them unchanged. No written-acceptance request or alternate-footprint decision is pending, and this is not supplier approval. Mainboard PCB placement and common 3D transform do not yet exist. Pin-1 alignment, physical engagement/contact performance, fabricator DFM/solderability, independent retention, DOL-001/arc clearance, power/inrush, EXI timing, RF and Swiss integration remain open. Do not copy donor SD-card circuitry. |
| G6 — I2SPI v3 bridge and power domains | **Open** | Normative command semantics retained; node-controller VBUS independent of switched sensor rail; discovery and fault recovery demonstrated |
| G7 — GameCube EXI and Swiss compatibility | **Open** | Pinned libogc/libogc2 APIs, EXI timing/DMA/cache behavior measured; a Swiss fork with this board's device handler reads the card (stock Swiss does not see this board as an SD2SP2) |
| G8 — Schematic and PCB release | **Blocked** | G2–G7 have documented dispositions; ERC/DRC, netlist, power, mechanical and independent design reviews pass |

## Ordered execution

**Parallel-software authorization:** Software-only SPI capture development may proceed before physical Phase A/B by using the documented HW-747 pad map as a provisional configuration assumption. This authorizes source implementation, pinned-IDF compile/link checks, host-side tests and QEMU checks of the normal default-off profile. It does **not** qualify the board, waive any safety check for physical experiments, or authorize connecting the GameCube/EXI host. Actual pin/voltage/loading/timing behavior remains open until measured. The one-shot bench test must use a controlled external master only after its supply and candidate-pad wiring are safe; Phase A/B remain separate physical qualification gates.


### Phase A — identify and measure the prototype

1. Photograph the exact HW-747 V0.0.2 front and back with orientation visible.
2. Verify continuity for every exposed pad against `hardware/boards/hw-747-v0.0.2/pinout.json`.
3. Identify what the BAT marking connects to; do not bridge it.
4. Read the charger IC marking and verify its datasheet and programming network.
5. Identify regulator, input paths and 3V3/5V/battery power domains.
6. Measure safe no-load and known-load rail behavior, current and temperature.
7. Record reset-time levels for GPIO0/3/45/46 and verify native USB recovery.

**No inferred measurement values.** Keep raw photos, meter readings, scope captures and instrument details.

**Controlled record package:** [Phase A procedure and record template](../../hardware/qualification/hw-747-v0.0.2/phase-a/README.md). Copy `phase-a-record.template.json` to a unit-specific filename; do not edit the template in place. The inventory contains 38 physical pads (18 outer, including 5V/GND/3V3, plus 20 underside GPIO pads) and the four strap observations. Run `python tools/validate_hw747_phase_a.py --record <record.json>` and `python -m unittest discover -s tools -p 'test_validate_hw747_phase_a.py' -v`. These checks validate record shape, pad identity and traceability fields only; they do not validate measurements or electrical limits.

### Phase B — pin and qualify the firmware platform

1. Pin ESP-IDF v6.1.1 at commit 051e4c4eb20346e043cdd47bc388fde75ff8af63; CI pins `espressif/idf:v6.1.1@sha256:2b4f966c37eaedc19542b0637a5f850b2eff9478d8e858192aa0073d92c2dc91` and verifies the IDF commit.
2. Build firmware/hw747-platform with 4 MiB flash and Quad-SPI PSRAM enabled (2 MiB expected; initial 40 MHz setting).
3. Record chip revision, CPU frequency, reset reason, flash image and physical sizes, PSRAM size, internal DMA-capable free heap and minimum free heap.
4. Run PSRAM write/read tests at 4 KiB, 64 KiB and 256 KiB, plus an internal DMA-capable allocation/read/write smoke test. This is not a DMA transaction test.
5. Build pinned qemu_esp32 revision 47327463992ef6c4ba9dcc6154a21c6148a943ff from the Espressif QEMU base in its patches/espressif-qemu/BASE; boot the actual firmware image with the SuperMini board model.
6. Treat that QEMU run as CPU/flash/PSRAM/startup coverage only. The pinned model does not implement GP-SPI2/3 slave mode; see the firmware platform README.
7. Repeat flash/PSRAM boot, USB Serial/JTAG connection, ROM-download recovery and reset-strap checks on the actual HW-747. These cannot be closed by QEMU.

**Current-head CI evidence:** [46964901599](https://github.com/HelaFaye/AllTheFish/actions/runs/46964901599) passed the HW-747 inventory validator and [46964902043](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043) passed both platform jobs on PR head `121fa8a40b7d8b4344e16e6eecfa1486d72b3c94`. The platform job passed the four strict UART parser tests, immutable Node 24 action pins, ESP-IDF v6.1.1 source verification, firmware compile/link, all four final-ELF SPI-slave symbol assertions, exact UART marker validation and QEMU startup/memory smoke. The retained [qualification artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/46964902043/artifacts/15652745492) reports 4 MiB flash image and physical capacity, 2 MiB PSRAM, passing 4/64/256 KiB PSRAM patterns, and a passing 16 KiB internal DMA-capable heap allocation/read/write test (not a DMA-engine transaction). It contains `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED`, all four defined SPI-slave symbols, `idf.py` v6.1.1, GCC 15.2.0 and GNU NM 2.45. It contains 12 regular files; QMP-socket cleanup eliminated the prior unsupported-entry warning. These results are QEMU/software evidence only, not physical HW-747 qualification, actual DMA transfer testing or SPI slave validation.

**Latest continuation CI:** board run [46977062148](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062148) on the current continuation head passed all 20 Phase A schema tests and the blank 38-pad record validation. Platform run [46977062045](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045) passed its QEMU build/parser/payload job; the ESP-IDF firmware container job was queued at the latest inspection. This run includes the new opt-in compile step, but the enabled build and final firmware/QEMU result remain pending. The preceding complete default platform run [46974325307](https://github.com/HelaFaye/AllTheFish/actions/runs/46974325307) passed before the one-shot harness was added.

### Phase C — prove SPI capture

1. Preserve the non-executing API compile/link probe in `firmware/hw747-platform/main/spi_slave_api_compile_probe.c`. It retains the pinned v6.1.1 SPI-slave declarations, candidate structures and four driver symbols. The marker `SPI_SLAVE_API_COMPILE_LINK: PASS runtime=NOT_EXECUTED` describes this probe only; it does not describe the separate opt-in experiment.
2. Build both profiles. The normal profile must leave `CONFIG_ALLTHEFISH_SPI_CAPTURE_EXPERIMENT` disabled and remains the only firmware image booted by QEMU. The separate opt-in profile uses `sdkconfig.capture.defaults`, a separate build directory and sdkconfig, and is compile/ELF-checked only. Never boot the enabled image in QEMU.
3. The one-shot harness is in `firmware/hw747-platform/main/spi_capture_experiment.c`. Confirm the final PR-head CI result for that enabled build before claiming it compiles. It supports paths 0 (SPI2 full duplex on GPIO11/13), 1 (SPI3 receive-only with known data directly on GPIO9), and 2 (paired SPI2 plus SPI3 response tap from GPIO13 to GPIO9). GPIO12 SCLK and GPIO10 CS are shared in the candidate topology; SPI3 MISO is `-1`. Test mode is selectable 0–3, with mode 0 only a controlled fixture default—not a GameCube EXI finding.
4. Prepare a controlled 3.3 V SPI master and logic analyzer. Do not connect the GameCube host. A physical run also requires a safe supply and candidate-pad/loading review on the exact unit; this software work has not established those conditions.
5. Run the isolated SPI2 path first. After READY, clock exactly 128 bits (16 bytes) with the fixed MOSI vector; verify the SPI2 RX buffer against the source vector and the MISO wire against the fixed SPI2 TX vector. Capture CS/SCLK/MOSI/MISO.
6. Run the SPI3 receive-only path separately. Drive the known vector directly onto GPIO9, share the selected mode/SCLK/CS and confirm RX equals the source vector. Confirm SPI3 MISO has no output route and cannot drive the bus.
7. Run paired path 2 only after the isolated paths pass. Install the temporary GPIO13-to-GPIO9 sense jumper, ensure SPI2 is the only MISO driver, queue both one-shot descriptors and clock exactly 128 bits. Compare SPI2 RX with analyzer MOSI and SPI3 RX with analyzer MISO. Retain raw data and analyzer traces.
8. Understand the one-shot error policy: buffers are internal/DMA-capable and four-byte aligned; each controller queues one 16-byte descriptor. A queued descriptor remains driver-owned until its result is returned. If the paired queue/result fails while a descriptor is outstanding, the code resets the MCU rather than returning with driver-owned state. It does not re-arm, repeat, measure throughput or implement a snooper.
9. After the one-shot baseline succeeds, extend with repeated matched queues, sequence IDs, exact/oversized length cases, short non-DMA transfers, DMA alignment boundaries, continuous/back-to-back CS, clock pauses, starvation, reset and overrun. Check actual clock counts with analyzer; descriptor `trans_len` alone cannot reveal clocks beyond descriptor capacity.
10. Implement application/snooper state machines only after capture-layer acceptance criteria pass and the necessary physical/platform gates have explicit dispositions.

The qemu_esp32 revision pinned by the HW-747 platform target is master-only. QEMU may test that target's default-off startup image, not execute the enabled SPI2/SPI3 bench experiment. The separate `firmware/sp2-exi/` fixture uses another pinned revision with an experimental GP-SPI slave/EXI-host model. Compile/ELF checks do not validate slave transactions, physical pin routing, DMA transfers, CS framing, MISO high impedance, signal integrity, power sequencing or GameCube EXI.

### Phase D — qualify the unified-slave SP2 interface and transport

> **Owner mechanical/equivalence direction (2026-12-19, connector update 2026-12-20):** model the design as two perpendicular PCBs: a thin vertical SP2 insertion/daughterboard with edge contacts and a horizontal main electronics PCB. Unless the owner says otherwise, treat SD2SP TF V1.3 as Pro-equivalent and use Pro 2.0 inner-board geometry/orientation as the default daughterboard reference. Prefer exact parts and footprints already in the Pro BOM/CAD. Connector assignment: Amphenol 10129382-908002BLF right-angle male on daughterboard and Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female on mainboard, using Pro's embedded standard KiCad footprint assignments. Apply the Pro README 1.2 mm / ENIG-minimum inner and 2.0 mm horizontal/outside stackup as working values; retain the Pro 1.6 mm metadata discrepancy. This assumption permits provisional daughterboard geometry/layout without photos/calipers but does not close mating/retention, power, EXI timing, RF or DOL-001 clearance. Preserve the curved/arc-shaped bay volume unallocated. The checked-in flat/single-board study is not the complete two-board 3D assembly. Use the donor-inspection worksheet for an owner-supplied override, not as a prerequisite.

> **2026-12-15 architecture decision:** the active board places no SD card on SP2. The old direct-card/sideband requirements below are retained only as historical audit evidence and are not prerequisites for this design. The active sequence is:
>
> 1. Use the owner-approved Pro 2.0 contact geometry/face assignment and 1.2 mm / ENIG-minimum insertion-board basis for provisional daughterboard layout. Before fabrication, verify insertion depth, board bevel, actual mating stack and DOL-001 clearance; these remain release checks, not prerequisites to the baseline layout.
> 2. Measure the console SP2 3.3 V rail, source impedance, load transient response and safe inrush envelope before selecting load-switch slew and bulk capacitance.
> 3. Confirm the ESP32-S3 SPI-slave driver, CS framing, clock mode and output timing at the actual EXI clock; use controlled EXI instrumentation and preserve raw captures.
> 4. Specify and test the two-phase framed command transport, status polling (Swiss gives SP2 no interrupt), reset, truncation, retry and unarmed-slave behavior.
> 5. Validate the microSD path independently on SDMMC, including initialization, 1-bit/4-bit mode, card-detect/absence, reset recovery and sustained reads.
> 6. Keep network/BBA traffic and storage arbitration explicit; test fairness, backpressure, timeout and fault isolation.

> **Emulated software check:** the pinned companion QEMU fixture at `firmware/sp2-exi/qemu_esp32.commit` exercises a synthetic two-phase read through GP-SPI slave mode and the `esp32s3.exi-host`. AllTheFish CI builds that fixture with ESP-IDF v6.1.1. It validates the sample transport path only; it does not freeze the command protocol or qualify physical timing/electrical behavior.
>
> Historical proposal (not active): direct microSD on SP2 with an OOB `A5 5A 5C 03` preamble. Keep the preamble rejected; the earlier audit explains why.

### Phase E — preserve I2SPI v3 semantics and power model

1. Keep node-controller VBUS independently powered for I2C discovery.
2. Switch sensor rails separately using the normative I2SPI operations.
3. Preserve `0x20 IDENTIFY` semantics and the separate four-byte identify read.
4. Keep any GameCube-facing adapter framing separate from I2SPI v3.
5. Test missing nodes, reset, timeouts, power faults and readiness semantics.

### Phase F — prove GameCube EXI and storage coexistence

1. Pin the exact libogc/libogc2 revision.
2. Verify Channel 2 selection/locking, immediate and DMA transfer APIs, alignment/cache behavior and clock divider.
3. Build a minimal homebrew EXI test.
4. Capture actual EXI bus transactions.
5. Verify Swiss and SD2SP2 reads before/after AllTheFish activity.
6. Prove deselection and return-to-SD recovery.

### Phase G — schematic, review and fabrication

Pro-based preliminary daughterboard layout and connector-interface design may proceed under the owner-approved V1.3 equivalence assumption. Production release and ordering remain blocked until G2–G7 have documented pass/fail dispositions or explicit redesign decisions, and ERC/DRC, netlist comparison, power/thermal/current budget, test points, reset safety, mainboard retention, DOL-001/arc mechanical review, BOM review and independent engineering sign-off are complete.

## Non-negotiable engineering rules

- Read the complete relevant source/documentation and current implementation before editing.
- Keep source facts, calculations, proposals, simulated results and bench measurements distinct.
- Never invent pin continuity, voltage/current ratings, charger behavior, timing or test results.
- A green inventory CI job validates the JSON/validator contract, not physical hardware.
- The qemu_esp32 ESP32-S3 GP-SPI2/3 model at the pinned revision is master-only; QEMU must not be used to claim SPI slave behavior.
- QEMU/host tests validate only their model boundary, not electrical or GameCube compatibility.
- Do not close Issue #1 or release a PCB while its P0 blockers remain unresolved.
- Update [PROGRESS.md](PROGRESS.md) and [ENGINEER_HANDOFF.md](ENGINEER_HANDOFF.md) whenever a material checkpoint changes.


## Phase A record-tooling checkpoint — 2026-12-02

- Added a unit-specific physical evidence record template and a procedure covering photographs/orientation, continuity endpoints, BAT marking (no bridging), charger/regulator identification, source/load mapping, 5V/3V3/battery-domain readings, and GPIO0/3/45/46 reset observations.
- Added a validator and regression tests to the existing board-validation workflow. It derives the 38-pad list from the canonical `pinout.json`; it does not synthesize readings or decide whether an observed connection is correct.
- Implementation commit: `d3531b5514b16c452beb444f61df3798f4a87094`. CI runs [46971848535](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848535) (board record/inventory validation) and [46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) (existing QEMU/platform workflow); their final conclusions must be taken from GitHub, not assumed from dispatch.
- **Physical status remains unchanged:** no board photographs, continuity measurements, BAT/charger identification, power measurements, or reset-strap captures have been supplied or performed in this work session. G2 remains open and G3 physical qualification remains open.


## Phase A validator hardening and CI checkpoint — 2026-12-02

- Follow-up commits `5e1b3fd` and `29ceb8a` hardened continuity-record provenance. A measured continuity observation now requires two named physical probe points, an expected relationship, a stated basis, raw meter display, timezone-qualified timestamp, and references to instrument and test-condition records. Instrument records require type, manufacturer, model, serial number and explicit calibration status; test conditions require a power-state classification and description. `not_accessible` cannot by itself establish a measured connection.
- Nine regression tests cover canonical 38-pad completeness, missing/duplicate/mislabeled pads, empty measured records, missing instrument serial metadata, invalid metadata types, inaccessible endpoints, and valid continuity provenance.
- Latest board validation [46972793082](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793082) passed all nine tests and the blank-record inventory check on `29ceb8a`.
- Latest platform workflow [46972793114](https://github.com/HelaFaye/AllTheFish/actions/runs/46972793114): QEMU build/parser/payload job passed; the separate ESP-IDF firmware/QEMU job remained in progress at latest inspection. The earlier full platform run [46971848520](https://github.com/HelaFaye/AllTheFish/actions/runs/46971848520) passed both jobs on the original Phase A package commit.
- The record validator is a structural/provenance guard. It does not interpret continuity correctness, certify a charger identification, establish regulator limits, or qualify voltage/current/thermal behavior. **G2 remains open** until evidence from the exact physical unit is attached and independently reviewed.


## Phase A evidence schema v2 — 2026-12-02

- Expanded `tools/validate_hw747_phase_a.py` beyond pad continuity to validate photo hashes/safe relative paths, instrument and test-condition metadata, BAT observations, exact charger identification fields, power-tree map records, rail measurements, reset-strap captures and review metadata.
- Resistance/continuity rows must resolve to an `unpowered_disconnected` condition. They require two distinct physical probe points, an expected relation and basis, a raw instrument display, a timezone-qualified timestamp and at least one supporting evidence path.
- Schema version is now 2. A `QUALIFIED` record additionally requires all 38 pad rows measured and assessed as matching their expectations, measured BAT observations assessed against their stated expectations, identified charger IC/datasheet, mapped power tree with verified paths, complete 5V/3V3/battery-domain entries, measured GPIO0/3/45/46 straps, hashed original front/back photos, no open findings, and an approved independent review.
- Regression suite: **20 tests**. Board-validation run [46974060398](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060398) passed on implementation head `d90f9d4`, including all 20 tests and blank-record validation against the canonical 38-pad inventory.
- Platform run [46974060404](https://github.com/HelaFaye/AllTheFish/actions/runs/46974060404): QEMU build/parser/payload job passed; the separate ESP-IDF firmware/QEMU job was in progress at the latest inspection. The immediately preceding platform run [46973119645](https://github.com/HelaFaye/AllTheFish/actions/runs/46973119645) completed both jobs successfully on head `f024c9b`; the later schema changes do not modify firmware or the platform workflow.
- The validator enforces record completeness and provenance; it does not decide whether readings match the actual copper/net topology, whether a datasheet mapping is correct, or whether measured power limits are safe. Physical G2 remains open.


**Kconfig correction / initial follow-up CI (historical checkpoint):** platform run [46977062045](https://github.com/HelaFaye/AllTheFish/actions/runs/46977062045) passed the QEMU build/parser/payload job and built/linked the normal profile with the four SPI-slave symbols, but failed the default-profile config assertion because the Kconfig file was not in a registered component. The file was moved to `firmware/hw747-platform/main/Kconfig.projbuild`. Board validation [46977872777](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872777) passed all 20 tests and the 38-pad blank-record check. Follow-up platform run [46977872838](https://github.com/HelaFaye/AllTheFish/actions/runs/46977872838) passed the QEMU build/parser/payload job. Its firmware job has passed container initialization, checkout, pinned ESP-IDF verification, runtime-library installation and QEMU artifact download; the combined normal/opt-in firmware build step is currently in progress. The enabled-profile build and default QEMU boot remain pending.


## Verified SPI capture software gate — 2026-12-02

- Source correction: [`1ec9bb3`](https://github.com/HelaFaye/AllTheFish/commit/1ec9bb30ec9f6f83e3ce83e52cd9fcc8296777c9) fixed three references to the already-defined GPIO12 shared-SCLK macro. No GPIO mapping or runtime behavior changed.
- Platform run [46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959) passed both jobs. The normal profile remained experiment-disabled; the opt-in profile compiled with the experiment enabled; the opt-in ELF contained the experiment entry point and all four SPI-slave API symbols; and the normal image passed QEMU startup/memory smoke. The opt-in image was not booted in QEMU.
- Board validation [46978950964](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950964) passed 20 tests and the 38-pad blank-record check. This is schema validation, not physical board evidence.
- Documentation closeout head: `98f722cb89d032cba0b430d9a2e7aca3a9763444` (106 ahead / 0 behind main). Board validation [46979955580](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955580) passed on that documentation head. Platform run [46979955574](https://github.com/HelaFaye/AllTheFish/actions/runs/46979955574) is a documentation-triggered rerun and was still initializing at the time of this update; the source-fix firmware gate is already closed by 46978950959.

**Remaining G4 work is physical:** safe exact-board setup, controlled-master SPI2-only, SPI3 receive-only and paired MISO-tap captures, then repeated queue/clock/CS/DMA and error-recovery qualification. Phase A remains `NOT_QUALIFIED`, and all other G2/G5–G8 blockers remain open.


## PR review hardening — Phase A independent-review provenance — 2026-12-02

The PR review found that schema v2 required a reviewer name/time for a reviewed disposition but did not reject the same identity as both operator and reviewer. The validator now requires an operator identity for any reviewed disposition and rejects reviewer/operator strings that match after trimming and case-folding. Two regression cases cover missing operator identity and self-review. This is a record-integrity check, not proof that two named people are genuinely independent; preserve human review and organizational controls.

The corrected Phase A suite is now **22 tests**. The updated board-validation workflow passed on the merged PR head in run 46983383872. The SPI capture software gate remains passed by [platform run 46978950959](https://github.com/HelaFaye/AllTheFish/actions/runs/46978950959); its separate opt-in profile is compile/ELF-tested only and never booted in QEMU.

## Firmware follow-up — scope capture-profile status — 2026-12-02

- The opt-in capture profile previously shared the generic `PLATFORM_QUALIFICATION_PASS/FAIL` output with the default platform smoke path. That allowed a bench-image vector match to be mistaken for platform qualification even though the vector result is only a fixed-buffer comparison.
- Split the opt-in profile's base flash/PSRAM/heap/API outcome into `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL`, identify the profile as `CAPTURE_BENCH_OPT_IN`, and reserve the existing generic qualification marker for the normal QEMU profile.
- Emit and flush the capture-profile base-smoke result before the bench's blocking result wait; skip the bench if those base prerequisites fail.
- Change the fixture prompt to require a logic-analyzer check of 128 SCLK clocks and CS framing rather than wording that sounds like firmware itself can guarantee the clock count.
- Add host-side source-contract regression tests and extend the existing platform workflow; do not create a new workflow and do not boot the enabled profile in QEMU.
- This does not open repeated-queue runtime work. Physical Phase A/B and controlled one-shot results remain prerequisites.


## Capture-profile status separation — PR #4 merged — 2026-12-03

- PR [#4](https://github.com/HelaFaye/AllTheFish/pull/4) merged into `main` at [`400f4d7`](https://github.com/HelaFaye/AllTheFish/commit/400f4d7e3c61297355e2bdc977fd29a871c771d3).
- The review found that the capture profile entered the one-shot's blocking `portMAX_DELAY` result wait before printing its independent base-smoke status. The merged fix emits and flushes the base flash/PSRAM/heap/SPI-API status first, then runs the controlled-master fixture only when those prerequisites pass; otherwise it reports `SPI_CAPTURE_SKIPPED`.
- The capture profile identifies itself with `PLATFORM_PROFILE: CAPTURE_BENCH_OPT_IN` and reports `PLATFORM_CAPTURE_PROFILE_BASE_SMOKE_PASS/FAIL`. It does not emit the generic `PLATFORM_QUALIFICATION_PASS/FAIL` marker. That generic marker remains exclusive to the normal capture-disabled profile booted in QEMU.
- Exact final-head platform run [47003661995](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995) passed both jobs: four UART parser tests, seven capture/profile contract tests, pinned ESP-IDF v6.1.1 verification, normal and isolated capture-enabled firmware builds, default-profile ELF API assertions, capture-profile entry/API symbol assertions, and normal-image QEMU startup/memory smoke. The enabled image was not booted.
- Artifact [15671327280](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15671327280); QEMU payload [15669339445](https://github.com/HelaFaye/AllTheFish/actions/runs/47003661995/artifacts/15669339445).
- This is software reporting/qualification-boundary work only. No physical Phase A/B, SPI slave transaction, DMA transfer, MISO electrical/load result, logic-analyzer capture, EXI timing or Swiss compatibility is established. G2 and G4 physical gates remain open; Issue #1 remains open.



## 2026-12-19 — QEMU PR #6 merged; downstream exact-SHA gate

QEMU PR [#6](https://github.com/HelaFaye/qemu_esp32/pull/6) is merged at
[`79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`](https://github.com/HelaFaye/qemu_esp32/commit/79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff). Its resulting
master SHA is now the SP2 fixture pin in `firmware/sp2-exi/qemu_esp32.commit`, and the
`.github/workflows/platform-bringup.yml` exact-pin guard was updated in the same branch commit.
The independent HW-747 QEMU pin remains unchanged.

The pre-merge AllTheFish platform run [50530242589](https://github.com/HelaFaye/AllTheFish/actions/runs/50530242589)
passed all four jobs and the 48-read SP2 fixture, but it used the earlier baseline pin
`4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8`. The exact merged-SHA fixture must now pass under ESP-IDF v6.1.1 before integration
is considered complete.

QEMU PR #8 head `9b0ae3df95801ab3ef40963e6906ac2cec423ae1` passed patch/build/QTests
[50530153855](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530153855), secondary
Espressif build [50530148442](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148442),
all nine firmware-matrix jobs [50530148427](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148427),
and legacy ESP-IDF 4.1 [50530148448](https://github.com/HelaFaye/qemu_esp32/actions/runs/50530148448).
PR #7 is still stacked on #6; PR #8 is still stacked on #7.

**Next gates:**
1. Verify the AllTheFish platform run triggered by the exact pin update; inspect the SP2 fixture logs
   and ensure the emulator payload commit is exactly `79ab3c1a3189337cf761bd5d4b4d9ea1d86e10ff`.
2. Once that passes, retarget QEMU PR #7 to `master`, verify that its effective diff contains only
   the linked-GDMA/reset test follow-up, run its current-base checks, then merge with a merge commit.
3. Retarget QEMU PR #8 to `master` after #7 merges, verify the remaining diff is the GPIO-matrix patch,
   re-run its checks, then move it from draft only after review.
4. Do not promote the AllTheFish pin to #7 or #8 until the corresponding later merge and downstream
   fixture validation are complete.

The QEMU test-side host's 8 KiB advertised payload limit exceeds its 16,384-byte line buffer once
the command prefix/terminator are counted. Current AllTheFish traffic is <=1 KiB; track a focused
boundary fix/test before using the full advertised host limit.

Physical SP2/GameCube, HW-747, electrical/timing, SDMMC, RF, Swiss, PCB DRC and fabrication gates
remain open. CI results are software/emulator evidence only.


## 2026-12-19 — Mainboard/daughterboard connector gender confirmed

Owner confirmed: **mainboard female 2×4 headers; daughterboard male right-angle 2×4 header**. The exact Pro BOM parts are Samtec SSW-104-22-F-D-VS-K-TR female and Amphenol 10129382-908002BLF male. Reuse the same Pro footprint IDs and embedded geometry, including the standard mainboard KiCad footprint. The 3D assembly, pin-1, engagement, retention, clearance and physical mating still require verification.


## 2026-12-19 continuation — preliminary donor-derived insertion PCB

Initial implementation is now `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb`, derived from pinned Pro 2.0 inner-board CAD. It uses donor BOM male header Amphenol EconoStik `10129382-908002BLF`, with manufacturer's 1.02 ± 0.08 mm recommended hole size and 2.54 mm hole-grid pitch. The 1.7 mm copper land and generic body/courtyard graphics remain inherited KiCad source-footprint choices; no exact Amphenol CAD/STEP imported. Working 1.2 mm / ENIG-minimum inner board follows donor README, not Pro PCB's conflicting 1.6 mm metadata.

This closes only the initial passive insertion-board CAD baseline task. It does not close donor specimen continuity/orientation, exact Pro BOM connector mating/engagement, retention, 3D mechanical, DOL-001/arc clearance, power/inrush, EXI electrical timing, RF, SDMMC or physical qualification. The mainboard female MPN/stock footprint are selected at schematic level but the mainboard PCB and assembly are not yet placed. No fabrication release is authorized.


## 2026-12-19 — J2 pad-centre datum

Use the Pro stock female footprint/pin numbering as the source datum; add a female aperture and board-placement transform only as part of the common two-board 3D assembly;


## Historical side-entry connector alternatives (superseded by Pro BOM reuse 2026-12-20)

Harwin M20-7920442R is retained as the first form-factor candidate, not selected. A project-library artifact `Harwin_M20-7920442R_LAND_PATTERN_ONLY.kicad_mod` captures the M20-792R drawing's recommended SMT land grid (4+4, 2.54 mm along-row pitch, 5.50 mm row separation ±0.05 mm, 1.00 × 2.00 mm typical lands). Placeholder pad labels A1–A4/B1–B4 intentionally avoid asserting connector pin numbering. The artifact has no body/courtyard/3D model and is not assigned to the schematic or PCB.

Next work is to obtain the manufacturer's full CAD, confirm the side-entry socket's aperture-to-land transform and pin numbering, prove the Amphenol 0.61–0.67 mm metric post range is acceptable, then model a two-board assembly and independent retention. Do not use this land-pattern-only file as a fabrication footprint.


## 2026-12-19 — Amphenol J2 supplier STEP model integrated

The DigiKey-distributed CAD model ID 7916132 for Amphenol EconoStik `10129382-908002BLF` is now organized at `hardware/sp2-board/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp`. The library J2 footprint and embedded J2 on the insertion board reference the same file. The original uploaded STEP blob is preserved; only its repository path was reorganized.

A 180° Z rotation, unit scale and (6.4, −1.27, 2.415) mm offset align all eight STEP tail-end centres to the existing 2×4 pad grid. The project regression test checks STEP format/units, terminal coordinates, transformed pad-grid equality and consistency of the library and embedded model links. The existing KiCad 9 workflow creates a board-only STEP baseline and a board-plus-J2 STEP export, then checks that the latter adds a substantial BREP face/point delta. Its raytraced PNG output omitted component models on this head, matching [upstream KiCad issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811), so that image is not treated as model verification. The STEP comparison verifies KiCad model resolution and export, not physical mating, retention, female socket compatibility, DOL-001 clearance or fabrication readiness.

The mainboard female remains unselected/unassigned. The 2D J2 land pattern and generic body/courtyard graphics remain provisional. Vendor model redistribution terms remain unverified; preserve DigiKey/Amphenol provenance and keep licensing distinct from project-owned files.


## 2026-12-19 — Daughterboard project path anchor

KiCad CLI logged a literal unresolved `${KIPRJMOD}` when exporting J2 because the standalone daughterboard PCB had no matching project file. A board-only `AllTheFish_SP2_Daughterboard.kicad_pro` was added beside the PCB to establish the project directory for model paths. The existing schematic remains in its authoritative `schematic/` source directory. The next KiCad export run must verify that the model is actually loaded and exported.


## 2026-12-19 — J2 STEP model export verified (CI 2026-12-20 UTC)

- Latest head `90871ad5305a7b1ec2d06ce4d1e14af34bcb3d8e`; board workflow [50579824518](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518) passed both jobs: 22 HW-747 validation tests, 35 SP2 schematic/design regression tests, KiCad 9.0.9 schematic export/ERC and report-only daughterboard DRC.
- KiCad's board-only STEP export was 39,631 bytes with 28 `ADVANCED_FACE` entities and 160 `CARTESIAN_POINT` entities. The board-plus-J2 export was 380,426 bytes with 316 faces and 1,562 points. The delta is **288 faces / 1,402 points**, exactly matching the source Amphenol STEP solid. This confirms the J2 model path resolves and its BREP is included in KiCad's exported assembly. Artifact: [17347331701 — sp2-kicad-erc-and-renders](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518/artifacts/17347331701).
- The board-only `AllTheFish_SP2_Daughterboard.kicad_pro` anchor is required for KiCad to resolve `${KIPRJMOD}` to `hardware/sp2-board`. Keep the model path relative and relocatable.
- ERC remains report-only: main schematic 0 errors / 2 `lib_symbol_mismatch` warnings (Y1 Crystal_GND24 and J2 Micro_SD_Card); daughterboard 0 errors / 1 `lib_symbol_mismatch` warning (J1 SP2_EdgeFinger).
- PCB DRC remains report-only: 7 findings (2 copper-to-edge clearances, 1 starved contact-2 ground thermal, 2 embedded/library footprint mismatches and 2 silkscreen text-height warnings), 0 unconnected pads and 0 footprint errors. These findings are not waived by the STEP-model work.
- KiCad 9.0.9 CLI raytraced preview omitted components on this branch (same symptom as [upstream issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)); it is not used as proof. The board-vs-board-plus-J2 STEP BREP delta is the actual model-resolution evidence.
- Remaining: generic donor-derived 1.7 mm copper lands and 2D F.Fab/SilkS/courtyard are not manufacturer-qualified; no mainboard female is selected; cross-vendor tolerance, engagement, contact life, common perpendicular-board pose, retention, DOL-001/curved-bay clearance and physical fit remain open. Model redistribution terms remain unverified. No fabrication or hardware qualification is claimed; PR #6 remains draft and Issue #1 remains open.


## 2026-12-20 — Pro connector source audit and next mechanical gates

The exact Pro 2.0 BOM connector pair is selected and assigned at schematic level: Samtec `SSW-104-22-F-D-VS-K-TR` female on the horizontal mainboard and Amphenol `10129382-908002BLF` right-angle male on the vertical daughterboard. Reuse Pro outer J2's stock KiCad footprint ID and pad numbering; do not substitute a different connector or a custom footprint without a documented issue and owner approval.

The Pro outer J2 embedded footprint has eight 3 × 1 mm SMT lands with 5.04 mm centre-to-centre land-row spacing. This is not the socket's mating-aperture pitch, which is 2.54 × 2.54 mm. Preserve the Pro geometry for the provisional baseline but review the copper lands against Samtec's current SSW-DVS recommended PCB layout before fabrication. The Pro's generic KiCad VRML is not vendor-specific Samtec CAD. The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected MPN has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key.

**Next order:** (1) preserve exact Pro BOM MPNs, stock footprint ID, pad centres, numbering and 3D-model references without changing donor lands; (2) derive the common two-board mating transform from the pinned Pro datum with explicit pin-1/polarization and mating axes; (3) use that transform for provisional mainboard female placement; (4) validate physical engagement, post/socket fit, contact resistance/force/cycles and independent retention; (5) complete ordinary fabricator DFM/solderability and evidence-backed dispositions for the five report-only DRC findings; (6) check DOL-001/arc clearance and continue power, EXI/Swiss, SDMMC and RF gates. No Samtec letter or alternate land-pattern substitution is required by the owner decision. Do not infer production readiness from QEMU, schematic ERC or source-footprint reuse.


## 2026-12-19 — SD2SP2 Pro 2.0 BOM reuse audit

See [`hardware/sp2-board/study/pro-2.0-bom-reuse.md`](../../hardware/sp2-board/study/pro-2.0-bom-reuse.md) for the item-by-item MPN/footprint comparison. The exact Samtec female and Amphenol male connector MPNs remain selected. The next sensible BOM reuse is Same Sky `MSD-4-A` for the microSD function, replacing the obsolete Molex 105027-0001 candidate only after building its separate CD-switch/cover-ground land pattern from the official drawing. Do not copy the Pro J3 footprint or LCSC C113206 identifier because the README MPN, embedded J3 datasheet, and current catalogue mapping conflict. The Pro 2.0 README BOM is the authority for part MPNs; embedded LCSC properties are not automatically authoritative. For C1 it specifies Murata `GRM158R61A226ME15D` / LCSC `C3845593`, while the embedded Pro PCB's `C1525` property currently maps to a 100 nF Samsung capacitor. The Murata MPN is therefore the preferred same-role part for C3/C4, but remains unapproved pending its 3.3 V DC-bias/effective-capacitance review, power transient/inrush analysis, and resolution of Murata's 'For only mobile devices' application limitation. Pro U1's 74AHC1G32 OR gate has no same-role counterpart in the AllTheFish 4-bit SDMMC topology and is not reused.


**MicroSD procurement status:** Same Sky still lists `MSD-4-A`, and DigiKey identifies the exact MPN as **Active** with stock listed; one other distributor reports EOL/stock-lot status. The Pro MPN remains the preferred same-function part, not a discontinued part by default. Reconfirm lead time/available quantity with Same Sky or the authorized distributor at procurement. Its dedicated CD switch and shell-ground interfaces still require symbol/footprint implementation from the datasheet.


**MicroSD integration detail:** Same Sky MSD-4-A is the Pro BOM preferred candidate, but the official datasheet defines 8 card contacts + a separate normally-open CD switch + cover ground. Its typical life is 5,000 cycles, insertion force 10 N max, withdrawal force 0.5 N min, maximum contact resistance 100 mΩ, 0.5 A rated current, and −40…+85 °C. Recommended board drawing has nine signal/switch lands, four cover-ground lands and two Ø1.00 mm holes on 8.00 mm centres. The current generic `Connector:Micro_SD_Card` symbol only exposes pins 1–8 plus SHIELD; it omits the dedicated switch pin. The legacy Molex footprint has one unnamed pad of unverified function. Do not guess a mapping or reuse the pad layout. Same Sky's CAD resource pages currently have no PCB footprint/3D model available; derive a reviewed evaluation footprint from the manufacturer drawing only after lifecycle confirmation.


## 2026-12-20 — Pro 2.0 BOM source-of-truth crosswalk

The canonical component list is the pinned Pro 2.0 README's explicit BOM section, not the older root-level `Kicad/Outer/jlcpcb/assembly/BOM-Gamecube_SD2SP2PRO.csv`. The crosswalk and regressions are in `hardware/sp2-board/study/pro-2.0-bom-reuse.md` and interface schema v16.

- **C1 → AllTheFish C3/C4:** prefer Murata `GRM158R61A226ME15D` / LCSC `C3845593`. Do not inherit Pro embedded `C1525`, which maps to Samsung `CL05B104KO5NNNC` 100 nF. Murata's datasheet says this part is for mobile devices only; exact 3.3 V effective capacitance and application-scope acceptance are unresolved, so keep C3/C4 provisional.
- **J2 → mainboard J1:** exact Samtec part and Pro stock footprint are selected/assigned; preserve the donor lands as-is per owner direction. The dimensional variance from Samtec's recommendation is not a supplier-acceptance or footprint-change gate. Complete normal fabricator DFM/solderability and physical mating/retention checks before release.
- **J3 → AllTheFish microSD J2:** prefer exact Same Sky `MSD-4-A`. Same Sky lists the part and DigiKey marks it Active; a conflicting distributor status exists, so reconfirm actual stock at order time. Do not copy Pro `C113206` or the old footprint: current C113206 maps SOFNG TF-015. Build a complete Same Sky symbol/footprint with its separate normally-open CD switch and cover-ground terminals before schematic assignment.
- **U1:** Pro README's primary is TI `SN74AHC1G32` / LCSC `C7470`; Nexperia `C12488` is explicitly the alternate, and is what the embedded PCB property currently says. No equivalent gate is needed in AllTheFish's 4-bit SDMMC architecture.
- **Inner J1 → daughterboard J2:** exact Amphenol `10129382-908002BLF` / LCSC `C492432` already reused.

The rule for future work is same-function reuse of exact Pro 2.0 README MPNs and sound existing CAD assets; do not copy stale embedded distributor properties in place of the explicit BOM. Deviations need a documented technical reason and owner approval.


### Samtec PSS scope correction — 2026-12-20

Samtec SSW/TSW Product Specification Revision B, Section 1.1, says the specification information defaults to a through-hole socket / through-hole terminal mated configuration unless otherwise noted. Sections 4.1.1 and 4.1.2 describe initial and final alignment allowances for applications where at least one half can float. The selected SSW-104 part is surface-mount; the general PSS alignment numbers are therefore family-level context only, not guaranteed acceptance limits for this SSW-SMT variant. Obtain variant-specific guidance from Samtec before using those numbers as requirements. Keep the fixed-board tolerance/alignment gate open without inferring a float requirement solely from this through-hole-scoped PSS. Source: https://suddendocs.samtec.com/productspecs/tsw-ssw.pdf, §§1.1, 4.1.1–4.1.2.

The candidate generic female aperture grid is now regression-checked against the Amphenol post grid as an unordered X/Z set with a 5.84 mm candidate axial interval. It does not establish pin-indexed correspondence or physical row polarity. This candidate remains a coordinate screen, not a placed female footprint or qualified mating assembly.


## 2026-12-22 — layered GameCube EXI and ESP32-S3 test design

The proposed test architecture is documented in [TEST_STRATEGY.md](TEST_STRATEGY.md), with the ordered execution gates in [TEST_IMPLEMENTATION_CHECKLIST.md](TEST_IMPLEMENTATION_CHECKLIST.md).

The design separates GameCube EXI host behavior (Dolphin), ESP32-S3 device/firmware behavior (the exact pinned qemu_esp32 model and ESP-IDF v6.1.1 fixture), deterministic scenario scheduling/telemetry (patterns adapted from OpenEMS), and physical qualification. It does not add OpenEMS as a dependency, change either QEMU pin, alter firmware or PCB sources, or claim physical qualification.

Priority order: preserve the current 24-read / 27 MHz and 1 MHz baseline; add schematic-to-fixture pin-map and ESP-IDF descriptor-contract tests; run the relevant QEMU device QTests in the existing SP2 QEMU build path; add a fork-only Dolphin SP2 mock-device test; then implement the explicitly framed Dolphin-to-QEMU bridge and deterministic scenario profiles. Physical SPI timing, power/inrush, SDMMC, RF and Swiss compatibility remain separate hardware/product gates.


## 2026-12-22 — P1/P2 CI implementation checkpoint

Implemented the fixture-derived GPIO/netlist validator, host-side header/status/payload and static driver-contract suite, and four relevant QEMU QTests in the existing SP2 platform workflow. The board workflow also triggers for changes under firmware/sp2-exi/**.

On implementation checkpoint [9d7e8ae57b4f40998fbcec847172058c296c83e8](https://github.com/HelaFaye/AllTheFish/commit/9d7e8ae57b4f40998fbcec847172058c296c83e8), board CI [51027407432](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407432) passed 2/2. Platform CI [51027407773](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773) passed its two QEMU build jobs, SP2 QTest/host-contract job, and HW-747 platform job. The separate SP2 firmware-in-QEMU repeated-read job completed 24/24 full-length reads at 27 MHz and 24/24 at 1 MHz, both ending at a7f11700. The platform workflow passed 4/4 jobs.

P1/P2 results: 5/5 fixture GPIO mappings pass; 9/9 host/source-contract tests pass; 22/22 QTest cases pass (3 EXI-host, 8 GP-SPI, 8 GPIO, 3 brown-out). QEMU logs/manifest are retained in [artifact 17534337059](https://github.com/HelaFaye/AllTheFish/actions/runs/51027407773/artifacts/17534337059). ESP-IDF v6.1.1, qemu_esp32 and Espressif QEMU base pins remain unchanged.

Next: complete runtime coverage for queue-full/timeout, delayed completion and buffer ownership, partial/short transfers, missing/stuck ready and reset/re-arm. Next add the missing runtime queue/timeout/partial-transfer/ready-fault/reset-rearm cases; then proceed to the fork-only Dolphin mock and explicit CS-aware bridge. P5 deterministic scenario runner and P6 physical tests remain separate. No physical or production-protocol qualification is claimed.
