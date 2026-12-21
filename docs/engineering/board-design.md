# AllTheFish SP2 board — design record

**Started:** 2026-12-15
**Status:** preliminary logical schematics and a legacy single-board V1.2a mechanical envelope exist; no production split-board layout exists. Owner-approved Pro-equivalent daughterboard geometry/layout work may proceed. Production PCB release and ordering remain blocked by G5–G8 in [PLAN.md](PLAN.md).
**KiCad sources:** [`hardware/sp2-board/`](../../hardware/sp2-board/README.md)

This records the board's design decisions, what each rests on, and what must be measured before
they can be trusted. Facts carry their source. Proposals, estimates and open questions are labelled
as such.

## 1. Decisions (the owner's, 2026-12-15)

| # | Decision | Basis |
|---|---|---|
| D1 | **Architecture: the ESP32-S3 is the only device on SP2.** The microSD card sits behind it on its own 4-bit SDMMC bus, and storage and Wi-Fi BBA traffic share SP2 through a framed command protocol. | The supplied handoff *"Unified ESP32-S3 SD Storage & Wireless BBA Bridge via GameCube Serial Port 2 (SP2)"* (PDF, received 2026-12-15; §1, §3, §4). |
| D2 | **A bare ESP32-S3FH4R2 chip with a chip antenna** (revised the same day from an ESP32-S3-MINI-1-N4R2 module, which cannot fit in D3's outline). | The same chip as the HW-747 prototype: QFN56 7 × 7 mm, 4 MB flash and 2 MB PSRAM in the package, so the prototype's pin work carries over. The module was 15.4 × 20.5 mm (datasheet v1.7); the largest free area in D3's outline is about 20.75 × 12.5 mm (§3.2), so neither the MINI-1 nor the 15.4 × 15.4 mm MINI-1U fits. |
| D3 | **Legacy single-board V1.2a envelope and face rules only; not the active split-board outline or daughterboard pad-face convention.** Retain its SD2SP2-derived edge-finger/slot geometry as the historic connector-envelope source. It is 36.5 × 19.5 mm and 1.2 mm in the V1.2a source; F was the inside face, B the outside face, and its single-board placement used odd F.Cu/even B.Cu contacts. | Original owner direction, 2026-12-15, for the earlier single-board concept. Those measurements remain facts about the V1.2a source. The current two-board architecture uses the Pro 2.0 inner-board reference as specified by D4; do not apply D3's face assignment to the new daughterboard. |
| D4 | **Unless the owner says otherwise, treat retail SD2SP TF V1.3 as SD2SP2 Pro-equivalent.** Use Pro 2.0 inner-board geometry/face assignment as the vertical daughterboard baseline and Pro README's 1.2 mm inner / 2.0 mm outer instructions with ENIG minimum. | Owner direction; preserve exact Pro BOM components and stock footprint/model assignments before considering substitutes. Keep Pro's 1.6 mm CAD metadata as a documented discrepancy against README order instructions. |
| D5 | **Connector gender, board assignment and exact Pro BOM MPNs are fixed: Amphenol 10129382-908002BLF right-angle male on vertical daughterboard; Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female on horizontal mainboard.** | Reuse the exact Pro inner J1 male-header footprint/pad layout and Pro outer J2 stock footprint ID `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`; retain Pro pin numbering/orientation. Do not invent a custom female land pattern or select alternate vendors. 3D transform, engagement, contact performance, retention and physical mating remain open. |

### What D1 changes

- **It replaces the earlier direction** of an SD2SP2-style card directly on SP2 plus a control
  sideband. For this board, the SD-safe sideband problem ([initial-audit.md](initial-audit.md)
  §4.2, gate G5) is no longer on the critical path: no SD card is on SP2, so no SP2 traffic can
  reach a card's command parser. G5 is redefined in PLAN.md.
- **Stock Swiss will not see the board as an SD2SP2.** It needs a Swiss fork with a device handler
  for this protocol (handoff §5). Until that exists, the board is not a drop-in SD2SP2
  replacement.
- **SP2's INT contact becomes the ESP32-S3's,** where SD2SP2 ties it to the card's DAT2. Swiss
  gives SP2 no interrupt (§3), so it's an optional handshake, and the protocol has to poll.
- **The hard parts move to the ESP32-S3:** it must drive the console's input line correctly as an
  SPI slave at the EXI clock, and turn commands round between phases (§5).

### What D2 changes

- **No module certification.** The radio's matching network, crystal and antenna are this board's
  own design. Its RF performance and any regulatory compliance must be established for the board
  itself.
- **RF design work:**
  - a 40 MHz crystal;
  - the RF matching network;
  - the chip antenna, its feed and its ground clearance;
  - decoupling, following Espressif's *ESP32-S3 Hardware Design Guidelines* (not yet reviewed
    here).
  The HW-747 is a working FH4R2 board to compare against.
- **The antenna's surroundings are the open risk.** It has to sit somewhere on this small board,
  close to the microSD socket's metal shell, with the console's interior on the inside face. Its
  range there is unknown until a board is measured in a console.

## 2. What is still needed from the console

D3 settles the outline. Still open, best measured on a DOL-001 with an SD2SP2 V1.2a fitted:

1. **The tallest part the inside face can carry.** SD2SP2's socket is known to fit; anything taller
   than it needs the clearance measured.
2. **Metal near the board:** shields and chassis on the inside-face side, and their distance from
   where the antenna would go.
3. **Which way the finger's faces point,** confirmed against the physical connector. V1.2a's
   silkscreen says F faces inside; checking it on a console closes that gate item.

### Two-board assembly direction and reserved bay clearance (owner direction, 2026-12-19)

The intended physical assembly is **two separate PCBs at a right angle**:

- The thin SP2 insertion/daughterboard carries the SD2SP2-derived edge-finger contacts and stands vertically in the GameCube SP2 connector.
- The main electronics PCB sits horizontally in the console bay, perpendicular to the insertion board. It carries the ESP32-S3, microSD/SDMMC, RF, power and supporting circuitry.
- The Pro 2.0 BOM pair is now specified: Amphenol 10129382-908002BLF right-angle male on the vertical daughterboard and Samtec SSW-104-22-F-D-VS-K-TR top-entry female on the horizontal mainboard. Mainboard J1 uses the same stock footprint ID as Pro outer J2 (`Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`). Common 3D assembly, pin-1 transform, insertion depth, loading and independent retention still require review before placement or fabrication.

**Reserved curved clearance:** preserve the arc-shaped feature and its adjacent clearance volume around the SP2 bay/assembly as an unallocated future-use region. Do not consume it with components, routing, mounting features or a revised board outline merely because it appears empty. Its exact origin, radius, extent and height have not been dimensioned against a physical DOL-001; keep it as a provisional reserved envelope until measured. No future component or function is assumed.

**Donor hardware in hand (owner identification, 2026-12-19):** the owner identifies the physical adapter as `SD2SP TF V1.3`. Current product listings associate this naming/version with an SD2SP2 Pro V1.3 / Bitfunx-style two-board adapter, not the single-board SD2SP2 Nano. Matching photos show a vertical SP2 insertion board joined to a horizontal microSD carrier. Treat this as the likely donor identity until the actual specimen is inspected and photographed; seller naming is not a manufacturing revision guarantee.

**Reference precedence:** retain the original AllTheFish circuit architecture and SD2SP2-derived contact geometry. Under the owner's Pro-equivalence instruction, use the Pro 2.0 inner-board CAD as the default vertical-daughterboard layout reference unless the owner says otherwise. Prefer exact parts and footprint/model assignments already present in the Pro BOM/CAD. Use the exact Amphenol 10129382-908002BLF male and Samtec SSW-104-22-F-D-VS-K-TR female, plus the Pro stock footprint IDs and pad-numbering orientation. Apply the Pro README's 1.2 mm inner / 2.0 mm horizontal/outside working stackup and ENIG minimum. Do not copy the Pro SD-card circuit. Do not substitute connector parts/footprints without documented reason and owner approval.

**Electrical mapping caution:** use the Pro 2.0 inner-board one-to-one contact/header mapping as the working baseline; its SD-card-side DI/DO names are not AllTheFish's console-direction names. Keep contact 5 as `SP2_GC_OUT` and contact 6 as `SP2_GC_IN`. If the physical specimen is later inspected or any exception is supplied, record actual contact-to-header continuity and viewing-side/orientation in the donor worksheet. This is an exception/acceptance check before fabrication, not a prerequisite to provisional Pro-based layout.

The next mechanical model must show both PCB solids, their actual/selected interconnect, the SP2 insertion/mating envelope, the reserved curved clearance volume and the measured console/bay surfaces. The current one-board envelope and 2D placement study do not yet represent this assembly.

### Public donor-CAD audit — 2026-12-19

The detailed, versioned source comparison and the blank physical inspection tables are in
[hardware/sp2-board/donor-inspection.md](../../hardware/sp2-board/donor-inspection.md).

The inspected [SD2SP2 Pro 2.0 inner-board CAD](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb)
shows all eight edge-finger contacts connected one-to-one to same-numbered pads on its 2×4
right-angle header. The matching Pro 2.0 outer-board J2 socket leaves pad 3 unconnected. This is
the donor's SD-card implementation, not an AllTheFish requirement: keep `SP2_INT` optional and
make an explicit design decision for the new main board rather than inheriting the donor's NC.

**Stackup source discrepancy:** the Pro README specifies 1.2 mm inner / 2.0 mm outer, while both
Pro 2.0 KiCad PCB files contain a nominal 1.6 mm thickness field and 1.51 mm dielectric stackup
with 0.035 mm copper on each side. These are conflicting reference records, not physical
measurements. Under owner direction, use the README's 1.2 mm inner / 2.0 mm outer instructions as the working thicknesses for provisional design. Do not use the contradictory 1.6 mm metadata as the default; keep bevel, header engagement and retention as separate engineering details.

The Pro project is MIT-licensed with the upstream notice `Copyright (c) 2019 citrus300psi`.
No donor circuit or CAD data is copied into AllTheFish. Record that attribution if any
upstream design files or substantial geometry are later adapted. The exact V1.3 specimen
remains unidentified beyond the owner's product label until photos and measurements are taken.

The Pro 2.0 BOM names the intended MPN pair: Amphenol `10129382-908002BLF` male and Samtec `SSW-104-22-F-D-VS-K-TR` female. The pinned Pro BOM/CAD assigns the Samtec J2 to the standard stock footprint `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`, with its embedded J2 pad geometry (eight 3 × 1 mm SMT lands, 2.54 mm along-row pitch and 5.04 mm centre-to-centre solder-land row spacing). The 5.04 mm solder-land spacing is distinct from the 2.54 × 2.54 mm mating-aperture grid. The earlier 6.10 mm / 2.54 × 1.27 mm project footprint matched Samtec SSW-DVS Rev A recommended lands. It was removed from active use solely to follow the owner's Pro-footprint reuse instruction; Pro J2's 5.04 mm / 3 × 1 mm lands are a known mismatch. AllTheFish now reuses the Pro outer J2 library footprint ID in schematic J1, while retaining the Amphenol male geometry and supplier STEP on the daughterboard. The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected MPN has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. Preserve Pro outer J2 pad numbering/orientation as the pin reference. The BOM pair is the required design reference, but full two-board 3D pose, actual mating/engagement, contact performance and retention still require verification.

**Edge-contact geometry cross-check:** the original SD2SP2 V1.2a board, Pro 2.0 inner-board
CAD and AllTheFish `SP2_EdgeFinger_SD2SP2` footprint all model eight 1.5 × 7.0 mm contacts
at 1.0 mm pitch, alternating odd/even contacts across the two copper faces. Pro 2.0 places
the same pattern on B.Cu at 180°, reversing the face assignment relative to the original
V1.2a / current AllTheFish footprint. This supports the CAD provenance of our contact dimensions,
but does not establish the in-hand V1.3 orientation, finish, thickness or mating condition.
The donor's visible side markings and all eight physical continuity paths must decide orientation;
see the inspection worksheet.

## 3. The SP2 interface (from SD2SP2)

**How the GameCube addresses SP2, from Swiss** ([emukidid/swiss-gc](https://github.com/emukidid/swiss-gc)
at `bb71b93`, `cube/swiss/source/devices/deviceHandler.c`):

- **Serial Port 2 is EXI channel 2, device 0.** `getExiDeviceByLocation` maps
  `LOC_SERIAL_PORT_2` there. Serial Port 1, the official Broadband Adapter's port, is channel 0,
  device 2.
  - The architecture handoff's "EXI Channel 0, Device 2" is SP1's address.
  - It matters for the Swiss fork (which channel the device handler opens) and for BBA
    emulation: retail games look for the adapter at SP1's address.
- **Swiss gives SP2 no EXI interrupt.** `getExiInterruptByLocation` returns `EXI_CHANNEL_MAX`
  for SP2; SP1's interrupt arrives on channel 2's line. Swiss already supports a network adapter
  in SP2 (`bba_location` 2), and passes it that same "no interrupt".
  - So **the protocol must work by polling a status read**. INT is optional, and is not the
    data-ready interrupt the handoff assumes.
  - Whether the SP2 connector's INT contact reaches any console input at all isn't established
    here.
- **Clock:** Swiss asks for `EXI_SPEED32MHZ` for an SD card in SD2SP2
  (`cube/swiss/source/devices/fat/deviceHandler-FAT.c`). The SCLK frequency that setting
  produces on SP2 isn't measured here; the handoff's 27 MHz is unconfirmed.

Source: SD2SP2 V1.2a `gc_sp2.net` and `gc_sp2.kicad_pcb` ([citrus3000psi/SD2SP2](https://github.com/citrus3000psi/SD2SP2),
MIT; read via the HelaFaye fork at `37001af`).

| Contact | SD2SP2 net | Direction (console's view) | This board's net | Proposed ESP32-S3 pin |
|---:|---|---|---|---|
| 1 | `+3.3` | supply from console | `SP2_3V3` | via the power path (§4.2) |
| 2 | `GND` | — | `GND` | — |
| 3 | `INT` | input to console | `SP2_INT` | GPIO14, open drain |
| 4 | `CLK` | output from console | `SP2_CLK` | GPIO12 (FSPICLK) |
| 5 | `DI` | output from console | `SP2_GC_OUT` | GPIO11 (FSPID, slave data in) |
| 6 | `DO` | input to console | `SP2_GC_IN` | GPIO13 (FSPIQ, slave data out) |
| 7 | `CS` | output from console | `SP2_CS` | GPIO10 (FSPICS0) |
| 8 | `GND` | — | `GND` | — |

- **Naming.** SD2SP2 names contacts 5 and 6 from the card's side (`DI` is the card's data in).
  [ENGINEER_HANDOFF.md](ENGINEER_HANDOFF.md) §4.1 labels them the other way round (5 `DO`, 6
  `DI`), but both agree on the wiring: contact 5 → card CMD, contact 6 → card DAT0. This board
  names them by direction from the console, `GC_OUT` and `GC_IN`, to avoid the ambiguity.
- **Directions** follow from SD SPI mode, where the host drives CMD and the card drives DAT0. They
  are not yet confirmed against the console's EXI hardware.
- **The ESP32-S3 pins** are the SPI2 IO_MUX group the HW-747 work already uses
  ([gpio-resource-assessment.md](gpio-resource-assessment.md)) and the handoff's §3 table. The
  FH4R2 leaves GPIO9–GPIO14 free for this; the HW-747 brings them out.
- **SD2SP2's own labels disagree with each other.** Its silkscreen names contact 5 `DO` and 6
  `DI`, the console's view; its netlist names them `/DI` and `/DO`, the card's view. `GC_OUT` on
  contact 5 matches the silkscreen.
- **The footprint**, `SP2_EdgeFinger_SD2SP2`: geometry identical to SD2SP2 V1.2a, without solder
  paste on the contacts. See the KiCad README for details and what is still unverified about
  orientation.

### 3.0.1 Schematic-derived split-board interface

The Pro 2.0 inner schematic directly wires donor SerialPort P1 pins 1–8 to 2×4 connector J1
pins 1–8. The AllTheFish KiCad project represents the assembly with two separate sheets:
AllTheFish_SP2_Daughterboard.kicad_sch shows edge-finger contacts J1 and an abstract same-numbered
2×4 header J2; AllTheFish_SP2.kicad_sch shows an abstract 2×4 receptacle J1 on the horizontal
mainboard, tied to the SP2 nets and ESP32-S3 pins. The daughterboard has its own
daughterboard-nets.json contract, and CI checks both exported netlists. The connector symbol
uses an odd/even two-column numbering convention only; it does not state a physical viewing side,
pin-1 direction, mating geometry or footprint. Data directions remain named from the console's
perspective: contact 5 SP2_GC_OUT, contact 6 SP2_GC_IN.

The daughterboard remains passive: no copied microSD or SD-SPI/OR-gate circuitry. The mainboard
keeps the ESP32-S3 as the sole SP2 device and the microSD behind it on 4-bit SDMMC. Contact 1
carries raw `SP2_3V3` to the mainboard load switch, not the post-switch `+3V3` rail. Contact 3
`SP2_INT` is carried provisionally but optional; Swiss has no SP2 interrupt, and R6's pull-up is
DNP pending electrical evidence. Contacts 2 and 8 both map to mainboard GND, but the passive daughterboard preserves separate local paths (`SP2_GND_CONTACT_2` and `SP2_GND_CONTACT_8`).

The public first-generation and Pro 2.0 inner-board PCBs provide a passive 2×4 male-header / SP2-edge-finger reference. Their extracted 1:1 route map, separate contact-2/contact-8 ground paths, mirrored copper-face assignment, 1.6 mm metadata vs 1.2 mm README recommendation, and differing outline definitions are recorded in [daughterboard-reference-layout.md](../../hardware/sp2-board/study/daughterboard-reference-layout.md). This is a reuse-analysis reference only; neither source layout is copied into AllTheFish.

The complete pin table, exact source revisions and machine-readable contract live in
[hardware/sp2-board/split-board-interface.md](../../hardware/sp2-board/split-board-interface.md)
and [split-board-interface.json](../../hardware/sp2-board/schematic/split-board-interface.json).
Source-level regression tests protect the eight daughterboard paths and mainboard pin mapping.
The independent contact-2/contact-8 daughterboard return paths are tested. Exact-code-head board run [50554451539](https://github.com/HelaFaye/AllTheFish/actions/runs/50554451539)
passed on `6c5530dfd92996c302df9c73515cfd21e1e83267`: KiCad checked 33 nets / 143 pins on
the mainboard and 8 nets / 16 pins on the daughterboard. Mainboard ERC has 0 errors / 2
report-only symbol mismatch warnings; daughterboard ERC has 0 errors / 0 warnings. Both
sheets exported to PDF/SVG and were visually reviewed. This resolves logical pin numbering only. It does not resolve physical V1.3 continuity, pin-1 orientation, mating
connector, row spacing, mating axis, retention, board separation or console fit. The Pro 2.0 J2
The earlier footprint discrepancy conclusion was superseded: prefer and reuse the footprint already embedded in the Pro BOM/CAD rather than creating a custom replacement.

### 3.1 The mechanical envelope

`hardware/sp2-board/AllTheFish_SP2.kicad_pcb` is not a layout. It holds:

- SD2SP2 V1.2a's outline;
- the SP2 finger (J1) at V1.2a's position;
- the microSD socket (J2, Molex 105027-0001) at V1.2a's position and rotation, so the card is
  reached exactly as on SD2SP2;
- two keep-out areas carrying D3's rules: no components on B, and no vias within 3.75 mm of the
  inserting edge.

KiCad 7.0.11 exported Gerbers from it. All 18 pad names (finger and socket, with the socket's four
shell pads) match SD2SP2 V1.2a's in position, size and copper side.

### 3.2 The space left for everything else

| Area | Size | Notes |
|---|---|---|
| Above the finger, left of the notch | x 63–83.75, y 100.5–113: about 20.75 × 12.5 mm | the largest; the ESP32-S3 goes here |
| Left wing | x 63–72.5, y 113–120: 9.5 × 7 mm | no vias below y 116.25 |
| Beside the notch | x 83.75–86.5, y 105.5–113: about 2.75 × 7.5 mm | between the finger area and the socket |
| microSD socket | about x 86.5–98, y 105.5–117 | the card overhangs above the board |

The ESP32-S3, its crystal, its RF match and antenna, decoupling, the power path and the microSD
pull-ups must all fit in these areas, on F only.

## 4. Proposed block design (not frozen)

### 4.1 Signals

| Function | Pins (proposal) | Notes |
|---|---|---|
| EXI slave (SPI2) | GPIO10 CS, 12 CLK, 11 in, 13 out | IO_MUX, as in §3 |
| Interrupt/ready to console | GPIO14 | Open drain; **optional**. Swiss gives SP2 no interrupt (§3), so the protocol polls a status read; INT stays wired for a console that can see it, or for a bench host. Its pull-up (R6) is DNP until the console side is known. |
| microSD, 4-bit SDMMC | GPIO33–38 (QFN pins 38–43) for CLK, CMD, D0–D3; order to suit layout | Revised by the placement study (§7). These pins are on the chip's side facing the socket. GPIO2 and 4–8, proposed earlier, are on the opposite side: every SD line would cross the EXI lines over 15–20 mm. For FH4R2, the chip datasheet (v2.2, Table 1-1) gives VDD_SPI = 3.3 V, so GPIO33–37 (powered from VDD_SPI) work at 3.3 V. Espressif's schematic checklist says in-package quad PSRAM "does not occupy GPIO33–GPIO37". The MINI-1 datasheet's note that their default function "is decided by eFuse bit" is still to confirm harmless at bring-up. The handoff proposed GPIO35–40; 39–40 are JTAG pins, avoided here. |
| microSD pull-ups and damping | 10 kΩ on CMD and D0–D3; 22–33 Ω series on CLK | The handoff's values (§3), to check against the SD specification and Espressif's SDMMC guidance. |
| Programming and console | USB D− GPIO19, D+ GPIO20; UART0 TXD0/RXD0; GPIO0 (boot); EN | Test pads, since nothing on the board is reachable once it's in the bay. |
| Reset | EN with an RC delay | The MINI-1 datasheet recommends R = 10 kΩ, C = 1 µF, "adjusted based on the power-up timing"; to check against the chip's own datasheet. |

### 4.2 Power (open, P0)

- **The only supply is SP2 contact 1, 3.3 V.** Its current limit, source impedance and behaviour
  when loaded are **unknown**.
- **The load:** the MINI-1 datasheet (v1.7, the same FH4R2 chip on a module) gives a 355 mA peak for Wi-Fi transmit (802.11b, 1 Mbps,
  20.5 dBm) and 340 mA for Bluetooth LE at 20 dBm, before the microSD card's own current.
- **Required before the schematic is frozen:**
  - Measure what SP2's 3.3 V rail can deliver: voltage under step loads up to at least the peak
    above, and droop and recovery time.
  - Size bulk capacitance from that measurement, not from the original handoff's figure, which the
    audit found off by a factor of ten.
  - Limit inrush. A large capacitor plugged into a live SP2 port can pull the console's 3.3 V rail
    down; a load switch with a controlled rise is the likely answer, part not chosen.
  - If the rail is marginal, a cap on Wi-Fi transmit power is a firmware lever, at a cost in range.
- **ESD.** The edge contacts are exposed while the board is handled. Whether to add protection, and
  its capacitance budget on a 27–32 MHz line, is open.

## 5. Interface timing — what is and isn't established

From the ESP-IDF *SPI Slave Driver* reference for the ESP32-S3 (latest docs, read 2026-12-15):

- "The SPI slaves are designed to operate at up to 60 MHz." At 40 MHz or below, routing through
  the GPIO matrix "will behave the same" as IO_MUX. The handoff's claim that IO_MUX is *required*
  at 27–32 MHz is stronger than the documentation; IO_MUX is kept anyway for margin.
- **Not documented:** how quickly the slave changes its data output after a clock edge. At 27 MHz
  the console has about 18.5 ns per half period to sample `SP2_GC_IN`. Whether the ESP32-S3 output
  is valid in time **must be measured** (PLAN Phase C).
- Responses are CPU-handled "and there might be noticeable latency", and Espressif recommends a
  separate handshake line. This supports the handoff's two-phase command protocol, with INT as the
  handshake.
- With DMA, buffers must be word-aligned and transfers a multiple of 4 bytes. The handoff's
  8-byte header and 512-byte sectors fit; Ethernet frames must be padded to a multiple of 4.

## 6. The supplied handoff — claims carried, and claims not yet verified

**Carried into this design:** the unified-slave architecture, the SPI2 IO_MUX pins for EXI, the
SDMMC microSD, the INT handshake, and the two-phase framing.

**Corrected by Swiss's source (§3):** SP2 is EXI channel 2, device 0, not channel 0, device 2
(that is SP1), and Swiss gives SP2 no interrupt.

**Not verified, and not to be relied on until they are:**

- EXI clock rates (27 MHz, 32 MHz in Swiss) and SD2SP2's 1.5–2.2 MB/s throughput figures.
- The behaviour of Mario Kart: Double Dash!! and Kirby Air Ride on LAN.
- The 15–25 µs turnaround figure.
- The Swiss file and function names in §5.
- The statement that BBA emulation cannot boot from a physical disc.

The PDF itself is not committed to this repository; this section and §1 record what was taken
from it.

## 7. Placement study (2026-12-15)

**Question:** do the bare FH4R2 and everything Espressif requires around it fit the free space of
D3's outline, on the inside face only?

**Method:** each part group is drawn as the sum of its KiCad library courtyards
(`kicad-footprints` at `eccfd9e`), placed by hand. A script checks every block against the
outline, finger, contacts, socket, the area under the card, and the other blocks. Nothing is
routed. Files:

- `hardware/sp2-board/study/placement_study.py` (run it to regenerate and re-check);
- `hardware/sp2-board/study/placement-study.kicad_pcb`.

The parts and values come from:

- Espressif's *ESP32-S3 Hardware Design Guidelines*: the schematic checklist and the PCB layout
  chapter, read 2026-12-15, source commit `8f537c0`;
- the *ESP32-S3 Series Datasheet* v2.2 (pin layout; its section 7, Packaging).

![Placement study](img/sp2-placement-study.png)

| # | Block | Contents (courtyard area) | Placement reason |
|---:|---|---|---|
| 1 | U1 ESP32-S3FH4R2 | QFN56 7 × 7, EPAD 5.7 mm (68.2 mm²) | EXI pins 15–19 face the contacts; pin 1 (LNA_IN) faces the antenna |
| 2 | Crystal | 40 MHz 2016, 2 load C, 24 nH series L; VDD3P3_CPU and VDDA caps (13.7 mm²) | XTAL pins 53/54 are top-left. The crystal goes ≥ 2 mm from them (guidelines) and as far from the antenna as the board allows |
| 3 | RF match, chip side | CLC, 3 × 0201 (2.9 mm²) | "close to the pin in a zigzag" |
| 4 | Antenna | Johanson 2450AT18A100, 3.2 × 1.6 × 1.3 mm (10.6 mm²), in a 6.5 × 6.5 mm corner free of copper on both layers | Johanson's evaluation-board arrangement. The top edge faces the bay opening, away from the connector and the socket's metal |
| 5 | Antenna-side match and ESD | pi slots (shunt-series-shunt) + ESD, 4 × 0201 (3.9 mm²) | just outside the antenna's corner; Johanson recommends the pi slots |
| 6 | RF supply | LC filter, 2 × 10 µF 0603, small caps (14.2 mm²) | VDD3P3 is pins 2–3, beside pin 1 |
| 7 | EN, GPIO0, UART | EN RC, GPIO0 pull-up, 499 Ω on U0TXD (4.6 mm²) | CHIP_PU and GPIO0 are pins 4–5; placed top-centre, out of the antenna's corner |
| 8 | Power entry | D1 TVS, C1 1 µF input bypass, U2 load switch, C2 CT timing capacitor, C3–C5 bulk (3 × 0402, switch, 0603 and 2 × 0805; 27.5 mm² courtyards) | Contact 1 (+3.3 V) is on the inside face; bulk and CT values wait for SP2 rail/slew measurements |
| 9 | microSD and two supply caps | 5 pull-ups, CLK resistor, 0.1 µF, 10 µF; VDD_SPI and VDD3P3_RTC caps (14.8 mm²) | GPIO33–38 face the socket; VDD_SPI is pin 29 |
| 10 | Test pads | 6 × 1.0 mm: 3V3, GND, EN, GPIO0, TXD, RXD | left wing, above the via-free strip |
| 11 | Test pads | 2 × 1.0 mm: USB D−/D+ | left side |

**Result (updated 2026-12-19):** the corrected blocks hold 178.5 mm² of courtyards in 214.2 mm² of blocks, inside the outline and
clear of the finger, contacts, socket and card. There is unused space top-centre and at the left.
Area is not what limits this board. These are:

1. **The CLK and GC_IN vias.**
   - Contacts 4 and 6 are on the outside face and must reach the chip on the inside face.
   - The gaps between the inside-face contacts are 0.5 mm, too narrow for a via.
   - Espressif wants unbroken ground on the bottom layer under the chip, so the vias can't go
     under it.
   - They have to sit in a row between the chip and the contacts. The study reserves 0.9 mm for
     that row (a proposal, to confirm with the board maker's via rules). That pushes the chip and
     crystal up against the top edge: the crystal block's courtyard is 0.1 mm from the edge.
2. **The antenna corner.** From Johanson's *2450AT18A100E-AEC* detail specification
   (12/22/2017; [johansontechnology.com](https://www.johansontechnology.com/datasheets/2450AT18A100/2450AT18A100.pdf)):
   - The part is 3.2 × 1.6 × 1.3 mm, 50 Ω, with 0.5 dBi peak and −0.5 dBi average gain.
   - It is characterised on an evaluation board in a **6.5 × 6.5 mm ground-free corner**, beside
     39.5 × 20 mm of ground, fed by a 50 Ω line through a pi match. On that board the match is
     1.0 pF shunt, 3.9 nH series and 2.7 nH shunt. Johanson says values on another board "will be
     different".
   - This study gives the antenna the same 6.5 × 6.5 mm corner, with no other block in it.
   - The board's ground is comparable: 19.5 mm across, against the evaluation board's 20, and
     about 30 mm of usable length, against 39.5.
   - What is not comparable: the microSD card and socket shell, and the console's metal around
     the bay. Espressif's module guidance asks for 15 mm to an enclosure, which the bay can't give.
   - So plan on **tuning the pi match on the real board in a console** (a VNA, or Johanson's
     paid tuning service), then range tests.
3. **VDD3P3_RTC's capacitor can't sit at its pin.** Pin 20 is bottom-centre, where the via row
   is; the capacitor goes in block 9, a few mm away.
4. **USB's series resistors can't be "close to the chip"** as Espressif recommends: pins 25/26 sit
   between the chip and the contacts. Proposal: program over UART0 with GPIO0 (both on test pads),
   and treat USB as optional.
5. **Nothing fits between the chip and the contacts** besides the via row. There is no room for
   series resistors on the EXI lines there. An INT pull-up, if the console lacks one, goes in
   block 8 or 9.

### RF analysis tools and evidence boundary

The current RF workflow has three distinct levels:

- **KiCad and `placement_study.py`:** KiCad holds the board geometry and schematic. The Python study checks mechanical outline/keep-outs and sums library courtyard areas. It is not an electromagnetic simulation and produces no S11, efficiency, gain, radiation-pattern or enclosure-detuning result.
- **Trace analysis:** the companion [`qemu_esp32/kicad/rfcheck.py`](https://github.com/HelaFaye/qemu_esp32/blob/4ebff77b4e4cc0c4a48f1fdd8ae4b034028569f8/kicad/rfcheck.py) wraps [circuitRF](https://github.com/potatobeanradio/circuitRF) for quasi-static trace cross-sections, characteristic impedance and layout review (coupling, return paths, edge copper and ground vias), with a stackup-based trace-capacitance estimate. It requires a saved PCB stackup and routed traces. It has **not** been run on this SP2 envelope, which currently has no routed traces or defined production stackup; it does not model the chip antenna or GameCube chassis.
- **Antenna/enclosure analysis:** no full-wave solver (OpenEMS, HFSS, CST or equivalent) is integrated into AllTheFish. OpenEMS is a possible optional study for antenna/feed/ground-plane interaction with measured console metal geometry, but it requires a trustworthy 3D model, material properties, feed/port definition and mesh convergence. It is not a prerequisite for the present schematic review and should not become a routine CI dependency.
- **Physical RF validation:** the antenna matching network is intended to remain tunable (DNP/0 Ω placeholders) and be characterized with a VNA and range/OTA testing on the assembled board in the console. Simulation does not replace that measurement.

For now, do not claim RF performance from the placement study. First settle board/bay geometry and stackup; use circuitRF after routing for feed/trace integrity, and consider OpenEMS only when the antenna/enclosure geometry is sufficiently measured to justify the model.

## 8. Preliminary schematic (2026-12-15)

`hardware/sp2-board/schematic/` holds the schematic. It's a concept to review, not a design to
lay out. ([PDF](img/sp2-schematic-preliminary.pdf))

![Preliminary schematic](img/sp2-schematic-preliminary.png)

**How it's built:**

- `gen_schematic.py` writes the KiCad 7 schematic from a net table in the script. Symbols come
  from KiCad's library at tag `7.0.9`, plus a project library (`AllTheFish_SP2.kicad_sym`). That
  library holds the ESP32-S3FH4R2, drawn from the datasheet v2.2 pin table, and the SP2 finger.
- Connections are net labels on the pin ends. Unused chip pins carry no-connect marks.
- `check_schematic.py` compares the netlist KiCad exports with the net table: 33 nets, 143 pins.
  It passes, and it fails when a pin is moved between nets (tested).

**What's in it** (54 parts):

| Block | Parts | Basis |
|---|---|---|
| SP2 | J1, contacts as SD2SP2 | §3 |
| Power entry | D1 TVS; C1 1 µF; U2 TPS22917DBV load switch (ON tied high; C2 from CT to VIN sets adjustable output slew rate per TI datasheet); C3–C5 bulk | ESD and 10 µF at the entry (Espressif checklist). A switch limits SP2's inrush. The switch is a candidate part; C2–C4 values wait for the SP2 measurement |
| RF supply | L1 (≥ 500 mA, value TBD) + C6/C7 10 µF + C8 to VDD3P3 (pins 2, 3) | the checklist's LC filter, one 10 µF per pin |
| Other supplies | 0.1 µF each on VDDA, VDD3P3_RTC, VDD3P3_CPU; 0.1 + 1 µF on VDD_SPI | the checklist. VDD_SPI is the chip's output (3.3 V on FH4R2), not tied to +3V3 |
| Crystal | Y1 40 MHz ±10 ppm (2016); L3 24 nH series on XTAL_P; C16/C17 load, TBD | the checklist; load caps tuned on the board |
| RF | C11/L2/C12 chip-side CLC (1.2–1.8 pF, 2.0–3.0 nH); C18/L4/C19 antenna pi (DNP, 0 Ω); D2 RF ESD; AE1 2450AT18A100 | the checklist's values. Shunt-series-shunt is inferred from "CLC". Johanson's pi slots are tuned on the built board |
| EN, boot, console | R1/C20 10 kΩ/1 µF on CHIP_PU; R2 10 kΩ GPIO0 pull-up; R3 499 Ω on U0TXD; R4/R5 22 Ω USB (optional) | the checklist |
| SP2 signals | CS GPIO10, console out GPIO11, CLK GPIO12, console in GPIO13, INT GPIO14; R6 INT pull-up DNP | §3, §4.1 |
| microSD | J2 Molex 105027-0001; GPIO33–38 for D1, D0, CLK, CMD, D3, D2 (order to suit layout); R7 33 Ω on CLK; R8–R12 10 kΩ pull-ups; C21/C22 | §4.1, §7 |
| Test pads | TP1–TP8: 3V3, GND, EN, BOOT, TXD, RXD, D−, D+ | programming over UART0 with GPIO0 |

The TPS22917 CT timing capacitor is wired from U2 pin 4 (CT) to U2 pin 1 (VIN, `SP2_3V3`). TI specifies a capacitor from CT to VIN for adjustable output slew rate; it is not a capacitor to ground. C2 remains TBD until the required slew rate and SP2 supply/inrush measurements are reviewed. See [TI TPS22917 datasheet, §9.3.2](https://www.ti.com/lit/ds/symlink/tps22917.pdf#page=15). The checked-in schematic PDF/PNG are earlier renders and are stale with respect to this correction; regenerate them from the corrected `.kicad_sch` before using the visuals for design review.

KiCad ERC identified three `power_pin_not_driven` messages on the external SP2 3.3 V input, the ESP32 `VDD3P3` rail after ferrite L1, and the common GND return. The generator now places schematic-only `PWR_FLAG` markers on those three nets: these document the expected supply origin across the board connector/filter and the shared return for ERC. They do **not** assert that the console rail can supply the design's peak current, that the power path is sized correctly, or that the board has been power-tested. The CI run also exposed missing library tables in the container; the job now loads the KiCad system libraries and the project's custom symbol/footprint libraries so those environment warnings can be separated from design findings.

**Left open, deliberately:**

- the TBD values (C2–C4, L1, C16/C17, the antenna pi);
- the TVS parts;
- GPIO45 and GPIO46, left to their internal pulls. GPIO45 also selects VDD_SPI's voltage, which
  needs checking against the FH4R2's eFuse setting at bring-up;
- whether INT is fitted at all.

## 9. Next steps, in order

1. The inside-face height limit and the metal around the antenna (§2).
2. SP2 power measurement (§4.2), with an instrumented console and a programmable load, never the
   board itself first.
3. Phase C slave timing (PLAN.md), extended to 27 and 32 MHz with the console's input-timing
   requirement once known.
4. Schematic: a preliminary one exists (§8). Next: review it, settle the TBD values from the
   measurements above, and run a full ERC in KiCad 8 or later (KiCad 7's command line has none).
5. Antenna: §7's corner now uses Johanson's numbers. Still to do: choose this part or another
   (the 6 × 2 mm 2450AT43F0100 has more gain and needs more room), then tune the match on a built
   board in a console.
6. Confirm via sizes and edge clearance with the intended board maker, and the via row in §7 (1).
7. Layout, only after G8's prerequisites.


## 2026-12-19 — Owner-approved Pro-equivalence design assumption

The owner has explicitly directed that the retail SD2SP TF V1.3 be treated as like the SD2SP2 Pro unless they say otherwise. This replaces the previous design policy that treated Pro 1.x/2.0 equivalence as an unresolved blocker. Use the Pro 2.0 inner board as the default daughterboard CAD basis. Default parameters: eight 1.5 × 7.0 mm edge contacts at 1.0 mm pitch; Pro 2.0 P1 face assignment/placement (B.Cu at 180°, odd B.Cu/even F.Cu); right-angle 2×4 male header on a 2.54 × 2.54 mm matrix; 1:1 contact paths; contact 2 on ground plane, contact 8 separate; 1.2 mm inner and 2.0 mm outer board thickness per the Pro README, ENIG minimum.

The Pro 2.0 outer BOM/footprint is the selected baseline: reuse its exact Samtec MPN and stock footprint ID;



## 2026-12-19 — Connector gender clarified by owner

The mainboard has the Pro 2.0 BOM's Samtec SSW-104-22-F-D-VS-K-TR vertical-SMT/top-entry female 2×4 socket. The vertical daughterboard has the Pro BOM's Amphenol 10129382-908002BLF right-angle male 2×4 header. Mainboard J1 uses the Pro outer J2 stock footprint `Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD`; the daughterboard retains the Pro-derived male header pad geometry with supplier STEP added. Remaining work: common 3D mating pose/pin-1 transform, actual engagement/contact tests, retention and independent structural support.


## Preliminary donor-derived insertion daughterboard PCB — 2026-12-19

A first-pass routed insertion-board PCB now lives at `AllTheFish_SP2_Daughterboard.kicad_pcb`. It is derived from pinned SD2SP2 Pro 2.0 inner-board CAD at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`, with donor 2×4 male header and edge-finger footprints reconciled to AllTheFish refs J2/J1 and `daughterboard-nets.json`. The exact donor README/BOM part is **Amphenol EconoStik 10129382-908002BLF** (DigiKey 10129382-908002BLF-ND; LCSC C492432). It retains same-numbered 1–8 contact/header paths, contact 2 on the local ground plane and contact 8 as a separate return. No donor microSD socket, OR gate or outer-board circuitry is carried over.

Amphenol drawing 10129382 Rev E recommends a 2.54 mm grid and Ø1.02 ± 0.08 mm finished holes. The copied generic KiCad header footprint's 1.7 mm copper pads, body/courtyard graphics and pin-1 visual treatment are not Amphenol-approved land/housing geometry; the generic 3D model is deliberately omitted. Working board thickness is 1.2 mm with ENIG minimum per donor README. This updates inherited Pro 2.0 1.6 mm CAD metadata to the explicit README order instruction and models a 1.11 mm core with 35 µm copper per side (nominal 1.20 mm before fab tolerances). Verify with the chosen fabricator before release.

This is a preliminary source-derived CAD baseline, **not** a verified copy of the owner's retail SD2SP TF V1.3. It has no physical donor continuity/measurement evidence; the DigiKey-distributed Amphenol J2 STEP model is integrated and its eight terminal-end centres are regression-checked against the 2×4 pad grid. The mainboard schematic now assigns the exact Pro BOM Samtec SSW-104-22-F-D-VS-K-TR and reuses the stock KiCad footprint ID embedded on Pro outer J2; the temporary custom 6.10 mm footprint has been removed. No mainboard PCB placement or complete two-board assembly exists yet. Actual mating, common 3D/DOL-001 clearance, independent retention and fabrication review remain open. Curved/arc reserve remains unallocated. No hardware, fit, timing, power or fabrication qualification is claimed.

Source: [pinned Pro 2.0 PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Inner/Gamecube_SD2SP2PRO.kicad_pcb), [donor README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md), [Amphenol drawing 10129382 Rev E](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/10129382.pdf), [Amphenol product page](https://www.amphenol-cs.com/product/10129382908002blf.html). Reused source is MIT; retain `hardware/sp2-board/LICENSE.SD2SP2` and its required notice.


## Amphenol J2 supplier STEP integration — 2026-12-19

DigiKey CAD model ID 7916132 for Amphenol EconoStik `10129382-908002BLF` is now stored at `hardware/sp2-board/AllTheFish_SP2.3dshapes/s10129382-X08002XLF.stp`. Both the library footprint and embedded daughterboard J2 reference the same file. STEP metadata indicates millimetre units and an FCI / Pro/ENGINEER source.

The applied KiCad transform is Z rotation 180°, scale (1,1,1), offset (6.4, −1.27, 2.415) mm. Eight STEP terminal-end centres (X 3.86/6.40 mm; Y −1.27/−3.81/−6.35/−8.89 mm; Z −4.705 mm) map onto the existing 2×4 J2 drilled-pad grid, and transformed pin ends lie 2.29 mm below the footprint datum. The transformed full model bounds are X −0.32…12.44 mm, Y −1.27…8.89 mm, Z −2.29…4.83 mm. Amphenol drawing Rev E specifies a 2.29 ± 0.25 mm solder-tail dimension and 4.83 mm body width; these are source-dimension cross-checks, not a physical fit qualification.

This integration supplies male J2 3D geometry only. The 1.7 mm copper lands and 2D F.Fab/SilkS/courtyard remain donor-derived and not manufacturer-qualified. There is still no selected female mainboard connector, accepted-post tolerance proof, common perpendicular-board pose, independent mechanical retention, measured DOL-001/curved-bay clearance, physical fit test or fabrication release. Vendor CAD redistribution terms have not been independently established; retain DigiKey/Amphenol provenance and do not imply the project licence applies to the model.


## 2026-12-19 — J2 STEP model export verified (CI 2026-12-20 UTC)

- Latest head `90871ad5305a7b1ec2d06ce4d1e14af34bcb3d8e`; board workflow [50579824518](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518) passed both jobs: 22 HW-747 validation tests, 35 SP2 schematic/design regression tests, KiCad 9.0.9 schematic export/ERC and report-only daughterboard DRC.
- KiCad's board-only STEP export was 39,631 bytes with 28 `ADVANCED_FACE` entities and 160 `CARTESIAN_POINT` entities. The board-plus-J2 export was 380,426 bytes with 316 faces and 1,562 points. The delta is **288 faces / 1,402 points**, exactly matching the source Amphenol STEP solid. This confirms the J2 model path resolves and its BREP is included in KiCad's exported assembly. Artifact: [17347331701 — sp2-kicad-erc-and-renders](https://github.com/HelaFaye/AllTheFish/actions/runs/50579824518/artifacts/17347331701).
- The board-only `AllTheFish_SP2_Daughterboard.kicad_pro` anchor is required for KiCad to resolve `${KIPRJMOD}` to `hardware/sp2-board`. Keep the model path relative and relocatable.
- Historical ERC snapshot from the earlier Molex-symbol schematic baseline: main schematic 0 errors / 2 `lib_symbol_mismatch` warnings (Y1 Crystal_GND24 and J2 Micro_SD_Card); daughterboard 0 errors / 1 `lib_symbol_mismatch` warning (J1 SP2_EdgeFinger). Superseded by the current Same Sky MSD-4-A symbol report in the final status block below.
- PCB DRC remains report-only: 7 findings (2 copper-to-edge clearances, 1 starved contact-2 ground thermal, 2 embedded/library footprint mismatches and 2 silkscreen text-height warnings), 0 unconnected pads and 0 footprint errors. These findings are not waived by the STEP-model work.
- KiCad 9.0.9 CLI raytraced preview omitted components on this branch (same symptom as [upstream issue #22811](https://gitlab.com/kicad/code/kicad/-/issues/22811)); it is not used as proof. The board-vs-board-plus-J2 STEP BREP delta is the actual model-resolution evidence.
- Remaining: generic donor-derived 1.7 mm copper lands and 2D F.Fab/SilkS/courtyard are not manufacturer-qualified; no mainboard female is selected; cross-vendor tolerance, engagement, contact life, common perpendicular-board pose, retention, DOL-001/curved-bay clearance and physical fit remain open. Model redistribution terms remain unverified. No fabrication or hardware qualification is claimed; PR #6 remains draft and Issue #1 remains open.


## 2026-12-20 — Pro connector solder-land and mating-grid distinction

The exact Pro 2.0 connector pair remains the design baseline: Samtec `SSW-104-22-F-D-VS-K-TR` on the horizontal mainboard and Amphenol `10129382-908002BLF` on the vertical daughterboard. The mainboard schematic uses the stock KiCad footprint ID embedded on Pro outer J2; the daughterboard retains the Pro-derived male footprint and the integrated Amphenol STEP model.

A source audit of pinned Pro 2.0 outer J2 confirms its origin at (89.064, 65) mm, rotation 0°, and eight 3 × 1 mm SMT pads. The pad rows are 5.04 mm centre-to-centre. This is the donor PCB's **solder-land row spacing**, not the socket's **mating-aperture row spacing**. Samtec's SSW series identifies the double-row mating geometry at 2.54 mm pitch; treat the mating grid and PCB land pattern as distinct datums. Preserve the donor footprint per owner direction, but review the inherited copper lands against Samtec's current [SSW-DVS recommended PCB layout](https://suddendocs.samtec.com/prints/ssw-dvs.pdf) before any fabrication decision.

The Samtec SSW series print, sheet 1 Figure 1 (-VS, double-row top view), shows pin 01 at the lower-row/rightmost position and pin 02 at the upper-row/rightmost position in the -D double-row top view. Sheet 2 Figure 4 depicts the optional -XX polarized-position feature; the selected MPN has no -XX code. Its -K code is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key. Keep the Pro outer J2 pad-number mapping/orientation as the source datum rather than citing Figure 4 as a pin-number view. The donor J2's 3D model assignment is the generic KiCad VRML socket model, not Samtec-native STEP geometry.

The female MPN/footprint are selected and assigned in the AllTheFish mainboard schematic, but there is still no mainboard PCB placement or complete common two-board 3D assembly. Do not infer the mating transform from the two independent PCB coordinate systems. Remaining gates: compare solder lands to the vendor recommendation; establish pin-1/polarization in a common model; confirm the Amphenol post tolerance is accepted by Samtec; verify engagement/contact performance, independent retention, and DOL-001/curved-arc clearance. No physical fit, fabrication or hardware qualification is claimed.


## 2026-12-20 — Samtec land-pattern discrepancy confirmed

Samtec SSW-DVS Rev A recommends 6.10 mm between pad-row centres and 2.54 × 1.27 mm lands. The 8.64 mm callout is outside-edge span; 1.78 mm is centreline-to-inner-pad-edge. Pro outer J2 instead has 5.04 mm row centres and 3 × 1 mm lands. The owner directs that the exact Pro 2.0 BOM pair and donor footprint/copper be retained as-is; there is no Samtec written-acceptance or alternate-footprint prerequisite. This is an owner-selected variance, not a claim of supplier approval or manufacturer-recommended geometry. Ordinary fabricator DFM/solderability, common mating-axis/pin-1 verification, physical engagement/contact testing and independent retention remain release checks.


## Current schematic and validation disposition — 2026-12-20

The mainboard's current microSD schematic component is Same Sky `MSD-4-A` from the pinned Pro 2.0 README BOM, not the legacy Molex part retained in the V1.2a mechanical-envelope board. Its symbol has eight SD contacts, a dedicated normally-open card-detect switch on pin 9 (`SD_CD_SW`) and cover ground on pin 10. The physical footprint remains deliberately unassigned pending a complete, dimension-checked manufacturer-drawing land pattern (including switch, cover lands and mounting holes). The old Molex footprint is historical geometry only and must not be treated as the current procurement or schematic component.

**Exact PR-head verification:** branch `claude/sp2-board-design` at tested head `a1872197e5155f928181c20ad361f1f3517d4c9e`. Board workflow [50671846288](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288) passed both jobs. Mainboard ERC: 0 errors / 2 warnings; daughterboard ERC: 0 errors / 1 warning. Both netlist contracts passed. The daughterboard's report-only DRC has **5 findings**: two 0.25 mm copper-to-Edge.Cuts violations against the 0.50 mm default; one J2.2 B.Cu starved thermal (1 spoke vs 2 required); and two 0.60 mm text-height warnings vs 0.80 mm minimum. It reports 0 unconnected pads and 0 footprint errors. The DRC step remains report-only. [KiCad report/render artifact](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846288/artifacts/17384237978).

The streamlined KiCad Python parity regression passed: J1 and J2 each have their expected eight pad numbers, relative rotations match modulo 360°, and `FootprintNeedsUpdate(DRC)=False` for both. The DRC no longer reports either library-footprint mismatch. Pad positions, dimensions, drills, layer sets, numbering and net assignments were not changed by the angle-encoding correction; neither library footprint was modified. The J2 STEP model was exported and verified (288 additional faces / 1,402 points).

Platform/QEMU workflow [50671846370](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370) passed all four jobs on the same tested PR head. HW-747 firmware built and booted under QEMU; 4 MiB flash, 2 MiB PSRAM, 4/64/256 KiB PSRAM checks and internal DMA heap test passed; artifact [17384852098](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384852098). The ESP-IDF 6.1.1 SP2 EXI fixture completed 24 two-phase reads at 27 MHz and 24 at 1 MHz, 48/48 full-length and successful, with status through `a7f11700`; artifact [17384252645](https://github.com/HelaFaye/AllTheFish/actions/runs/50671846370/artifacts/17384252645). Turnaround is QEMU virtual time only.

The board-source PCB remains commit `aec12b5fc3609e68ad151253c461eb9a48f1972a`. Comparison through tested head `a187219` shows the intervening changes were limited to the board-validation workflow and documentation, not the schematic or PCB. The five DRC findings, Same Sky footprint, Samtec land-pattern mismatch and physical qualification gates remain open. The one-page mainboard and daughterboard PDFs in the artifact were visually inspected at overview scale and retain PRELIMINARY markings; this is a rendering check, not detailed schematic review or physical qualification.


## 2026-12-20 — owner confirms SD2SP2 Pro connector pair and footprint as-is

Use the exact SD2SP2 Pro 2.0 BOM pair without substitution: Samtec `SSW-104-22-F-D-VS-K-TR` female on the horizontal board and Amphenol `10129382-908002BLF` right-angle male on the vertical daughterboard. Preserve Pro outer J2's stock KiCad footprint, copper geometry (3 × 1 mm lands; 5.04 mm land-row spacing), numbering and orientation unchanged. This supersedes earlier language requesting written Samtec acceptance or owner authorization to change the pattern. The dimensional difference from Samtec SSW-DVS Rev A remains documented as a variance; it is not supplier approval. Keep common 3D pose/pin-1, ordinary fabricator DFM/solderability, physical mating/engagement/contact, independent retention, DOL-001/arc, electrical, power, EXI and RF checks open.


## 2026-12-20 — provisional common mating datum

The source-backed common grid and candidate axes are recorded in [hardware/sp2-board/study/common-mating-datum.json](../../hardware/sp2-board/study/common-mating-datum.json). The selected Amphenol STEP model projects the male post-tip grid to four daughterboard-X columns at 2.54 mm pitch and two daughterboard-Z rows at 2.54 mm pitch. The generic KiCad stock STEP surrogate for the Samtec footprint has the matching 2.54 × 2.54 mm aperture grid. The Pro 5.04 mm SMT land-row spacing remains a separate PCB-footprint datum, not an aperture pitch.

The study keeps the male STEP row-to-pin assignment unresolved and lists both polarity candidates. It also records the generic KiCad female model's 7.30 mm Z envelope versus Samtec SSW Figure 1's 8.51 mm body dimension (1.21 mm difference); their exact datum endpoints must be reconciled before any board standoff is fixed. Amphenol's 5.84 mm mating-length drawing dimension is not itself proof of cross-vendor insertion depth. No mainboard PCB footprint or final common assembly transform is assigned. The study does not modify the daughterboard PCB or schematic and is not physical fit/fabrication qualification.

## 2026-12-20 — exact-head CI and connector datum refinement

The source/design head validated by the first exact-head runs is `1ca9442ab9cebd3676bd7e31d70dfb5192d76cf8`; the following documentation-only tip `9b6ba93dcb39350c4a255c269223afe4344ab0d9` also passed both workflows. Board workflow [50726822142](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142) passed both jobs; platform/QEMU workflow [50726822144](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144) passed all four jobs. The latter includes the ESP-IDF v6.1.1 synthetic EXI fixture (24 full-length two-phase reads at 27 MHz and 24 at 1 MHz) and HW-747 V0.0.2 firmware boot/memory smoke in the ESP32-S3 QEMU model. Artifacts: [board](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822142/artifacts/17406303473), [EXI](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17407136169), [HW-747](https://github.com/HelaFaye/AllTheFish/actions/runs/50726822144/artifacts/17406312870). Emulator timing is virtual; neither workflow proves physical board qualification.

The latest Amphenol STEP/footprint correlation narrows the candidate row mapping to odd daughterboard pads 1/3/5/7 at +Z and even pads 2/4/6/8 at −Z. This is derived from the STEP tail profile and PCB footprint pad mapping. Amphenol Rev E does not number the pins or mark pin 1, so physical header orientation remains an open check. Older sections in this design record that say the row assignment is completely unresolved are historical snapshots; this model-derived candidate supersedes them, but does not eliminate physical verification.

The female model in the study is still generic KiCad geometry, not Samtec MPN-specific CAD. Its 7.30 mm envelope and Samtec SSW Figure 1's 8.51 mm body dimension differ by 1.21 mm with endpoints not reconciled. The candidate 90° transform is not a placed mainboard footprint; no board-plane Y, stand-off or insertion depth is frozen. Obtain exact MPN-specific vendor CAD, reconcile the housing datum, and confirm mounted row orientation before placing the mainboard connector. The owner-selected Pro stock footprint/copper remains unchanged; no Samtec acceptance request or alternate land pattern is required.


## Samtec MPN-specific model access — 2026-12-20

The official [Samtec SSW-104 product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k) lists the chosen `SSW-104-22-F-D-VS-K-TR` packaging variant, but its 3D-model flow requires an email address. The [SnapMagic part page](https://www.snapeda.com/parts/SSW-104-22-F-D-VS-K/Samtec/view-part/) lists a 3D model but routes download through account sign-up. No account or contact information was submitted and no exact MPN-specific vendor STEP was obtained. A public third-party component record identifies its STEP as the generic KiCad `PinSocket_2x04_P2.54mm_Vertical_SMD` model, so it is not a replacement for MPN-specific housing geometry. Keep the existing generic model only as a grid surrogate; do not use its 7.30 mm envelope to freeze board placement or standoff.


## 2026-12-20 — conditional connector insertion and alignment simulation

A deterministic analytical screen now lives at hardware/sp2-board/study/simulate_mating_interface.py, with inputs/provenance in hardware/sp2-board/study/mating-interface-tolerance.json. It retains the exact owner-selected Pro Samtec/Amphenol pair and does not place or modify a mainboard footprint.

Amphenol 10129382 Rev E calls out 5.84 ± 0.20 mm mating length (5.64–6.04 mm). Samtec's SSW surface-mount catalog states an insertion-depth interval of 0.145–0.250 in (3.683–6.350 mm). Under a conditional common-datum assumption, full interval overlap requires datum gap g between 0 and 1.957 mm. This is an arithmetic compatibility screen only; the two functional datums are not shown to coincide, so this is not a PCB board gap or standoff recommendation.

Amphenol's 0.025 ± 0.001 in square posts convert to 0.6096–0.6604 mm. Samtec describes its SSW family as a 0.025 in square-post socket but does not publish the accepted dimensional interval for this cross-vendor Amphenol post in the reviewed catalog; fit is unknown. The Amphenol ⌀0.51 mm positional tolerance at MMC also needs its datum frame reconciled to Samtec's alignment limits.

Samtec's SSW/TSW product specification gives initial ±0.67 mm and final ±0.08 mm X/Y alignment allowances with at least one connector half free to float. The current rigid-board concept has no demonstrated float/adjustment. Amphenol's selected header has no retention feature, so provide independent structural retention before treating the connector as a board-to-board structural interconnect. The Samtec SSW catalog's 100-cycle value is associated with 10 µin gold, not the selected -F gold-flash option; no cycle-life claim is made.

The simulator rechecks the eight same-numbered grid residuals under the candidate 90° transform. It does not model exact Samtec housing CAD, contact mechanics, board-plane stack, console body or retention. CI runs the regression using existing test discovery and places the generated JSON report in the existing KiCad artifact. The result advances the tolerance analysis; it does not qualify physical mating or authorize mainboard placement.



## Samtec SSW/TSW alignment-data scope correction — 2026-12-20

Samtec's SSW/TSW Product Specification Revision B §1.1 defaults its specification data to through-hole socket / through-hole terminal mating unless otherwise noted. The initial/final alignment figures in §§4.1.1–4.1.2 are for cases where at least one half can float. Because the selected SSW-104 female is surface-mount, those figures are not treated as SSW-SMT acceptance limits in this design screen. They are recorded as family-level context only; request SSW-SMT variant-specific alignment guidance before using them as a design requirement. The fixed-board tolerance and alignment disposition remains open; this does not establish that a float mechanism is required by the selected SMT part. Samtec SSW/TSW PSS Rev B: https://suddendocs.samtec.com/productspecs/tsw-ssw.pdf.



## 2026-12-20 — SSW-SMT catalog, PSS scope and mechanical-support refinement

The selected female remains Samtec SSW-104-22-F-D-VS-K-TR; the Pro outer J2 stock footprint and 3 × 1 mm / 5.04 mm donor copper remain unchanged. This review does not reopen connector selection or land-pattern authority.

The [SSW surface-mount catalog](https://suddendocs.samtec.com/catalog_english/ssw_sm.pdf) explicitly covers SSW SMT sockets and provides the 0.145–0.250 in insertion-depth range (3.683–6.350 mm) and 0.10 mm maximum SMT lead coplanarity. Its “100 cycles with 10 µin Au” statement does not establish a cycle-life rating for selected -F gold-flash contacts. The reviewed catalog does not document cross-vendor mating acceptance for the selected Amphenol post.

The [SSW/TSW Product Specification Rev B](https://suddendocs.samtec.com/productspecs/tsw-ssw.pdf) §1.1 defaults performance data to through-hole socket / through-hole terminal mating unless otherwise noted. Thus §§4.1.1–4.1.2 linear alignment and §§4.2.1–4.2.2 angular alignment remain family-level reference only—not SSW-SMT acceptance limits for this assembly. The linear alignment figures also state a floating-half condition. PSS §4.8 discusses general board-to-board standoffs; it does not define the structural support/retention geometry for our perpendicular boards. No support strategy is presently designed.

A [scoped technical-data request checklist](../../hardware/sp2-board/study/samtec-ssw-smt-data-request.md) now records the exact MPN-specific CAD, mechanical datum, SSW-SMT alignment/engagement and selected-contact-life information still needed. It is explicitly **not sent**. The request does not seek approval of the owner-selected Pro land pattern or propose a footprint change. The exact MPN model access is still behind Samtec's authorized email/customer-support flow; no bypass was attempted.

The simulator now reports these separate data scopes. The insertion interval and conditional 0–1.957 mm datum-gap arithmetic are unchanged, and neither establishes a common datum or physical mating. The generic KiCad STEP remains a grid surrogate only. Keep pin-1/row polarity, fixed-board alignment, cross-vendor post acceptance, insertion engagement, contact force/resistance/cycle life, independent retention, mainboard placement, full-body/console clearance and physical mating open. No fabrication or hardware qualification is claimed.


## Exact MPN finish and public-CAD provenance — 2026-12-20

The exact [DigiKey -TR MPN listing](https://www.digikey.com/en/products/detail/samtec-inc/SSW-104-22-F-D-VS-K-TR/7892510) reports 3.00 µin (0.076 µm) mating-contact gold. This is recorded as a distributor product attribute, not as a Samtec life-cycle qualification. The SSW surface-mount catalog's 100-cycle entry is qualified at 10 µin Au; selected -F gold-flash / 3 µin cycle life remains unestablished.

The public [Adom record for this exact MPN](https://wiki.adom.inc/adom/ssw-104-22-f-d-vs-k-tr/files/README.md) identifies its STEP/footprint model as KiCad's generic `PinSocket_2x04_P2.54mm_Vertical_SMD` family and explicitly marks package-fit verification as skipped. It does not provide exact MPN-specific Samtec housing CAD and is not suitable for full-body clearance. Continue treating the generic model as a grid surrogate only.

These source distinctions are included in the simulation input/report and regression suite. The exact-head commit `3f4d403d5f920891c78b8730960f60c264520354` passed board workflow [50736290419](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290419) (53 tests, 2/2 jobs) and platform workflow [50736290410](https://github.com/HelaFaye/AllTheFish/actions/runs/50736290410) (4/4 jobs). See the root README and progress log for per-artifact links. The Pro lands remain unchanged, mainboard footprint unplaced, datums unreconciled, independent retention undesigned; no physical qualification is claimed.


## 2026-12-20 — independent orthogonal-board support concept

A source inspection of `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb` confirms that the current insertion board contains zero NPTH mounting holes. Its eight plated through-hole pads are the Amphenol 2×4 connector pads; they must not be repurposed as fasteners. The mainboard remains schematic-only and has no PCB, connector placement or support-anchor pattern.

The [mechanical support concept study](../../hardware/sp2-board/study/mechanical-support-concept.md) selects a **mainboard-anchored dielectric edge-capture bridge** as the preferred architecture for further CAD exploration. A dielectric saddle would capture a yet-to-be-selected clear perimeter segment of the daughterboard and transfer axial extraction/insertion forces and bending moment through two separated mainboard anchors. It deliberately avoids adding holes to the donor-derived insertion board and does not load the connector solder joints as the sole retention system.

This is not a dimensioned design. No edge segment, bridge section, fastener position, material, load case, support datum, FEA result or physical retention test has been selected/performed. A shim/adjustment stack may only be resolved after exact connector housing/aperture datums and the permitted engagement are established; the bridge must not impose an invented board gap. DOL-001 shell/arc clearance and a complete body model must precede any support placement. Paired L-brackets through both boards remain a fallback only if the edge-capture approach cannot be made clear of the enclosure and electrical keepouts.

The exact source head `39e033b22d1d06bca3902e1fab850332605bce76` passed board workflow [50737299734](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299734) (54 tests, 2/2 jobs) and platform/QEMU [50737299728](https://github.com/HelaFaye/AllTheFish/actions/runs/50737299728) (4/4 jobs). See the engineering progress log for per-artifact details. These are CI/QEMU results only. Pro connector pair and outer J2 lands remain unchanged; mainboard footprint remains unplaced; no fabrication or hardware qualification is claimed.


## 2026-12-20 — current-head CI and actual daughterboard STEP render

Current branch head `b464aea58c13f13e405cf5151a82062721c43e5b` passed [board workflow 50738303459](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459) (2/2 jobs, 54 tests) and [platform/QEMU workflow 50738303496](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303496) (4/4 jobs). ERC/DRC disposition is unchanged: zero ERC errors, three ERC warnings across the two schematics and five report-only daughterboard DRC findings; zero unconnected pads and zero footprint errors. EXI fixture passed 24/24 full-length reads at each of 27 MHz and 1 MHz. HW-747 V0.0.2 QEMU passed flash, PSRAM and internal-DMA-heap checks. These are emulator/CI results, not physical qualification.

A 3D render was generated from the current-head artifact [17411925141](https://github.com/HelaFaye/AllTheFish/actions/runs/50738303459/artifacts/17411925141), using `AllTheFish_SP2_Daughterboard_board_plus_J2.step`. The STEP contains two geometry bodies: the daughterboard PCB body and its placed Amphenol J2 2×4 right-angle male model. The visualization's material colors are presentation choices; the source geometry is the CI STEP export. Copper artwork is not represented. The model does not contain a mainboard PCB, Samtec female, support bracket or DOL-001 enclosure; no mated assembly, fit, contact engagement or clearance is established. The render is a generated review image and is not a source CAD replacement.

The Pro pair and donor lands are unchanged. Mainboard PCB placement remains unplaced; exact Samtec vendor housing CAD, functional mating datums, physical pin-row orientation, independent retention and DOL-001 clearance remain release gates. No fabrication or hardware qualification is claimed.


## 2026-12-21 — Amphenol J2 STEP model registration correction

The prior STEP-derived image was visibly wrong: the Amphenol right-angle header body was displaced relative to the insertion board. That image is withdrawn. Source inspection plus actual KiCad STEP export separated the 2D and 3D coordinate layers:

- The 2D J2 footprint is intentionally at `(77.160286, 116.25)` mm with rotation 90°, matching the Pro-derived source placement. Its eight pads and holes are on-board and were not moved.
- The model offset had been `(6.4, -1.27, 2.415)`, which produced as much as 7.62 mm XY displacement of the eight post tips from the board pad centres.
- The offset is now `(6.4, -8.89, 2.415)` in both the embedded board instance and the project footprint library. The 2D footprint anchor/rotation, pad numbering, drilled holes, copper, routes, board outline and connector MPN are unchanged.

The existing board workflow now runs `hardware/sp2-board/schematic/validate_j2_step_registration.py` after exporting the KiCad assembly STEP. The validator reads the eight native Amphenol post-tip centres, loads the eight J2 pad centres from KiCad `pcbnew`, applies the exported assembly frame and requires maximum XY residual ≤0.02 mm. The previous offset has a 7.62 mm regression assertion. The legacy 3D-model test was also corrected to include the parent footprint's 90° board rotation rather than comparing incompatible local coordinate frames.

Exact code head `dcccd511bc5a8a6acd120551d84f4e2a27b3790f` passed board workflow [50746388797](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797) (2/2 jobs, **58 tests**) and platform/QEMU [50746388912](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388912) (4/4 jobs). The exact exported geometry reports **8/8 post centres registered; maximum XY residual 0.000000 mm**. Board ERC/DRC findings remain as recorded in PROGRESS.md. The corrected STEP export is in artifact [17414945169](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797/artifacts/17414945169). The replacement render is a review aid only; it does not include copper artwork, a mainboard, Samtec female, support bridge or DOL-001 enclosure. It proves geometric pin-to-pad registration only, not pin-number orientation, mating, clearance or physical qualification.


## 2026-12-21 — Common mating-datum record synchronized to corrected J2 model

The common mating-datum JSON now records the corrected Amphenol model offset `(6.4, -8.89, 2.415)` used in the KiCad board and .pretty library. Its 4×2 male post grid and candidate Samtec aperture transform remain geometry-only candidates; the mainboard PCB remains unplaced.

The exact-code-head board artifact [17414945169](https://github.com/HelaFaye/AllTheFish/actions/runs/50746388797/artifacts/17414945169) confirms eight bent terminal tail-tip centres coincide with the eight drilled pad centres with 0.000000 mm maximum XY residual. Importantly, this is an **unordered spatial grid check**, not a pin-indexed electrical mapping. Amphenol's reviewed drawing/model does not provide a pin-numbered view. The common-datum record now states that physical pin-number identity and odd/even row polarity remain unconfirmed; the candidate Samtec aperture mapping must not be promoted to a placed/electrical assembly.



## 2026-12-21 — Exact Samtec CAD remains inaccessible through public routes

The public exact-MPN routes were checked: Samtec's instant model download requires email submission; Ultra Librarian lists STEP/IGES/STL for the -TR MPN but gates downloads behind login/registration; SnapMagic's visible page is for the base non-TR part, has no 3D preview, and offers a one-business-day model request rather than an already available exact -TR file; Adom's exact-MPN record is generic KiCad socket STEP with package-fit validation skipped. DigiKey's exact model page (ID 7892510) currently says no models are available for this part and presents account/login options. No model was obtained; no email, account, login, request or supplier contact was submitted. See [the unsent CAD/data checklist](../hardware/sp2-board/study/samtec-ssw-smt-data-request.md). Keep the mainboard footprint unplaced and the generic model out of housing-clearance/standoff decisions.


### Public Samtec CAD route review — correction and access status (2026-12-21)

The [Samtec product page](https://www.samtec.com/products/ssw-104-22-f-d-vs-k) lists the selected `-TR` packaging variant but gates instant 3D model access behind email submission. [Ultra Librarian's exact -TR page](https://app.ultralibrarian.com/details/b16628e2-107a-11e9-ab3a-0a3560a4cccc/Samtec-Inc/SSW-104-22-F-D-VS-K-TR) lists STEP/IGES/STL, but its download requires login and the model could not be inspected in this environment. [SnapMagic's visible page](https://www.snapeda.com/parts/SSW-104-22-F-D-VS-K/Samtec/view-part/) is for the base non-`-TR` part, shows no 3D preview and offers a one-business-day model request; no request was made. [Adom's exact-MPN record](https://wiki.adom.inc/adom/ssw-104-22-f-d-vs-k-tr/releases) provides a public package with a generic KiCad STEP model and explicitly skips package-fit verification; it also says the datasheet has no pin numbers and the library assigns pins 1/2 by convention. DigiKey's exact-MPN model page (ID 7892510) also currently says no models are available for this part and prompts account/login. No exact Samtec-native `-TR` housing STEP was obtained; the contact checklist remains NOT SENT. Keep the mainboard unplaced and do not treat generic CAD as clearance or pin-polarity evidence.


## 2026-12-21 — Candidate female aperture grid and source-access boundary

Code head `3b77384d922144fa76e19958cefcfd3798cf1b86` passed [board CI 50751163508](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163508) (2/2, 60 tests) and [platform/QEMU CI 50751163496](https://github.com/HelaFaye/AllTheFish/actions/runs/50751163496) (4/4). The new regression transforms the eight generic female aperture centres to the candidate common frame and compares their X/Z coordinates against the Amphenol male post grid as an unordered set; the candidate aperture plane is 5.84 mm beyond the male post-tip plane. This confirms coordinate-grid consistency only. Pin-number mapping, male row polarity and physical mating remain unverified; do not place the mainboard footprint.

The public CAD review is now recorded in the [unsent Samtec checklist](../hardware/sp2-board/study/samtec-ssw-smt-data-request.md): official Samtec model access is email-gated; Ultra Librarian exact -TR model formats are listed but download is login-gated; SnapMagic's visible entry is the base non-TR variant with no 3D preview and a one-business-day model-request path; Adom's exact-MPN package provides generic KiCad STEP, skips package-fit verification, and says datasheet pin numbering follows library convention. No exact Samtec-native -TR CAD was obtained or requested.


## 2026-12-21 — Samtec numbering and polarization drawing correction

The official [Samtec SSW series print](https://suddendocs.samtec.com/prints/ssw-1xx-22-xxx-x-xx-xx-x-xx-mkt.pdf) places the -D double-row connector's pin numbering in sheet 1 Figure 1 (-VS, double-row top view), “Connector Layouts and Position Numbering.” In the top view as drawn, pin 01 is lower-row/rightmost and pin 02 is upper-row/rightmost. Sheet 2 Figure 4 shows the optional -XX polarized-position feature. The selected `SSW-104-22-F-D-VS-K-TR` contains no -XX code; -K is the Kapton pad option shown in sheet 3 Figure 6, not a mechanical key.

This corrects earlier references in the project record that assigned polarization to sheet 3 Figure 3. Do not infer that the generic KiCad STEP model shares the drawing's orientation. Amphenol 10129382-908002BLF remains unmarked/unshrouded in the reviewed drawing; male physical pin-1/row polarity and female-to-male pin correspondence remain unconfirmed. The mainboard footprint remains unplaced.


## 2026-12-21 — Pro 2.0 board-local connector orientation defaults

A direct inspection of the pinned Pro 2.0 PCB files at [`ea0657616986a5dfb90fe1a38fafc9c63941c21b`](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b) establishes the board-local footprint rotations: outer-board female J2 is at **0°** (origin 89.064, 65.000 mm); inner-board male J1 is at **90°** (origin 77.160286, 116.250 mm). AllTheFish's existing daughterboard male J2 already uses the matching 90° local rotation. The future horizontal mainboard female J1 therefore uses **0° as its Pro-derived board-local default**, without placing it on the current legacy single-board PCB or assigning a mainboard coordinate.

These board-local source rotations are separate from the 90° candidate orientation of the generic female STEP model in the common assembly frame. That model transform remains provisional. This audit does not determine the Samtec drawing-to-model orientation, physical Amphenol pin-1/row polarity, pin-indexed contact pairing, assembled body datum, clearance or retention. Preserve the donor lands/copper and leave the mainboard female unplaced.
