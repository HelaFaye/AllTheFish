# Schematic-derived split-board interface

**Status:** owner-approved Pro-equivalent working baseline for provisional split-board layout. This remains an assumption, not physical specimen qualification or production sign-off.

**Default unless the owner says otherwise:** V1.3 follows the SD2SP2 Pro two-board architecture. Use Pro 2.0 inner-board geometry/orientation as the layout reference and the Pro README callout of 1.2 mm inner / 2.0 mm outside board thickness. The Pro 2.0 KiCad inner-board metadata's 1.6 mm value is retained as a source conflict, not the active default. Do not hold provisional layout work for caliper/photo confirmation.

The design can progress without photographs or caliper measurements by using the checked-in source schematics to freeze the **provisional pin-number contract**. The KiCad project now has a mainboard sheet and a separate passive daughterboard sheet. Both are schematic-level artifacts; they do not assert physical identity, connector mating, orientation, trace geometry or dimensions.

## 1. Assembly partition

- **Vertical daughterboard:** `schematic/AllTheFish_SP2_Daughterboard.kicad_sch` represents the SP2 edge-finger contacts as J1 and an abstract 2×4 header as J2. `schematic/daughterboard-nets.json` is the separate netlist contract: each J1 contact is connected to the same-numbered J2 pin on its own daughterboard-local net. Contacts 2 and 8 remain separate conductors (SP2_GND_CONTACT_2 and SP2_GND_CONTACT_8); both join GND only at the horizontal mainboard. This is passive logical topology only; it does not specify trace routing or copy the donor's direct-to-microSD circuit and OR-gate logic.
- **Horizontal mainboard:** `schematic/AllTheFish_SP2.kicad_sch` represents the incoming 2×4 receptacle as abstract J1. Its pin numbers connect to the AllTheFish nets below. The physical connector family, footprint, pitch, mating axis, pin-1 orientation and retention strategy remain unselected.
- **Storage:** the microSD socket remains on the mainboard behind the ESP32-S3 using 4-bit SDMMC, as drawn by AllTheFish. It is not part of the donor daughterboard.
- **Schematic-only connector representation:** `SP2_2x4_LogicalConnector` numbers pins 1/3/5/7 down one side and 2/4/6/8 down the other. This is only an abstract numbering convention; it does not indicate a viewing side, physical pin-1 direction, row spacing or a specific package.

This is a logical partition. The two sheets are checked independently in CI using KiCad-exported netlists. The mainboard and daughterboard connector symbols are pin-number placeholders with no physical footprints; no package, mating geometry or mechanical support has been selected.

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
- Mainboard connector: 2×4 **female** headers that receive the daughterboard's male header. Gender and board assignment are fixed by owner direction; the exact female series/part, entry orientation, land pattern and footprint remain to be selected.
- Inner/daughterboard thickness: 1.2 mm per the Pro README's explicit manufacturing instruction; ENIG minimum. The Pro 2.0 KiCad metadata still says 1.6 mm, and this discrepancy remains in the source record. Use 1.2 mm as the working assumption unless the owner overrides it.
- Horizontal/outside/mainboard thickness baseline: 2.0 mm per the Pro README. This is a working baseline, not a DOL-001 clearance or mechanical retention result.
- Contact 2 connects to the daughterboard ground plane; contact 8 remains an independent routed return to header pin 8. Both meet mainboard GND only after the mating connector.

The strongest current manufacturer-documented form-factor candidate is Harwin M20-7920442R: 4+4 (eight-contact), double-row, right-angle horizontal SMT female; the product page explicitly specifies side-entry, 2.54 mm contact pitch and a 0.64 mm square mating pin. Its recommended PCB pattern uses 5.50 mm row separation (2.54 mm pitch along each row, 2.00 × 1.00 mm typical pads); its height above PCB is 5.00 mm and product envelope is 10.41 × 15.40 × 5.00 mm. The drawing states 1.96 N maximum insertion force per contact, 0.29 N minimum withdrawal force per contact and 300 mating operations for the gold-contact version. The separate 7.84 N series contact-retention figure is contact-to-housing retention, not mated-pair withdrawal force. Harwin does not publish the full accepted male-pin tolerance range; the Amphenol 0.025 ± 0.001 in post may therefore exceed the 0.64 mm nominal/reference. This is the first part to evaluate, not an approved or selected Amphenol mate. Obtain written Harwin confirmation or test actual tolerance-limit posts, import the native CAD, check board clearance and insertion depth, and provide independent mechanical support. Do not reuse the Pro 2.0 generic J2 footprint (5.04 mm row spacing); use Harwin's 5.50 mm manufacturer land pattern.

The mainboard female must be a **side-entry** 2×4 receptacle because the horizontal mainboard receives the right-angle male posts projecting from the perpendicular vertical daughterboard. The leading dimensional candidate is E-tec BS2-008-R390-55: 2.54 mm dual-row SMT side-entry, eight contacts, gold plating, dual-beam contact with pin stop, and a manufacturer-stated acceptance of 0.64 mm square pins. Amphenol's 10129382-908002BLF male post drawing specifies 0.025 ± 0.001 in square (0.64 ± 0.03 mm typical), approximately 0.6096–0.6604 mm from the inch callout. E-tec does not publish the allowable socket-pin tolerance range in its side-entry sheet. The nominal sizes are close, but the male's indicated upper dimension exceeds E-tec's 0.64 mm reference; tolerance compatibility is unresolved and may disqualify this pair unless E-tec confirms it or measured mating tests prove it. Both publish a 2.54 × 2.54 mm nominal grid. The E-tec dual-row footprint is not a 2.54 mm × 2.54 mm through-hole pattern: its SMT pad rows are 13.00 mm apart, with 2.54 mm pitch along each row; dual-row body height is 6.10 mm above the PCB. Reserve and verify that footprint/body envelope. This is a **candidate only**, not manufacturer-approved Amphenol/E-tec mating or physical qualification. A parallel alternative is Würth Elektronik WR-PHD 610108249221: its official drawing shows a double-row right-angle SMT socket header with horizontal side-entry mating, an 8-position configuration, 2.54 mm contact pitch, 1.40 mm mounting holes, and 8.50 ± 0.20 mm housing height; its catalogue provides STEP/IGES CAD. The Würth datasheet does not publish the accepted male square-pin size/tolerance, and its 0.64 × 0.4 ± 0.08 profile callout must not be treated as a mating aperture specification. Obtain written Würth approval or test the Amphenol post tolerance before treating it as a candidate pair. The Pro BOM's Samtec SSW-104-22-F-D-VS-K-TR is vertical/top-entry; the SSW -D-RA form bends tails but keeps top-facing socket apertures, so neither is a demonstrated side-entry match. The Pro 2.0 generic outer J2 footprint has 5.04 mm pad-row spacing and must not be reused. Keep the exact female part/footprint unset pending order-code confirmation, native CAD, stack/clearance, engagement-depth and cross-vendor mating tests. Add an independent structural load path so board insertion/extraction forces are not carried only by SMT pads or solder joints. Connector gender remains fixed by owner direction. A second mechanical comparison should import Würth's official STEP model and check its two 1.40 mm mounting holes, housing height, board edge, 2×4 mating alignment and retention features against the same assembly envelope; no Würth footprint is selected. A first-pass pad/courtyard overlay at the Pro 2.0 outer J2 center finds a 0.433 mm × 3.400 mm overlap with adjacent U1's courtyard if the E-tec 13 mm pad-row axis follows the old J2 axis. Rotating the pad-row axis 90° avoids U1 with 1.317 mm X clearance and leaves 3.820 mm to the source board's straight upper edge, but the daughterboard pin-array transform and side-entry body envelope still need an assembly check. This is not placement DRC. The E-tec series page lists a 3D/IGES/STEP column without a visible downloadable model for this product; request native CAD.

## 5. Assumption scope and remaining release gates

The owner has directed that the retail SD2SP TF V1.3 be treated as Pro-equivalent unless they say otherwise. For routine design work, use the Pro two-board topology and Pro 2.0 inner-board geometry as the default rather than reopening the V1.3 identity question. The assumption does not turn seller listings or public CAD into measurements of the specimen.

Still open before production release: SP2 rail/inrush margin; real EXI output timing and bus contention; RF performance; exact mainboard female 2×4 part/footprint, mating stack and structural retention; DOL-001 assembly clearance including the reserved curved/arc volume; full power/reset behavior; and EXI/Swiss integration. The curved/arc region remains unallocated. QEMU and schematic CI results are not physical qualification.

## 7. Two-sheet schematic validation snapshot

Exact-code-head board workflow [50554451539](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539) passed on `6c5530dfd92996c302df9c73515cfd21e1e83267`. KiCad checked 33 nets / 143 pins on the mainboard and 8 nets / 16 pins on the daughterboard. Source regression tests verify contact 2 and contact 8 remain separate local daughterboard paths while both connect to mainboard GND. Mainboard ERC reports 0 errors and 2 report-only symbol mismatch warnings (Y1 and microSD J2); daughterboard ERC reports 0 errors and 0 warnings. CI exported both netlists, ERC reports, PDFs and SVG renders. This validates the schematic net contracts only; it does not validate routed copper, connector mating, electrical performance or physical fit.

### Source revisions

- Donor Pro 2.0 inner/outer schematics and PCB: [silverstee1/SD2SP2-Pro at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad).
- AllTheFish schematic/net contract at `31e19262c8b839e87b99ce6a43de5854cbcf1c65`.
- Original SD2SP2 V1.2a netlist at [HelaFaye/SD2SP2 `37001af`](https://github.com/HelaFaye/SD2SP2/blob/37001af/V1.2a/gc_sp2.net).


## Connector gender clarified by owner — 2026-12-19

The horizontal mainboard carries **female 2×4 headers**; the vertical connector/daughterboard carries the **male right-angle 2×4 header**. This mating direction is fixed. Remaining selection is the exact female part, footprint, board-entry orientation, land pattern, mating stack and retention. Do not describe gender or board assignment as undecided, and do not use the mismatched Pro 2.0 outer J2/Samtec combination.


## Preliminary donor-derived insertion daughterboard PCB — 2026-12-19

A first-pass routed insertion-board PCB now lives at `AllTheFish_SP2_Daughterboard.kicad_pcb`. It is derived from pinned SD2SP2 Pro 2.0 inner-board CAD at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, with donor 2×4 male header and edge-finger footprints reconciled to AllTheFish refs J2/J1 and `daughterboard-nets.json`. The exact donor README/BOM part is **Amphenol EconoStik 10129382-908002BLF** (DigiKey 10129382-908002BLF-ND; LCSC C492432). It retains same-numbered 1–8 contact/header paths, contact 2 on the local ground plane and contact 8 as a separate return. No donor microSD socket, OR gate or outer-board circuitry is carried over.

Amphenol drawing 10129382 Rev E recommends a 2.54 mm grid and Ø1.02 ± 0.08 mm finished holes. The copied generic KiCad header footprint's 1.7 mm copper pads, body/courtyard graphics and pin-1 visual treatment are not Amphenol-approved land/housing geometry; the generic 3D model is deliberately omitted. Working board thickness is 1.2 mm with ENIG minimum per donor README. This updates inherited Pro 2.0 1.6 mm CAD metadata to the explicit README order instruction and models a 1.11 mm core with 35 µm copper per side (nominal 1.20 mm before fab tolerances). Verify with the chosen fabricator before release.

This is a preliminary source-derived CAD baseline, **not** a verified copy of the owner's retail SD2SP TF V1.3. It has no physical donor continuity/measurement evidence, no verified Amphenol native STEP model, no cross-vendor mainboard female mating proof, no assembled 3D/DOL-001 clearance result and no production fabrication review. Mainboard side-entry female remains unselected and unassigned; Harwin M20-7920442R remains evaluation-only. Curved/arc reserve remains unallocated. No hardware, fit, timing, power or fabrication qualification is claimed.

Source: [pinned Pro 2.0 PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [donor README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Amphenol drawing 10129382 Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html). Reused source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` and its required notice.


## Amphenol pin-size tolerance clarification — drawing Rev E

The 10129382 Rev E drawing shows both the inch callout `.025 ± .001 in SQ` and its printed metric callout `0.64 ± 0.03 mm TYP`. The machine-readable interface now treats the explicit metric drawing interval as **0.61–0.67 mm** and keeps the inch-converted range **0.6096–0.6604 mm** as a separate reference. The rounded unit equivalents are not numerically identical; do not silently substitute one for the other. The selected provisional board footprint is unchanged. No female candidate publishes a verified accepted-pin tolerance range, so cross-vendor mating remains unqualified pending written supplier approval or tolerance-limit testing.


## J2 male-header mating datum — 2026-12-19

The provisional J2 part is Amphenol EconoStik `10129382-908002BLF` (8-position, double-row, right-angle through-hole; -002 variant). Rev E specifies a 2.54 mm contact grid, recommended Ø1.02 ± 0.08 mm finished holes, 0.64 ± 0.03 mm TYP square posts, 5.84 ± 0.20 mm mating projection, 2.29 ± 0.25 mm solder tails, 1.52 mm bend dimension and 4.83 mm body width. DIM U varies with position count and is not numerically assigned to the 8-position part in the drawing; note 6 limits family OAL to 25.4 mm. The drawing also states 0.9 kg minimum pin retention in either direction before reflow; this is not a mating-pair withdrawal force or board-level retention rating.

Machine-readable J2 pin centres are now recorded in `schematic/split-board-interface.json` as `daughterboard_mating_datum`. J2 is placed at (77.160286, 116.25) mm at +90°; J1 edge-finger datum is (98.064286, 115.9) mm at 180°. Applying the KiCad transform places the 2×4 pad array at 2.54 mm pitch on both axes. Each pin centre is recorded in PCB XY and relative to J1, with its net. This defines the daughterboard pin array for future female placement; it is not a 3D mating pose.

The exact Amphenol product page lists native STP, PRT and IGES models but requires sign-in. The linked DigiKey/SnapMagic ZIP download URLs could not be retrieved into this environment, so no manufacturer solid has been imported. The local 1.7 mm copper lands and body/courtyard outlines remain generic donor-derived KiCad geometry, not an Amphenol-qualified land pattern or housing envelope. Keep the female mainboard aperture/land pattern unselected until the native model, accepted post tolerance and common 3D assembly transform are available. Do not derive mainboard XY placement directly from the J1-relative coordinates without an assembly transform.

Sources: [Amphenol 10129382 Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html), [DigiKey CAD models page](https://www.digikey.com/en/models/7916132).


## Harwin M20-7920442R land-pattern-only evaluation

A project-library artifact now captures only the manufacturer's recommended SMT land pattern for the first side-entry form-factor candidate, Harwin M20-7920442R:

`AllTheFish_SP2.pretty/Harwin_M20-7920442R_LAND_PATTERN_ONLY.kicad_mod`

From Harwin drawing M20-792R, sheet 3, the pattern is four contacts per row at 2.54 mm pitch, two rows separated by 5.50 mm (±0.05 mm), using typical 1.00 × 2.00 mm pads. The local coordinates are centred: X = −3.81, −1.27, +1.27, +3.81 mm; Y = −2.75 and +2.75 mm. The 5.50 mm PCB pad-row separation is not the same as the nominal 2.54 mm mating-aperture row pitch.

This is deliberately a **land-pattern-only study footprint**. It contains eight pads with geometric placeholder labels A1–A4/B1–B4, not electrical connector pin numbers. It has no housing outline, courtyard, 3D model, confirmed aperture-to-pad mapping or pin-1 viewing orientation. It is not assigned to the mainboard schematic, not placed on the mainboard PCB, and does not mean Harwin has been selected. The interface keeps `footprint_assigned=false` and `physical_part_selected=false`.

Harwin specifies a 0.64 mm square mating pin, but does not publish the accepted pin-size tolerance range. Amphenol Rev E gives 0.64 ± 0.03 mm TYP for J2, so nominal similarity does not establish the cross-vendor fit. Obtain written Harwin approval or tolerance-limit mating tests; import the full native CAD; confirm pin numbering, insertion depth, contact force/resistance/cycles, body clearance and a separate mechanical retention path before assigning a connector footprint or making a two-board assembly claim.

Sources: [Harwin M20-7920442R product page](https://www.harwin.com/products/M20-7920442R), [Harwin M20-792R technical drawing / datasheet](https://content.harwin.com/asset/329b33e0-c659-44bb-96f0-1d1a2178afd8/DRG-02614-Technical-Drawing-Datasheet-M20-792R-pdf.pdf), [Amphenol 10129382 Rev E drawing](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf).
