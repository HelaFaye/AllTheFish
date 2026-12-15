# AllTheFish SP2 board — KiCad sources (draft)

**Status: concept. Not for layout review or fabrication.** PCB release (gate G8) stays blocked
until the gates in [PLAN.md](../../docs/engineering/PLAN.md) have dispositions. The design
record is [board-design.md](../../docs/engineering/board-design.md).

## Contents

| Path | What it is |
|---|---|
| `AllTheFish_SP2.pretty/SP2_EdgeFinger_SD2SP2.kicad_mod` | GameCube Serial Port 2 edge finger: 8 contacts and the finger's board outline |
| `LICENSE.SD2SP2` | MIT notice for the geometry the footprint is derived from |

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
