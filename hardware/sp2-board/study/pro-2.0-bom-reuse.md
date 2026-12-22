# SD2SP2 Pro 2.0 BOM reuse audit

**Audit date:** 2026-12-19  
**Donor source:** [silverstee1/SD2SP2-Pro](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b), pinned at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`.  
**BOM authority:** the Pro 2.0 README's explicit Outside PCB / Inside PCB BOM lists. Embedded PCB properties and legacy library names are treated as supporting CAD data, not allowed to silently override an explicit MPN when they conflict.

## Disposition

| Pro 2.0 BOM item | Donor MPN / order reference | AllTheFish same-role match | Disposition |
|---|---|---|---|
| Outer J2 female 2×4 socket | Samtec `SSW-104-22-F-D-VS-K-TR`; LCSC C5160819 | Mainboard J1 | **Exact Pro MPN, stock footprint and donor copper selected/retained as-is by owner direction.** Pro copper is 5.04 mm / 3 × 1 mm; Samtec SSW-DVS Rev A recommends 6.10 mm / 2.54 × 1.27 mm. Record the variance; no separate Samtec written-acceptance or footprint-change requirement. Normal fabricator DFM/solderability and physical mating validation remain open. |
| Inner J1 male right-angle 2×4 header | Amphenol `10129382-908002BLF`; LCSC C492432 | Daughterboard J2 | **Selected and implemented.** Pro-derived pad geometry and supplier STEP model are integrated and regression-tested. |
| Outer J3 microSD connector | Same Sky `MSD-4-A`; DigiKey `2223-MSD-4-ACT-ND`; README also lists LCSC C113206 | AllTheFish J2 microSD | **Exact Pro MPN selected in the AllTheFish schematic; footprint remains unassigned.** Same Sky lists the part and DigiKey marks it Active; one other distributor lists EOL/stock-lot, so reconfirm quantity and lead time at procurement. The legacy Molex 105027-0001 entry is not the procurement baseline. Do not copy the Pro embedded J3 footprint/C113206 metadata: donor identifiers and CAD disagree. Build a project footprint from the Same Sky recommended PCB-layout drawing and model the separate card-detect switch/cover ground explicitly before changing the generated schematic. |
| Outer C1, 22 µF | Murata `GRM158R61A226ME15D`; DigiKey `490-GRM158R61A226ME15DCT-ND`; README lists LCSC C3845593 | AllTheFish C3/C4 are 22 µF bulk positions, currently 0805 and value/selection provisional | **Candidate only, not drop-in.** The donor part is 0402, 10 V X5R. Verify effective capacitance at the actual rail voltage, load-switch inrush/transient requirements, placement and assembly robustness before changing the 0805 positions. AllTheFish C1 is a 1 µF pre-switch part and is not the same role. |
| Outer U1 single OR gate | 74AHC1G32; README lists TI `296-1093-1-ND`, Nexperia alternate `1727-3067-1-ND`; LCSC C12488 | No same-role logic stage identified in AllTheFish | **Not reused.** Pro PCB pad nets show U1 inputs connected to outer J2 `DO` and `CS`, output feeding microSD `CMD`, with VCC/GND. AllTheFish has an ESP32-controlled 4-bit SDMMC interface and no equivalent DO/CS-to-CMD logic function. Do not add this gate solely to match the donor BOM. |

## Source conflicts to retain in the record

### MicroSD BOM versus embedded Pro CAD

The Pro 2.0 README names Same Sky `MSD-4-A`, but the Pro outer PCB embeds J3 as `VideoGames_KiCad6:Micro_SD_C113206`, with LCSC property `C113206`. The embedded schematic's J3 datasheet field points to Würth `693072010801`, not Same Sky. Current LCSC catalogue data maps C113206 to SOFNG `TF-015`, not MSD-4-A. These records cannot all identify the same physical connector. The README's explicit manufacturer MPN is the authority. The AllTheFish mainboard schematic now uses a project symbol for exact Same Sky `MSD-4-A` with 8 signal pins, dedicated CD-switch pin 9, and cover-ground pin 10. The physical footprint is deliberately blank; no Pro/Molex land pattern is copied.

**Lifecycle check (2026-12-19):** Same Sky's own catalogue still lists `MSD-4-A` as a 9-contact microSD push-in/auto-eject connector, but current distributor signals conflict: Ecco states that the supplier has discontinued it and lists stock-lot availability, while Future Electronics lists 3,000 global units but zero factory stock and an 8-week lead time. Treat the exact Pro MPN as the preferred *engineering candidate*, not a production-locked part, until Same Sky confirms lifecycle and replenishment status in writing. Do not silently substitute another family member; verify footprint, card-detect pin and mechanical fit separately.

Same Sky's official `MSD-4-A` datasheet describes eight card-signal contacts (DAT2, DAT3/CD, CMD, VDD, CLK, VSS, DAT0, DAT1), a separate normally-open card-detect switch terminal (`CD`), and a cover-ground terminal (`GND`). Its recommended PCB layout shows nine contact/switch lands, four cover-ground lands and two Ø1.00 mm mounting holes. The current manufacturer CAD resource endpoints report no published footprint or 3D model file. The drawing is usable as a source for a new, explicitly project-owned footprint; it is not a license to reuse the mismatched Pro J3 geometry. Record and test the footprint against the dimensions before placing it on a PCB. **Update 2026-12-21:** the lands are now transcribed as `AllTheFish_SP2.pretty/SameSky_MSD-4-A.kicad_mod` from datasheet rev 1.02 page 3, with dimensions in `msd-4-a-land-pattern.json` and regression `schematic/test_msd4a_footprint.py`. As of 2026-12-22 it includes the page 2 housing envelope and is assigned to schematic J2; CI loads it with KiCad and checks it against the transcription.

Sources:
- [Same Sky MSD-4-A product page](https://www.sameskydevices.com/product/interconnect/connectors/memory-card-connectors/sd-card-connectors/msd-4-a)
- [Same Sky MSD-4-A datasheet](https://www.sameskydevices.com/product/resource/msd-4-a.pdf)
- [Same Sky PCB-footprint resource status](https://www.sameskydevices.com/product/resource/pcbfootprint/msd-4-a)
- [LCSC C113206 catalogue entry](https://www.lcsc.com/product-detail/C113206.html)

### Capacitor BOM versus board properties

The Pro 2.0 README specifies Murata `GRM158R61A226ME15D` for C1, but the embedded Pro outer-board C1 footprint carries LCSC property C1525. The current LCSC C1525 record is Samsung `CL05B104KO5NNNC`, 100 nF, 16 V, X7R, 0402—not the README's 22 µF Murata part. Reuse the explicit Murata MPN as a *candidate*, not the contradictory C1525 metadata.

Murata's reference sheet identifies GRM158R61A226ME15 as 0402, X5R, 22 µF, 10 V, ±20%, and states it is for mobile-device applications. That rating alone does not establish effective capacitance at the AllTheFish operating point or suitability for the present power tree. Keep C3/C4 provisional until derating and inrush are assessed.

Sources:
- [Murata GRM158R61A226ME15 reference sheet](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM158R61A226ME15-01A.pdf)
- [LCSC C1525 current product mapping](https://www.lcsc.com/product-detail/C1525.html)

### OR-gate topology

The Pro outer PCB maps U1 pins 1/2 to nets `DO`/`CS`, pin 4 to the microSD `CMD` net, pin 3 to GND and pin 5 to +3.3 V. The 74AHC1G32 is a single 2-input positive OR gate. This is a donor-specific signal-conditioning topology, not a generic SD-card requirement. The AllTheFish 4-bit SDMMC schematic routes its SD data/command/clock bus to the ESP32-S3 and does not expose the same pair of donor signals. Leave U1 out unless a later, evidence-backed interface change creates the same need.

Sources:
- [Pro 2.0 pinned donor schematic/PCB](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b)
- [74AHC1G32 manufacturer function](https://www.nexperia.com/products/analog-logic-ics/logic/gates/or-gates/series/74ahc1g32-74ahct1g32.html)



### Same Sky MSD-4-A electrical and mechanical integration facts (datasheet Rev 1.02, 2024-11-01)

- Rated contact current 0.5 A; rated voltage 30 V; maximum contact resistance 100 mΩ (measured at 20 mV / 100 mA); insulation resistance minimum 1,000 MΩ at 500 Vdc; withstand 100 Vac for one minute.
- Manufacturer specifies 5,000 mating cycles typical, insertion force 10 N maximum and withdrawal force 0.5 N minimum (specified test rate 25 mm/min), operating range −40…+85 °C.
- Package envelope is approximately 16.15 mm across and 14.75 mm in the top-view axis; height 1.80–2.00 mm. Card signal contacts are at 1.10 mm pitch. The recommended PCB layout contains nine signal/switch lands (CD plus contacts 8…1), four cover-ground lands, and two Ø1.00 mm mounting holes on 8.00 mm centres.
- The datasheet explicitly distinguishes the card's DAT3/CD signal (pin 2) from a separate normally-open card-detect switch terminal (`CD`), and identifies a separate cover-ground (`GND`). The present generic KiCad `Connector:Micro_SD_Card` symbol has pins 1–8 plus pin 9 `SHIELD`; it does not represent a dedicated switch terminal. The legacy Molex-derived footprint also has one unnamed contact whose function is not established. Do not guess that this unnamed pad is Same Sky's CD switch or reuse its physical pad layout.
- Same Sky's official resource pages currently provide neither a downloadable PCB footprint nor a downloadable 3D model for this MPN. The official datasheet's recommended PCB layout is the only manufacturer geometry source presently identified; the full drawing must be digitized/check-dimensioned before creating a project evaluation footprint. Do not place it on the mainboard until lifecycle, pad mapping, mechanical fit and switch handling are resolved.

## Next engineering actions

1. Keep the exact Samtec/Amphenol connector pair already implemented.
2. Replace the obsolete Molex microSD procurement baseline with Same Sky `MSD-4-A` only after Same Sky confirms lifecycle/replenishment, the drawing-derived evaluation footprint is dimension-checked, and the separate CD switch/cover-ground pin model is implemented. The current generic SD symbol is incomplete for the dedicated switch contact.
3. Keep the Murata 22 µF MPN as a candidate; evaluate effective capacitance at 3.3 V and power transient/inrush before changing C3/C4 package or BOM.
4. Do not add the Pro OR gate to the AllTheFish SDMMC design without a demonstrated matching signal function.
5. Preserve all unresolved mechanical/electrical checks separately from CI, ERC and QEMU results. No physical or fabrication qualification is claimed.


### Samtec female land-pattern mismatch — current disposition

Samtec's official [SSW-DVS Rev A recommended PCB layout](https://suddendocs.samtec.com/prints/ssw-dvs.pdf) was visually inspected. The 8.64 mm callout is outside-edge span, and 1.78 mm is centreline-to-inner-pad-edge, yielding 6.10 mm between pad-row centres. Recommended pads are 2.54 × 1.27 mm on 2.54 mm pitch. Pro outer J2 has 5.04 mm row centres and 3 × 1 mm pads. Donor pad rows are 1.06 mm closer; donor pads are 0.46 mm longer and 0.27 mm narrower in the respective axes.

The exact Pro MPN/stock-footprint assignment and donor copper remain unchanged by owner direction. The temporary 6.10 mm Samtec footprint was removed from active design to follow the Pro reuse decision, not because its dimensional interpretation was wrong. No Samtec written-acceptance request or land-pattern redesign is required. The 5.04 mm / 3 × 1 mm donor geometry remains a known variance, not a supplier-approved or manufacturer-recommended pattern; complete normal fabricator DFM/solderability and physical mating/contact checks.


## 2026-12-20 — Pro 2.0 BOM source-of-truth reconciliation

### Authority and revision scope

For the Pro **2.0** component list, use the explicit `SD2SP2 PRO 2.0 BOM` section of the pinned donor `README.md` at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`. The separate root-level `Kicad/Outer/jlcpcb/assembly/BOM-Gamecube_SD2SP2PRO.csv` is outside the `SD2SP2-Pro 2.0/Kicad/Outer` project tree and belongs to the earlier project directory. It lists `C1=100n / C1525`; do not treat it as the Pro 2.0 22 µF BOM. The same C1525 property was inherited into Pro 2.0's embedded C1 footprint, so that stale property is not an authoritative part selection.

### Exact Pro 2.0 README MPNs versus embedded PCB properties

| Ref | Pro 2.0 README BOM authority | Pinned Pro 2.0 PCB property | Reuse rule |
|---|---|---|---|
| Outer C1 | Murata `GRM158R61A226ME15D`, DigiKey `490-GRM158R61A226ME15DCT-ND`, LCSC `C3845593` | Value `22u`, 0402 footprint, but stale LCSC `C1525` | Keep README Murata MPN / C3845593 as the intended Pro part. Do not copy C1525. It currently maps to Samsung `CL05B104KO5NNNC`, 100 nF, 16 V X7R 0402. AllTheFish C3/C4 are same-role 22 µF bulk locations; prefer this exact Murata MPN after application-scope, DC-bias, effective-capacitance and inrush checks. |
| Outer J2 | Samtec `SSW-104-22-F-D-VS-K-TR`, LCSC `C5160819` | Stock KiCad female-socket footprint and C5160819 | Exact MPN and stock footprint assignment retained with Pro donor copper as-is. The dimensional variance from Samtec's published recommendation is documented; no written-acceptance or alternate-footprint request is pending. Normal DFM/solderability and physical mating checks remain open. |
| Outer J3 | Same Sky `MSD-4-A`, DigiKey `2223-MSD-4-ACT-ND`; README also prints LCSC `C113206` | Generic Micro_SD_Card symbol/Pro-specific footprint `VideoGames_KiCad6:Micro_SD_C113206`, LCSC `C113206` | The exact Same Sky MPN is the preferred AllTheFish microSD part. Do not copy embedded J3 CAD or C113206: current LCSC C113206 maps to SOFNG `TF-015`, not Same Sky. Build a project-owned, dimension-checked footprint and symbol from the MSD-4-A datasheet's dedicated CD switch and cover-ground terminals. |
| Outer U1 | Primary: TI `296-1093-1-ND` / LCSC `C7470`; Nexperia `1727-3067-1-ND` / `C12488` is explicitly an alternate | 74AHC1G32 value, LCSC `C12488` | The embedded property points to the documented Nexperia alternate, not the README primary TI part. AllTheFish has no matching DO/CS-to-CMD logic function in its 4-bit SDMMC architecture, so do not add U1 merely for BOM similarity. If a later design change requires it, prefer the README's TI primary unless there is a reason to select the Nexperia alternate. |
| Inner J1 | Amphenol `10129382-908002BLF`, LCSC `C492432` | Same LCSC C492432 and corresponding right-angle 2×4 footprint | Exact MPN and Pro-derived geometry/model are already implemented on the AllTheFish daughterboard. |

### Same Sky MSD-4-A supply and CAD status (checked 2026-12-20)

Same Sky's product page continues to list `MSD-4-A` with its 9-contact microSD connector/ejector, normally-open card-detect switch and 1.8 mm height. DigiKey's product record identifies the exact manufacturer MPN, calls its part status **Active**, gives an 8-week standard lead time, and displayed 19,453 units in stock when checked. One other distributor's page continues to show an EOL/stock-lot warning. Treat the manufacturer listing and DigiKey's active listing as positive current evidence; recheck actual ship quantity/date at procurement rather than repeating the other distributor's discontinued claim as the global lifecycle status.

The Same Sky manufacturer's PCB-footprint and 3D-model resource pages currently return "does not exist" for this MPN. The datasheet provides a recommended PCB layout. It identifies eight card-signal contacts plus a separate card-detect switch terminal `CD` and cover-ground `GND`. The recommended land drawing shows eight signal pads at 1.10 mm pitch, a separate CD land, cover-ground lands and two Ø1.00 mm mounting holes at 8.00 mm centres. Use the datasheet drawing as the dimensional authority; do not substitute the old Pro J3 footprint/C113206. The AllTheFish generic microSD symbol (pins 1–8 plus SHIELD) is not a complete model of the dedicated CD switch.

Sources:
- [Pinned Pro 2.0 README/BOM](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/README.md)
- [Pinned Pro 2.0 outer PCB](https://github.com/silverstee1/SD2SP2-Pro/blob/ea0657616986a5dfb90fe1a38fafc9c63941c21b/SD2SP2-Pro%202.0/Kicad/Outer/Gamecube_SD2SP2PRO.kicad_pcb)
- [Same Sky MSD-4-A product page](https://www.sameskydevices.com/product/interconnect/connectors/memory-card-connectors/sd-card-connectors/msd-4-a)
- [Same Sky MSD-4-A Rev 1.02 datasheet](https://www.sameskydevices.com/product/resource/msd-4-a.pdf)
- [DigiKey MSD-4-A exact MPN record](https://www.digikey.com/en/products/detail/same-sky-formerly-cui-devices/MSD-4-A/21796808)
- [Conflicting distributor lifecycle page](https://www.onlinecomponents.com/en/productdetail/same-sky/msd4a-61285635.html)
- [LCSC C113206 current mapping to SOFNG TF-015](https://www.lcsc.com/product-detail/Card-Sockets-Connectors_SOFNG-TF-015_C113206.html)
- [LCSC C1525 current mapping to Samsung CL05B104KO5NNNC](https://www.lcsc.com/product-detail/_Samsung-Electro-Mechanics-CL05B104KO5NNNC_C1525.html)
- [LCSC C3845593 Murata GRM158R61A226ME15D](https://www.lcsc.com/product-detail/C3845593.html)

### Murata C1 — manufacturer scope and effective capacitance gate

The Murata reference sheet identifies `GRM158R61A226ME15D` as a 0402 (1.0 × 0.5 × 0.8 mm maximum) 22 µF, ±20%, 10 V X5R part. The same sheet marks its limited application as **"For only mobile devices"** and warns that high-dielectric MLCC capacitance can change sharply with DC bias. Murata's current SimSurfing record for this exact MPN is available and was updated 2026-12-17, but the AllTheFish operating-point effective capacitance at 3.3 V has not yet been recorded. Do not mark this part adopted for C3/C4 until the SimSurfing DC-bias result at 3.3 V is captured, the required effective bulk capacitance/inrush is known, and Murata's application-scope note is resolved for this GameCube accessory. It remains the first-choice Pro MPN candidate, not yet a qualified AllTheFish selection.

Sources:
- [Murata GRM158R61A226ME15D reference sheet](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM158R61A226ME15-01A.pdf)
- [Murata SimSurfing record for GRM158R61A226ME15D, updated 2026-12-17](https://ds.murata.com/simsurfing/mlcc.html?oripartnumbers=%5B%22GRM158R61A226ME15D%22%5D&partnumbers=%5B%22GRM158R61A226ME15%22%5D&rgear=zzo&rgearinfo=eu-en)
- [JLCPCB C3845593 part record](https://jlcpcb.com/partdetail/C3845593)


### Same Sky exact MPN added to the schematic (2026-12-20)

The generated AllTheFish mainboard schematic now identifies J2 as the exact Pro 2.0 BOM part `Same Sky MSD-4-A` using project symbol `AllTheFish_SP2:SameSky_MSD-4-A`. Its ten logical pins are: eight SD card contacts (1 DAT2, 2 DAT3/CD, 3 CMD, 4 VDD, 5 CLK, 6 VSS, 7 DAT0, 8 DAT1), pin 9 the separate card-detect switch terminal reserved on `SD_CD_SW`, and pin 10 cover ground on GND. The reserved switch net has not been allocated to an ESP32 GPIO. The footprint field is intentionally empty pending an independently dimension-checked project land pattern from the Same Sky drawing; no geometry is inferred from the Pro J3 or Molex footprint. Regression tests check the exact MPN/symbol, card-pin map, switch net, cover-ground net and deliberately unassigned footprint.
