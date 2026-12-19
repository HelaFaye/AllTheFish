# Schematic-derived split-board interface

**Status:** logical interface baseline only. This is not a physical donor qualification or a selected connector footprint.

The design can progress without photographs or caliper measurements by using the checked-in donor and AllTheFish schematics to freeze the **provisional pin-number contract**. Physical identity, connector mating, orientation and dimensions remain explicit open items.

## 1. Assembly partition

- **Vertical daughterboard:** retain the SP2 insertion fingers and make a one-to-one pass-through from edge contact 1–8 to the same-numbered pin on the 2×4 right-angle male header. Treat this board as passive copper only; discard the donor's direct-to-microSD circuit and OR-gate logic.
- **Horizontal mainboard:** use a matched 2×4 female receptacle as the incoming interface. Route its pins to the AllTheFish nets below. The exact connector family, footprint, mating axis, pin-1 orientation and retention strategy are not yet selected.
- **Storage:** the microSD socket remains on the mainboard behind the ESP32-S3 using 4-bit SDMMC, as drawn by AllTheFish. It is not part of the donor daughterboard.

This is a logical partition. The new mainboard receptacle part, package, orientation and mechanical support have not been selected.

## 2. Provisional 2×4 pin contract

The SD2SP2 Pro 2.0 inner schematic connects its `P1:1..8` SerialPort pins one-to-one to the same-numbered `J1:1..8` connector pins. AllTheFish's current `nets.json` connects its edge-finger `J1:1..8` to the following mainboard nets and MCU pins. Use the pin numbers as the interconnect contract; do not infer connector orientation from a rendering or assume which face is toward the console.

| 2×4 pin | SP2 contact | Donor schematic name | AllTheFish net | Mainboard function |
|---:|---:|---|---|---|
| 1 | 1 | +3.3 | `SP2_3V3` | Raw console 3.3 V input to power-entry path |
| 2 | 2 | GND | `GND` | Ground return |
| 3 | 3 | INT | `SP2_INT` | Optional interrupt/sideband; leave pull-up DNP unless electrically justified |
| 4 | 4 | CLK | `SP2_CLK` | EXI clock to ESP32-S3 GPIO12 / U1 pin 17 |
| 5 | 5 | DO in Pro 2.0 inner symbol; `/DI` in original card-side netlist | `SP2_GC_OUT` | Console-to-device data; ESP32-S3 GPIO11 / U1 pin 16 |
| 6 | 6 | DI in Pro 2.0 inner symbol; `/DO` in original card-side netlist | `SP2_GC_IN` | Device-to-console data; ESP32-S3 GPIO13 / U1 pin 18 |
| 7 | 7 | CS | `SP2_CS` | EXI chip select to ESP32-S3 GPIO10 / U1 pin 15 |
| 8 | 8 | GND | `GND` | Second ground return |

**Data-direction rule:** contact 5 is driven by the console and received by the ESP32-S3; contact 6 is driven by the ESP32-S3 and received by the console. SD-card-side `DI/DO` naming is reversed relative to console direction, so keep `SP2_GC_OUT` and `SP2_GC_IN` as the AllTheFish net names.

The complete machine-readable table is [schematic/split-board-interface.json](schematic/split-board-interface.json). The companion schematic regression test is intended to verify the current AllTheFish net table still assigns these contact numbers and ESP32-S3 pins correctly.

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

The schematic fixes the **logical pin assignment**, not physical continuity. The following remain unverified without inspecting the unit: whether V1.3 matches this reference, pin-1's physical location, which face points inward/outward, edge-finger finish/thickness/bevel, connector part numbers, mating orientation, board angle, retention and console clearance.

The curved/arc-shaped SP2-bay feature remains a reserved, unallocated clearance volume. No component, trace, mounting feature or board outline may consume it.

### Source revisions

- Donor Pro 2.0 inner/outer schematics and PCB: [silverstee1/SD2SP2-Pro at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad).
- AllTheFish schematic/net contract at `31e19262c8b839e87b99ce6a43de5854cbcf1c65`.
- Original SD2SP2 V1.2a netlist at [HelaFaye/SD2SP2 `37001af`](https://github.com/HelaFaye/SD2SP2/blob/37001af/V1.2a/gc_sp2.net).
