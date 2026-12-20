# SD2SP TF V1.3 donor inspection

**Date:** 2026-12-19  
**Status:** Pro-equivalent working baseline approved by owner; physical specimen not independently measured. The worksheet now records deviations if supplied, not a prerequisite to preliminary layout.  
**Workstream:** AllTheFish unified-slave SP2 hardware, G5.

Owner direction (2026-12-19): assume the retail SD2SP TF V1.3 is like the SD2SP2 Pro unless the owner says otherwise. Use the Pro 2.0 inner-board design as the default layout baseline. Keep this worksheet's source facts separate from any actual measurements; record measured deviations only when such evidence is available. Do not block preliminary layout waiting for physical inspection.

## 1. Design intent

The candidate reuse strategy is to retain the physical vertical SP2 insertion PCB as a temporary/donor module and design a new AllTheFish horizontal main PCB around it. The boards remain perpendicular. AllTheFish's unified-slave architecture remains authoritative: the ESP32-S3 is the only SP2 device and the microSD card is behind it on SDMMC. Do not copy the donor's direct-SD circuit or its component placement.

Keep the curved/arc-shaped SP2-bay feature and adjacent clearance volume unallocated for possible future use. No part, track, via, mounting feature, or board outline may consume that reserved region until its three-dimensional shape and height are measured against a DOL-001. The arc is a design reserve, not a present component requirement.

## 2. Public reference source audit

Reviewed upstream repository: [silverstee1/SD2SP2-Pro](https://github.com/silverstee1/SD2SP2-Pro), master at `ea0657616986a5dfb90fe1a38fafc9c63941c21b` (2025-06-08).

The repository contains more than one generation:
- First-generation KiCad projects: [Kicad/Inner](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Inner) and [Kicad/Outer](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Outer).
- Pro 2.0 KiCad projects: [2.0 Inner](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner) and [2.0 Outer](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Outer).
- The 2.0 project includes an assembly STEP file under `Kicad/Outer/`.

The current upstream README describes the Pro 2.0 manufacturing arrangement as a 1.2 mm inner board (ENIG minimum) and a 2.0 mm outer board. Its BOM describes a 2×4, 2.54 mm right-angle male header on the inner board and a matching 2×4 female socket on the outer board. These are the adopted default design parameters under the owner's Pro-equivalence instruction; they are not measurements of the specimen.

### 2.1 Inner-board contact-to-header mapping in the inspected Pro 2.0 CAD

In `SD2SP2-Pro 2.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb`, each of the eight SP2 edge-contact pads is on the same named net as the same-numbered pad of the 2×4 header J1. This confirms a one-to-one electrical mapping in that reference CAD:

| SP2 contact | Reference function (AllTheFish / console perspective) | Inner-board J1 pad | In-hand V1.3 continuity |
|---:|---|---:|---|
| 1 | +3.3 V from console | 1 | Not measured |
| 2 | GND | 2 | Not measured |
| 3 | INT (optional) | 3 | Not measured |
| 4 | CLK, console to device | 4 | Not measured |
| 5 | Data, console to ESP32-S3 (`SP2_GC_OUT`) | 5 | Not measured |
| 6 | Data, ESP32-S3 to console (`SP2_GC_IN`) | 6 | Not measured |
| 7 | CS, console to device | 7 | Not measured |
| 8 | GND | 8 | Not measured |

Contact numbers, not the strings DI/DO, are the safe cross-reference. SD-card-side and console-side naming conventions are reversed for the two data signals in different source files and silkscreens. Use the authoritative AllTheFish console-direction map in [board-design.md §3](../../docs/engineering/board-design.md), then prove the physical path on the actual donor.

The public Pro 2.0 outer-board socket J2 has pad 3 marked unconnected in its PCB/schematic. That is a property of the donor's SD-card design; it is not an instruction to leave AllTheFish's corresponding contact unconnected. Preserve the optional `SP2_INT` decision in the AllTheFish design and explicitly route, test-pad, or omit it only after reviewing the actual donor and the protocol requirements. Swiss does not provide an SP2 EXI interrupt, so the current protocol remains polling-based regardless.

### 2.2 Stackup discrepancy — working value selected

The upstream README specifies 1.2 mm inner / 2.0 mm outer board thicknesses. The inspected Pro 2.0 KiCad PCB files instead carry a nominal `(thickness 1.6)` field and a stackup with 1.51 mm dielectric plus 0.035 mm copper on each side. The general thickness field/stackup is CAD metadata; neither value proves the finished board thickness. Under the owner's instruction to use the Pro baseline, take the README's explicit order specification as the working design input: 1.2 mm inner, 2.0 mm outer, ENIG minimum. Retain the 1.6 mm KiCad field/stackup as an internal source inconsistency; do not use it as the working insertion-board thickness unless the owner overrides the assumption. Physical measurement may later confirm or identify an exception, but does not block provisional layout.

The upstream repository's LICENSE is MIT and carries the notice `Copyright (c) 2019 citrus300psi`. No upstream CAD file or circuit is copied into this worksheet. Should geometry or design files later be adapted, preserve the required notice and record exactly which source revision and portions were reused.

### 2.3 Interconnect BOM / footprint conflict — do not reuse as documented

The Pro 2.0 README/BOM names:
- Inner-board right-angle male header: [Amphenol EconoStik 10129382-908002BLF](https://www.amphenol-cs.com/product/10129382908002blf.html).
- Outer-board female socket: [Samtec SSW-104-22-F-D-VS-K-TR](https://www.samtec.com/products/ssw-104-22-f-d-vs-k).

However, the actual Pro 2.0 PCB footprint data do not agree with that BOM as documented:

| Item | Verified reference geometry | Source |
|---|---|---|
| Inner J1, generic KiCad PinHeader 2x04 P2.54mm Horizontal footprint | 2.54 mm between the two rows and 2.54 mm pitch along each row (J1 local pad coordinates 0/2.54/5.08/7.62 mm by 0/2.54 mm) | Pro 2.0 Inner PCB; Amphenol 10129382 drawing recommends a 0.100 in × 0.100 in (2.54 mm × 2.54 mm) hole grid |
| BOM-listed Samtec SSW-DVS female socket | Manufacturer's recommended two-row SMD land pattern uses 0.100 in (2.54 mm) pitch along each row but 0.070 in (1.78 mm) between rows | Samtec SSW-DVS series drawing, recommended PCB layout |
| Actual Pro 2.0 outer J2 footprint, generic KiCad PinSocket 2x04 P2.54mm Vertical SMD | Pad centers are x = ±2.52 mm and y = −3.81, −1.27, +1.27, +3.81 mm: 5.04 mm between rows, 2.54 mm along each row | Pro 2.0 Outer PCB; matches the KiCad library footprint |

Therefore, the BOM-listed Samtec recommended 1.78 mm row-spacing land pattern does not match the embedded J2 footprint's 5.04 mm row spacing; the Amphenol male header's 2.54 mm row spacing also does not match that 5.04 mm J2 footprint. The public Pro 2.0 BOM, J1 drawing and J2 footprint are **not mutually consistent as checked**. Treat this as a likely upstream BOM/footprint mismatch or unresolved design error. Do not adopt the Samtec part, J2 footprint, or claim that the two specified connectors mate without a corrected source design or physical proof. This finding does not establish that the owner's retail V1.3 has the same parts or defect.

Retention is also not settled by the part numbers alone. Amphenol lists the male header's retention feature as "No"; Samtec describes its SSW family contact system as high-retention. Neither statement supplies the mated pair's assembly-level withdrawal force or proves a separate mechanical retention path. Confirm exact part markings and drawings on the actual donor; design mechanical support so console insertion/extraction loads are not assumed to be safely carried by solder joints.

The Pro 2.0 CAD's eight contact-to-J1 net assignments remain a source-derived mapping observation only; they do not validate the outer-board socket or interconnect mating. Keep physical continuity from each edge contact to each actual header pin as the primary test. By owner direction, the daughterboard connector is male and the mainboard connector is female. Use the Pro 2.0 inner 2.54 × 2.54 mm male-header pad matrix as the daughterboard target. The AllTheFish mainboard's female 2×4 headers receive this male header. Keep the Pro outer female BOM/footprint conflict excluded; select the exact AllTheFish female part/footprint and entry orientation against the 2.54 × 2.54 mm matrix. Verify manufacturer's mating data, mating height, insertion depth, retention and mechanical support before fabrication.

References: [Pro 2.0 README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Pro 2.0 Inner PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [Pro 2.0 Outer PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Outer/Gamecube_SD2SP2PRO.kicad_pcb), [Amphenol drawing](https://www.amphenol-cs.com/product/10129382908002blf.html), and [Samtec SSW-DVS drawing](https://suddendocs.samtec.com/prints/ssw-dvs.pdf). No connector compatibility is inferred for the in-hand V1.3.

### 2.4 SP2 edge-contact geometry cross-check

The edge-contact geometry is a useful point of agreement between the historical SD2SP2 design,
Pro 2.0 and the AllTheFish footprint. The three checked CAD sources represent eight rectangular
contacts, each 1.5 × 7.0 mm, at 1.0 mm center pitch, alternating odd/even contacts between the
two copper faces:

| Source | PCB thickness metadata | Contact pad geometry | Copper-face assignment / placement |
|---|---:|---|---|
| Original SD2SP2 V1.2a `V1.2a/gc_sp2.kicad_pcb` | 1.2 mm | 8 × 1.5 × 7.0 mm; 1.0 mm pitch | Odd pads F.Cu, even pads B.Cu; P1 origin at (75.5, 115.9) |
| SD2SP2 Pro 2.0 Inner `gc_sp2:SP2_FootPrint` | 1.6 mm nominal field (conflicts with README 1.2 mm) | 8 × 1.5 × 7.0 mm; 1.0 mm pitch | Odd pads B.Cu, even pads F.Cu; footprint on B.Cu at 180° |
| AllTheFish `SP2_EdgeFinger_SD2SP2` | 1.2 mm | 8 × 1.5 × 7.0 mm; 1.0 mm pitch | Odd pads F.Cu, even pads B.Cu; origin-relative x = −3.5…+3.5 mm |

This is strong CAD provenance that the AllTheFish footprint preserves the original SD2SP2 V1.2a
contact dimensions and that Pro 2.0 carries the same contact pattern in a mirrored/rotated
placement. It is **not** a measurement of the retail SD2SP TF V1.3, proof of its coating/finish,
or proof of which face mates toward the console. The Pro2 face assignment is opposite the
original/AllTheFish local footprint assignment because its P1 footprint is on B.Cu and rotated
180°. Use physical face markings and continuity measurements to establish the actual V1.3
orientation before mapping console-side DI/DO names or designing the mating assembly.

Source files: [original SD2SP2 V1.2a board](https://github.com/HelaFaye/SD2SP2/blob/37001af/V1.2a/gc_sp2.kicad_pcb),
[Pro 2.0 Inner PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb),
and [AllTheFish edge-finger PCB footprint](https://github.com/HelaFaye/AllTheFish/blob/a79b6bc969c1a81fd86bc9936900de21d1b498bb/hardware/sp2-board/AllTheFish_SP2.kicad_pcb).
### 2.5 Inner schematic confirms the logical pin-number mapping

The Pro 2.0 inner schematic defines P1 as `SerialPort` and J1 as a generic 2×4 odd/even
connector. The schematic wires P1 pins 1–8 directly and in order to J1 pins 1–8. P1's named
functions are `+3.3`, `GND`, `INT`, `CLK`, `DO`, `DI`, `CS`, `GND`. This is a
schematic-level cross-check of the same-numbered mapping already seen in the PCB nets; it is not
continuity evidence from the commercial V1.3.

The current AllTheFish schematic and `hardware/sp2-board/schematic/nets.json` assign its
edge contacts J1:1–8 to `SP2_3V3`, GND, `SP2_INT`, `SP2_CLK`, `SP2_GC_OUT`,
`SP2_GC_IN`, `SP2_CS`, GND. The new mainboard can therefore use a **provisional same-number
2×4 pin contract** without guessing at signal order. The exact connector part, female footprint,
mating axis, physical pin-1 marker, viewing side and actual V1.3 continuity remain open. See
[split-board-interface.md](split-board-interface.md) and its machine-readable
[split-board-interface.json](schematic/split-board-interface.json).

## 3. In-hand V1.3 inspection checklist

Before inspection: remove the adapter from the console, remove the microSD card, and keep the assembly unpowered and disconnected. Do not desolder, bend, file, or otherwise modify the donor during identification.

### 3.1 Photograph

- [ ] Whole adapter, component side.
- [ ] Whole adapter, reverse side.
- [ ] Edge-on side profile showing the 90-degree board relationship and connector engagement.
- [ ] Close-up of every version/date/brand marking.
- [ ] Close-up of the insertion fingers and board bevel.
- [ ] Close-up of the 2×4 interconnect, including the pin-1 marker / square pad if visible.
- [ ] Photograph with a ruler or calipers in frame for scale.

### 3.2 Dimensions to measure

| Measurement | Reference / purpose | Actual V1.3 value |
|---|---|---|
| Vertical insertion PCB thickness | Compare with connector and any published specification | Not measured |
| Horizontal carrier PCB thickness | Main-board envelope only; not assumed reusable | Not measured |
| Edge-finger width and contact pitch | Compare with SD2SP2 V1.2a baseline | Not measured |
| Exposed finger length and board bevel | Insertion/mating engagement | Not measured |
| Insertion depth / stop position | Console-side fit | Not measured |
| 2×4 header pitch and orientation | Public reference is 2.54 mm; verify physical unit | Not measured |
| Board-to-board included angle | Nominal design intent is perpendicular | Not measured |
| Connector engagement depth / exposed pin length | New main-board socket height and mechanical support | Not measured |
| Interconnect part numbers / housing height | Check against the Pro 2.0 BOM parts; do not assume the V1.3 uses them | Not identified |
| Overall assembly width, height and projection | DOL-001 bay envelope | Not measured |
| Arc/curved clearance extent and height | Preserve future-use volume | Not measured |

### 3.3 Continuity record

With the adapter unpowered and disconnected, measure each edge contact to the corresponding header pin. First identify pin 1 from a square pad, silkscreen, or manufacturer marking; do not infer header orientation from a photograph alone.

| Edge contact | Expected header pad from Pro 2.0 inner CAD | Measured resistance / meter display | Result |
|---:|---:|---|---|
| 1 | J1-1 | Not measured | Pending |
| 2 | J1-2 | Not measured | Pending |
| 3 | J1-3 | Not measured | Pending |
| 4 | J1-4 | Not measured | Pending |
| 5 | J1-5 | Not measured | Pending |
| 6 | J1-6 | Not measured | Pending |
| 7 | J1-7 | Not measured | Pending |
| 8 | J1-8 | Not measured | Pending |

Also check for unintended shorts between adjacent edge contacts and between header pins. Record the meter make/model, mode, raw display, probe points, and test date with the photographs. "Open" in this worksheet means not yet tested; it is not an electrical-open finding.

## 4. Reuse decision gate

The vertical donor PCB is reusable only after all of the following are checked on the actual V1.3:
1. All eight contact-to-header paths and their orientation match the intended contact-number map.
2. Finger geometry, thickness, bevel, insertion depth and mating faces are compatible with the GameCube SP2 connector.
3. The 2×4 interconnect pitch, pin-1 orientation, socket engagement and available clearance are measured.
4. The horizontal main-board envelope can be designed without consuming the reserved arc volume.
5. A retention/load path prevents insertion and removal forces from being carried solely by electrical solder joints.

If any of these differ, update the donor strategy from actual measurements rather than forcing the public CAD geometry to fit. The donor's original outer SD-card circuit is not part of AllTheFish.

## 5. Evidence boundary and next action

Public CAD proves only the connectivity and construction represented by that specific reference revision. It does not establish that the commercial `SD2SP TF V1.3` specimen matches it. No physical dimensions, continuity paths, console clearance, power behavior, RF performance, EXI timing or compatibility are qualified by this document.

**Next action:** inspect and photograph the owner's adapter, complete the continuity/dimension tables above, and then create the dimensioned two-board assembly using the measured donor geometry. Keep the curved/arc reserve as an unallocated 3D clearance volume throughout that work.


## 5. Owner-approved V1.3 default

Unless the owner says otherwise, treat V1.3 as Pro-equivalent for ongoing design work. Use the Pro 2.0 inner board as the default reference where variants differ. The active assumptions are: 1.2 mm / ENIG-minimum inner board, 2.0 mm horizontal/outside board, Pro 2.0 finger-face placement, 2.54 × 2.54 mm right-angle male-header matrix, 1:1 contacts, contact 2 on GND plane and contact 8 an independent return. The 1.6 mm Pro 2.0 KiCad stackup metadata remains documented but is not the selected working value. The mismatched Pro 2.0 outer female J2 is expressly excluded; the AllTheFish mainboard requires a coherent female connector selected for the 2.54 × 2.54 mm male interface.

The unmeasured columns remain unmeasured; they are not blockers for preliminary layout. Treat the worksheet as a place to record any owner-supplied exception or later physical discrepancy. All electrical, retention, DOL-001 clearance, power/inrush and timing qualification gates remain separate from this design assumption.



## 6. Fixed connector gender / selection scope

Owner clarification (2026-12-19): **female 2×4 headers are on the horizontal mainboard; the male right-angle 2×4 header is on the vertical connector/daughterboard.** This gender and board assignment is fixed. Remaining work is exact female series/part and footprint selection, correct board-entry orientation, manufacturer land-pattern match, mating height/insertion depth, retention and independent structural support. Do not treat female-vs-male assignment as unresolved, and do not reuse Pro 2.0 outer J2 or its mismatched Samtec BOM entry.
