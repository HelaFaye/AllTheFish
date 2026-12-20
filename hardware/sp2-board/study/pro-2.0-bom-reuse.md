# SD2SP2 Pro 2.0 BOM reuse audit

**Audit date:** 2026-12-19  
**Donor source:** [silverstee1/SD2SP2-Pro](https://github.com/silverstee1/SD2SP2-Pro/tree/ea0657616986a5dfb90fe1a38fafc9c63941c21b), pinned at `ea0657616986a5dfb90fe1a38fafc9c63941c21b`.  
**BOM authority:** the Pro 2.0 README's explicit Outside PCB / Inside PCB BOM lists. Embedded PCB properties and legacy library names are treated as supporting CAD data, not allowed to silently override an explicit MPN when they conflict.

## Disposition

| Pro 2.0 BOM item | Donor MPN / order reference | AllTheFish same-role match | Disposition |
|---|---|---|---|
| Outer J2 female 2×4 socket | Samtec `SSW-104-22-F-D-VS-K-TR`; LCSC C5160819 | Mainboard J1 | **Selected and schematic-assigned.** Reuse exact Pro outer J2 stock KiCad footprint ID and pad numbering/orientation. Land pattern still requires manufacturer review. |
| Inner J1 male right-angle 2×4 header | Amphenol `10129382-908002BLF`; LCSC C492432 | Daughterboard J2 | **Selected and implemented.** Pro-derived pad geometry and supplier STEP model are integrated and regression-tested. |
| Outer J3 microSD connector | Same Sky `MSD-4-A`; DigiKey `2223-MSD-4-ACT-ND`; README also lists LCSC C113206 | AllTheFish J2 microSD | **Preferred engineering candidate; lifecycle confirmation required.** Current AllTheFish Molex 105027-0001 entry is obsolete and should not be a new procurement choice. Same Sky's catalogue still lists the Pro MPN, but distributor lifecycle/stock signals conflict; do not production-lock it until Same Sky confirms availability. Reuse the Same Sky MPN only if lifecycle is confirmed, but do not copy the Pro embedded J3 footprint/C113206 metadata: donor identifiers and CAD disagree. Build a project footprint from the Same Sky recommended PCB-layout drawing and model the separate card-detect switch/cover ground explicitly before changing the generated schematic. |
| Outer C1, 22 µF | Murata `GRM158R61A226ME15D`; DigiKey `490-GRM158R61A226ME15DCT-ND`; README lists LCSC C3845593 | AllTheFish C3/C4 are 22 µF bulk positions, currently 0805 and value/selection provisional | **Candidate only, not drop-in.** The donor part is 0402, 10 V X5R. Verify effective capacitance at the actual rail voltage, load-switch inrush/transient requirements, placement and assembly robustness before changing the 0805 positions. AllTheFish C1 is a 1 µF pre-switch part and is not the same role. |
| Outer U1 single OR gate | 74AHC1G32; README lists TI `296-1093-1-ND`, Nexperia alternate `1727-3067-1-ND`; LCSC C12488 | No same-role logic stage identified in AllTheFish | **Not reused.** Pro PCB pad nets show U1 inputs connected to outer J2 `DO` and `CS`, output feeding microSD `CMD`, with VCC/GND. AllTheFish has an ESP32-controlled 4-bit SDMMC interface and no equivalent DO/CS-to-CMD logic function. Do not add this gate solely to match the donor BOM. |

## Source conflicts to retain in the record

### MicroSD BOM versus embedded Pro CAD

The Pro 2.0 README names Same Sky `MSD-4-A`, but the Pro outer PCB embeds J3 as `VideoGames_KiCad6:Micro_SD_C113206`, with LCSC property `C113206`. The embedded schematic's J3 datasheet field points to Würth `693072010801`, not Same Sky. Current LCSC catalogue data maps C113206 to SOFNG `TF-015`, not MSD-4-A. These records cannot all identify the same physical connector. The README's explicit manufacturer MPN is therefore the reusable BOM choice; the old footprint and LCSC code are not accepted as proof of Same Sky compatibility.

**Lifecycle check (2026-12-19):** Same Sky's own catalogue still lists `MSD-4-A` as a 9-contact microSD push-in/auto-eject connector, but current distributor signals conflict: Ecco states that the supplier has discontinued it and lists stock-lot availability, while Future Electronics lists 3,000 global units but zero factory stock and an 8-week lead time. Treat the exact Pro MPN as the preferred *engineering candidate*, not a production-locked part, until Same Sky confirms lifecycle and replenishment status in writing. Do not silently substitute another family member; verify footprint, card-detect pin and mechanical fit separately.

Same Sky's official `MSD-4-A` datasheet describes eight card-signal contacts (DAT2, DAT3/CD, CMD, VDD, CLK, VSS, DAT0, DAT1), a separate normally-open card-detect switch terminal (`CD`), and a cover-ground terminal (`GND`). Its recommended PCB layout shows nine contact/switch lands, four cover-ground lands and two Ø1.00 mm mounting holes. The current manufacturer CAD resource endpoints report no published footprint or 3D model file. The drawing is usable as a source for a new, explicitly project-owned footprint; it is not a license to reuse the mismatched Pro J3 geometry. Record and test the footprint against the dimensions before placing it on a PCB.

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

## Next engineering actions

1. Keep the exact Samtec/Amphenol connector pair already implemented.
2. Replace the obsolete Molex microSD procurement baseline with Same Sky `MSD-4-A` only after the project footprint and correct card-detect/cover-ground pin model are implemented from the official datasheet.
3. Keep the Murata 22 µF MPN as a candidate; evaluate effective capacitance at 3.3 V and power transient/inrush before changing C3/C4 package or BOM.
4. Do not add the Pro OR gate to the AllTheFish SDMMC design without a demonstrated matching signal function.
5. Preserve all unresolved mechanical/electrical checks separately from CI, ERC and QEMU results. No physical or fabrication qualification is claimed.
