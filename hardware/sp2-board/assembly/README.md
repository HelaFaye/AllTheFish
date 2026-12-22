# Two-board assembly view and interference check (provisional)

Status: **geometry study, not a fit check.** The placement uses the provisional
connector mating transform in `../study/common-mating-datum.json` (J1 socket
apertures on the J2 header posts, same-number pins, Amphenol's 5.84 mm mating
length). The socket model is KiCad's generic one, not Samtec's exact model.

## Files

- `make_assembly_pcb.py` (KiCad 9 `pcbnew`): copies the mainboard and adds a
  board-only footprint `ASSY1` whose 3D model is the daughterboard's own KiCad
  STEP export. Every daughterboard part travels with that STEP, so it renders
  as soldered. Model rotation `(90, 0, 90)`, offset `(85.449, 15.9703, -102.35)` mm;
  `--socket-lift-mm 1.21` applies Samtec's 8.51 mm body height instead of the
  generic model's 7.30 mm.
- `check_interference.py` (OpenCascade / cadquery-ocp): solid-by-solid common
  volume between the two STEP exports, for both socket heights.

## Reproduce (2026-12-22, KiCad 9.0.9 from the CI image, cadquery-ocp)

```
kicad-cli pcb export step --subst-models --user-origin 0x0mm -o Daughterboard.step AllTheFish_SP2_Daughterboard.kicad_pcb
kicad-cli pcb export step --subst-models --user-origin 0x0mm -o Mainboard.step AllTheFish_SP2_Mainboard.kicad_pcb
python3 make_assembly_pcb.py AllTheFish_SP2_Mainboard.kicad_pcb '${KIPRJMOD}/AllTheFish_SP2_Daughterboard.step' AllTheFish_SP2_Assembly.kicad_pcb
kicad-cli pcb render --quality high --perspective --rotate '-55,0,40' -o assembly-iso.png AllTheFish_SP2_Assembly.kicad_pcb
python3 check_interference.py Mainboard.step Daughterboard.step
```

Placement check: in a STEP export of the assembly file, a 0.2 mm slice at
z = 18 mm (edge-finger region, board only) spans x 85.399–86.609 mm,
y −94.594 to −58.094 mm, matching the derived 1.2 mm board at mainboard
x 85.449–86.649, board y 58.094–94.594 (plus mask/silk thickness).

## Result at `1f0b566` (derived)

The daughterboard stands on the mainboard along a 1.2 mm strip at
**mainboard x 85.45–86.65 mm, y 58.09–94.59 mm**. Its top edge is at
mainboard z 0.65 mm (generic socket) or 1.86 mm (Samtec height) above the
board bottom; the mainboard top is at 2.0 mm. The daughterboard's 0.5 mm top-edge
step (daughterboard x 75.56–87.56) maps to mainboard y 59.6–71.6 mm, the span
of J1's solder lands, so the Pro step clears the socket lands when the
daughterboard edge rests on the mainboard.

| Overlap (Samtec height) | Common volume | Meaning |
|---|---|---|
| C3 470 µF polymer (7343-20) | 9.91 mm³ | collides: move C3 |
| U1 ESP32-S3 QFN-56 | 6.62 mm³ | collides: move U1 |
| J1 generic socket body | 2.53 mm³ | body face tangent to daughterboard F face (generic model) |
| mainboard body | 1.36 mm³ | 0.14 mm: edge rests on the board within tolerance |
| J2 posts in J1 apertures | 0.65 mm³ | expected (pins in generic socket holes) |
| Y1 crystal | 0.12 mm³ | collides: move Y1 |

With the generic 7.30 mm socket the daughterboard edge sits 1.35 mm inside the
mainboard (44.4 mm³), which is not physical; Samtec's height makes the edge
rest on the board. Courtyards crossing the strip: J1 (by design), C3, U1, Y1,
and D1 (0.03 mm courtyard touch only).

Corroboration (source fact): every Pro 2.0 outer-board part (J2 89.064/65,
J3 95.8/87.8, U1 97.84/67.80, C1 94.01/90.40) lies at x > 86.65, on the
daughterboard's front-face side; nothing is placed across the strip.

**Placement rule (provisional):** keep the strip x 85.2–86.9, y 57.8–94.9 on
the mainboard free of parts, except J1. Whether the region at x < 85.45 (behind
the daughterboard's back face) has usable height in the SP2 bay is unknown.

Not verified: real socket datums, insertion depth, console clearance, DOL-001 fit.
