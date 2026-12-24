# Schematic-derived split-board interface

**Status:** owner-approved Pro-equivalent working baseline for provisional split-board layout. This remains an assumption, not physical specimen qualification or production sign-off.

**Default unless the owner says otherwise:** V1.3 follows the SD2SP2 Pro two-board architecture. Use Pro 2.0 inner-board geometry/orientation as the layout reference and the Pro README callout of 1.2 mm inner / 2.0 mm outside board thickness. The Pro 2.0 KiCad inner-board metadata's 1.6 mm value is retained as a source conflict, not the active default. Do not hold provisional layout work for caliper/photo confirmation.

The design can progress without photographs or caliper measurements by using the checked-in source schematics to freeze the **provisional pin-number contract**. The KiCad project now has a mainboard sheet and a separate passive daughterboard sheet. Both are schematic-level artifacts; they do not assert physical identity, connector mating, orientation, trace geometry or dimensions.

## 1. Assembly partition

- **Vertical daughterboard:** `schematic/AllTheFish_SP2_Daughterboard.kicad_sch` represents the SP2 edge-finger contacts as J1 and an abstract 2×4 header as J2. `schematic/daughterboard-nets.json` is the separate netlist contract: each J1 contact is connected to the same-numbered J2 pin on its own daughterboard-local net. Contacts 2 and 8 remain separate conductors (SP2_GND_CONTACT_2 and SP2_GND_CONTACT_8); both join GND only at the horizontal mainboard. This is passive logical topology only; it does not specify trace routing or copy the donor's direct-to-microSD circuit and OR-gate logic.
- **Horizontal mainboard:** `schematic/AllTheFish_SP2.kicad_sch` represents the incoming 2×4 receptacle as logical J1, assigned to the Pro BOM Samtec SSW-104-22-F-D-VS-K-TR. Its footprint property uses the exact stock KiCad library ID embedded on Pro outer J2: `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`. No mainboard PCB placement or common two-board assembly transform exists yet.
- **Storage:** the microSD socket remains on the mainboard behind the ESP32-S3 using 4-bit SDMMC, as drawn by AllTheFish. It is not part of the donor daughterboard.
- **Schematic-only connector representation:** `SP2_2x4_LogicalConnector` numbers pins 1/3/5/7 down one side and 2/4/6/8 down the other. This is only an abstract numbering convention; it does not indicate a viewing side, physical pin-1 direction, row spacing or a specific package.

This is a logical partition. The two sheets are checked independently in CI using KiCad-exported netlists. The connector symbols remain pin-number placeholders, but mainboard J1 carries the Pro outer J2 stock KiCad footprint property and daughterboard J2 carries the Pro-derived Amphenol footprint/STEP. No mainboard PCB placement or common assembly transform exists yet.

## 2. Provisional 2×4 pin contract

The SD2SP2 Pro 2.0 inner schematic connects its `P1:1..8` SerialPort pins one-to-one to the same-numbered `J1:1..8` connector pins. AllTheFish's current `nets.json` connects its edge-finger `J1:1..8` to the following mainboard nets and MCU pins. Use the pin numbers as the interconnect contract; do not infer connector orientation from a rendering or assume which face is toward the console.

| 2×4 pin | SP2 contact | Donor schematic name | Mainboard net | Daughterboard-local net | Mainboard function |
|---:|---:|---|---|---|
| 1 | 1 | +3.3 | `SP2_3V3` | `SP2_3V3` | Raw console 3.3 V input to power-entry path |
| 2 | 2 | GND | `GND` | `SP2_GND_CONTACT_2` | Ground return; separate pass-through on daughterboard |
| 3 | 3 | INT | `SP2_INT` | `SP2_INT` | Optional interrupt/sideband; leave pull-up DNP unless electrically justified |
| 4 | 4 | CLK | `SP2_CLK` | `SP2_CLK` | EXI clock to ESP32-S3 GPIO12 / U1 pin 17 |
| 5 | 5 | DO in Pro 2.0 inner symbol; `/DI` in original card-side netlist | `SP2_GC_OUT` | `SP2_GC_OUT` | Console-to-device data; ESP32-S3 GPIO11 / U1 pin 16 |
| 6 | 6 | DI in Pro 2.0 inner symbol; `/DO` in original card-side netlist | `SP2_GC_IN` | `SP2_GC_IN` | Device-to-console data; ESP32-S3 GPIO13 / U1 pin 18 |
| 7 | 7 | CS | `SP2_CS` | `SP2_CS` | EXI chip select to ESP32-S3 GPIO10 / U1 pin 15 |
| 8 | 8 | GND | `GND` | `SP2_GND_CONTACT_8` | Second ground return; separate pass-through on daughterboard |

**Data-direction rule:** contact 5 is driven by the console and received by the ESP32-S3; contact 6 is driven by the ESP32-S3 and received by the console. SD-card-side `DI/DO` naming is reversed relative to console direction, so keep `SP2_GC_OUT` and `SP2_GC_IN` as the AllTheFish net names.

The machine-readable table is [schematic/split-board-interface.json](schematic/split-board-interface.json). Mainboard and daughterboard use separate KiCad netlist contracts (`schematic/nets.json` and `schematic/daughterboard-nets.json`). The mainboard uses GND for both return pins; the passive daughterboard retains separate local pass-through names for contacts 2 and 8. This follows public Pro inner-board CAD, where contact 2 is on the GND zone and contact 8 is its own routed net. Source-level tests protect the eight one-to-one daughterboard paths and mainboard MCU/net mapping; CI also exports each schematic with KiCad and checks both netlists.

## 3. Schematic-derived power and storage boundaries

Contact 1 must carry the **raw** `SP2_3V3` supply to the mainboard power-entry circuit. The AllTheFish schematic then routes it through the provisional D1 TVS and C1 input bypass to the TPS22917DBV switch:
- U2 pin 1 VIN = `SP2_3V3`.
- U2 pin 3 ON = `SP2_3V3` (enabled when console power is present).
- U2 pin 4 CT = `SW_CT`; C2 connects CT to VIN, with value still TBD.
- U2 pin 5 QOD is intentionally not connected, disabling quick output discharge.
- U2 pin 6 VOUT = `+3V3`, the mainboard rail for the ESP32-S3 and microSD circuitry.

This matches TI's TPS22917 DBV pin table and CT-to-VIN guidance. It does not establish that the GameCube SP2 rail can supply the eventual load or inrush. See the [TI datasheet](https://www.ti.com/lit/ds/symlink/tps22917.pdf#page=4).

Pin 3 / `SP2_INT` remains optional. Swiss reports no SP2 EXI interrupt, so the protocol must poll status. AllTheFish has an R6 10 kΩ pull-up marked DNP, to fit only if later measurements/protocol evidence justify it.

The donor's microSD socket wiring and 74AHC1G32 OR-gate arrangement are not part of this split-board design. The AllTheFish mainboard schematic uses the ESP32-S3's 4-bit SDMMC signals to J2.

## 4. Pro-equivalent connector and daughterboard baseline

Use the Pro 2.0 inner board as the default daughterboard layout basis:

- SP2 edge fingers: eight 1.5 × 7.0 mm contacts at 1.0 mm pitch.
- Finger placement/face assignment: Pro 2.0 P1 on B.Cu at 180°; odd pads on B.Cu, even pads on F.Cu.
- Daughterboard connector: right-angle 2×4 **male** header, 2.54 mm pitch along each row and 2.54 mm between rows. The reference pad geometry is 1.7 mm pad / 1.0 mm drill.
- Mainboard connector: Samtec **SSW-104-22-F-D-VS-K-TR**, exact Pro outer J2 BOM MPN. Reuse the source stock KiCad footprint `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`, preserving Pro pad numbering/orientation.
- Inner/daughterboard thickness: 1.2 mm per the Pro README's explicit manufacturing instruction; ENIG minimum. The Pro 2.0 KiCad metadata still says 1.6 mm, and this discrepancy remains in the source record. Use 1.2 mm as the working assumption unless the owner overrides it.
- Horizontal/outside/mainboard thickness baseline: 2.0 mm per the Pro README. This is a working baseline, not a DOL-001 clearance or mechanical retention result.
- Contact 2 connects to the daughterboard ground plane; contact 8 remains an independent routed return to header pin 8. Both meet mainboard GND only after the mating connector.

The selected mainboard female is **Samtec SSW-104-22-F-D-VS-K-TR**, exactly as listed in the pinned SD2SP2 Pro 2.0 BOM beside the Amphenol 10129382-908002BLF right-angle male header. The Pro outer BOM assigns `PinSocket_2x04_P2.54mm_Vertical_SMD` (LCSC C5160819); embedded Pro outer J2 uses `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`. AllTheFish mainboard schematic J1 now uses the same stock KiCad footprint ID. Its embedded source instance has eight 3 × 1 mm SMT pads, 2.54 mm pitch along each row and 5.04 mm centre-to-centre spacing between the SMT solder-land rows. That 5.04 mm land datum is not the socket's 2.54 × 2.54 mm mating-aperture grid. Samtec SSW-DVS Rev A recommends 6.10 mm pad-row centres and 2.54 × 1.27 mm pads. Pro outer J2 uses 5.04 mm row centres and 3 × 1 mm pads. The 8.64 mm callout is outside-edge span; 1.78 mm is centreline-to-inner-pad-edge. This is a known land-pattern variance, not supplier approval. The owner has directed that the Pro footprint and copper remain unchanged; no Samtec written-acceptance request or footprint-change prerequisite is being pursued. Complete ordinary fabricator DFM/solderability and physical mating/retention checks before any fabrication release. Preserve Pro pad numbering/orientation.

The Pro inner BOM lists Amphenol **10129382-908002BLF**, and the inner PCB embeds the corresponding right-angle male-header footprint. AllTheFish retains that Pro-derived copper/pad geometry and adds the supplier-distributed STEP model to the J2 footprint.

Samtec SSW is vertical-SMT/top-entry. The pinned Pro topology places the daughterboard upright and the mainboard horizontally; the Amphenol right-angle posts therefore enter the Samtec sockets normal to the horizontal mainboard. The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected `SSW-104-22-F-D-VS-K-TR` has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. This defines the female numbering in the manufacturer drawing view only; it does not orient the generic KiCad STEP model or establish mating pin correspondence to the Amphenol male. Preserve the exact Pro outer J2 pad numbering/orientation as the PCB source reference. The Pro outer J2 3D model is generic KiCad VRML, not an exact Samtec vendor STEP solid.

The temporary 6.10 mm / 2.54 × 1.27 mm project-only Samtec footprint matched the manufacturer's SSW-DVS Rev A recommended pattern. It was removed from active use solely to follow the owner's Pro-footprint reuse instruction, not because its dimensions were a drawing misread. Pro outer J2 is a known mismatch; Samtec SSW-DVS Rev A recommends 6.10 mm pad-row centres and 2.54 × 1.27 mm pads. Pro outer J2 uses 5.04 mm row centres and 3 × 1 mm pads. The 8.64 mm callout is outside-edge span; 1.78 mm is centreline-to-inner-pad-edge. This is a known land-pattern variance, not supplier approval. The owner has directed that the Pro footprint and copper remain unchanged; no Samtec written-acceptance request or footprint-change prerequisite is being pursued. Complete ordinary fabricator DFM/solderability and physical mating/retention checks before any fabrication release.

No mainboard PCB placement or common two-board 3D assembly exists yet. Verify the common pin-1 transform, insertion depth, physical mating, contact resistance/force/cycles, independent structural retention, DOL-001 clearance and reserved curved/arc envelope before fabrication. The BOM pair is the required design baseline, not a claim of physical qualification.

Sources: [pinned SD2SP2 Pro 2.0 repository](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b), [Samtec product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k), [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-xx-xx-x-xx-mkt.pdf), [Amphenol Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf). [Pro assembly photograph]( https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/assembly.jpeg ), [Pro installed side view]( https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Assets/side.jpg ), [Pro outer-board STEP reference]( https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/Kicad/Outer/Gamecube_SD2SP2PRO-Gamecube_SD2SP2PRO.step ). The photo/side view establish qualitative topology only; the STEP is the outer board, not the complete two-board assembly. They do not establish AllTheFish dimensions or physical qualification.

## 5. Assumption scope and remaining release gates

The owner has directed that the retail SD2SP TF V1.3 be treated as Pro-equivalent unless they say otherwise. For routine design work, use the Pro two-board topology and Pro 2.0 inner-board geometry as the default rather than reopening the V1.3 identity question. The assumption does not turn seller listings or public CAD into measurements of the specimen.

Still open before production release: SP2 rail/inrush margin; real EXI output timing and bus contention; RF performance; common 3D connector pose/pin-1 alignment, accepted-post tolerance, engagement/contact performance and independent structural retention; DOL-001 clearance including the reserved curved/arc volume; full power/reset behavior; and EXI/Swiss integration. The curved/arc region remains unallocated. QEMU and schematic CI results are not physical qualification.

## 7. Two-sheet schematic validation snapshot

Exact-code-head board workflow [50554451539](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539) passed on `6c5530dfd92996c302df9c73515cfd21e1e83267`. KiCad checked 33 nets / 143 pins on the mainboard and 8 nets / 16 pins on the daughterboard. Source regression tests verify contact 2 and contact 8 remain separate local daughterboard paths while both connect to mainboard GND. Mainboard ERC reports 0 errors and 2 report-only symbol mismatch warnings (Y1 and microSD J2); daughterboard ERC reports 0 errors and 0 warnings. CI exported both netlists, ERC reports, PDFs and SVG renders. This validates the schematic net contracts only; it does not validate routed copper, connector mating, electrical performance or physical fit.

### Source revisions

- Donor Pro 2.0 inner/outer schematics and PCB: [silverstee1/SD2SP2-Pro at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad).
- AllTheFish schematic/net contract at `31e19262c8b839e87b99ce6a43de5854cbcf1c65`.
- Original SD2SP2 V1.2a netlist at [HelaFaye/SD2SP2 `37001af`](https://github.com/HelaFaye/SD2SP2/blob/37001af/V1.2a/gc_sp2.net).


## Connector gender clarified by owner — 2026-12-19

The horizontal mainboard carries the Pro BOM's Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female 2×4 socket and reuses Pro outer J2's stock KiCad footprint `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`; the vertical daughterboard carries the Pro BOM's Amphenol 10129382-908002BLF right-angle male 2×4. Mainboard PCB placement and the common 3D transform remain open.


## Preliminary donor-derived insertion daughterboard PCB — 2026-12-19

A first-pass routed insertion-board PCB now lives at `AllTheFish_SP2_Daughterboard.kicad_pcb`. It is derived from pinned SD2SP2 Pro 2.0 inner-board CAD at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, with donor 2×4 male header and edge-finger footprints reconciled to AllTheFish refs J2/J1 and `daughterboard-nets.json`. The exact donor README/BOM part is **Amphenol EconoStik 10129382-908002BLF** (DigiKey 10129382-908002BLF-ND; LCSC C492432). It retains same-numbered 1–8 contact/header paths, contact 2 on the local ground plane and contact 8 as a separate return. No donor microSD socket, OR gate or outer-board circuitry is carried over.

Amphenol drawing 10129382 Rev E recommends a 2.54 mm grid and Ø1.02 ± 0.08 mm finished holes. The copied generic KiCad header footprint's 1.7 mm copper pads, body/courtyard graphics and pin-1 visual treatment are not Amphenol-approved land/housing geometry; the generic 3D model is deliberately omitted. Working board thickness is 1.2 mm with ENIG minimum per donor README. This updates inherited Pro 2.0 1.6 mm CAD metadata to the explicit README order instruction and models a 1.11 mm core with 35 µm copper per side (nominal 1.20 mm before fab tolerances). Verify with the chosen fabricator before release.

The Pro BOM Samtec female part and Pro stock KiCad footprint are selected/assigned at schematic level; no mainboard PCB placement or exact Samtec vendor STEP model exists.

Source: [pinned Pro 2.0 PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [donor README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Amphenol drawing 10129382 Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html). Reused source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` and its required notice.


## Amphenol pin-size tolerance clarification — drawing Rev E

The 10129382 Rev E drawing shows both the inch callout `.025 ± .001 in SQ` and its printed metric callout `0.64 ± 0.03 mm TYP`. The machine-readable interface now treats the explicit metric drawing interval as **0.61–0.67 mm** and keeps the inch-converted range **0.6096–0.6604 mm** as a separate reference. The rounded unit equivalents are not numerically identical; do not silently substitute one for the other. The selected provisional board footprint is unchanged. Samtec's reviewed documentation does not publish a verified accepted-pin tolerance range for the Amphenol cross-vendor pair, so mating remains unqualified pending written supplier approval or tolerance-limit testing.


## J2 male-header mating datum — 2026-12-19

The provisional J2 part is Amphenol EconoStik `10129382-908002BLF` (8-position, double-row, right-angle through-hole; -002 variant). Rev E specifies a 2.54 mm contact grid, recommended Ø1.02 ± 0.08 mm finished holes, 0.64 ± 0.03 mm TYP square posts, 5.84 ± 0.20 mm mating projection, 2.29 ± 0.25 mm solder tails, 1.52 mm bend dimension and 4.83 mm body width. DIM U varies with position count and is not numerically assigned to the 8-position part in the drawing; note 6 limits family OAL to 25.4 mm. The drawing also states 0.9 kg minimum pin retention in either direction before reflow; this is not a mating-pair withdrawal force or board-level retention rating.

Machine-readable J2 pin centres are now recorded in `schematic/split-board-interface.json` as `daughterboard_mating_datum`. J2 is placed at (77.160286, 116.25) mm at +90°; J1 edge-finger datum is (98.064286, 115.9) mm at 180°. Applying the KiCad transform places the 2×4 pad array at 2.54 mm pitch on both axes. Each pin centre is recorded in PCB XY and relative to J1, with its net. This defines the daughterboard pin array for future female placement; it is not a 3D mating pose.

The Pro stock Samtec footprint is selected and assigned to the mainboard schematic;

Sources: [Amphenol 10129382 Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html), [DigiKey CAD models page](https://www.digikey.com/en/models/7916132).


## Superseded connector alternative study

Harwin M20-7920442R, E-tec BS2-008-R390-55 and Würth WR-PHD alternatives were superseded by the owner's explicit instruction to use the exact SD2SP2 Pro 2.0 BOM connector pair and stock footprint assignments. They remain historical only, not active design alternatives.
