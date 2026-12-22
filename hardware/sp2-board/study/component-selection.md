# Mainboard component selection — open values and candidates

**Status:** source review, 2026-12-22. Values marked *adopted* are in the schematic; *candidate* parts are not, and each needs its datasheet checked before adoption. Nothing here is a hardware measurement.

## Adopted

| Ref | Value | Source |
|---|---|---|
| L1 (VDD3P3 LC filter) | 2.0 nH ±0.1 nH, rated ≥500 mA, 0402 | Espressif ESP32-S3 reference schematic in the ESP32-S3 hardware design guidelines, schematic checklist, "Analog Power Supply" ("L1 2.0nH(0.1nH) 500 mA"; "The inductor's rated current is preferably 500 mA and above"). https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html (guidelines source at espressif/esp-hardware-design-guidelines `8f537c0`) |
| C3, C4 (bulk on +3V3) | 470 µF 6.3 V polymer tantalum each, EIA 7343-20 (Kemet V case, ≤2.0 mm tall); polarized, pin 1 (+3V3) = anode | Owner direction 2026-12-22: add bulk capacitance rather than any 5 V/12 V supply. Sizing below. Candidate part **KEMET T520V477M006ATE035**, checked against KEMET T52X/T530 datasheet T2076_T52X-530 (2026-12-03, SHA-256 `3e09ebf0…efd52ac`): 470 µF, 6.3 V, V case (listed as V/7343-19 in the ratings table and 7343-20 in the dimensions table: 7.3 ± 0.3 × 4.3 ± 0.3 × 1.9 ± 0.1 mm), ESR 35 mΩ max at 25 °C, ripple 2.3 A rms, MSL 3, 105 °C. A 55 mΩ variant (…ATE055) also exists. The earlier "ATE015" was wrong; KEMET lists no 15 mΩ version. 3.3 V is 52 % of rated voltage. Distributor stock not checked. |
| C2 (TPS22917 CT) | 47 nF X7R ≥10 V, 0402 | `study/power_entry_ct.py` with the 2 × 470 µF bulk: 57.6 mA bracketed inrush, ~179 ms typical turn-on, 33 ms CHIP_PU margin. |
| C20 (CHIP_PU RC) | 10 µF, 0603 (was 1 µF 0402) | Needed with the slower rail ramp: with 1 µF no CT value passes both the inrush and the reset-timing bound. R1 stays 10 kΩ (τ = 100 ms). |

### Daughterboard bulk C101/C102 (2026-12-22)

On the owner's request, two 22 µF 10 V X5R 0805 capacitors (C101, C102) sit on the daughterboard between `SP2_3V3` and `SP2_GND_CONTACT_2`, on the front (header) face at (104.0, 106.5) and (106.5, 106.5), fed by a back-layer tee from the 3.3 V finger track, one via at (103.0, 111.6) and a front-layer track. They are ahead of the mainboard load switch, so they charge straight from the console at power-up with no ramp control: inrush ≈ C × (console 3.3 V rise rate), and that rise rate is unknown. 44 µF nominal (roughly half that effective at 3.3 V for 0805 X5R, DC-bias derived, not measured) is twice the single 22 µF the SD2SP2 Pro puts directly on the same rail. They add little to TX-burst support next to the mainboard's 940 µF; their main value is local decoupling at the connector. Height: 0805 is about 1.25 mm, below the Amphenol header on the same face, so within the owner's height assumption.

### Hold-up power path (2026-12-22, owner direction: most bulk on the daughterboard)

| Ref | Part | Role | Source |
|---|---|---|---|
| U101 | TI LM66100DCK (SC-70-6) | Input ideal diode: edge contact 1 (`SP2_3V3_RAW`) to `SP2_3V3`; `CE` tied to `VOUT` (always-on reverse-current blocking) isolates the console rail | LM66100 datasheet SLVSEZ8A (Jun 2019), sha256 `a2900bf8…e188`: 1.5–5.5 V, 1.5 A, RON 91 mΩ typ / 110 mΩ max at 3.6 V; turns off when VOUT exceeds VIN by VOFF 0–80 mV, within tOFF 2 µs |
| R101 | 33 Ω 1 % 1206 (≥0.25 W) | Charges the bank from `SP2_3V3`; peak 100 mA with the bank empty, τ ≈ 65 ms | derived |
| C103–C108 | 6 × KEMET T520B337M006ATE040, 330 µF 6.3 V polymer, B/3528-20, 40 mΩ | Hold-up bank `SP2_BANK`, 1.98 mF nominal (1.58–2.38 mF) | KEMET T52X datasheet T2076_T52X-530, sha256 `3e09ebf0…2ac` |
| U102 | TI LM66100DCK | Bank-to-rail ideal diode (`CE` to `VOUT`): conducts once `SP2_3V3` falls VON 80–250 mV (150 typ) below the bank; its hysteresis stops a top-off surge through the diode | SLVSEZ8A |
| C4 | removed | the switch output keeps C3 (470 µF) plus ceramics; CT (C2) 47 nF → 22 nF | `study/power-entry-ct.json` |

Derived from datasheet-typical values, not measured (`study/power_entry_ct.py`): switch inrush ≤ 64 mA with 22 nF; console draw at power-up ≤ 164 mA (bank charge + switch inrush, series resistance ignored); typical turn-on ~84 ms (was ~179 ms); hold-up of 1.32–1.65 ms for a 300 mA deficit and 3.96–4.95 ms for 100 mA over a 0.25 V window. Header pin 1 still carries the mainboard load-switch input, so the split-board contract is unchanged at the header.

Why not supercapacitors: common EDLC cells are 2.7 V, so 3.3 V needs two in series with balancing (or a 3.8 V lithium-ion capacitor), small coin types have tens of ohms of ESR, and they leak and age with heat. They would only help behind this same R101/U102 path, for longer dips; the SP2 rail still supplies the average current.

### Height check (2026-12-22)

- KiCad's `CP_EIA-7343-20_Kemet-V` model (kicad-packages3D 9.0.0) measures 7.5 × 4.6 × 2.0 mm with OpenCascade; KEMET gives 1.9 ± 0.1 mm, so ≤2.0 mm. The microSD (Same Sky STEP) is 1.836 mm; the Samtec female socket on the same board is 8.51 mm per Samtec's SSW drawing.
- No DOL-001 SP2 bay model is available. The pinned SD2SP2 Pro repo (MIT, `silverstee1/SD2SP2-Pro@ea06576`) has an outer-board outline identical to this mainboard and carries the same 8.51 mm Samtec socket at the same position, and it fits DOL-001 consoles. C3/C4 sit 6–10 mm from that socket position and are under a quarter of its height, so a 2.0 mm part there is very likely clear; this is inference, not a bay measurement.
- The Pro repo's `SD2SP2-Pro 2.0/STL Cover/SD2SP2 Cover.stl` (README: "fits flush with the outside pcb") is a small printed plug, 11.55 × 21.20 × 17.10 mm (base to 2.6 mm, post to 14.6 mm, rounded cap to 17.1 mm). Its 21.20 mm side matches the board's lower section. **Update (owner, 2026-12-22):** the cover sits on top of the microSD card slot and takes the remaining clearance above it; with that, its registration is inferred as x 99.01–110.56, y 79.78–101.00 on the mainboard, and only the microSD may sit there.
- The Pro README recommends JLCPCB for PCB production (1.2 mm inner, 2.0 mm outer, ENIG minimum). That is a lead for the open fabricator-rules question, not a decision.

### Bulk capacitance sizing (derived, not measured)

The bulk supplies the part of a TX burst above what FIL22 and the console rail deliver; FIL22 still has to carry the average current. Droop ΔV ≈ ΔI·t/C (two 35 mΩ-max polymer parts in parallel, ~17.5 mΩ, add about 4 mV at 240 mA):

| Excess ΔI | 0.3 ms | 0.6 ms | 1 ms |
|---|---|---|---|
| 140 mA | 45–56 mV | 89–112 mV | 149–186 mV |
| 240 mA | 77–96 mV | 153–191 mV | 255–319 mV |

(940 µF nominal / 752 µF at −20 %.) ΔI = 240 mA is ESP32-S3 TX peak 340 mA plus ~100 mA SD write minus an assumed 200 mA from FIL22; 140 mA assumes 300 mA from FIL22. A 1500-byte frame lasts about 0.2 ms at 802.11n MCS7 HT20 (65 Mbps) but about 12 ms at 802.11b 1 Mbps, so the bulk covers high-rate frames and cannot cover long low-rate frames: firmware should avoid 802.11b/low rates and cap TX power. ESP32-S3 needs ≥3.0 V on VDD3P3, so with a 3.3 V SP2 rail the budget for bead drop plus droop is about 0.3 V before measurement.

Turn-on is slower with this much capacitance: about 179 ms typical for the rail, then the 100 ms CHIP_PU RC. Whether that suits GameCube boot timing (when Swiss or IPL first touches SP2) is unverified.

## Confirmed against Espressif (no change)

- RF chip matching C11 / L2 / C12: 1.2–1.8 pF, 2.0–3.0 nH, 1.8–1.2 pF, 0201, CLC, first capacitor with a stub to its ground pad. Values must be tuned per board (S11 near 35+j0, S21 < −35 dB at 4.8 and 7.2 GHz). The schematic's ranges are correct as placeholders.
- XTAL_P series inductor L3: 24 nH initial value, to be adjusted after test.
- CHIP_PU RC: R = 10 kΩ, C = 1 µF.
- Crystal: only 40 MHz is supported; accuracy within ±10 ppm; amplitude > 500 mV recommended.
- ESD protection recommended at the main power entrance (D1) and on the antenna (D2).

## Differences from the Espressif reference worth reviewing

- **VDDA (pins 55/56):** reference uses 1 µF + 10 nF (C3, C2); AllTheFish has a single 0.1 µF (C9).
- **VDD3P3 (pins 2/3):** reference uses 10 µF + 1 µF + 0.1 µF before L1 and 0.1 µF after; AllTheFish has 10 µF (C6), 10 µF (C7), 0.1 µF (C8). The guidelines ask for at least 10 µF on VDD3P3, so the current values meet the stated requirement; the 1 µF mid-value is the difference.

## Crystal load capacitors C16 / C17

Espressif gives C_L = (C1 × C4)/(C1 + C4) + C_stray, then tuning to within ±10 ppm with the Certification and Test Tool in TX tone mode. Values depend on the chosen crystal.

**Candidate crystal:** Murata XRCGB40M000F1S1BR0 (2.0 × 1.6 mm, 40 MHz, 8 pF load). A user on esp32.com reports it as approved by Espressif for ESP32-S3; that is unverified, and Murata's datasheet host is not reachable from this environment. With C_L = 8 pF and an assumed 2–3 pF stray, C16 = C17 ≈ 10–12 pF is the starting estimate (derived, not measured).

## ESD parts

- **D2 (antenna):** candidate onsemi **ESD10201MUT5G** — datasheet ESD10201/D Rev. 2 (September 2025), SHA-256 `9be547e3…a54a1d`: 0.3 pF typical, ±21 V working voltage, IEC 61000-4-2 level 4 (15 kV air / 9 kV contact), 0201 X3DFN2 0.62 × 0.32 mm, RF/antenna application listed. Capacitance is specified at 1 MHz; the 2.4 GHz effect must be included in RF tuning. Land pattern to be checked against the datasheet before use with KiCad's `D_0201_0603Metric`.
- **D1 (3.3 V power entry):** candidate Nexperia **PESD3V3S1ULS** (DFN1006BD-2, unidirectional, high capacitance, rated for 30 kV IEC 61000-4-2 per search results). Nexperia's datasheet server refused automated download (HTTP 403 from Nexperia), so its parameters are unverified here. Alternatives seen: Nexperia PESD3V3U1UL (DFN1006-2, 2.6 pF, data-line part), Diodes D3V3F2UD3LP.

## Still unknown

- **SP2 3.3 V source current:** no published limit. See "SP2 power budget" below. Measure on a DOL-001 before fixing the C2 (CT) value, the inrush budget and the Wi-Fi transmit power.

## SP2 power budget (2026-12-22)

**Provenance:** the owner supplied a summary on 2026-12-22 (source not named) that cites ConsoleArtisan's GameCube reference (https://consoleartisan.com/reference/gamecube/), a Reddit thread on missing SP2 parts on later DOL-001 boards (https://www.reddit.com/r/Gamecube/comments/18c0c0j/missing_sp2_components_on_later_dol001s/) and GBAtemp SD2SP2 threads (pages 4–5). Those pages were not re-read from this environment.

Reported, from those sources:
- Nintendo published no schematic or current rating for SP2's 3.3 V pin.
- SP2 3.3 V comes from the console's main 3.3 V logic rail (DC-DC board, P1 connector pins 3 and 4), shared with Flipper, 1T-SRAM, memory cards and controller logic.
- The feed passes through an SMD ferrite bead, FIL22, on the motherboard underside. Later DOL-001 boards without the SP2 connector leave FIL22 unpopulated, so the pads have no 3.3 V unless it is bridged.

Generic estimates in that summary, not measurements of the GameCube: small 0603/0805 beads "typically" saturate or drop voltage above 200–500 mA; card-edge pins and thin traces "generally" stay under 300–500 mA continuous; an SD2SP2 draws about 30–100 mA.

**Checked here:** ESP32-S3 datasheet v2.2 Table 5-7 (3.3 V, 25 °C, TX at 100 % duty): Wi-Fi TX peak 340 mA (802.11b 1 Mbps @ 21 dBm), 283–291 mA (802.11g/n), RX 88–91 mA; Table 5-8: BLE TX 335 mA @ 21 dBm. The summary's "350–500+ mA" overstates the chip figure.

**Correction:** the SP2 connector carries 3.3 V only (pins: 3.3 V, GND, INT, CLK, DO, DI, CS, GND). 5 V or 12 V would need extra wiring inside the console and would break the drop-in SP2 design.

**Owner decision (2026-12-22):** no 5 V or 12 V supply. The board is powered from SP2's 3.3 V only; the power budget must close within it.

**Derived estimate (not measured):** ESP32-S3 TX peak ~340 mA plus a microSD card writing (~30–100 mA reported above) gives ~370–440 mA peak, inside the range the summary gives for small-bead saturation. Treat FIL22's drop at that load as the main power risk.

**Mitigations to evaluate:**
- Cap Wi-Fi TX power in firmware (`esp_wifi_set_max_tx_power`) and avoid 802.11b at 21 dBm; the datasheet does not list Wi-Fi current at reduced power, so measure it.
- Schedule firmware so SD writes and Wi-Fi TX bursts do not overlap.
- **Adopted:** 2 × 470 µF polymer bulk after U2 (C3/C4), with C2 and C20 resized; see "Adopted" above. The load switch CT (C2) bounds turn-on inrush only, not steady draw.
- Measure on a DOL-001 with FIL22 fitted: SP2 3.3 V at the connector, idle and during TX bursts, and the console's own rail, before fixing the power budget.
- **Fabricator capabilities** (copper-to-edge, minimum silk height, thermal spokes) depend on the chosen fabricator.

## Sources

- KEMET T52X/T530 Polymer Electrolytic Capacitors datasheet T2076_T52X-530 (2026-12-03): https://content.kemet.com/datasheets/KEM_T2076_T52X-530.pdf
- SD2SP2 Pro repository (MIT), pinned `ea0657616986a5dfb90fe1a38fafc9c63941c21b`: README and `SD2SP2-Pro 2.0/STL Cover/SD2SP2 Cover.stl`.

- Espressif ESP32-S3 hardware design guidelines, schematic checklist (online, retrieved 2026-12-22).
- onsemi ESD10201/D Rev. 2: https://www.onsemi.com/download/data-sheet/pdf/esd10201-d.pdf
- Nexperia PESD3V3S1ULS product page: https://www.nexperia.com/product/PESD3V3S1ULS (not retrievable here)
- esp32.com thread on ESP32 crystal recommendation: https://esp32.com/viewtopic.php?p=98190
- ESP32-S3 Series Datasheet v2.2, Tables 5-7 and 5-8 (Espressif).
- GBAtemp thread on SP2 power through a filter bead: https://gbatemp.net/threads/diy-sd2sp2-installed-internally-soldering-a-micro-sd-adapter-to-gamecube-serial-port-2.550301/page-4
