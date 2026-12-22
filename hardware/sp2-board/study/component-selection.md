# Mainboard component selection — open values and candidates

**Status:** source review, 2026-12-22. Values marked *adopted* are in the schematic; *candidate* parts are not, and each needs its datasheet checked before adoption. Nothing here is a hardware measurement.

## Adopted

| Ref | Value | Source |
|---|---|---|
| L1 (VDD3P3 LC filter) | 2.0 nH ±0.1 nH, rated ≥500 mA, 0402 | Espressif ESP32-S3 reference schematic in the ESP32-S3 hardware design guidelines, schematic checklist, "Analog Power Supply" ("L1 2.0nH(0.1nH) 500 mA"; "The inductor's rated current is preferably 500 mA and above"). https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html (guidelines source at espressif/esp-hardware-design-guidelines `8f537c0`) |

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

- **SP2 3.3 V source current:** no published limit found. A forum report says the DOL-001 SP2 3.3 V pin is fed through a filter bead, which limits current, but gives no rating. Measure on a DOL-001 before fixing the C2 (CT) value and the inrush budget.
- **Fabricator capabilities** (copper-to-edge, minimum silk height, thermal spokes) depend on the chosen fabricator.

## Sources

- Espressif ESP32-S3 hardware design guidelines, schematic checklist (online, retrieved 2026-12-22).
- onsemi ESD10201/D Rev. 2: https://www.onsemi.com/download/data-sheet/pdf/esd10201-d.pdf
- Nexperia PESD3V3S1ULS product page: https://www.nexperia.com/product/PESD3V3S1ULS (not retrievable here)
- esp32.com thread on ESP32 crystal recommendation: https://esp32.com/viewtopic.php?p=98190
- GBAtemp thread on SP2 power through a filter bead: https://gbatemp.net/threads/diy-sd2sp2-installed-internally-soldering-a-micro-sd-adapter-to-gamecube-serial-port-2.550301/page-4
