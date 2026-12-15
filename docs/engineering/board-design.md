# AllTheFish SP2 board — design record

**Started:** 2026-12-15
**Status:** concept and requirements. No schematic is frozen and no layout exists. PCB layout and
ordering stay blocked (gate G8 in [PLAN.md](PLAN.md)).
**KiCad sources:** [`hardware/sp2-board/`](../../hardware/sp2-board/README.md)

This records the board's design decisions, what each rests on, and what must be measured before
they can be trusted. Facts carry their source. Proposals, estimates and open questions are labelled
as such.

## 1. Decisions (the owner's, 2026-12-15)

| # | Decision | Basis |
|---|---|---|
| D1 | **Architecture: the ESP32-S3 is the only device on SP2.** The microSD card sits behind it on its own 4-bit SDMMC bus, and storage and Wi-Fi BBA traffic share SP2 through a framed command protocol. | The supplied handoff *"Unified ESP32-S3 SD Storage & Wireless BBA Bridge via GameCube Serial Port 2 (SP2)"* (PDF, received 2026-12-15; §1, §3, §4). |
| D2 | **ESP32-S3-MINI-1-N4R2 module, PCB antenna.** | Espressif *ESP32-S3-MINI-1 & MINI-1U Datasheet* v1.7: -N4R2 contains the ESP32-S3FH4R2, the same chip as the HW-747 prototype. It has 4 MB Quad SPI flash and 2 MB Quad SPI PSRAM, measures 15.4 × 20.5 × 2.4 mm and runs from 3.0–3.6 V. Its radio comes pre-certified with the module. |
| D3 | **The board fits inside the SP2 bay with the console's port cover closed.** | Owner's requirement. |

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

### D2 and D3 may not both be possible

- The module alone is 15.4 × 20.5 mm. SD2SP2's whole board is 36.5 × 19.5 mm, including its
  contact finger and slots (§3). A microSD socket and the module's antenna keep-out also need room.
- The datasheet sends antenna keep-out details to the *ESP32-S3 Hardware Design Guidelines*
  (General Principles of PCB Layout for Modules); they are not reviewed here yet. In any case, a
  PCB antenna under the cover sits next to the console's chassis and shielding, which can detune
  it and cut its range.

**Whether a module with a PCB antenna fits under the cover, and still works there, is unknown
until the bay is measured (§2).** If it doesn't, the options in order of least change are:

1. ESP32-S3-MINI-1U-N4R2 (15.4 × 15.4 × 2.4 mm, same chip) with a small antenna on a cable,
   placed where the cover is plastic.
2. The bare ESP32-S3FH4R2 (as on the HW-747) with a chip antenna. This needs RF matching and a
   layout of our own, and loses the module's certification.

## 2. Measurements needed from the console

To be taken on a real DOL-001 with the SP2 cover in place and removed. Record the console
revision and the method; photographs with a scale help.

1. Bay opening width and height at the port face, and the usable depth from the port face to the
   connector.
2. Where the connector sits in the bay: its distance from each wall, and which wall the finger's
   front (odd-contact) side faces.
3. Height available above and below the board's plane, with the cover closed. This decides whether
   parts fit on both sides. The module is 2.4 mm tall; microSD sockets are typically about 1.5–2 mm.
4. The cover: its inner clearance, the material over the bay, and any ribs or clips that protrude.
5. Metal near the bay: the chassis, RF shields and ground planes, and their distances from where an
   antenna would sit.
6. Whether a card in the bay can be reached with the cover closed. A microSD card that is only
   reachable with the cover off is a usability decision.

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
  module brings out GPIO9–GPIO14 (datasheet pin table).
- **The footprint**, `SP2_EdgeFinger_SD2SP2`: geometry identical to SD2SP2 V1.2a, without solder
  paste on the contacts. See the KiCad README for details and what is still unverified about
  orientation.

## 4. Proposed block design (not frozen)

### 4.1 Signals

| Function | Pins (proposal) | Notes |
|---|---|---|
| EXI slave (SPI2) | GPIO10 CS, 12 CLK, 11 in, 13 out | IO_MUX, as in §3 |
| Interrupt/ready to console | GPIO14 | Open drain. Whether the console already pulls INT up, and to what, is **unknown**: measure before adding a pull-up here. |
| microSD, 4-bit SDMMC | GPIO2, 4, 5, 6, 7, 8 for CLK, CMD, D0–D3; order to suit layout | The handoff proposed GPIO35–40. Changed because: the datasheet says the default function of module pins 28–29 and 31–33 (GPIO33–37) "is decided by eFuse bit"; 39–40 are JTAG pins; and the S3's SDMMC host can use any pins through the GPIO matrix. GPIO2 and 4–8 avoid the strapping pins (0, 3, 45, 46) and sit beside the EXI pins on the module. |
| microSD pull-ups and damping | 10 kΩ on CMD and D0–D3; 22–33 Ω series on CLK | The handoff's values (§3), to check against the SD specification and Espressif's SDMMC guidance. |
| Programming and console | USB D− GPIO19, D+ GPIO20; UART0 TXD0/RXD0; GPIO0 (boot); EN | Test pads, since nothing on the board is reachable once it's in the bay. |
| Reset | EN with an RC delay | The datasheet recommends R = 10 kΩ, C = 1 µF, "adjusted based on the power-up timing". |

### 4.2 Power (open, P0)

- **The only supply is SP2 contact 1, 3.3 V.** Its current limit, source impedance and behaviour
  when loaded are **unknown**.
- **The load:** the module's datasheet gives a 355 mA peak for Wi-Fi transmit (802.11b, 1 Mbps,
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

1. Bay measurements (§2) → choose between D2 as decided and the fallbacks in §1.
2. SP2 power measurement (§4.2), with an instrumented console and a programmable load, never the
   board itself first.
3. Phase C slave timing (PLAN.md), extended to 27 and 32 MHz with the console's input-timing
   requirement once known.
4. Schematic: power path, module, microSD, SP2, test pads. ERC with `kicad-cli sch erc`.
5. Layout only after G8's prerequisites, starting with a mechanical fit check (a printed or blank
   board in the bay) before copper.
