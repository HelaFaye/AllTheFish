# SD2SP TF V1.3 donor inspection

> **Current connector decision — owner clarification, 2026-12-20:** the exact SD2SP2 Pro 2.0 BOM pair is fixed: Samtec `SSW-104-22-F-D-VS-K-TR` female on the horizontal mainboard and Amphenol `10129382-908002BLF` right-angle male on the vertical daughterboard. Preserve Pro outer J2's stock footprint, 3 × 1 mm / 5.04 mm solder-land geometry, pad numbering and orientation as-is. The owner has explicitly rejected reopening alternate pairs or requesting Samtec written acceptance/footprint changes. Samtec SSW-DVS Rev A's different 6.10 mm / 2.54 × 1.27 mm recommendation remains a recorded variance, not supplier approval. Harwin, E-tec and Würth evaluations below are historical only. Continue physical mating, contact, retention, common-pose, fabricator DFM and console-clearance checks; these are not waived. See [current Pro 2.0 BOM reuse audit](study/pro-2.0-bom-reuse.md) and [current engineering handoff](../../docs/engineering/ENGINEER_HANDOFF.md).


**Date:** 2026-12-19  
**Status:** Pro-equivalent working baseline approved by owner; physical specimen not independently measured. The worksheet now records deviations if supplied, not a prerequisite to preliminary layout.  
**Workstream:** AllTheFish unified-slave SP2 hardware, G5.

Owner direction (2026-12-19): assume the retail SD2SP TF V1.3 is like the SD2SP2 Pro unless the owner says otherwise. Use the Pro 2.0 inner-board design as the default layout baseline. Keep this worksheet's source facts separate from any actual measurements; record measured deviations only when such evidence is available. Do not block preliminary layout waiting for physical inspection.

## 1. Design intent

The candidate reuse strategy is to retain the physical vertical SP2 insertion PCB as a temporary/donor module and design a new AllTheFish horizontal main PCB around it. The boards remain perpendicular. AllTheFish's unified-slave architecture remains authoritative: the ESP32-S3 is the only SP2 device and the microSD card is behind it on SDMMC. Do not copy the donor's direct-SD circuit or its component placement.

Keep the curved/arc-shaped SP2-bay feature and adjacent clearance volume unallocated for possible future use. No part, track, via, mounting feature, or board outline may consume that reserved region until its three-dimensional shape and height are measured against a DOL-001. The arc is a design reserve, not a present component requirement. **Located and reserved (2026-12-22, owner direction):** the arc/notch clearance belongs on the daughterboard's top edge next to J2. `AllTheFish_SP2_Daughterboard.kicad_pcb` now carries rule area `SP2_BAY_ARC_RESERVE_PROVISIONAL`: x 75.564–87.564 mm, from the existing 0.5 mm Pro step (y 101.5) to y 103.0 (2.0 mm from the original top edge), F.Cu and B.Cu, no tracks, vias, pads, pour or footprints. The outline is unchanged; the actual arc shape still needs measuring on a DOL-001. Checked by `schematic/test_daughterboard_arc_reserve.py`.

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

### 2.3 Historical mainboard female connector — side-entry candidates (superseded)

The mainboard PCB is horizontal and the daughterboard is vertical. The daughterboard's right-angle Amphenol male pins project parallel to the mainboard plane. The mainboard receptacle therefore needs **side-entry sockets** whose apertures face the arriving horizontal pins; a nominal 2.54 mm grid alone is not sufficient.

**Historical candidate at the time of this study (not selected): Harwin M20-7920442R.**

- Exact part: [Harwin M20-7920442R](https://www.harwin.com/products/M20-7920442R) — 4+4 position (eight-contact), double-row, right-angle/horizontal SMT female receptacle, tape-and-reel.
- The product page explicitly lists **Side Entry**, **0.64 mm square mating pin**, 2 rows, 8 contacts and 2.54 mm contact pitch. It lists gold contact areas, tin terminations, 3 A per contact, 5.00 mm height above PCB and a 10.41 × 15.40 × 5.00 mm product envelope. The component specification describes the M20 socket as a box-section contact with a latch retaining it in the insulator and identifies the series as 2.54 mm pitch / 0.64 mm square board-to-board connectors.
- The exact M20-792 drawing shows a manufacturer-recommended PCB layout with 2.54 mm pitch along each row and **5.50 mm separation between the two SMT pad rows** (layout tolerance ±0.05 mm; pad dimensions 2.00 × 1.00 mm typical). This is not the Pro 2.0 generic outer J2 layout (5.04 mm row spacing); do not reuse the generic footprint.
- The drawing gives **1.96 N maximum insertion force per contact**, **0.29 N minimum withdrawal force per contact**, and **300 mating operations** for this gold-contact version. These are component mating figures, not proof of board-level retention. The M20 series specification's separate 7.84 N minimum contact-retention value is contact-to-housing retention, not mated-pair separation force. Provide an independent mechanical load path.
- Harwin states a 0.64 mm square mating pin, but does not publish the full accepted pin-size tolerance range on the product page/drawing. The Amphenol 10129382-908002BLF post is specified as 0.025 ± 0.001 in square (about 0.6096–0.6604 mm from the inch callout). The nominal sizes match closely; full tolerance compatibility is **not proven**. Get written Harwin confirmation for this exact Amphenol post or conduct tolerance-spanning insertion/contact tests before selecting it.
- Harwin exposes 3D/CAD/ECAD access through TraceParts and Supplyframe (may require registration); obtain the native model and use the manufacturer land pattern before a 3D placement/clearance decision.

References: [Harwin M20-7920442R product page](https://www.harwin.com/products/M20-7920442R), [M20-792R technical drawing PDF](https://content.harwin.com/asset/329b33e0-c659-44bb-96f0-1d1a2178afd8/DRG-02614-Technical-Drawing-Datasheet-M20-792R-pdf.pdf), [M20 Series component specification C00120](https://cdn.harwin.com/pdfs/C001XX_M20_Series_Connectors.pdf).

**Other side-entry candidates retained for comparison:**

- Female: [E-tec BS2-008-R390-55](https://www.e-tec.cn/products/pcb-interconnect-products/female-headers/smt-types/smt-side-entry-types/pitch-2_54-mm/2_54mm-pitch-female-header-smt-single-and-double-row_-side-entry_79.html) — two-row, eight-contact, 2.54 mm pitch SMT female header, side entry, gold plating, tube packaging.
- Male: [Amphenol EconoStik 10129382-908002BLF](https://www.amphenol-cs.com/product/10129382908002blf.html) — two-row, eight-contact, 2.54 mm grid, right-angle through-hole male header on the vertical daughterboard.

The E-tec drawing explicitly identifies the product as a 2.54 mm **side-entry** female header, with single- and dual-row versions. It states that the contact accepts 0.64 mm square pins. Amphenol's drawing specifies its male post as 0.025 ± 0.001 in square (0.64 ± 0.03 mm typical); the inch callout corresponds to approximately 0.6096–0.6604 mm. E-tec does not publish an allowable socket-pin tolerance range on this sheet. The nominal values are close, but the tolerance fit is **not proven**: the Amphenol upper drawing limit exceeds E-tec's stated 0.64 mm pin reference. Obtain written E-tec confirmation for this specific Amphenol post or test actual pins spanning the drawing tolerance before treating the pair as a viable mate. E-tec identifies the side-entry female contact as a high-reliability dual-beam contact with a pin stop. This is dimensional research only, not an approved cross-vendor mating declaration or physical test.

| Item | Published geometry | Design implication |
|---|---|---|
| Amphenol 10129382-908002BLF | 2×4 male; 2.54 mm pitch in both axes; 0.025 in (0.635 mm) square posts ±0.001 in; variant -002 mating projection 0.230 in (5.84 mm), tail 0.090 in (2.29 mm) | Correct nominal contact grid for the logical 2×4 interface; posts extend from the vertical daughterboard toward the mainboard. |
| E-tec BS2-008-R390-55 | Dual-row, 8-contact, SMT side-entry receptacle; 2.54 mm contact pitch; explicitly accepts 0.64 mm square pins; high-reliability dual-beam contacts and pin stop | The sockets face into the horizontal/parallel-to-mainboard insertion direction, matching the required board-to-board mating axis at the drawing level. Cross-vendor mating, contact force, insertion depth and electrical stability remain unverified. |
| E-tec dual-row SMT land pattern | 2.54 mm pitch along each row; 13.00 mm spacing between the two SMT pad rows; pad length 2.90 mm; 1.02 mm pad width; dual-row connector height 6.10 mm above PCB | Unlike the 2.54 mm × 2.54 mm mating grid, the SMT tail-pad footprint is spread to 13.00 mm between rows. Reserve that width and check actual adjacent-component/edge clearance before adopting it. |
| E-tec dual-row housing envelope | Drawing shows 8.10 mm housing depth and 12.00 mm overall depth dimension for the dual-row version | Use the controlled drawing / 3D CAD for exact board-edge and shell clearance; do not infer the connector body envelope from the mating grid. |
| Pro 2.0 generic outer J2 KiCad footprint | Pad centers x = ±2.52 mm (5.04 mm between pad rows), y = −3.81, −1.27, +1.27, +3.81 mm | Not the E-tec side-entry SMT footprint (13.00 mm pad-row spacing). Do not reuse it. |

**Pro 2.0 outer-board placement screen — reference only.** The pinned Pro 2.0 outer PCB places its old generic J2 at (89.064, 65.000) mm; nearby U1 has an F.CrtYd rectangle spanning x=95.6408…100.0408 and y=66.1039…69.5039 mm. Overlaying only the E-tec SMT pad dimensions (13.00 mm row separation, 2.54 mm pitch for four contacts, 1.02 × 2.90 mm pads) at that same center gives two possible board-plane orientations:
- With the 13 mm pad-row axis on X and four-pad axis on Y, the pad envelope is x=82.054…96.074, y=59.740…70.260 mm. It intrudes 0.433 mm into U1's courtyard over 3.400 mm of Y.
- Rotated 90° (13 mm pad-row axis on Y), the envelope is x=83.804…94.324, y=58.490…71.510 mm. It clears U1's courtyard by 1.317 mm in X and remains 3.820 mm below the source board's straight upper edge at y=54.670 mm (the board outline then chamfers at x=95.564 mm).

This preliminary 2D screen suggests carrying the rotated orientation into the next assembly study, **only if** the 2×4 mating array can be rotated consistently on the daughterboard without violating the SP2-finger transform. It is not a KiCad placement, 3D-body clearance check, DRC result or assembled-board proof. The manufacturer's E-tec product-family table exposes a 3D/IGES/STEP column but provides no visible 3D download link for the 2.54 mm side-entry series; request the native model from E-tec before assigning a footprint.

**Parallel side-entry candidate with downloadable CAD: Würth Elektronik WR-PHD 610108249221.**

- Manufacturer catalogue identifies part **610108249221** as an active, eight-position, double-row WR-PHD socket header, angled/right-angle, SMT. The catalogue lists a 10.66 mm length and provides 3D PDF, IGES and STEP downloads.
- Its official datasheet is titled “2.54 mm PCB socket header — SMT type, double row, right angle.” The mating cross-section depicts horizontal male contacts entering the female socket from the side; the PCB contact tails bend down to the SMT land pattern. The drawing specifies 2.54 mm contact pitch, two 1.40 mm mounting holes, and an 8.50 ± 0.20 mm housing height.
- **Do not interpret the drawing's "PIN 0.64 × 0.4 ± 0.08" profile callout as a published accepted male mating-pin size.** It describes the connector contact/profile geometry in the side view; the datasheet does not state an allowable square male-post acceptance range or explicitly approve the Amphenol 0.025 ± 0.001 in post.
- The downloadable STEP/IGES model and mounting-hole layout make Würth a useful alternative for the next footprint and mechanical-support study. Exact mating pin compatibility, 2×4 alignment, board-to-board insertion depth, contact resistance, extraction force and retention remain unverified. Obtain Würth's written mating specification for the Amphenol post or test tolerance-limit pins before selection.

References: [Würth 2.54 mm connector catalogue](https://www.we-online.com/en/components/products/em/connectors/board-to-board_connectors/wr-phd_pin_header_socket_header/wr-phd_pin_header_socket_header_2_54mm), [WR-PHD 610 1xx 249 221 three-sheet datasheet](https://www.we-online.com/components/products/datasheet/6101xx249221.pdf), [DigiKey 610108249221 product attributes](https://www.digikey.de/en/products/detail/w%C3%BCrth-elektronik/610108249221/5047534).

**Prior Samtec candidate — rejected for this board orientation.** The Pro 2.0 BOM identifies Samtec SSW-104-22-F-D-VS-K-TR, but that specific -VS variant is vertical surface-mount / top-entry. The SSW -D-RA variant bends the solder tails at 90 degrees, while its product image / series drawing still shows socket apertures on the top face; the -RA designation describes the tail orientation and does not establish a side-entry mating axis. Neither the -VS nor -D-RA SSW form is a demonstrated fit for the side-entry interface needed here. The earlier 1.78 mm SSW-DVS tail-pad row-spacing analysis is historical and must not be used to size the new E-tec footprint.

**Historical disposition at authoring time (superseded):** E-tec BS2-008-R390-55 + Amphenol 10129382-908002BLF was the leading *dimensional candidate only*. Keep the exact female part and both physical footprints unassigned in the schematic. Before adopting it, confirm the ordering configuration with E-tec, obtain the native 3D/CAD model, check the 13 mm SMT land-pattern and 12 mm body envelope against the mainboard, verify the Amphenol post insertion depth against the E-tec contact's usable engagement range, test actual cross-vendor insertion/withdrawal and contact resistance, and design a separate structural load path. E-tec's pin-stop / dual-beam geometry does not replace console-level mechanical retention.

References: [E-tec product page](https://www.e-tec.cn/products/pcb-interconnect-products/female-headers/smt-types/smt-side-entry-types/pitch-2_54-mm/2_54mm-pitch-female-header-smt-single-and-double-row_-side-entry_79.html), [E-tec drawing PDF PC-07a page 79](https://www.e-tec.cn/documents/pdfs/pcb-interconnect-products/PC-07a_79.pdf), [E-tec BS-series manufacturer catalogue](https://www.chronix.co.jp/chronixjp/products/connector/e-tec/pdf/4-E-TEC_%20IC-SOCKETS%20%26%20PRECISION%20CONNECTORS.pdf#page=13), [Amphenol product and drawing](https://www.amphenol-cs.com/product/10129382908002blf.html), [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw.pdf), and [Pro 2.0 README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md).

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

Unless the owner says otherwise, treat V1.3 as Pro-equivalent for ongoing design work. Use the Pro 2.0 inner board as the default reference where variants differ. The active assumptions are: 1.2 mm / ENIG-minimum inner board, 2.0 mm horizontal/outside board, Pro 2.0 finger-face placement, 2.54 × 2.54 mm right-angle male-header matrix, 1:1 contacts, contact 2 on GND plane and contact 8 an independent return. The 1.6 mm Pro 2.0 KiCad stackup metadata remains documented but is not the selected working value. The earlier exclusion of Pro 2.0 outer female J2 is superseded by the owner's later explicit instruction to use the exact Pro 2.0 BOM connector pair; current details are in §7 below.

The unmeasured columns remain unmeasured; they are not blockers for preliminary layout. Treat the worksheet as a place to record any owner-supplied exception or later physical discrepancy. All electrical, retention, DOL-001 clearance, power/inrush and timing qualification gates remain separate from this design assumption.



## 6. Fixed connector gender / selection scope

Owner clarification (2026-12-19): **female 2×4 headers are on the horizontal mainboard; the male right-angle 2×4 header is on the vertical connector/daughterboard.** This gender and board assignment is fixed. The exact female MPN and Pro outer J2 stock footprint are selected and assigned to the mainboard schematic. Remaining work is mainboard PCB placement, land-pattern review, common board-entry/pin-1 pose, mating height/insertion depth, contact testing, retention and independent structural support. The previous instruction not to reuse Pro outer J2/Samtec was superseded by the owner's later explicit direction.


## Amphenol pin-size tolerance clarification — drawing Rev E

The 10129382 Rev E drawing shows both the inch callout `.025 ± .001 in SQ` and its printed metric callout `0.64 ± 0.03 mm TYP`. The machine-readable interface now treats the explicit metric drawing interval as **0.61–0.67 mm** and keeps the inch-converted range **0.6096–0.6604 mm** as a separate reference. The rounded unit equivalents are not numerically identical; do not silently substitute one for the other. The selected provisional board footprint is unchanged. No female candidate publishes a verified accepted-pin tolerance range, so cross-vendor mating remains unqualified pending written supplier approval or tolerance-limit testing.


## 7. Current connector baseline — exact SD2SP2 Pro 2.0 BOM (supersedes §2.3 and earlier exclusions)

The owner's current instruction is to use the exact Pro 2.0 connector MPNs and prefer existing Pro BOM/CAD assets where the same function exists:

- **Mainboard female J1:** Samtec `SSW-104-22-F-D-VS-K-TR`, Pro 2.0 outer J2, vertical-SMT/top-entry. AllTheFish mainboard schematic J1 uses the exact stock footprint ID embedded in that donor PCB: `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`.
- **Daughterboard male J2:** Amphenol `10129382-908002BLF`, Pro 2.0 inner J1, right-angle 2×4. AllTheFish retains the Pro-derived pad arrangement and verified supplier STEP model integration.
- **Separate mechanical datums:** Pro outer J2 has eight 3 × 1 mm SMT solder lands, 2.54 mm along-row pitch and 5.04 mm centre-to-centre spacing between the PCB solder-land rows. That 5.04 mm land dimension is not the socket aperture row spacing; the Samtec mating grid is 2.54 × 2.54 mm. Preserve donor pad numbering/orientation and copper dimensions unchanged. The Samtec-recommended land dimensions remain a comparison datum only; no supplier-acceptance request or footprint change is required by the owner decision. Include the selected donor lands in normal fabricator DFM/solderability review.
- **Drawing reference:** The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected `SSW-104-22-F-D-VS-K-TR` has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. This defines the female numbering in the manufacturer drawing view only; it does not orient the generic KiCad STEP model or establish mating pin correspondence to the Amphenol male. Use Pro outer J2 pad numbering/orientation as the PCB source datum.
- **Model limitation:** Pro outer J2 uses generic KiCad VRML `PinSocket_2x04_P2.54mm_Vertical_SMD.wrl`, not Samtec-native STEP. It is a Pro-CAD reference, not exact vendor geometry.
- **Current state:** female MPN/footprint is schematic-assigned; no mainboard PCB placement or common two-board 3D transform exists. Verify pin-1/polarization, land pattern, engagement, cross-vendor Amphenol post tolerance, contact performance, independent retention, DOL-001 and reserved curved/arc clearance before fabrication. No physical qualification is claimed.

The Pro 2.0 BOM reuse beyond J1/J2 is itemized in [`study/pro-2.0-bom-reuse.md`](study/pro-2.0-bom-reuse.md). Same Sky `MSD-4-A` remains an engineering microSD candidate pending lifecycle confirmation and a new manufacturer-drawing-derived footprint; the old Pro J3 CAD metadata is inconsistent and must not be copied. The Murata 22 µF MPN remains candidate-only pending derating/inrush review. Pro U1's OR gate has no matching function in AllTheFish's current 4-bit SDMMC architecture.


### Known Samtec SSW-DVS land-pattern variance — owner-selected donor geometry

Samtec's recommended pattern is 6.10 mm between solder-pad row centres with 2.54 × 1.27 mm lands. The 8.64 mm callout is outside-edge span; 1.78 mm is centreline-to-inner-pad-edge. Pro embedded J2 is 5.04 mm with 3 × 1 mm pads. The owner has selected the Pro footprint and copper as-is. No Samtec written-acceptance request or owner authorization for a footprint change is required. Do not describe the donor geometry as supplier-approved; retain the exact dimensional comparison and complete normal fabricator DFM/solderability and physical mating tests.
