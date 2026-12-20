# AllTheFish SP2 board — KiCad sources (draft)

**Status: Pro-equivalent preliminary split-board layout is authorized; not for fabrication.** The owner has directed that SD2SP TF V1.3 be treated as SD2SP2 Pro-equivalent unless they state otherwise. Provisional daughterboard geometry may proceed from Pro 2.0 inner CAD. PCB release (gate G8) stays blocked
until the gates in [PLAN.md](../../docs/engineering/PLAN.md) have dispositions. The design
record is [board-design.md](../../docs/engineering/board-design.md).

## Pro-equivalent split-board default

Unless the owner says otherwise, use the public SD2SP2 Pro two-board design as the default V1.3 baseline. Use Pro 2.0 inner PCB geometry/orientation for the vertical insertion daughterboard: 8 × 1.5 × 7 mm fingers at 1.0 mm pitch, Pro 2.0 odd/even face assignment (odd B.Cu / even F.Cu), a right-angle male 2×4 header on a 2.54 × 2.54 mm matrix, mating with female 2×4 headers on the horizontal mainboard, and a 1:1 pin mapping. Apply the Pro README manufacturing instructions as working parameters: 1.2 mm / ENIG-minimum insertion board and 2.0 mm horizontal/outside board. Pro 2.0 inner KiCad metadata says 1.6 mm; record the discrepancy but prefer the README's explicit "must be ordered" instruction for the provisional baseline.

This is an owner-directed design assumption, not a measured claim about the retail specimen. Do not block preliminary layout for photographs or measurements. The female connector must be side-entry because the right-angle male pins project parallel to the horizontal mainboard plane from the perpendicular daughterboard. The best-documented form-factor candidate to evaluate first is Harwin M20-7920442R: an 8-contact 4+4 side-entry SMT female with 0.64 mm square mating-pin reference and 5.50 mm recommended pad-row spacing. Harwin does not publish the full accepted pin tolerance range, so Amphenol post compatibility is unverified. Secondary alternatives remain E-tec BS2-008-R390-55 and Würth WR-PHD 610108249221; their pin tolerance or pin acceptance specifications are also incomplete. Würth does not publish accepted male-post size/tolerance in this drawing; its 0.64 × 0.4 mm profile dimension is not a mating-pin specification. Check both against the same Amphenol post and board assembly before selecting either. The leading dimensional candidate is E-tec BS2-008-R390-55, an 8-contact dual-row 2.54 mm SMT side-entry female header. E-tec's drawing states it accepts 0.64 mm square pins; Amphenol's male-post drawing gives 0.025 ± 0.001 in (0.64 ± 0.03 mm typical), approximately 0.6096–0.6604 mm from the inch callout. E-tec does not publish its contact's allowable pin-size tolerance range, so the nominal match is not tolerance-qualified and the male post's indicated upper limit may exceed the socket's 0.64 mm reference. Its dual-row SMT pads are 13.00 mm apart, pitch 2.54 mm along rows, with 6.10 mm height above PCB and 12.00 mm overall depth. A first-pass overlay at the Pro 2.0 J2 center finds a 0.433 mm × 3.400 mm intrusion into adjacent U1's courtyard when the 13 mm pad-row axis follows the old J2 axis; a 90° row-axis rotation clears U1 by 1.317 mm in X and leaves 3.820 mm to the board's straight upper edge. That rotated case is a candidate for the next assembly study only; it is not a selected placement or clearance approval. The current E-tec product-family table shows no visible 3D/IGES/STEP download for this series; request native CAD before footprint work. Order code, CAD envelope, insertion depth, cross-vendor mating, contact resistance, retention and structural support remain unqualified. The Pro BOM-listed Samtec SSW variants are top-entry, even where -RA bends the solder tails, and must not be treated as side-entry mates. Keep the schematic/footprint assignment TBD. Production release remains blocked by power/inrush, EXI timing, RF, retention and console-clearance gates. The curved/arc reserve remains unallocated.

## Intended physical assembly

The owner-directed mechanical architecture is a **two-PCB right-angle assembly**: a thin vertical
SP2 insertion/daughterboard carries the edge contacts; a separate horizontal main PCB carries the
ESP32-S3 and the rest of the electronics. The boards are perpendicular and require a defined
electrical/mechanical interconnect. The checked-in `AllTheFish_SP2.kicad_pcb` is still only the
original single-board SP2 mechanical envelope; it does not yet model this two-board assembly.

Keep the curved/arc-shaped SP2-bay feature and its adjacent clearance volume reserved and
unallocated for possible future use. Do not place parts, route signals or expand the board into
that volume until its shape and height are measured on a DOL-001. No dimensions are inferred.

The original AllTheFish circuit architecture and SD2SP2-derived mating geometry remain the
baseline. The owner identifies the adapter in hand as **SD2SP TF V1.3**, likely the SD2SP2 Pro
V1.3 two-board variant rather than SD2SP2 Nano. The immediate investigation is whether its
vertical SP2 insertion PCB can be reused as a donor/temporary module with a new AllTheFish main
PCB. Verify the actual specimen's 8 contact-to-2×4-header continuity, orientation, thickness,
bevel, interconnect and retention before adapting it. Its SD-card DI/DO naming must not be assumed
to match AllTheFish's console-direction signal names.

The open [SD2SP2 Pro KiCad source](https://github.com/silverstee1/SD2SP2-Pro) documents first-
generation Inner/Outer boards and is the nearest public mechanical source. Pro 2.0 remains a
secondary reference only if needed. Neither project's SD-card circuit/layout is to be copied.
See [board-design.md](../../docs/engineering/board-design.md) and the [SD2SP TF V1.3 donor-inspection worksheet](donor-inspection.md). The worksheet records the exact public-CAD reference revision, the eight-contact/header map, the Pro 2.0 INT omission and its stackup discrepancy; it deliberately leaves all in-hand V1.3 measurements unfilled.

## Schematic-derived split-board interface

The Pro 2.0 inner schematic and the current AllTheFish schematic define a provisional
same-numbered 1–8 connector contract. The pin mapping, power path, data-direction naming,
mainboard/daughterboard partition and unresolved connector selection are documented in
[split-board-interface.md](split-board-interface.md). The public Pro inner-board reuse analysis is in [study/daughterboard-reference-layout.md](study/daughterboard-reference-layout.md); it records the 1:1 route precedent, separate contact-2/contact-8 ground paths, face assignment, and unresolved stackup/outline differences without copying a donor layout. The contract is machine-readable in
[schematic/split-board-interface.json](schematic/split-board-interface.json) and checked against
the AllTheFish net table by `test_schematic_design_rules.py`.

The owner-approved Pro-equivalence assumption allows provisional daughterboard PCB geometry/routing to proceed without a photograph or caliper session. The mainboard is female and the daughterboard is male. Select the exact female 2×4 headers and footprint for the male 2.54 × 2.54 mm matrix; do not reuse Pro 2.0 outer J2's mismatched socket footprint/BOM as a matched pair. The assumption does not qualify electrical behavior, DOL-001 clearance, retention or fabrication readiness.

## Contents

| Path | What it is |
|---|---|
| `AllTheFish_SP2.kicad_pcb` | **Mechanical envelope, not a layout:** SD2SP2 V1.2a's outline, the finger (J1) and microSD socket (J2) at V1.2a's positions, and keep-outs for the face rules below |
| `AllTheFish_SP2.pretty/SP2_EdgeFinger_SD2SP2.kicad_mod` | GameCube Serial Port 2 edge finger: 8 contacts and the finger's board outline |
| `AllTheFish_SP2.pretty/Molex_1050270001_SD2SP2.kicad_mod` | microSD socket (Molex 105027-0001) as on SD2SP2 V1.2a |
| `LICENSE.SD2SP2` | MIT notice for the geometry these are derived from |
| `schematic/AllTheFish_SP2.kicad_sch`, `schematic/nets.json` | Horizontal mainboard schematic and SP2-receptacle/MCU/power/storage netlist contract |
| `schematic/AllTheFish_SP2_Daughterboard.kicad_sch`, `schematic/daughterboard-nets.json` | Passive insertion daughterboard schematic: eight independent same-numbered edge-contact/header paths; contact 2 and contact 8 retain separate local ground-return nets |
| `schematic/gen_schematic.py`, `schematic/AllTheFish_SP2.kicad_sym` | Generator and project symbols; `gen_schematic.py KICAD_SYMBOLS_7.0.9_DIR` writes both schematic sheets and both JSON netlist contracts |
| `schematic/check_schematic.py` | Checks a KiCad-exported netlist against a selected expected JSON netlist; pass the second argument for the daughterboard contract |
| `study/placement_study.py`, `study/placement-study.kicad_pcb` | Historical mainboard courtyard placement study inside the single-board envelope; not the split-board layout |
| `study/daughterboard-reference-layout.md`, `study/daughterboard-reference-layout.json` | Source-backed comparison of public Pro inner-board PCB geometry, independent 1:1 paths, and unresolved stackup/outline differences; reference analysis only |

## Legacy mechanical-envelope face rules (from SD2SP2 V1.2a; design record D3)

These rules describe the checked-in single-board V1.2a-derived envelope only. They are not the face convention for the new Pro-equivalent split insertion board; use the Pro 2.0 placement convention there (P1 on B.Cu at 180°, odd contacts B.Cu / even contacts F.Cu).

- **F is the inside face** (V1.2a silkscreen: "THIS SIDE FACE INSIDE") and carries every
  component.
- **B is the outside face:** no components. A keep-out on B.Cu forbids footprints there.
- **No vias within 3.75 mm of the inserting edge** (y 116.25–120 here, as on V1.2a). A keep-out
  forbids them.
- Tracks and pours may use both faces, as on V1.2a. Its ground pours reach 0.71 mm from the edge.

## The microSD socket

Taken from V1.2a's board file, since the library footprint isn't in the repository. KiCad 5
stores pad angles in absolute terms, so they were rebased to the footprint's own frame. The
socket was then upgraded with `kicad-cli fp upgrade` (KiCad 7.0.11).

Placed at V1.2a's (96.1, 110.3, 180°). One pad is unnamed in the source; it is kept, and its
function is not identified. The footprint is not checked against Molex's current drawing.

## Checks

The lightweight source/net regression and placement geometry checks can be run from the repository root:

```sh
python -m unittest discover -s hardware/sp2-board/schematic -p 'test_*.py' -v
python hardware/sp2-board/study/placement_study.py
```

The second command regenerates the study board; CI also requires that the generated file remain unchanged. These checks are not KiCad ERC/DRC and do not validate electrical behavior.

KiCad 7.0.11 loads the board and the library. Gerbers exported from the envelope board were
compared pad by pad with SD2SP2 V1.2a's board file: all 18 pad names (both footprints, including
the socket's four shell pads) match in position, size and copper side.

KiCad 7's command line has no DRC (it arrived in KiCad 8), so the keep-outs are not yet checked
by a tool.

The board-validation workflow also runs the official KiCad CLI **9.0.9** container, pinned by
manifest digest. Its `sp2-schematic-erc` job exports a KiCad netlist and compares it with
`nets.json`, runs schematic ERC, and uploads a fresh PDF plus SVG render alongside the report.
The job builds complete global symbol and footprint tables from the image's installed
stock-library directories and preflights every library nickname referenced by the schematic
before invoking KiCad; it does not copy an arbitrary template table.
The net table represents on-board component pins; schematic-only ERC markers such as the three
`PWR_FLAG` symbols remain connected for ERC but are intentionally omitted from the exported
board netlist because they are marked `on_board no`.
ERC is deliberately **report-only during this first review pass**: a successful job confirms
that KiCad parsed and checked the schematic and produced artifacts; it does not mean the report
contains zero violations. Review the report before converting any severity to a blocking gate.
The committed images under `docs/engineering/img/` remain historical renders until replaced
from a reviewed current output.

No PCB DRC is claimed for this concept. The checked-in PCB is a mechanical envelope / placement
study, not a routed electrical board; a DRC run on it would not establish routing or manufacturability.

## The SP2 edge finger

Derived from [SD2SP2](https://github.com/citrus3000psi/SD2SP2) V1.2a, `V1.2a/gc_sp2.kicad_pcb`
(footprint `gc_sp2:SP2_FootPrint` and the board's Edge.Cuts around it). The fork
[HelaFaye/SD2SP2](https://github.com/HelaFaye/SD2SP2) at `37001af` was read. MIT licence,
copyright 2019 citrus300psi; see `LICENSE.SD2SP2`.

- 8 contacts, 1.0 mm pitch, alternating sides: odd on F.Cu, even on B.Cu; each 1.5 × 7 mm,
  ending 0.6 mm from the inserting edge.
- A 9 mm finger between two 2 × 7 mm slots, with 0.6 mm radius corners. The footprint's Edge.Cuts
  draws only the slots and finger; the rest of the outline belongs to the board.
- Origin: the middle of the finger's inserting edge.
- Checked: every pad's position, size and copper side, and every outline point, equal SD2SP2
  V1.2a's (script in the 2026-12-15 progress entry).
- **Deliberate difference:** no solder paste on the contacts. They are plated fingers, never
  soldered; SD2SP2 has paste on seven of them, and an adhesive layer on pad 4.
- SD2SP2 specifies a 1.2 mm board and at least ENIG. Hard gold suits a connector that is
  inserted and removed; that is a choice still to make.
- **Not verified:** which side faces which way in the console, and the connector's tolerances.
  Check against the physical SP2 connector before any layout.


## Fixed interconnect gender

The vertical daughterboard uses a right-angle male 2×4 header. The horizontal mainboard carries female 2×4 headers that receive it. This gender assignment is owner-directed and fixed. The remaining selection is the exact female connector series/part, entry orientation, land pattern/footprint, mating stack and retention. The mismatched Pro 2.0 outer J2/Samtec combination is not the selected female connector.


## Preliminary donor-derived insertion daughterboard PCB — 2026-12-19

A first-pass routed insertion-board PCB now lives at `AllTheFish_SP2_Daughterboard.kicad_pcb`. It is derived from pinned SD2SP2 Pro 2.0 inner-board CAD at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, with donor 2×4 male header and edge-finger footprints reconciled to AllTheFish refs J2/J1 and `daughterboard-nets.json`. The exact donor README/BOM part is **Amphenol EconoStik 10129382-908002BLF** (DigiKey 10129382-908002BLF-ND; LCSC C492432). It retains same-numbered 1–8 contact/header paths, contact 2 on the local ground plane and contact 8 as a separate return. No donor microSD socket, OR gate or outer-board circuitry is carried over.

Amphenol drawing 10129382 Rev E recommends a 2.54 mm grid and Ø1.02 ± 0.08 mm finished holes. The copied generic KiCad header footprint's 1.7 mm copper pads, body/courtyard graphics and pin-1 visual treatment are not Amphenol-approved land/housing geometry; the generic 3D model is deliberately omitted. Working board thickness is 1.2 mm with ENIG minimum per donor README. This updates inherited Pro 2.0 1.6 mm CAD metadata to the explicit README order instruction and models a 1.11 mm core with 35 µm copper per side (nominal 1.20 mm before fab tolerances). Verify with the chosen fabricator before release.

This is a preliminary source-derived CAD baseline, **not** a verified copy of the owner's retail SD2SP TF V1.3. It has no physical donor continuity/measurement evidence; the DigiKey-distributed Amphenol J2 STEP model is now integrated and its eight terminal-end centres are regression-checked against the 2×4 pad grid. Cross-vendor mainboard female mating proof, a complete 3D/DOL-001 assembly clearance result and production fabrication review remain open. Mainboard side-entry female remains unselected and unassigned; Harwin M20-7920442R remains evaluation-only. Curved/arc reserve remains unallocated. No hardware, fit, timing, power or fabrication qualification is claimed.

Source: [pinned Pro 2.0 PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [donor README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Amphenol drawing 10129382 Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html). Reused source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` and its required notice.


## Amphenol pin-size tolerance clarification — drawing Rev E

The 10129382 Rev E drawing shows both the inch callout `.025 ± .001 in SQ` and its printed metric callout `0.64 ± 0.03 mm TYP`. The machine-readable interface now treats the explicit metric drawing interval as **0.61–0.67 mm** and keeps the inch-converted range **0.6096–0.6604 mm** as a separate reference. The rounded unit equivalents are not numerically identical; do not silently substitute one for the other. The selected provisional board footprint is unchanged. No female candidate publishes a verified accepted-pin tolerance range, so cross-vendor mating remains unqualified pending written supplier approval or tolerance-limit testing.


## J2 male-header mating datum — 2026-12-19

The provisional J2 part is Amphenol EconoStik `10129382-908002BLF` (8-position, double-row, right-angle through-hole; -002 variant). Rev E specifies a 2.54 mm contact grid, recommended Ø1.02 ± 0.08 mm finished holes, 0.64 ± 0.03 mm TYP square posts, 5.84 ± 0.20 mm mating projection, 2.29 ± 0.25 mm solder tails, 1.52 mm bend dimension and 4.83 mm body width. DIM U varies with position count and is not numerically assigned to the 8-position part in the drawing; note 6 limits family OAL to 25.4 mm. The drawing also states 0.9 kg minimum pin retention in either direction before reflow; this is not a mating-pair withdrawal force or board-level retention rating.

Machine-readable J2 pin centres are now recorded in `schematic/split-board-interface.json` as `daughterboard_mating_datum`. J2 is placed at (77.160286, 116.25) mm at +90°; J1 edge-finger datum is (98.064286, 115.9) mm at 180°. Applying the KiCad transform places the 2×4 pad array at 2.54 mm pitch on both axes. Each pin centre is recorded in PCB XY and relative to J1, with its net. This defines the daughterboard pin array for future female placement; it is not a 3D mating pose.

The DigiKey CAD model listing (model ID `7916132`) supplies the STEP file `s10129382-X08002XLF.stp`, now linked from both the library J2 footprint and embedded daughterboard J2 footprint. Its STEP header identifies FCI / Pro/ENGINEER source metadata and millimetre units. The model is stored in `AllTheFish_SP2.3dshapes/`; it is supplier-distributed CAD for the selected Amphenol 2×4 male header, not a replacement for the still-generic 2D footprint graphics. The alignment transform is Z rotation 180° with offset (6.4, −1.27, 2.415) mm and unit scale. Eight STEP terminal-end centres at model X={3.86, 6.40}, Y={−1.27, −3.81, −6.35, −8.89}, Z=−4.705 mm map to the existing 2.54 mm J2 hole grid; transformed tail ends lie 2.29 mm below the footprint datum. The transformed full model bounds are X=[−0.32, 12.44], Y=[−1.27, 8.89], Z=[−2.29, 4.83] mm. This is a CAD coordinate-alignment check, not a physical fit check or perpendicular two-board mating pose. The local 1.7 mm copper lands and F.Fab/SilkS/courtyard geometry remain generic donor-derived KiCad geometry, not an Amphenol-approved land pattern or housing envelope. Keep the female mainboard aperture/land pattern unselected until accepted-post tolerance, pin numbering, engagement, retention and a common 3D assembly transform are established. Do not derive mainboard XY placement directly from J1-relative coordinates without an assembly transform.

Sources: [Amphenol 10129382 Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html), [DigiKey CAD models page](https://www.digikey.com/en/models/7916132).


## Harwin M20-7920442R land-pattern-only evaluation

A project-library artifact now captures only the manufacturer's recommended SMT land pattern for the first side-entry form-factor candidate, Harwin M20-7920442R:

`AllTheFish_SP2.pretty/Harwin_M20-7920442R_LAND_PATTERN_ONLY.kicad_mod`

From Harwin drawing M20-792R, sheet 3, the pattern is four contacts per row at 2.54 mm pitch, two rows separated by 5.50 mm (±0.05 mm), using typical 1.00 × 2.00 mm pads. The local coordinates are centred: X = −3.81, −1.27, +1.27, +3.81 mm; Y = −2.75 and +2.75 mm. The 5.50 mm PCB pad-row separation is not the same as the nominal 2.54 mm mating-aperture row pitch.

This is deliberately a **land-pattern-only study footprint**. It contains eight pads with geometric placeholder labels A1–A4/B1–B4, not electrical connector pin numbers. It has no housing outline, courtyard, 3D model, confirmed aperture-to-pad mapping or pin-1 viewing orientation. It is not assigned to the mainboard schematic, not placed on the mainboard PCB, and does not mean Harwin has been selected. The interface keeps `footprint_assigned=false` and `physical_part_selected=false`.

Harwin specifies a 0.64 mm square mating pin, but does not publish the accepted pin-size tolerance range. Amphenol Rev E gives 0.64 ± 0.03 mm TYP for J2, so nominal similarity does not establish the cross-vendor fit. Obtain written Harwin approval or tolerance-limit mating tests; import the full native CAD; confirm pin numbering, insertion depth, contact force/resistance/cycles, body clearance and a separate mechanical retention path before assigning a connector footprint or making a two-board assembly claim.

Sources: [Harwin M20-7920442R product page](https://www.harwin.com/products/M20-7920442R), [Harwin M20-792R technical drawing / datasheet](https://content.harwin.com/asset/329b33e0-c659-44bb-96f0-1d1a2178afd8/DRG-02614-Technical-Drawing-Datasheet-M20-792R-pdf.pdf), [Amphenol 10129382 Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf).


## Amphenol J2 STEP model integration — 2026-12-19

The uploaded DigiKey CAD model (model ID `7916132`, original file `s10129382-X08002XLF.stp`) is now organized beside the project footprint library at `AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp`. The identical model link is present in the library footprint and embedded J2 on `AllTheFish_SP2_Daughterboard.kicad_pcb`.

The model is millimetre-based. A Z rotation of 180°, unit scale and offset (6.4, −1.27, 2.415) mm align all eight model terminal-end centres to the existing J2 2×4 drilled-pad grid. The daughterboard KiCad project anchor `AllTheFish_SP2_Daughterboard.kicad_pro` makes `${KIPRJMOD}` resolve to this board directory when the project is opened. This is protected by `schematic/test_j2_3d_model.py`; the KiCad 9 board-validation workflow exports J2 alone back to STEP and checks that substantive solid geometry is present. The CLI raytraced PNG was not used as proof because the generated preview omitted component models (the same symptom is reported in [KiCad issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)). The 2D copper land, silk, fabrication outline and courtyard remain donor-derived and not manufacturer-qualified; the mainboard female connector, mating engagement, two-board pose, mechanical retention, DOL-001/arc clearance and fabrication release remain open. The STEP model redistribution terms have not been separately established, so the project's own licence must not be read as relicensing vendor geometry.


## KiCad 9 model-resolution verification

The board workflow verifies the STEP model by generating a board-only STEP baseline and a board-plus-J2 STEP export (`--component-filter J2`) and asserting the latter adds at least 50 `ADVANCED_FACE` and 200 `CARTESIAN_POINT` entities. This exercises the KiCad 3D model resolver and geometry-export path, not merely the source file's existence. The KiCad 9 CLI raytraced PNG was explicitly rejected as a verification artifact on this head because it showed the board and footprint outline but omitted the component solid; this matches the symptom described in [upstream KiCad issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811). The renderer output is not used to claim that J2 is visible or fitted.


## Daughterboard KiCad project anchor

`AllTheFish_SP2_Daughterboard.kicad_pro` is the board-only KiCad project settings file for the insertion daughterboard. It is colocated with `AllTheFish_SP2_Daughterboard.kicad_pcb` so KiCad's `${KIPRJMOD}` resolves to this directory and the J2 model path `${KIPRJMOD}/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp` remains relocatable. The engineering schematic source remains in `schematic/AllTheFish_SP2_Daughterboard.kicad_sch` and its corresponding schematic regression workflow; this project anchor does not move or duplicate that source.


## 2026-12-19 — J2 STEP model export verified (CI 2026-12-20 UTC)

- Latest head `90871ad5305a7b1ec2d06ce4d1e14af34bcb3d8e`; board workflow [50579824518](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518) passed both jobs: 22 HW-747 validation tests, 35 SP2 schematic/design regression tests, KiCad 9.0.9 schematic export/ERC and report-only daughterboard DRC.
- KiCad's board-only STEP export was 39,631 bytes with 28 `ADVANCED_FACE` entities and 160 `CARTESIAN_POINT` entities. The board-plus-J2 export was 380,426 bytes with 316 faces and 1,562 points. The delta is **288 faces / 1,402 points**, exactly matching the source Amphenol STEP solid. This confirms the J2 model path resolves and its BREP is included in KiCad's exported assembly. Artifact: [17347331701 — sp2-kicad-erc-and-renders](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518/artifacts/17347331701).
- The board-only `AllTheFish_SP2_Daughterboard.kicad_pro` anchor is required for KiCad to resolve `${KIPRJMOD}` to `hardware/sp2-board`. Keep the model path relative and relocatable.
- ERC remains report-only: main schematic 0 errors / 2 `lib_symbol_mismatch` warnings (Y1 Crystal_GND24 and J2 Micro_SD_Card); daughterboard 0 errors / 1 `lib_symbol_mismatch` warning (J1 SP2_EdgeFinger).
- PCB DRC remains report-only: 7 findings (2 copper-to-edge clearances, 1 starved contact-2 ground thermal, 2 embedded/library footprint mismatches and 2 silkscreen text-height warnings), 0 unconnected pads and 0 footprint errors. These findings are not waived by the STEP-model work.
- KiCad 9.0.9 CLI raytraced preview omitted components on this branch (same symptom as [upstream issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)); it is not used as proof. The board-vs-board-plus-J2 STEP BREP delta is the actual model-resolution evidence.
- Remaining: generic donor-derived 1.7 mm copper lands and 2D F.Fab/SilkS/courtyard are not manufacturer-qualified; no mainboard female is selected; cross-vendor tolerance, engagement, contact life, common perpendicular-board pose, retention, DOL-001/curved-bay clearance and physical fit remain open. Model redistribution terms remain unverified. No fabrication or hardware qualification is claimed; PR #6 remains draft and Issue #1 remains open.
