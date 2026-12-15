# AllTheFish SP2 board — design record

**Started:** 2026-12-15
**Status:** concept and requirements; a mechanical envelope board exists. No schematic is frozen
and no layout exists. PCB layout and
ordering stay blocked (gate G8 in [PLAN.md](PLAN.md)).
**KiCad sources:** [`hardware/sp2-board/`](../../hardware/sp2-board/README.md)

This records the board's design decisions, what each rests on, and what must be measured before
they can be trusted. Facts carry their source. Proposals, estimates and open questions are labelled
as such.

## 1. Decisions (the owner's, 2026-12-15)

| # | Decision | Basis |
|---|---|---|
| D1 | **Architecture: the ESP32-S3 is the only device on SP2.** The microSD card sits behind it on its own 4-bit SDMMC bus, and storage and Wi-Fi BBA traffic share SP2 through a framed command protocol. | The supplied handoff *"Unified ESP32-S3 SD Storage & Wireless BBA Bridge via GameCube Serial Port 2 (SP2)"* (PDF, received 2026-12-15; §1, §3, §4). |
| D2 | **A bare ESP32-S3FH4R2 chip with a chip antenna** (revised the same day from an ESP32-S3-MINI-1-N4R2 module, which cannot fit in D3's outline). | The same chip as the HW-747 prototype: QFN56 7 × 7 mm, 4 MB flash and 2 MB PSRAM in the package, so the prototype's pin work carries over. The module was 15.4 × 20.5 mm (datasheet v1.7); the largest free area in D3's outline is about 20.75 × 12.5 mm (§3.2), so neither the MINI-1 nor the 15.4 × 15.4 mm MINI-1U fits. |
| D3 | **SD2SP2 V1.2a's outline and face rules are the fit.** The board is 36.5 × 19.5 mm with SD2SP2's notch, finger and slots, 1.2 mm thick. All components go on the inside face (F); the outside face (B) carries no components. Vias and tracks follow SD2SP2 V1.2a: allowed on both faces, but none within 3.75 mm of the inserting edge. | The owner, 2026-12-15: SD2SP2's footprint "is designed to fit", and its outside face is kept clear on purpose. V1.2a's silkscreen marks F "THIS SIDE FACE INSIDE" and B "OUTSIDE", and all its parts are on F; the older revision under `Kicad/` had C1 on B. Measured from V1.2a's board file: vias and tracks reach y 116.25 on a board ending at y 120; ground pours on both faces fill to 0.71 mm from the edge; the socket's pads reach 3.04 mm from it. |

### What D1 changes

- **It replaces the earlier direction** of an SD2SP2-style card directly on SP2 plus a control
  sideband. For this board, the SD-safe sideband problem ([initial-audit.md](initial-audit.md)
  §4.2, gate G5) is no longer on the critical path: no SD card is on SP2, so no SP2 traffic can
  reach a card's command parser. G5 is redefined in PLAN.md.
- **Stock Swiss will not see the board as an SD2SP2.** It needs a Swiss fork with a device handler
  for this protocol (handoff §5). Until that exists, the board is not a drop-in SD2SP2
  replacement.
- **SP2's INT contact becomes the ESP32-S3's** interrupt and ready line to the console. On SD2SP2
  it is tied to the card's DAT2.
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

## 3. The SP2 interface (from SD2SP2)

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
| Interrupt/ready to console | GPIO14 | Open drain. Whether the console already pulls INT up, and to what, is **unknown**: measure before adding a pull-up here. |
| microSD, 4-bit SDMMC | GPIO2, 4, 5, 6, 7, 8 for CLK, CMD, D0–D3; order to suit layout | The handoff proposed GPIO35–40. Changed because: the MINI-1 datasheet (v1.7, same FH4R2 chip) says the default function of GPIO33–37 "is decided by eFuse bit"; 39–40 are JTAG pins; and the S3's SDMMC host can use any pins through the GPIO matrix. GPIO2 and 4–8 avoid the strapping pins (0, 3, 45, 46). Their positions on the QFN, relative to the EXI pins, are still to check for layout. |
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

**Not verified, and not to be relied on until they are:**

- EXI clock rates (27 MHz, 32 MHz in Swiss) and SD2SP2's 1.5–2.2 MB/s throughput figures.
- The behaviour of Mario Kart: Double Dash!! and Kirby Air Ride on LAN.
- The 15–25 µs turnaround figure.
- The Swiss file and function names in §5.
- The statement that BBA emulation cannot boot from a physical disc.

The PDF itself is not committed to this repository; this section and §1 record what was taken
from it.

## 7. Next steps, in order

1. The inside-face height limit and the metal around the antenna (§2).
2. SP2 power measurement (§4.2), with an instrumented console and a programmable load, never the
   board itself first.
3. Phase C slave timing (PLAN.md), extended to 27 and 32 MHz with the console's input-timing
   requirement once known.
4. Schematic: power path, the FH4R2 with its crystal and RF match, microSD, SP2, test pads. ERC with `kicad-cli sch erc`.
5. A placement study in the envelope board: can the FH4R2, crystal, antenna with its clearance,
   and the rest fit §3.2's areas? Then layout, only after G8's prerequisites.
