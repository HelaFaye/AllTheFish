# AllTheFish SP2 board — KiCad sources (draft)

**Status: Pro-equivalent preliminary split-board layout is authorized; not for fabrication.** The owner has directed that SD2SP TF V1.3 be treated as SD2SP2 Pro-equivalent unless they state otherwise. Provisional daughterboard geometry may proceed from Pro 2.0 inner CAD. PCB release (gate G8) stays blocked
until the gates in [PLAN.md](../../docs/engineering/PLAN.md) have dispositions. The design
record is [board-design.md](../../docs/engineering/board-design.md).

## Pro-equivalent split-board default

Unless the owner says otherwise, use the public SD2SP2 Pro two-board design as the default V1.3 baseline. Use Pro 2.0 inner PCB geometry/orientation for the vertical insertion daughterboard: 8 × 1.5 × 7 mm fingers at 1.0 mm pitch, Pro 2.0 odd/even face assignment (odd B.Cu / even F.Cu), a right-angle male 2×4 header on a 2.54 × 2.54 mm matrix, mating with female 2×4 headers on the horizontal mainboard, and a 1:1 pin mapping. Apply the Pro README manufacturing instructions as working parameters: 1.2 mm / ENIG-minimum insertion board and 2.0 mm horizontal/outside board. Pro 2.0 inner KiCad metadata says 1.6 mm; record the discrepancy but prefer the README's explicit "must be ordered" instruction for the provisional baseline.

This is an owner-directed design baseline, not a measured claim about the retail specimen. Use the exact connector MPNs in the pinned SD2SP2 Pro 2.0 BOM: Samtec **SSW-104-22-F-D-VS-K-TR** (8-position, 2×4, vertical SMT / top-entry) on the horizontal mainboard and Amphenol **10129382-908002BLF** right-angle male 2×4 on the vertical daughterboard. Reuse Pro outer J2's exact KiCad stock footprint ID `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`; preserve pad numbering, orientation and embedded 3 × 1 mm / 5.04 mm donor geometry unchanged. The 5.04 mm dimension is centre-to-centre spacing of the SMT solder-land rows, not the socket's 2.54 × 2.54 mm mating-aperture grid. Samtec SSW-DVS Rev A recommends 6.10 mm pad-row centres and 2.54 × 1.27 mm lands; the Pro donor geometry differs. The 8.64 mm callout is outside-edge span; 1.78 mm is centreline-to-inner-pad-edge. The owner explicitly directs use of the Pro pair and copper as-is: no Samtec written-acceptance request or alternate land-pattern change is required. This owner selection is not Samtec approval or a claim of manufacturer-recommended geometry. Keep ordinary fabricator DFM/solderability, common pin-1/mating-axis, physical engagement/contact, retention, DOL-001 and curved/arc clearance checks open before release. Do not substitute a custom or alternate-vendor female connector. Mainboard J1 references the same standard footprint in its schematic; there is no placed mainboard PCB or complete two-board assembly yet. The Pro source uses a generic KiCad VRML model, not exact Samtec vendor STEP. `-K` is the Kapton pick-and-place pad and `-TR` is tape-and-reel packaging.

### Pro 2.0 connector orientation defaults

The pinned [SD2SP2 Pro 2.0 outer PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Outer/Gamecube_SD2SP2PRO.kicad_pcb) places female J2 at 0° in the outer-board-local frame (origin 89.064, 65.000 mm). The pinned [inner PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb) places male J1 at 90° in the inner-board-local frame (origin 77.160286, 116.250 mm). AllTheFish's daughterboard male J2 already follows the donor's 90° local orientation. Use **0° as the default local rotation for the future horizontal mainboard female J1**, while keeping the mainboard footprint unplaced.

These are two independent PCB-local rotations. They are not the same as the 90° candidate rotation of the generic female 3D model in the common assembly coordinate frame in `study/common-mating-datum.json`. Do not infer Samtec model-to-drawing orientation, physical Amphenol row polarity or pin-indexed mating from these rotations. The common-frame candidate, physical pin correspondence, housing datums and console clearance remain unverified.

## Intended physical assembly

The owner-directed mechanical architecture is a **two-PCB right-angle assembly**: a thin vertical
SP2 insertion/daughterboard carries the edge contacts; a separate horizontal main PCB carries the
ESP32-S3 and the rest of the electronics. The boards are perpendicular and require a defined
electrical/mechanical interconnect. The checked-in `AllTheFish_SP2.kicad_pcb` is still only the
original single-board SP2 mechanical envelope; it does not yet model this two-board assembly.

Keep the curved/arc-shaped SP2-bay feature and its adjacent clearance volume reserved and
unallocated for possible future use. Do not place parts, route signals or expand the board into
that volume until its shape and height are measured on a DOL-001. No dimensions are inferred.

**Owner height assumption (2026-12-22):** the GameCube SP2 panel accommodates at least the height of the SD2SP2 Pro daughterboard (its outline, plus parts no taller than its tallest, the Amphenol right-angle header on the front face; on the back face the Pro has only the header's solder tails, about 1 mm). **Exception:** the small projection under the microSD card slot, which is the mainboard's own lower-right section (Pro 2.0 outer outline, x 102.10–110.56, y 79.78–101.00; owner clarification 2026-12-22). It is already in the mainboard outline; the clearance above it is taken by the Pro printed cover, so only the microSD may sit there (see the cover rule).

**Pro cover over the microSD slot (owner, 2026-12-22):** the SD2SP2 Pro 2.0 printed cover (`SD2SP2-Pro 2.0/STL Cover/SD2SP2 Cover.stl`, MIT, 11.55 × 21.20 × 17.10 mm) sits on top of the microSD card slot and takes the remaining clearance above it. Registration inferred from its size: flush with the mainboard's +x edge and spanning the lower section, x 99.01–110.56, y 79.78–101.00. Nothing but the microSD (J2, 1.836 mm tall) may sit there; `test_mainboard_placement.py` checks that no other part has a pad inside it.

**Located and reserved (2026-12-22, owner direction):** the arc/notch clearance belongs on the daughterboard's top edge next to J2. `AllTheFish_SP2_Daughterboard.kicad_pcb` now carries rule area `SP2_BAY_ARC_RESERVE_PROVISIONAL`: x 75.564–87.564 mm, from the existing 0.5 mm Pro step (y 101.5) to y 103.0 (2.0 mm from the original top edge), F.Cu and B.Cu, no tracks, vias, pads, pour or footprints. The outline is unchanged; the actual arc shape still needs measuring on a DOL-001. Checked by `schematic/test_daughterboard_arc_reserve.py`.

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
mainboard/daughterboard partition and selected Pro BOM connector pair are documented in
[split-board-interface.md](split-board-interface.md). The public Pro inner-board reuse analysis is in [study/daughterboard-reference-layout.md](study/daughterboard-reference-layout.md); it records the 1:1 route precedent, separate contact-2/contact-8 ground paths, face assignment, and unresolved stackup/outline differences without copying a donor layout. The contract is machine-readable in
[schematic/split-board-interface.json](schematic/split-board-interface.json) and checked against
the AllTheFish net table by `test_schematic_design_rules.py`.

The owner-approved Pro-equivalence assumption allows preliminary daughterboard PCB geometry/routing without photographs or calipers. Reuse the exact Pro BOM connector pair and source footprint assignments: Amphenol 10129382-908002BLF right-angle male on the vertical daughterboard and Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female on the horizontal mainboard. Mainboard schematic J1 uses the stock KiCad footprint ID `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD` embedded on Pro outer J2. Do not substitute Harwin/E-tec/Würth connectors or custom footprint geometry absent a documented need and owner approval. This does not qualify actual mating, electrical behavior, DOL-001 clearance, retention or fabrication readiness.

## Contents

| Path | What it is |
|---|---|
| `AllTheFish_SP2.kicad_pcb` | **Legacy mechanical envelope, not the split-board layout:** SD2SP2 V1.2a's outline, edge finger and legacy Molex microSD footprint at V1.2a positions, plus keep-outs for the face rules below |
| `AllTheFish_SP2.pretty/SP2_EdgeFinger_SD2SP2.kicad_mod` | GameCube Serial Port 2 edge finger: 8 contacts and the finger's board outline |
| `AllTheFish_SP2.pretty/Molex_1050270001_SD2SP2.kicad_mod` | **Historical only:** Molex 105027-0001 footprint inherited from SD2SP2 V1.2a; not the current schematic/procurement part |
| `LICENSE.SD2SP2` | MIT notice for the geometry these are derived from |
| `schematic/AllTheFish_SP2.kicad_sch`, `schematic/nets.json` | Horizontal mainboard schematic and SP2-receptacle/MCU/power/storage netlist contract |
| `AllTheFish_SP2_Mainboard.kicad_pcb`, `mainboard/gen_mainboard_placement.py` | Preliminary, unrouted mainboard placement study on the Pro 2.0 outer outline (4 layers, 2.0 mm); generated with KiCad 9 `pcbnew`; not for fabrication. Stock parts use KiCad's own 3D models through `${KICAD9_3DMODEL_DIR}` (install KiCad's 3D library, e.g. the `kicad-library-3d` package); the Samtec socket model is generic KiCad geometry. KiCad has no models for `D_0201_0603Metric` or `D_0402_1005Metric`, so D1/D2 render without bodies until real parts are chosen; test points have no model by design. |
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

## Legacy V1.2a Molex microSD footprint — historical envelope only

The footprint below is retained solely as part of the original V1.2a-derived single-board
mechanical-envelope artifact. It was taken from the V1.2a board file, rebased from absolute
KiCad 5 pad angles into the footprint frame, then upgraded with `kicad-cli fp upgrade`
(KiCad 7.0.11). It is not the selected microSD component in the current mainboard schematic
and is not the procurement baseline. Its unnamed pad remains unidentified; do not infer that
it implements the Same Sky card-detect switch or shell-ground terminal.



## Current mainboard microSD symbol — Same Sky MSD-4-A

The current mainboard schematic uses the exact Same Sky `MSD-4-A` MPN from the pinned
SD2SP2 Pro 2.0 README BOM. The project symbol explicitly models the eight card contacts,
the separate normally-open card-detect switch (pin 9, net `SD_CD_SW`) and the cover-ground
terminal (pin 10, GND). The switch net is reserved and is not yet routed to an MCU GPIO.

The footprint assignment is deliberately blank. The legacy Molex footprint above and the
Pro J3 embedded footprint/C113206 metadata are not interchangeable with this part. Before
assigning a footprint or placing the socket, derive and dimension-check the complete Same Sky
land pattern from its official drawing, including the switch, cover-ground lands and mounting
holes. Do not claim mechanical or electrical qualification from the schematic symbol alone.

Same Sky J2.9 is intentionally reserved on `SD_CD_SW` and represented by a passive global label directly at the symbol pin. There is no added wire stub, extra pin or MCU GPIO assignment. KiCad 9.0.9 reports this one-pin global net as `global_label_dangling` (warning), accurately recording that it has no other destination yet. The generator, checked-in schematic and regression must remain synchronized.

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

The vertical daughterboard uses the Pro BOM's Amphenol right-angle male 2×4 header and retains the Pro inner-board male-header footprint/pad layout with the supplier STEP model integrated. The horizontal mainboard uses the Pro BOM's Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female socket and the same stock KiCad footprint ID used by Pro outer J2. The exact MPN pair and footprint references are fixed. Mainboard PCB placement, common 3D mating transform, pin-1 pose, engagement and independent retention remain open.


## Preliminary donor-derived insertion daughterboard PCB — 2026-12-19

A first-pass routed insertion-board PCB now lives at `AllTheFish_SP2_Daughterboard.kicad_pcb`. It is derived from pinned SD2SP2 Pro 2.0 inner-board CAD at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, with donor 2×4 male header and edge-finger footprints reconciled to AllTheFish refs J2/J1 and `daughterboard-nets.json`. The exact donor README/BOM part is **Amphenol EconoStik 10129382-908002BLF** (DigiKey 10129382-908002BLF-ND; LCSC C492432). It retains same-numbered 1–8 contact/header paths, contact 2 on the local ground plane and contact 8 as a separate return. No donor microSD socket, OR gate or outer-board circuitry is carried over.

Amphenol drawing 10129382 Rev E recommends a 2.54 mm grid and Ø1.02 ± 0.08 mm finished holes. The copied generic KiCad header footprint's 1.7 mm copper pads, body/courtyard graphics and pin-1 visual treatment are not Amphenol-approved land/housing geometry; the generic 3D model is deliberately omitted. Working board thickness is 1.2 mm with ENIG minimum per donor README. This updates inherited Pro 2.0 1.6 mm CAD metadata to the explicit README order instruction and models a 1.11 mm core with 35 µm copper per side (nominal 1.20 mm before fab tolerances). Verify with the chosen fabricator before release.

This is a preliminary source-derived CAD baseline, **not** a verified copy of the owner's retail SD2SP TF V1.3. It has no physical donor continuity/measurement evidence; the DigiKey-distributed Amphenol J2 STEP model is integrated and its eight terminal-end centres are regression-checked against the 2×4 pad grid. The mainboard schematic uses the Pro BOM Samtec SSW-104-22-F-D-VS-K-TR and reuses the stock KiCad footprint ID embedded on Pro outer J2. No mainboard PCB placement or complete two-board assembly exists yet. Actual mating, common 3D/DOL-001 clearance, independent retention and fabrication review remain open. Curved/arc reserve remains unallocated. No hardware, fit, timing, power or fabrication qualification is claimed.

Source: [pinned Pro 2.0 PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [donor README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Amphenol drawing 10129382 Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html). Reused source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` and its required notice.


## Amphenol pin-size tolerance clarification — drawing Rev E

The Pro BOM specifies the Samtec/Amphenol pair, but the reviewed Samtec material does not publish a minimum/maximum accepted post-size window for the cross-vendor combination. Keep actual mating and engagement qualification open until verified by supplier confirmation or controlled physical testing.


## J2 male-header mating datum — 2026-12-19

The provisional J2 part is Amphenol EconoStik `10129382-908002BLF` (8-position, double-row, right-angle through-hole; -002 variant). Rev E specifies a 2.54 mm contact grid, recommended Ø1.02 ± 0.08 mm finished holes, 0.64 ± 0.03 mm TYP square posts, 5.84 ± 0.20 mm mating projection, 2.29 ± 0.25 mm solder tails, 1.52 mm bend dimension and 4.83 mm body width. DIM U varies with position count and is not numerically assigned to the 8-position part in the drawing; note 6 limits family OAL to 25.4 mm. The drawing also states 0.9 kg minimum pin retention in either direction before reflow; this is not a mating-pair withdrawal force or board-level retention rating.

Machine-readable J2 pin centres are now recorded in `schematic/split-board-interface.json` as `daughterboard_mating_datum`. J2 is placed at (77.160286, 116.25) mm at +90°; J1 edge-finger datum is (98.064286, 115.9) mm at 180°. Applying the KiCad transform places the 2×4 pad array at 2.54 mm pitch on both axes. Each pin centre is recorded in PCB XY and relative to J1, with its net. This defines the daughterboard pin array for future female placement; it is not a 3D mating pose.

The mainboard female part and source footprint are selected from the Pro BOM. Keep mainboard XY placement and the common 3D assembly transform open until the Pro source mating datum and pin-1 orientation are carried into a two-board model. Do not invent independent female aperture/land transforms from daughterboard-relative coordinates.

Sources: [Amphenol 10129382 Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html), [DigiKey CAD models page](https://www.digikey.com/en/models/7916132).


## Exact SD2SP2 Pro BOM connector and footprint reuse

The pinned SD2SP2 Pro 2.0 BOM lists **Samtec SSW-104-22-F-D-VS-K-TR** (outer/mainboard J2) and **Amphenol 10129382-908002BLF** (inner/daughterboard J1). AllTheFish uses those exact MPNs; no Harwin, E-tec or Würth substitute is proposed.

The Pro outer BOM assigns `PinSocket_2x04_P2.54mm_Vertical_SMD` (LCSC C5160819), and embedded Pro outer J2 uses `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`. AllTheFish mainboard schematic J1 now uses that same stock KiCad footprint ID. The embedded Pro instance has eight 3 × 1 mm SMT pads, 2.54 mm pitch along the four positions and 5.04 mm row spacing. Preserve the source Pro pad numbering/orientation. The temporary custom 6.10 mm / 2.54 × 1.27 mm footprint was removed because the owner selected the Pro source footprint as-is, not because the Samtec drawing was misinterpreted. Samtec SSW-DVS Rev A recommends 6.10 mm pad-row centres and 2.54 × 1.27 mm pads, so the Pro geometry remains a documented dimensional variance. The owner decision removes any request for Samtec written acceptance or a footprint change; it does not establish supplier approval. Complete ordinary fabricator DFM/solderability and physical mating/contact review.

The Pro inner BOM lists Amphenol 10129382-908002BLF, and the inner PCB embeds the corresponding horizontal male-header footprint. AllTheFish retains the Pro-derived male footprint/pad geometry and adds the supplier-distributed STEP model as an additive 3D representation.

The Pro outer J2 embeds a generic KiCad VRML model, not an exact Samtec vendor STEP model. No mainboard PCB placement or common two-board 3D assembly exists yet. Preserve the Pro perpendicular-board topology and connector orientations; verify pin-1, engagement depth, contact performance, retention and DOL-001/arc clearance before fabrication. The exact Pro BOM pair is the required design baseline, not a claim that the AllTheFish assembly has been physically qualified.

Source assembly references (pinned Pro commit `ea0657616986a5dfb90fe1a38fafc9c63941c21b`): [assembly photograph](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/assembly.jpeg) confirms the qualitative perpendicular-board layout and connector engagement; [installed side view](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/side.jpg) gives qualitative bay/console context; [outer-board STEP export](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Outer/Gamecube_SD2SP2PRO-Gamecube_SD2SP2PRO.step) provides source outer-board geometry. That STEP is the outer board only, not a combined two-board assembly. The photographs are not dimensional evidence. No Pro PCB/STEP/photo binaries were copied into this repository; the source repository declares MIT licensing.

Sources: [pinned SD2SP2 Pro 2.0 repository](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b), [Samtec product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k), [Samtec SSW series drawing](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-xx-xx-x-xx-mkt.pdf), [Amphenol Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf).


## Donor BOM reuse beyond the connector pair

The detailed MPN-by-MPN crosswalk is in [`study/pro-2.0-bom-reuse.md`](study/pro-2.0-bom-reuse.md), with machine-readable identity tests in interface schema v16. Prefer the exact Pro 2.0 README BOM parts whenever AllTheFish has the same function: Same Sky `MSD-4-A` for microSD (manufacturer-listed; DigiKey marks Active), and Murata `GRM158R61A226ME15D` / C3845593 for 22 µF bulk. The Molex 105027-0001 footprint is obsolete and not the new procurement baseline. Do not copy Pro J3's footprint/C113206 because current C113206 maps to SOFNG TF-015; implement the Same Sky separate card-detect switch and cover-ground contacts. Do not copy Pro C1's embedded C1525 (100 nF Samsung); the Pro README's Murata MPN is the intended 22 µF. Murata's datasheet says `For only mobile devices`, so effective capacitance at 3.3 V, inrush requirements and the application limitation must be resolved before using it. Pro U1 is TI C7470 primary / Nexperia C12488 alternate; no same-role OR gate is needed in AllTheFish 4-bit SDMMC.


## Daughterboard KiCad 9.0.9 DRC disposition — exact PR-head validation — 2026-12-20

The PCB geometry source remains `aec12b5fc3609e68ad151253c461eb9a48f1972a`. Exact PR-head validation on `a1872197e5155f928181c20ad361f1f3517d4c9e` passed both jobs in [board workflow 50671846288](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288); artifact [17384237978](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288/artifacts/17384237978) contains the reports, schematic renders and exports. The daughterboard DRC has **5 findings**, 0 unconnected pads and 0 footprint errors:

- J1.1 and J1.8 edge fingers remain 0.25 mm from the rounded insertion-end Edge.Cuts arcs, against the generic 0.50 mm board-edge rule. The pinned Pro 2.0 inner PCB has the same pad placement and arcs. Do not move these inherited contacts or lower the global edge clearance without the actual slot/bevel and fabricator copper-to-edge requirements. The pinned Pro 2.0 inner `.kicad_pro` sets `min_copper_edge_clearance` to 0.075 mm, which is why the donor passes its own DRC; it also sets `min_text_height` 0.8 mm and `min_resolved_spokes` 2, so the donor's own rules would report the silk and spoke findings below.
- J2.2 / `SP2_GND_CONTACT_2` still has one B.Cu thermal spoke where two are required. The pinned Pro donor's saved ground-zone fill has the same one-spoke topology at the equivalent pad. Per-pad thermal-angle experiments at 45° and 22.5° did not increase the B.Cu spoke count and remain removed. Do not substitute a solid plane connection or reduce the spoke-count rule without checking current, thermal and solderability requirements.
- The two 0.60 mm pinout silk labels are identical to the pinned Pro 2.0 donor text/positions/rotations; the project minimum is 0.80 mm. Leave them open for fabricator/readability review rather than changing size or lowering the generic minimum without evidence.
- The two former library-parity warnings are resolved. The runtime cause was footprint-relative pad rotation: the embedded J2 pads used 0° relative to the rotated instance while the library used 90°; J1 used 0° while the library used 180°. The board instance pad angles have been normalized to the library definition. The current KiCad Python regression passes for both J1 and J2: each has eight matching pad numbers, relative rotations equivalent modulo 360°, and `FootprintNeedsUpdate(DRC)=False`. Pad coordinates, dimensions, drills, layers, numbering and nets are unchanged; the project library footprints were not modified.
- The J2 supplier STEP export check passed (288 additional faces / 1,402 points).

The board run's mainboard ERC is 0 errors / 2 warnings; daughterboard ERC is 0 errors / 1 warning. Both netlist contracts pass. DRC remains report-only; its green workflow status does not clear the five remaining findings for fabrication. The daughterboard remains preliminary and not for fabrication.

Platform/QEMU workflow [50671846370](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370) passed all four jobs on the same tested PR head. HW-747 firmware boot and memory smoke passed (4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM tests and internal DMA heap); artifact [17384852098](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384852098). The SP2 EXI fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, 48/48 full-length successful, status `a7f10000` through `a7f11700`; artifact [17384252645](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384252645). Emulator turnaround values are virtual QEMU time only and do not qualify physical timing or hardware.


## Provisional common mating-datum study — refined 2026-12-20

See [study/common-mating-datum.json](study/common-mating-datum.json). The Amphenol male post-tip grid and generic KiCad female aperture grid both use 2.54 × 2.54 mm spacing. Applying the STEP model transform and the existing daughterboard footprint pad map provisionally correlates odd pads 1/3/5/7 with the +Z post row and even pads 2/4/6/8 with the −Z row. This correlation is derived from the STEP tail profile; Amphenol Rev E has no pin-numbered view or pin-1 mark. Verify the mounted physical header orientation before treating it as the assembly pin map.

The study records a candidate 90° Samtec footprint transform only. The female STEP is generic KiCad stock geometry, not exact MPN-specific Samtec CAD. Its 7.30 mm height envelope differs from Samtec SSW Figure 1's 8.51 mm body dimension by 1.21 mm, with exact datum endpoints unresolved. Amphenol's 5.84 mm mating-length dimension is not independently measured cross-vendor insertion depth or board stand-off. **No footprint is placed on a mainboard PCB**; no board-plane Y, stand-off or insertion depth is frozen.

The exact Pro connector pair and original Pro female stock land geometry remain selected as-is by owner direction. No written Samtec acceptance or alternate footprint is required. This is not supplier approval. Obtain MPN-specific Samtec CAD through its official product model-download flow, reconcile its housing datum with the drawing and Amphenol post geometry, and verify the physical row orientation before mainboard placement. Complete normal fabricator DFM/solderability and physical mating/contact/retention validation before release.

## Latest exact-head validation — 2026-12-20

Board workflow [50726822142](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142) passed 2/2 jobs on PR head `1ca9442ab9cebd3676bd7e31d70dfb5192d76cf8`. Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Five report-only daughterboard DRC findings remain, with 0 unconnected pads and 0 footprint errors. [Report/render artifact 17406303473](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142/artifacts/17406303473).

Platform/QEMU workflow [50726822144](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144) passed all four jobs on the same head. The SP2 EXI fixture completed 48/48 full-length two-phase reads across 27 MHz and 1 MHz runs; [artifact 17407136169](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17407136169). HW-747 QEMU boot and 4 MiB flash / 2 MiB PSRAM / internal DMA-heap smoke passed; [artifact 17406312870](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17406312870). These are software/emulation checks, not physical qualification.


## Documentation-tip validation — 2026-12-20

The documentation-only follow-up `9b6ba93dcb39350c4a255c269223afe4344ab0d9` passed board workflow [50728367506](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367506) (2/2 jobs) and platform/QEMU workflow [50728367520](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367520) (4/4 jobs). The fresh board report/render artifact is [17407850364](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367506/artifacts/17407850364). The EXI runtime artifact is [17407800339](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367520/artifacts/17407800339); the HW-747 firmware/QEMU result is [17407393323](https://github.com/HelaFaye/AllTheFish/actions/runs/50728367520/artifacts/17407393323). Both runtime jobs passed; the EXI fixture recorded 48/48 full-length successful two-phase reads and the HW-747 firmware booted with the documented flash/PSRAM/internal-DMA checks. These results do not establish physical connector mating or hardware qualification.

The exact MPN-specific Samtec STEP has not been obtained. The official Samtec product-page model download is email-gated; the SnapMagic's accessible page is for the base non-TR part, has no 3D preview and offers a one-business-day 3D model request; no request was submitted. Keep the generic KiCad socket STEP classified as a surrogate only, and do not assign the female footprint to a mainboard PCB until exact housing datums and physical row orientation are verified.


## Connector insertion-depth and alignment simulation

Run the deterministic analytical screen from the repository root:

    python3 hardware/sp2-board/study/simulate_mating_interface.py

The simulator reads study/mating-interface-tolerance.json and study/common-mating-datum.json, prints a JSON report, and optionally writes it using --output <path>. It checks the eight same-numbered grid centres, converts the Amphenol post and mating-length tolerances to millimetres, and compares the conditional post-length interval to the Samtec SSW insertion-depth interval across an explicit datum-gap sweep. The existing board-validation workflow runs the regression test and stores mating-interface-tolerance-report.json in the KiCad artifact.

Interpret the calculated 0–1.957 mm datum-gap interval only as a conditional mathematical overlap. It does not establish a common functional datum or set board spacing. Post-size acceptance, fixed-board alignment/float, independent retention, contact performance and cycle life remain unresolved. The script intentionally leaves the mainboard footprint unplaced; no physical mating or qualification is claimed.



### SSW alignment PSS scope

Samtec SSW/TSW PSS Revision B §1.1 defaults the specification's performance data to through-hole socket / through-hole terminal mating unless otherwise noted. The initial/final alignment figures in §§4.1.1–4.1.2 are for applications where at least one half can float. Because the selected SSW-104 socket is surface-mount, do not treat those generic PSS alignment figures as SSW-SMT acceptance limits without variant-specific confirmation. The simulator marks them as family-level context only. The insertion-depth range is separately shown in Samtec's SSW surface-mount catalog. PSS Rev B: https://suddendocs.samtec.com/productspecs/tsw-ssw.pdf; SSW-SMT catalog: https://suddendocs.samtec.com/catalog_english/ssw_sm.pdf.



### Surface-mount source scope and next mechanical gate — 2026-12-20

The SSW surface-mount catalog—not the general PSS—is the source for the family insertion window (0.145–0.250 in / 3.683–6.350 mm) and max SMT lead coplanarity (0.10 mm). Its 100-cycle statement is qualified with 10 µin gold, not the selected -F gold-flash contacts. It does not document cross-vendor acceptance for the selected Amphenol post.

PSS Revision B §1.1 defaults its performance data to through-hole socket/terminal mating. Both the linear alignment sections (§§4.1.1–4.1.2) and angular alignment sections (§§4.2.1–4.2.2) are therefore family-level context, not SSW-SMT acceptance limits for this assembly. The linear figures also assume at least one interface half can float. PSS §4.8 gives general board-to-board standoff context only; it is not a retention design for the perpendicular board pair.

See [the unsent Samtec technical-data request checklist](study/samtec-ssw-smt-data-request.md). It does not request a land-pattern change or approval; the Pro copper remains owner-selected and unchanged. Keep the mainboard footprint unplaced and independent retention open until the exact model/datum, variant-specific mechanics, physical row orientation and load path are resolved.


### Exact MPN finish and public CAD provenance — 2026-12-20

The exact [DigiKey listing](https://www.digikey.com/en/products/detail/samtec-inc/SSW-104-22-F-D-VS-K-TR/7892510) for SSW-104-22-F-D-VS-K-TR reports 3.00 µin mating-contact gold. This is a distributor-reported product attribute, not a contact-life rating. The SSW-SMT catalog's 100-cycle statement is associated with 10 µin gold; mating-cycle life for the selected 3 µin finish remains unestablished.

The public [Adom exact-MPN CAD record](https://wiki.adom.inc/adom/ssw-104-22-f-d-vs-k-tr/files/README.md) identifies its 3D model as KiCad's generic `PinSocket_2x04_P2.54mm_Vertical_SMD` family and explicitly says package-fit verification was skipped. It is not exact Samtec vendor housing CAD and must not be used for full-body clearance. The current STEP remains a grid surrogate only.

The simulator records these provenance sources separately. The MPN-specific Samtec model, cross-vendor post acceptance, functional datums, physical pin-row orientation and independent retention remain open. The Pro connector lands remain unchanged and the mainboard footprint unplaced.


### Independent mechanical support concept — study only

The current daughterboard PCB has zero NPTH mounting holes; all eight plated through-holes are connector pins and must not be reused as mounting points. The [mechanical-support concept study](study/mechanical-support-concept.md) identifies a mainboard-anchored dielectric edge-capture bridge as the preferred architecture to examine. It would transfer daughterboard pull-out/push-in and bending loads through two separated mainboard anchors, without drilling the insertion board or making the connector solder joints the structural retention system.

No support dimensions, edge-capture location, anchor pattern, material, load case, FEA or physical retention test has been established. The mainboard PCB, exact Samtec housing CAD, functional datum reconciliation and DOL-001 shell/arc clearance are still missing. Keep all support geometry unplaced and the mainboard footprint unplaced. Do not change the Pro lands or claim mechanical qualification.




### Amphenol J2 placement correction and validated STEP render — 2026-12-21

The earlier render generated from artifact 17411925141 is withdrawn. Its J2 2D footprint anchor and pads were on the PCB, but its attached native STEP model offset was wrong. The old offset `(6.4, -1.27, 2.415)` displaced post centres by up to 7.62 mm. The corrected offset is `(6.4, -8.89, 2.415)` in both the embedded board footprint and project footprint library. Do not move the 2D anchor `(77.160286, 116.25, 90°)` or change pads, holes, copper or board outline to compensate.

The existing board workflow now validates the KiCad-exported STEP against all eight real pad centres through `hardware/sp2-board/schematic/validate_j2_step_registration.py`. Exact code head `dcccd511bc5a8a6acd120551d84f4e2a27b3790f` passed [board CI 50746388797](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797) (58 tests, 2/2) and [platform/QEMU CI 50746388912](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388912) (4/4). Registration: **8/8; maximum XY residual 0.000000 mm**. Corrected STEP and CI report: [artifact 17414945169](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797/artifacts/17414945169). This does not prove pin-number orientation, housing clearance, cross-vendor mating, contact performance or physical qualification.

The replacement render was generated from the corrected CI STEP; it is a review image, not a committed CAD source file. It contains only the daughterboard and Amphenol connector model. Copper artwork, mainboard/Samtec female, support bridge and DOL-001 enclosure are absent.


### Common mating-datum state after J2 model correction — 2026-12-21

The common-mating-datum study records the corrected J2 model offset `(6.4, -8.89, 2.415)`. The transformed male post grid remains a provisional geometry set, and the candidate Samtec placement stays unassigned. Current board CI validated the eight bent terminal tail-tip centres against the eight drilled pad centres as an unordered grid (8/8, maximum XY residual 0.000000 mm). This is not a pin-numbered tail-to-pad map or mating-post polarity proof. Preserve pin-number identity, physical row polarity, housing datum and full mating orientation as open gates.


### Exact Samtec housing CAD access — 2026-12-21

Public access routes were checked for SSW-104-22-F-D-VS-K-TR. Samtec's instant model download prompts for email submission; Ultra Librarian lists STEP/IGES/STL but gates download behind login/registration; SnapMagic's accessible page is for the base non-TR part and offers a model request; no exact -TR model was downloaded or inspected; Adom's exact-MPN record identifies a generic KiCad STEP and skipped package-fit validation. No exact Samtec-native -TR housing model was obtained. No email/account/contact request was submitted. The mainboard footprint remains unplaced; do not use generic STEP geometry for body clearance or standoff decisions.


### Exact Samtec model-source review — 2026-12-21 (clarified)

The official page lists `SSW-104-22-F-D-VS-K-TR` as a tape-and-reel packaging option and prompts for email to access instant model downloads. Ultra Librarian lists exact -TR STEP/IGES/STL formats but requires login; its source geometry could not be inspected. SnapMagic's visible page is for base `SSW-104-22-F-D-VS-K`, has no 3D preview and offers a model request within one business day; no request was made. Adom's exact-MPN page supplies an installable package whose STEP is the generic KiCad socket model, explicitly skips package-fit verification, and notes that pin numbering follows library convention because the datasheet has no pin numbers. No exact Samtec-native -TR housing CAD was obtained. No email or account was submitted; the checklist remains NOT SENT.


### Candidate female aperture-grid test and CAD provenance — 2026-12-21

The common-mating-datum regression transforms all eight generic KiCad female aperture centres into the candidate common frame and verifies unordered X/Z set coincidence with the male post grid, with a 5.84 mm candidate axial plane separation. It passed on code head `3b77384d922144fa76e19958cefcfd3798cf1b86` as part of the 60-test board suite [50751163508](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163508). This is geometry only, not a pin-number or row-polarity confirmation. Public CAD access: Samtec email-gated; Ultra Librarian exact -TR listing login-gated; SnapMagic base non-TR page has no preview and offers a model request; Adom exact-MPN package uses generic KiCad STEP and skips package-fit validation. No exact Samtec-native -TR housing model was obtained and no request was sent. Mainboard footprint remains unplaced.


## Samtec numbering-source correction

The official [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-xx-xx-x-xx-mkt.pdf) shows the -D pin-numbering view in sheet 1 Figure 1 (-VS, double-row top view): pin 01 is lower-row/rightmost and pin 02 is upper-row/rightmost. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature. The selected `SSW-104-22-F-D-VS-K-TR` has no -XX code; -K is the Kapton pad option in sheet 3 Figure 6, not a mechanical key. This supersedes older Figure 3 / sheet 3 polarization references.

This establishes numbering in the Samtec drawing view only. It does not establish the generic KiCad STEP orientation against that view or the physical row polarity/pin-1 identity of the unmarked Amphenol male. Keep the mainboard female unplaced.


## Exact-MPN CAD availability recheck — 2026-12-21

DigiKey's [exact-part model page](https://www.digikey.com/en/models/7892510) identifies Samtec `SSW-104-22-F-D-VS-K-TR` but currently states **“No models are currently available for this part”** and presents guest account/login options. No account was created, no login attempted and no model-download agreement accepted. This does not change the status of the other routes recorded in [the CAD request checklist](study/samtec-ssw-smt-data-request.md): Samtec's official route remains email-gated; Ultra Librarian login-gated; SnapMagic is the non-`-TR` base page; and Adom's exact-MPN package is generic KiCad CAD with package-fit skipped. No exact Samtec-native housing model is available to this study; the mainboard footprint remains unplaced.
