# AllTheFish SP2 board — KiCad sources (draft)

**Status: Pro-equivalent preliminary split-board layout is authorized; not for fabrication.** The owner has directed that SD2SP TF V1.3 be treated as SD2SP2 Pro-equivalent unless they state otherwise. Provisional daughterboard geometry may proceed from Pro 2.0 inner CAD. PCB release (gate G8) stays blocked
until the gates in [PLAN.md](../../docs/engineering/PLAN.md) have dispositions. The design
record is [board-design.md](../../docs/engineering/board-design.md).

## Pro-equivalent split-board default

Unless the owner says otherwise, use the public SD2SP2 Pro two-board design as the default V1.3 baseline. Use Pro 2.0 inner PCB geometry/orientation for the vertical insertion daughterboard: 8 × 1.5 × 7 mm fingers at 1.0 mm pitch, Pro 2.0 odd/even face assignment (odd B.Cu / even F.Cu), a right-angle male 2×4 header on a 2.54 × 2.54 mm matrix, mating with female 2×4 headers on the horizontal mainboard, and a 1:1 pin mapping. Apply the Pro README manufacturing instructions as working parameters: 1.2 mm / ENIG-minimum insertion board and 2.0 mm horizontal/outside board. Pro 2.0 inner KiCad metadata says 1.6 mm; record the discrepancy but prefer the README's explicit "must be ordered" instruction for the provisional baseline.

This is an owner-directed design assumption, not a measured claim about the retail specimen. The exact female part is taken from the pinned SD2SP2 Pro 2.0 BOM: Samtec **SSW-104-22-F-D-VS-K-TR** (8-position, 2×4, vertical SMT / top-entry), mating with the Pro BOM's Amphenol **10129382-908002BLF** right-angle male header on the daughterboard. Use Samtec's `SSW-DVS` manufacturer-recommended land pattern: 2.54 mm pitch along each row, 6.10 mm centre-to-centre solder-land row spacing, and 2.54 × 1.27 mm lands. Do not copy the Pro 2.0 outer J2 embedded generic KiCad footprint (5.04 mm row spacing, 3 × 1 mm lands); it differs from the SSW-DVS drawing. The project footprint is land-pattern-only: housing outline, courtyard, exact vendor 3D model, common assembly transform, pin-1 pose, contact engagement and cross-vendor accepted-post tolerance remain to be qualified. The Samtec part is assigned to the mainboard schematic but is not placed on a mainboard PCB. `-K` is the Kapton pick-and-place pad and `-TR` is tape-and-reel packaging. Keep production release blocked by power/inrush, EXI timing, RF, retention and console-clearance gates. The curved/arc reserve remains unallocated.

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

The vertical daughterboard uses the Pro BOM's Amphenol right-angle male 2×4 header. The horizontal mainboard uses the Pro BOM's Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female socket. The exact MPN pair is fixed; the custom SSW-DVS land-pattern-only footprint is assigned in the mainboard schematic. Mainboard PCB placement, housing/courtyard, exact 3D mating transform, pin-1 pose, accepted-post tolerance, engagement and independent retention remain open.


## Preliminary donor-derived insertion daughterboard PCB — 2026-12-19

A first-pass routed insertion-board PCB now lives at `AllTheFish_SP2_Daughterboard.kicad_pcb`. It is derived from pinned SD2SP2 Pro 2.0 inner-board CAD at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, with donor 2×4 male header and edge-finger footprints reconciled to AllTheFish refs J2/J1 and `daughterboard-nets.json`. The exact donor README/BOM part is **Amphenol EconoStik 10129382-908002BLF** (DigiKey 10129382-908002BLF-ND; LCSC C492432). It retains same-numbered 1–8 contact/header paths, contact 2 on the local ground plane and contact 8 as a separate return. No donor microSD socket, OR gate or outer-board circuitry is carried over.

Amphenol drawing 10129382 Rev E recommends a 2.54 mm grid and Ø1.02 ± 0.08 mm finished holes. The copied generic KiCad header footprint's 1.7 mm copper pads, body/courtyard graphics and pin-1 visual treatment are not Amphenol-approved land/housing geometry; the generic 3D model is deliberately omitted. Working board thickness is 1.2 mm with ENIG minimum per donor README. This updates inherited Pro 2.0 1.6 mm CAD metadata to the explicit README order instruction and models a 1.11 mm core with 35 µm copper per side (nominal 1.20 mm before fab tolerances). Verify with the chosen fabricator before release.

This is a preliminary source-derived CAD baseline, **not** a verified copy of the owner's retail SD2SP TF V1.3. It has no physical donor continuity/measurement evidence; the DigiKey-distributed Amphenol J2 STEP model is now integrated and its eight terminal-end centres are regression-checked against the 2×4 pad grid. Cross-vendor mainboard female mating proof, a complete 3D/DOL-001 assembly clearance result and production fabrication review remain open. The Samtec SSW-104-22-F-D-VS-K-TR is selected as the Pro BOM reference and its manufacturer land-pattern-only footprint is assigned to mainboard schematic J1, but it is not placed on a mainboard PCB. Housing/courtyard geometry, vendor 3D model, common assembly pose, cross-vendor mating, retention, curved/arc clearance and physical fit remain open. No hardware, fit, timing, power or fabrication qualification is claimed.

Source: [pinned Pro 2.0 PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [donor README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Amphenol drawing 10129382 Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html). Reused source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` and its required notice.


## Amphenol pin-size tolerance clarification — drawing Rev E

The 10129382 Rev E drawing shows both the inch callout `.025 ± .001 in SQ` and its printed metric callout `0.64 ± 0.03 mm TYP`. The machine-readable interface now treats the explicit metric drawing interval as **0.61–0.67 mm** and keeps the inch-converted range **0.6096–0.6604 mm** as a separate reference. The rounded unit equivalents are not numerically identical; do not silently substitute one for the other. The selected provisional board footprint is unchanged. No female candidate publishes a verified accepted-pin tolerance range, so cross-vendor mating remains unqualified pending written supplier approval or tolerance-limit testing.


## J2 male-header mating datum — 2026-12-19

The provisional J2 part is Amphenol EconoStik `10129382-908002BLF` (8-position, double-row, right-angle through-hole; -002 variant). Rev E specifies a 2.54 mm contact grid, recommended Ø1.02 ± 0.08 mm finished holes, 0.64 ± 0.03 mm TYP square posts, 5.84 ± 0.20 mm mating projection, 2.29 ± 0.25 mm solder tails, 1.52 mm bend dimension and 4.83 mm body width. DIM U varies with position count and is not numerically assigned to the 8-position part in the drawing; note 6 limits family OAL to 25.4 mm. The drawing also states 0.9 kg minimum pin retention in either direction before reflow; this is not a mating-pair withdrawal force or board-level retention rating.

Machine-readable J2 pin centres are now recorded in `schematic/split-board-interface.json` as `daughterboard_mating_datum`. J2 is placed at (77.160286, 116.25) mm at +90°; J1 edge-finger datum is (98.064286, 115.9) mm at 180°. Applying the KiCad transform places the 2×4 pad array at 2.54 mm pitch on both axes. Each pin centre is recorded in PCB XY and relative to J1, with its net. This defines the daughterboard pin array for future female placement; it is not a 3D mating pose.

The DigiKey CAD model listing (model ID `7916132`) supplies the STEP file `s10129382-X08002XLF.stp`, now linked from both the library J2 footprint and embedded daughterboard J2 footprint. Its STEP header identifies FCI / Pro/ENGINEER source metadata and millimetre units. The model is stored in `AllTheFish_SP2.3dshapes/`; it is supplier-distributed CAD for the selected Amphenol 2×4 male header, not a replacement for the still-generic 2D footprint graphics. The alignment transform is Z rotation 180° with offset (6.4, −1.27, 2.415) mm and unit scale. Eight STEP terminal-end centres at model X={3.86, 6.40}, Y={−1.27, −3.81, −6.35, −8.89}, Z=−4.705 mm map to the existing 2.54 mm J2 hole grid; transformed tail ends lie 2.29 mm below the footprint datum. The transformed full model bounds are X=[−0.32, 12.44], Y=[−1.27, 8.89], Z=[−2.29, 4.83] mm. This is a CAD coordinate-alignment check, not a physical fit check or perpendicular two-board mating pose. The local 1.7 mm copper lands and F.Fab/SilkS/courtyard geometry remain generic donor-derived KiCad geometry, not an Amphenol-approved land pattern or housing envelope. Keep the female mainboard aperture/land pattern unselected until accepted-post tolerance, pin numbering, engagement, retention and a common 3D assembly transform are established. Do not derive mainboard XY placement directly from J1-relative coordinates without an assembly transform.

Sources: [Amphenol 10129382 Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html), [DigiKey CAD models page](https://www.digikey.com/en/models/7916132).


## Samtec SSW-104-22-F-D-VS-K-TR manufacturer land pattern

The pinned SD2SP2 Pro 2.0 BOM lists **Samtec SSW-104-22-F-D-VS-K-TR** as outside/mainboard J2 and Amphenol **10129382-908002BLF** as inside/daughterboard J1. AllTheFish now uses that same reference pair.

The project footprint `AllTheFish_SP2.pretty/Samtec_SSW-104-22-F-D-VS-K-TR.kicad_mod` transcribes Samtec's [SSW-DVS recommended PCB layout](https://suddendocs.samtec.com/prints/ssw-dvs.pdf), rotated 90 degrees into KiCad local axes: four positions per row at 2.54 mm pitch, 6.10 mm solder-pad row-centre separation, and 2.54 × 1.27 mm lands. Pad numbering follows the Samtec SSW double-row convention.

The Pro 2.0 outer J2 embedded footprint is generic KiCad `PinSocket_2x04_P2.54mm_Vertical_SMD` (5.04 mm land-row spacing and 3 × 1 mm lands). It is **not** the Samtec-recommended SSW-DVS land pattern and must not be copied. This is a source PCB-footprint discrepancy; the BOM MPN pair is retained.

The custom footprint contains only copper lands and reference/value text. It has no housing outline, courtyard, process keepout or 3D model. It is assigned as mainboard J1's schematic footprint, but no mainboard PCB placement exists. Cross-vendor Amphenol-post acceptance, engagement depth, contact resistance, insertion/withdrawal force, mating-cycle life, full 3D pose, DOL-001 clearance and independent board retention remain unverified. Obtain Samtec confirmation for the Amphenol post tolerance or conduct controlled tolerance-limit mating tests before fabrication.

Sources: [SD2SP2 Pro 2.0 BOM/source revision](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b), [Samtec product](https://www.samtec.com/products/ssw-104-22-f-d-vs-k), [Samtec SSW-DVS layout](https://suddendocs.samtec.com/prints/ssw-dvs.pdf), [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-vs-xx-x-x-xx-mkt.pdf), [Amphenol Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf).
