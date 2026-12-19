# AllTheFish SP2 board — KiCad sources (draft)

**Status: concept. Not for layout review or fabrication.** PCB release (gate G8) stays blocked
until the gates in [PLAN.md](../../docs/engineering/PLAN.md) have dispositions. The design
record is [board-design.md](../../docs/engineering/board-design.md).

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

This allows schematic-level progress without a photograph or caliper session, but it does not
qualify the in-hand V1.3 or select a physical mating connector. Do not reuse Pro 2.0 outer J2's
socket footprint/BOM as a matched pair.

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

## Face rules (from SD2SP2 V1.2a; design record D3)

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
