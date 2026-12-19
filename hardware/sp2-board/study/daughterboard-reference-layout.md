# Public Pro inner-board layout reference study

**Disposition:** reuse candidate / source-analysis only. This is not a physical V1.3 inspection, not an AllTheFish PCB layout, and not a fabrication recommendation.

## Why this reference matters

The public SD2SP2 Pro repository contains both first-generation and Pro 2.0 inner-board PCB sources. Each is a useful precedent for the intended passive vertical insertion board: the inner board has only the SP2 edge-finger footprint and a right-angle 2×4 male header. It does not place the microSD circuit on the insertion board.

The reference project may help determine whether the existing V1.3 insert can be reused instead of recreated. The retail specimen remains unverified; do not infer that it uses these exact outlines, parts, stackup, routing or pin orientation.

## Extracted geometry and routing

Both public inner-board PCB files have the same extracted component placement and route statistics:

| Item | Public inner-board reference |
|---|---:|
| Footprints | 2 (edge fingers + right-angle 2×4 male header) |
| Board outline bounding box | 36.5 × 19.0 mm |
| Edge-finger footprint origin | (98.064286, 115.9), 180° |
| Header footprint origin | (77.160286, 116.25), 90° |
| Header pad array | 2×4, 2.54 mm pitch in both axes |
| Header pads | 1.7 mm pads, 1.0 mm drill |
| Edge contacts | 8 × 1.5 × 7.0 mm pads, 1.0 mm pitch |
| Routed copper | 40 track segments |
| Vias | 19 GND stitching vias |
| Signal vias | 0 in the source CAD |

The reference uses 1.0 mm routing for contact 1 (SP2_3V3) and 0.25 mm for contacts 3–8. Contacts 3/5/7 route on B.Cu; contacts 4/6/8 route on F.Cu. Contact 2 is connected to the GND plane with 19 stitching vias. These are historical source-CAD widths and routing, not validated AllTheFish design rules.

### One-to-one net disposition

Both public inner-board PCBs route each edge contact to the same-numbered header pin. Importantly, contact 2 and contact 8 are **not joined together on the insertion board** in either public PCB. Contact 2 belongs to the GND plane; contact 8 has its own routed path to header pin 8. On the AllTheFish mainboard, both returns can join GND after the mating connector.

The AllTheFish daughterboard schematic and net contract now preserve eight independent paths. Contacts 2 and 8 have distinct daughterboard-local net names (SP2_GND_CONTACT_2 and SP2_GND_CONTACT_8), while both connector pins map to mainboard GND.

| Edge contact | Header pin | Public inner-board net | AllTheFish mainboard net | Daughterboard-local net |
|---:|---:|---|---|---|
| 1 | 1 | Net-(J1-Pad1) | SP2_3V3 | SP2_3V3 |
| 2 | 2 | /GND | GND | SP2_GND_CONTACT_2 |
| 3 | 3 | Net-(J1-Pad3) | SP2_INT | SP2_INT |
| 4 | 4 | Net-(J1-Pad4) | SP2_CLK | SP2_CLK |
| 5 | 5 | Net-(J1-Pad5) | SP2_GC_OUT | SP2_GC_OUT |
| 6 | 6 | Net-(J1-Pad6) | SP2_GC_IN | SP2_GC_IN |
| 7 | 7 | Net-(J1-Pad7) | SP2_CS | SP2_CS |
| 8 | 8 | Net-(J1-Pad8) | GND | SP2_GND_CONTACT_8 |

### Relative footprint placement in the public source PCB

In both public inner-board files, the edge-finger footprint P1 is placed at (98.064286, 115.9) mm, rotation 180°, and the right-angle header J1 at (77.160286, 116.25) mm, rotation 90°. In the source PCB coordinate frame, the header origin is therefore offset by (-20.904, +0.35) mm from the edge-finger origin; the origin-to-origin distance is approximately 20.90693 mm.

This relative placement is useful as a reference transform if a new candidate is later compared against the public inner board. It does not describe the connector's mating face, board-to-board gap, physical clearance or actual V1.3 geometry, and it is not an AllTheFish placement decision.

## Variant differences and contradictions

- Both source PCB files carry a 1.6 mm board-thickness value in their metadata.
- The repository README says to order the inner PCB at **1.2 mm** and use at least ENIG. This is an unresolved source contradiction, not a value to choose by assumption.
- The first-generation file has 30 Edge.Cuts primitives and its GND zone is on F.Cu. Pro 2.0 has 38 Edge.Cuts primitives and its GND zone is on F.Cu and B.Cu. Their extracted bounding boxes, connector origins, pad maps and route statistics match, but their outline and ground-zone definitions are not identical.
- The edge-finger is placed on B.Cu at 180° in the Pro inner-board CAD, giving odd pads on B.Cu and even pads on F.Cu. The current AllTheFish V1.2a-derived footprint has odd pads on F.Cu and even pads on B.Cu. This is a face-assignment mirror; the physical viewed side and console-facing orientation must be established before adaptation.
- The Pro 2.0 BOM names Amphenol 10129382-908002BLF-ND for its male header, while the embedded board footprint is the generic KiCad PinHeader_2x04_P2.54mm_Horizontal. Treat the footprint as a pad-position reference, not proof of the BOM component's full mechanical compatibility.
- The Pro 2.0 outer female socket BOM/footprint row-spacing discrepancy remains unresolved. Do not use that outer footprint as the AllTheFish mainboard receptacle.

## What this changes in AllTheFish

1. The daughterboard remains a passive 1:1 contact-to-header pass-through.
2. Contacts 2 and 8 now have independent daughterboard-local paths; they join mainboard GND only after the connector.
3. The public Pro inner PCB is a reuse reference for assessing the actual insert, not a layout copied into the AllTheFish tree.
4. No connector footprint, daughterboard outline, thickness, bevel, mating direction, pin-1 orientation or retention feature is selected.
5. The curved/arc SP2-bay reserve remains completely unallocated.

## Source revisions

- [First-generation Pro inner PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb)
- [Pro 2.0 inner PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb)
- [Project README](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md)
- [MIT license](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/LICENSE) — copyright (c) 2019 citrus300psi

The machine-readable extracted facts are in daughterboard-reference-layout.json.
