# Schematic-derived split-board interface

**Status:** logical interface baseline only. This is not a physical donor qualification or a selected connector footprint.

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

## 4. Connector selection is deliberately unresolved

Do **not** copy the Pro 2.0 outer J2 socket footprint/BOM as a mating pair. Source audit found:
- Pro 2.0 inner J1 uses an Amphenol 2×4 right-angle male header footprint with 2.54 mm row spacing.
- The named Samtec SSW-DVS female's recommended land pattern has 1.78 mm row spacing.
- Pro 2.0 outer J2 embeds a generic KiCad SMD socket footprint with pad rows 5.04 mm apart.

Those dimensions do not describe a mutually consistent connector pair. The product BOM, manufacturer land pattern and actual outer-board footprint need correction or independent validation. The commercial SD2SP TF V1.3 may use a different connector, so this is not a claim that the owner's donor is defective.

Choose a matched connector pair only after the exact manufacturer drawings establish pin pitch, row spacing, mating axis, insertion depth, mating length, board-to-board gap and retention. Do not use an electrical header/socket as the only mechanical load path unless its specified mated retention and structural support are adequate.

## 5. What remains unverified

The two schematics fix the **logical pin assignment**, not physical continuity. The daughterboard schematic also does not describe its copper trace paths or layer transitions. The following remain unverified: whether V1.3 matches this reference, pin-1's physical location, which face points inward/outward, edge-finger finish/thickness/bevel, connector part numbers, mating orientation, board angle, retention and console clearance.

The curved/arc-shaped SP2-bay feature remains a reserved, unallocated clearance volume. No component, trace, mounting feature or board outline may consume it.

## 6. Public Pro inner-board layout reference

The public first-generation and Pro 2.0 inner-board PCB files provide a passive-insert precedent: two footprints (SP2 edge fingers and a 2×4 right-angle male header), 1:1 contact-to-header paths, 40 track segments and 19 GND stitching vias. They share a 36.5 × 19.0 mm extracted bounding box and component origins. Contact 2 is on the GND plane; contact 8 is a separate routed path. See [daughterboard-reference-layout.md](study/daughterboard-reference-layout.md) and [daughterboard-reference-layout.json](study/daughterboard-reference-layout.json).

The references are not interchangeable mechanical designs: first-generation and Pro 2.0 have different Edge.Cuts primitive counts and GND-zone layer definitions. Both PCB metadata files say 1.6 mm, while the project README recommends 1.2 mm for the inner board. Pro inner-board edge-contact face assignment is mirrored relative to the current AllTheFish V1.2a-derived footprint. Do not import either outline, copper layout, stackup or face orientation into AllTheFish until actual V1.3 evidence resolves these differences.

The study does not copy either donor PCB into AllTheFish and does not qualify the retail V1.3. Connector selection, physical pin-1 orientation, retention, board thickness, bevel and DOL-001 fit remain open. The curved/arc reserve remains unallocated.

## 7. Two-sheet schematic validation snapshot

Exact-code-head board workflow [50554451539](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539) passed on `6c5530dfd92996c302df9c73515cfd21e1e83267`. KiCad checked 33 nets / 143 pins on the mainboard and 8 nets / 16 pins on the daughterboard. Source regression tests verify contact 2 and contact 8 remain separate local daughterboard paths while both connect to mainboard GND. Mainboard ERC reports 0 errors and 2 report-only symbol mismatch warnings (Y1 and microSD J2); daughterboard ERC reports 0 errors and 0 warnings. CI exported both netlists, ERC reports, PDFs and SVG renders. This validates the schematic net contracts only; it does not validate routed copper, connector mating, electrical performance or physical fit.

### Source revisions

- Donor Pro 2.0 inner/outer schematics and PCB: [silverstee1/SD2SP2-Pro at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad).
- AllTheFish schematic/net contract at `31e19262c8b839e87b99ce6a43de5854cbcf1c65`.
- Original SD2SP2 V1.2a netlist at [HelaFaye/SD2SP2 `37001af`](https://github.com/HelaFaye/SD2SP2/blob/37001af/V1.2a/gc_sp2.net).
