# EXI nets on the daughterboard in openEMS (derived values)

Status: **simulation only, 2026-12-23.** Effective values for one copper geometry, stackup and
port choice. Not a measurement, not a signal-integrity qualification, and not a statement about
the console's side of the SP2 port or the mainboard's traces.

## What was solved

- Board: `hardware/sp2-board/AllTheFish_SP2_Daughterboard.kicad_pcb`, sha256
  `8663ddf111b96c08531e4c38da932379bd6768628be65601327420080f260a61` (branch
  `claude/sp2-board-design` at `93b80e8`). `schematic/test_exi_si.py` skips as stale when the
  board's hash differs: solve again then.
- Nets: the five EXI signals, each from its edge finger (J1) to its Samtec header pin (J2):
  SP2_INT J1.3–J2.3, SP2_CLK J1.4–J2.4, SP2_GC_OUT J1.5–J2.5, SP2_GC_IN J1.6–J2.6,
  SP2_CS J1.7–J2.7 (`schematic/daughterboard-nets.json`).
- Reference copper: `SP2_GND_CONTACT_2` and `SP2_GND_CONTACT_8`, plus three added boxes on
  `SP2_GND_CONTACT_2` standing for the console's ground (an **assumption**: the console side is
  not modelled):
  - a through-board bar at x 90.0–99.2, y 119.9–120.6;
  - F.Cu tabs at x 96.314–97.814 and x 90.314–91.814, y 119.0–119.95.
- Not modelled: `SP2_3V3`, `SP2_3V3_RAW` and `SP2_BANK` (supply copper without its decoupling
  would be floating, ringing islands), all components, the mainboard and the console.
- Tool: `kicad/emsim.py` in HelaFaye/qemu_esp32 `f485860` (branch
  `claude/kicad-emsim-openems`). Solver: openEMS-Project `71dec6f` (openEMS
  v0.37.0-102-g37022fc, CSXCAD `ff72b26`), Python modules, not vendored (GPLv3).
- Settings: 50 ohm lumped ports at every pad; one run per net with its J1 port excited and all ports
  loaded. Gaussian excitation 0–4 GHz; 0.15 mm cells, 1.59 M cells; PML_8; end criterion
  −25 dB energy. Each run converged in 80,745–86,128 steps (12.6–14 min); the whole solve took 71 min.

Command (paths are the board file and a work directory):

```sh
LD_LIBRARY_PATH=$PREFIX/lib $PREFIX/venv/bin/python kicad/emsim.py AllTheFish_SP2_Daughterboard.kicad_pcb \
  --net SP2_CLK=J1.4,J2.4 --net SP2_GC_OUT=J1.5,J2.5 --net SP2_GC_IN=J1.6,J2.6 \
  --net SP2_CS=J1.7,J2.7 --net SP2_INT=J1.3,J2.3 \
  --ground SP2_GND_CONTACT_2,SP2_GND_CONTACT_8 \
  --reference SP2_GND_CONTACT_2:90.0,119.9,99.2,120.6 \
  --reference SP2_GND_CONTACT_2:96.314,119.0,97.814,119.95:F.Cu \
  --reference SP2_GND_CONTACT_2:90.314,119.0,91.814,119.95:F.Cu \
  --res 0.15 --fmax 4e9 --workdir work --out exi-si.json
```

`exi-si.json` holds the inputs, ports, settings and raw S-parameters, rounded to six
significant figures, plus the reduction. It was reduced again from the rounded data
(`--result exi-si.json`); no value moved by more than 0.01 dB. `pinsim-lines.json` is the
same reduction as qemu_esp32 `la/pinsim.py` per-pin inputs (`c_trace`, `delay_s`), keyed by
the mainboard ESP32-S3 pin each net reaches (`schematic/nets.json`: U1.17 SP2_CLK, U1.16
SP2_GC_OUT, U1.18 SP2_GC_IN, U1.15 SP2_CS, U1.19 SP2_INT). These cover the daughterboard
only.

## Results

Each net taken as a uniform line, with Z0 and one-way delay td fitted over 200 MHz–1.5 GHz.
C = td / Z0 and L = td · Z0. Pads and port inductance are folded in.

| Net | Z0 (ohm) | td (ps) | C (pF) | S21 at 200 MHz / 500 MHz / 1 GHz (dB) | S11 at 200 MHz (dB) |
|---|---|---|---|---|---|
| SP2_CLK | 83.3 | 259 | 3.11 | −0.37 / −0.83 / −1.68 | −16.4 |
| SP2_GC_OUT | 88.1 | 234 | 2.66 | −0.81 / −1.87 / −2.62 | −13.3 |
| SP2_GC_IN | 100.2 | 236 | 2.35 | −0.68 / −1.91 / −4.05 | −13.2 |
| SP2_CS | 102.4 | 163 | 1.59 | −0.73 / −1.97 / −4.45 | −14.1 |
| SP2_INT | 89.0 | 276 | 3.10 | −0.53 / −1.50 / −2.06 | −13.5 |

Near-end coupling at 200 MHz, the same value from either run within the stated agreement:

| Pair | Coupling (dB) |
|---|---|
| SP2_CS ↔ SP2_GC_OUT | −17.2 |
| SP2_CS ↔ SP2_GC_IN | −17.6 |
| SP2_GC_OUT ↔ SP2_INT | −19.2 |
| SP2_GC_IN ↔ SP2_GC_OUT | −19.3 |
| SP2_CS ↔ SP2_INT | −22.5 |
| SP2_GC_IN ↔ SP2_INT | −25.0 to −25.3 |
| SP2_CLK ↔ any other net | −25.5 to −27.8 |

At 1 GHz the strongest pair is CS ↔ GC_IN at −12.4 dB.

Checks on the model:
- Near-end coupling is reciprocal (S_ij = S_ji). The two runs agree within 0.13 dB for each
  pair stronger than −20 dB, and within 0.85 dB for all pairs.
- Far-end values from the two runs are different S-parameters and differ by up to 3.3 dB
  (CLK ↔ INT, −31/−35 dB).
- A first solve, before the port rules were fixed, had ports that crossed other fingers, ran
  along their own track or ended on floating copper. It gave S21 of −4 to −15 dB at 200 MHz
  on GC_IN, GC_OUT and INT. It was discarded.
- openEMS's 20 "Unused primitive (type: Polygon)" warnings per run are via pads lying wholly
  inside pads or pours of the same copper. Removing either the vias or the pads clears them.

## Cross-check on HelaFaye/openEMS (2026-12-23)

SP2_CLK was solved again on openEMS-Project `71dec6f` with only its openEMS submodule moved to HelaFaye/openEMS `master` (`40a3dcd`, `v0.37.0-106-g40a3dcd`). That adds four commits, two of which change lumped elements:
- `1f11cdb`: lumped elements replace their edges' material;
- `4a837f7`: the series RLC share is stored instead of its factor.

The model was the same: all five nets ported, SP2_CLK excited (`--excite SP2_CLK`), the same 1,589,520 cells. The result is bit-identical to the run above:
- raw S-parameters at both CLK ports: difference 0 from 50 MHz to 4 GHz;
- Z0, td, C, S11, S21 and CLK's coupling to the other four nets: unchanged;
- 80,745 steps, as before.

So those commits do not reach these 50 ohm resistive ports, and the results hold on either build.

## Reading the numbers against EXI (interpretation, not verified)

- **Delay.** 0.16–0.28 ns one way is under 1 % of a 37 ns period at the 27 MHz EXI clock
  this project targets in emulation. The SP2_CLK-to-data skew on this board is 23–25 ps
  (GC_OUT, GC_IN), and CS arrives 96 ps before CLK. None of this is timing evidence for the
  console, the mainboard routing, or the ESP32-S3 input path.
- **Crosstalk.** The data lines and CS couple about 8 dB more strongly to each other than to
  SP2_CLK, consistent with their adjacent fingers and traces. How much this matters depends
  on the console's and the ESP32-S3's edge rates, which have not been measured. The 200 MHz
  figures are an upper-frequency screen, not a noise budget.
- **Impedance.** 83–102 ohm effective. The console's source and termination are unknown, so no
  reflection budget follows from this alone.

## Not covered

- The console side of the SP2 port, the mating contact, the Samtec connector's own
  inductance, the mainboard traces, components, and supply nets.
- Copper thickness: the model uses zero-thickness PEC.
- Frequencies below a few tens of MHz, which the record length does not resolve.
- Anything physical: a TDR or VNA measurement on a built board is what would confirm these
  values.
