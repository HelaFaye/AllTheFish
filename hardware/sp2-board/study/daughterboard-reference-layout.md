# Public Pro inner-board layout reference study

**Disposition:** owner-approved Pro-equivalent design baseline for provisional AllTheFish split-board layout. This is not a physical V1.3 measurement, electrical qualification or fabrication release.

## Owner-directed baseline assumption

The owner has directed: **assume the in-hand SD2SP TF V1.3 is like the SD2SP2 Pro unless the owner says otherwise.** Accordingly, use the Pro two-board topology and Pro 2.0 inner-board design as the default for daughterboard geometry, contact-face placement and interconnect layout. For differences between first-generation and Pro 2.0, use Pro 2.0 unless the owner overrides it.

Working design defaults:
- Inner/insertion PCB: 1.2 mm, ENIG minimum, following the Pro README's explicit manufacturing instruction.
- Horizontal/outside PCB: 2.0 mm, following the same README.
- Edge fingers: eight 1.5 × 7.0 mm pads at 1.0 mm pitch; Pro 2.0 placement P1 on B.Cu at 180°, odd B.Cu / even F.Cu.
- Daughterboard: right-angle male 2×4, 2.54 mm pitch on both axes. Mainboard: female 2×4 headers receive the daughterboard male connector. Gender/board assignment is fixed by owner direction; choose the exact female part/footprint and entry orientation independently, not Pro 2.0 outer J2.
- Contact 2 on the GND plane; contact 8 a separate routed return; same-numbered 1:1 header paths.

These are adopted design assumptions by owner direction, not measurements of the specimen. The Pro 2.0 PCB metadata's 1.6 mm thickness field conflicts with the README; the explicit README manufacturing instruction is selected as the working value. The Pro 2.0 female BOM/footprint mismatch remains an engineering defect and is not adopted.

## Why this reference matters

The public SD2SP2 Pro repository contains both first-generation and Pro 2.0 inner-board PCB sources. Each is a useful precedent for the intended passive vertical insertion board: the inner board has only the SP2 edge-finger footprint and a right-angle 2×4 male header. It does not place the microSD circuit on the insertion board.

The Pro inner-board design is the default baseline for the V1.3-derived insertion board under the owner's explicit assumption. Use these dimensions and geometry for preliminary design; physical confirmation is a later exception/acceptance check, not a prerequisite to layout.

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
- The repository README says to order the inner PCB at **1.2 mm** and use at least ENIG. The Pro 2.0 PCB metadata says 1.6 mm. Under the owner's instruction, use the explicit README manufacturing callout (1.2 mm) as the working design value and retain the CAD metadata as a documented source discrepancy.
- The first-generation file has 30 Edge.Cuts primitives and its GND zone is on F.Cu. Pro 2.0 has 38 Edge.Cuts primitives and its GND zone is on F.Cu and B.Cu. Their extracted bounding boxes, connector origins, pad maps and route statistics match, but their outline and ground-zone definitions are not identical.
- The edge-finger is placed on B.Cu at 180° in the Pro inner-board CAD, giving odd pads on B.Cu and even pads on F.Cu. The current AllTheFish V1.2a-derived footprint has odd pads on F.Cu and even pads on B.Cu. This is a face-assignment mirror; the physical viewed side and console-facing orientation must be established before adaptation.
- The Pro 2.0 BOM names Amphenol 10129382-908002BLF-ND for its male header, while the embedded board footprint is the generic KiCad PinHeader_2x04_P2.54mm_Horizontal. Treat the footprint as a pad-position reference, not proof of the BOM component's full mechanical compatibility.
- The Pro 2.0 outer female socket BOM/footprint row-spacing discrepancy remains unresolved. Do not use that outer footprint as the AllTheFish mainboard receptacle.

## What this changes in AllTheFish

1. The daughterboard remains a passive 1:1 contact-to-header pass-through.
2. Contacts 2 and 8 now have independent daughterboard-local paths; they join mainboard GND only after the connector.
3. The public Pro inner PCB is a reuse reference for assessing the actual insert, not a layout copied into the AllTheFish tree.
4. No connector footprint, daughterboard outline, thickness, bevel, mating direction, pin-1 orientation or retention feature is selected.
5. Use the owner-approved Pro-equivalence assumption for the V1.3 unless an explicit owner override or contradictory evidence is supplied. The curved/arc SP2-bay reserve remains completely unallocated.

## Source revisions

- [First-generation Pro inner PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb)
- [Pro 2.0 inner PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb)
- [Project README](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md)
- [MIT license](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/LICENSE) — copyright (c) 2019 citrus300psi

The machine-readable extracted facts are in daughterboard-reference-layout.json.


## Retail V1.3 provenance check — 2026-12-19

The public project lineage and retail naming have now been cross-checked. This narrows the provenance question but still does **not** identify the physical owner specimen.

### Public CAD lineage and revision coverage

- The inspected [silverstee1/SD2SP2-Pro repository at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b) is a fork of [misteraddons/SD2SP2-Pro](https://github.com/misteraddons/SD2SP2-Pro), which is itself a fork of [citrus3000psi/SD2SP2](https://github.com/citrus3000psi/SD2SP2). The silverstee1 repository describes its scope as the first-generation design and Pro 2.0; its inspected master tree contains the first-generation `Kicad/Inner` and a separate `SD2SP2-Pro 2.0` project, not a V1.3-labelled board release.
- The upstream [misteraddons Pro README](https://github.com/misteraddons/SD2SP2-Pro/blob/master/README.md) explicitly specifies the **inside PCB at 1.2 mm with ENIG minimum** and the **outside PCB at 2.0 mm**. This is consistent with the README instruction already found in the silverstee1 fork. It does not override the 1.6 mm thickness value embedded in the Pro 2.0 KiCad inner-board files; that metadata/README contradiction remains unresolved.
- Retail pages do market products as “SD2SP2 Pro V1.3” under BitFunx / RetroScaler naming and one listing identifies model `XLL-SD2SP2PRO`. Some merchant copy says “2 mm” without a controlled drawing that identifies whether the number refers to the outside PCB, the full assembly, or the insertion PCB. Treat it as seller text, not a board-stack measurement or a V1.3 mechanical specification.
- Sources: [BitFunx V1.3 listing](https://www.alibitress.com/item/1005004139606792), [RetroScaler V1.3 listing](https://gameloopx.com/products/retroscaler-v1-3-ngc-sd2sp2-por-microsd-card-reader-adapter-for-gamecube-ntsc-serial-port-2-gold-hq-enig-surface), and [Sears/Servitae V1.3 listing](https://www.sears.com.mx/producto/5024922/lector-adaptador-sd-gamecube-ngc-nintendo-sd2sp2-pro-v1-3).
- These pages do not establish that the commercial V1.3 specimen uses either public CAD project, nor do they provide a revision-controlled PCB drawing, connector part number, land pattern, verified 3D assembly, contact-face assignment, or board thickness for the owner's exact unit. Keep V1.3 identity and all physical acceptance gates open.

### SP2 INT interoperability observation (not a V1.3 pinout)

A [PicoLoader issue](https://github.com/makeo/PicoLoader/issues/4), opened 2025-10-22, records one user's black SD2SP2 Pro adapter marked `sd2sp2 connect 1.2 20220401` failing to enumerate with PicoLoader v1.3 until its INT trace was cut; the same adapter reportedly worked with Swiss r1957 across six consoles. This is a single community report on a differently identified adapter and software stack. It does not prove the owner's V1.3 INT wiring or justify modifying the donor. Retain `SP2_INT` in the logical pass-through contract and do not copy the reported trace change.

### Design disposition

The public Pro README's 1.2 mm inside / 2.0 mm outside split helps explain why an unqualified “2 mm thick” retail description cannot be assigned to the vertical insertion PCB. The Pro 2.0 metadata still says 1.6 mm for the inner PCB. No new AllTheFish thickness, bevel, edge-finger, connector, outline, or retention value is selected. Continue to treat the donor as unverified until the actual unit is inspected and measured.


## Owner-directed implementation status

The V1.3-to-Pro equivalence is now an explicit owner-approved project assumption. It supersedes earlier cautions that prevented using Pro 1.x/2.0 geometry as the default design basis. It does not suppress the internal Pro source conflicts: 1.2 mm README instruction versus 1.6 mm PCB metadata, and the Pro 2.0 female connector BOM versus embedded outer-footprint row spacing. The former resolves to 1.2 mm for provisional layout; the latter remains an exception and the Pro outer J2 is not to be reused.



## Owner connector-gender clarification — 2026-12-19

The **vertical daughterboard/connector board carries the male right-angle 2×4 header; the horizontal mainboard carries female 2×4 headers**. The gender/board assignment is fixed. The female part/footprint, board-entry orientation, land pattern, mating stack and retention remain to be selected against the male 2.54 × 2.54 mm pad matrix. The Pro 2.0 outer J2/Samtec mismatch is excluded and does not change this owner-specified mating direction.


## Preliminary donor-derived insertion daughterboard PCB — 2026-12-19

A first-pass routed insertion-board PCB now lives at `AllTheFish_SP2_Daughterboard.kicad_pcb`. It is derived from pinned SD2SP2 Pro 2.0 inner-board CAD at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, with donor 2×4 male header and edge-finger footprints reconciled to AllTheFish refs J2/J1 and `daughterboard-nets.json`. The exact donor README/BOM part is **Amphenol EconoStik 10129382-908002BLF** (DigiKey 10129382-908002BLF-ND; LCSC C492432). It retains same-numbered 1–8 contact/header paths, contact 2 on the local ground plane and contact 8 as a separate return. No donor microSD socket, OR gate or outer-board circuitry is carried over.

Amphenol drawing 10129382 Rev E recommends a 2.54 mm grid and Ø1.02 ± 0.08 mm finished holes. The copied generic KiCad header footprint's 1.7 mm copper pads, body/courtyard graphics and pin-1 visual treatment are not Amphenol-approved land/housing geometry; the generic 3D model is deliberately omitted. Working board thickness is 1.2 mm with ENIG minimum per donor README. This updates inherited Pro 2.0 1.6 mm CAD metadata to the explicit README order instruction and models a 1.11 mm core with 35 µm copper per side (nominal 1.20 mm before fab tolerances). Verify with the chosen fabricator before release.

This is a preliminary source-derived CAD baseline, **not** a verified copy of the owner's retail SD2SP TF V1.3. It has no physical donor continuity/measurement evidence, no verified Amphenol native STEP model, no cross-vendor mainboard female mating proof, no assembled 3D/DOL-001 clearance result and no production fabrication review. Mainboard side-entry female remains unselected and unassigned; Harwin M20-7920442R remains evaluation-only. Curved/arc reserve remains unallocated. No hardware, fit, timing, power or fabrication qualification is claimed.

Source: [pinned Pro 2.0 PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [donor README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Amphenol drawing 10129382 Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html). Reused source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` and its required notice.


## J2 mating-array datum

J2 pad centres derived from the embedded footprint and +90° placement:
- J2 origin (77.160286, 116.25) mm; J1 edge-contact datum (98.064286, 115.9) mm.
- Header contacts form four columns along board +X and two rows along board −Y. Both pitches are 2.54 mm.
- Pin centres in board coordinates: row y=116.25 mm has pins 1, 3, 5, 7 at x=77.160286, 79.700286, 82.240286, 84.780286 mm; row y=113.71 mm has pins 2, 4, 6, 8 at the same x coordinates.
- Every pin's net and J1-relative offset are stored in `daughterboard_mating_datum` in the machine-readable interface.

This is a 2D CAD datum only. The mainboard female's footprint placement requires the board-to-board 3D transform and the socket's aperture-to-land transform. Neither is frozen.


## Harwin M20-7920442R evaluation land grid

Harwin's M20-792R drawing sheet 3 gives a recommended PCB layout for the 4+4 side-entry receptacle: four pads per row at 2.54 mm pitch, two rows 5.50 mm apart (±0.05 mm), typical pad 1.00 × 2.00 mm. The project library contains a land-pattern-only footprint at `../AllTheFish_SP2.pretty/Harwin_M20-7920442R_LAND_PATTERN_ONLY.kicad_mod`.

The pad centres are stored in a centred local frame: X = −3.81, −1.27, +1.27, +3.81 mm; Y = −2.75 and +2.75 mm. The labels A1–A4/B1–B4 are geometry placeholders, not connector pin numbers. The file has no housing/courtyard or 3D solid and is not assigned to the board. The 5.50 mm PCB pad-row separation must not be confused with the nominal 2.54 mm mating-aperture row pitch.

The candidate remains unselected because Harwin does not publish accepted male-post size tolerance. The Amphenol J2 post is 0.64 ± 0.03 mm TYP; obtain written Harwin approval or complete tolerance-limit mating tests, and import native CAD, before converting the study into an assignable footprint.
