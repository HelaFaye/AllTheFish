#!/usr/bin/env python3
"""Generate AllTheFish's preliminary SP2 board schematic (KiCad 7) from a net table.

    hardware/sp2-board/schematic/gen_schematic.py KICAD_SYMBOLS_DIR

KICAD_SYMBOLS_DIR is a checkout of KiCad's symbol library at tag 7.0.9
(https://gitlab.com/kicad/libraries/kicad-symbols). Writes, next to this file:

  AllTheFish_SP2.kicad_sym   project symbols: ESP32-S3FH4R2 (from Espressif's ESP32-S3 Series
                             Datasheet v2.2 pin table) and the SP2 edge finger
  AllTheFish_SP2.kicad_sch   the schematic: every connection is a net label on a pin's end;
                             unused chip pins carry no-connect marks
  nets.json                  the mainboard netlist contract
  AllTheFish_SP2_Daughterboard.kicad_sch / daughterboard-nets.json
                             passive edge-finger to same-numbered 2x4 header sheet/contract

It is preliminary: values marked TBD wait for measurements (SP2 supply, antenna tuning), DNP
parts are footprints kept for later, and the design record (docs/engineering/board-design.md)
says what each choice rests on.
"""
import json
import os
import re
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
NS = uuid.UUID("6f1d3a52-6b0e-4c43-9a1e-a77f15e5a7f1")    # stable UUIDs: the file diffs cleanly


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(str(p) for p in parts)))


# ---- Project symbols --------------------------------------------------------------------

# ESP32-S3FH4R2, QFN56 + EPAD (57), ESP32-S3 Series Datasheet v2.2, pin layout and Table 2-1
ESP_PINS = {
    1: ("LNA_IN", "passive"), 2: ("VDD3P3", "power_in"), 3: ("VDD3P3", "power_in"),
    4: ("CHIP_PU", "input"), 5: ("GPIO0", "bidirectional"), 6: ("GPIO1", "bidirectional"),
    7: ("GPIO2", "bidirectional"), 8: ("GPIO3", "bidirectional"), 9: ("GPIO4", "bidirectional"),
    10: ("GPIO5", "bidirectional"), 11: ("GPIO6", "bidirectional"), 12: ("GPIO7", "bidirectional"),
    13: ("GPIO8", "bidirectional"), 14: ("GPIO9", "bidirectional"), 15: ("GPIO10", "bidirectional"),
    16: ("GPIO11", "bidirectional"), 17: ("GPIO12", "bidirectional"), 18: ("GPIO13", "bidirectional"),
    19: ("GPIO14", "bidirectional"), 20: ("VDD3P3_RTC", "power_in"),
    21: ("XTAL_32K_P/GPIO15", "bidirectional"), 22: ("XTAL_32K_N/GPIO16", "bidirectional"),
    23: ("GPIO17", "bidirectional"), 24: ("GPIO18", "bidirectional"), 25: ("GPIO19/USB_D-", "bidirectional"),
    26: ("GPIO20/USB_D+", "bidirectional"), 27: ("GPIO21", "bidirectional"), 28: ("SPICS1", "bidirectional"),
    29: ("VDD_SPI", "power_out"), 30: ("SPIHD", "bidirectional"), 31: ("SPIWP", "bidirectional"),
    32: ("SPICS0", "bidirectional"), 33: ("SPICLK", "bidirectional"), 34: ("SPIQ", "bidirectional"),
    35: ("SPID", "bidirectional"), 36: ("SPICLK_N", "bidirectional"), 37: ("SPICLK_P", "bidirectional"),
    38: ("GPIO33", "bidirectional"), 39: ("GPIO34", "bidirectional"), 40: ("GPIO35", "bidirectional"),
    41: ("GPIO36", "bidirectional"), 42: ("GPIO37", "bidirectional"), 43: ("GPIO38", "bidirectional"),
    44: ("MTCK/GPIO39", "bidirectional"), 45: ("MTDO/GPIO40", "bidirectional"),
    46: ("VDD3P3_CPU", "power_in"), 47: ("MTDI/GPIO41", "bidirectional"), 48: ("MTMS/GPIO42", "bidirectional"),
    49: ("U0TXD/GPIO43", "bidirectional"), 50: ("U0RXD/GPIO44", "bidirectional"),
    51: ("GPIO45", "bidirectional"), 52: ("GPIO46", "bidirectional"), 53: ("XTAL_N", "passive"),
    54: ("XTAL_P", "passive"), 55: ("VDDA", "power_in"), 56: ("VDDA", "power_in"), 57: ("GND", "power_in"),
}
ESP_LEFT = [2, 3, 55, 56, 20, 46, 29, 57, None, 1, None, 53, 54, None, 4, None, 21, 22]
ESP_RIGHT = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, None, 15, 16, 17, 18, 19, None, 23, 24, 25, 26, 27,
             None, 38, 39, 40, 41, 42, 43, None, 44, 45, 47, 48, None, 49, 50, None, 51, 52, None,
             28, 30, 31, 32, 33, 34, 35, 36, 37]
SP2_PINS = {1: "+3V3", 2: "GND", 3: "INT", 4: "CLK", 5: "GC_OUT", 6: "GC_IN", 7: "CS", 8: "GND"}


def font(size=1.27):
    return "(effects (font (size %s %s)))" % (size, size)


def project_symbols():
    """(lib text, {name: {number: (x, y)}})"""
    pinpos = {}
    out = ['(kicad_symbol_lib (version 20220914) (generator gen_schematic)']

    # ESP32-S3FH4R2: pins 2.54 apart, left and right
    rows = max(len(ESP_LEFT), len(ESP_RIGHT))
    top = (rows // 2) * 2.54
    w = 22.86
    pins, pos = [], {}
    for side, col, x, ang in (("L", ESP_LEFT, -w / 2 - 5.08, 0), ("R", ESP_RIGHT, w / 2 + 5.08, 180)):
        for i, n in enumerate(col):
            if n is None:
                continue
            y = round(top - i * 2.54, 2)
            name, kind = ESP_PINS[n]
            pins.append('      (pin %s line (at %.2f %.2f %d) (length 5.08) (name "%s" %s) (number "%d" %s))'
                        % (kind, x, y, ang, name, font(), n, font()))
            pos[str(n)] = (x, y)
    pinpos["ESP32-S3FH4R2"] = pos
    bottom = round(top - (rows - 1) * 2.54 - 2.54, 2)
    out.append('''  (symbol "ESP32-S3FH4R2" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
    (property "Reference" "U" (at 0 %.2f 0) %s)
    (property "Value" "ESP32-S3FH4R2" (at 0 %.2f 0) %s)
    (property "Footprint" "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP5.6x5.6mm" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Description" "ESP32-S3 with 4 MB quad flash and 2 MB quad PSRAM in package, QFN56 7x7 (EPAD 5.7, datasheet v2.2 fig. 7-2)" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "ESP32-S3FH4R2_0_1"
      (rectangle (start %.2f %.2f) (end %.2f %.2f) (stroke (width 0.254) (type default)) (fill (type background)))
    )
    (symbol "ESP32-S3FH4R2_1_1"
%s
    )
  )''' % (top + 3.81, font(), bottom - 1.27, font(), -w / 2, top + 2.54, w / 2, bottom, "\n".join(pins)))

    # SP2 edge finger: 8 contacts, SD2SP2's assignment
    pins, pos = [], {}
    for n in range(1, 9):
        y = round(8.89 - (n - 1) * 2.54, 2)
        pins.append('      (pin passive line (at -7.62 %.2f 0) (length 2.54) (name "%s" %s) (number "%d" %s))'
                    % (y, SP2_PINS[n], font(), n, font()))
        pos[str(n)] = (-7.62, y)
    pinpos["SP2_EdgeFinger"] = pos
    out.append('''  (symbol "SP2_EdgeFinger" (pin_names (offset 1.016)) (in_bom no) (on_board yes)
    (property "Reference" "J" (at 0 12.7 0) %s)
    (property "Value" "SP2_EdgeFinger" (at 0 -12.7 0) %s)
    (property "Footprint" "AllTheFish_SP2:SP2_EdgeFinger_SD2SP2" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Description" "GameCube Serial Port 2 edge finger, contacts as SD2SP2 V1.2a (MIT, citrus3000psi): 1 +3.3 V, 2/8 GND, 3 INT, 4 CLK, 5 console out, 6 console in, 7 CS" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "SP2_EdgeFinger_0_1"
      (rectangle (start -5.08 11.43) (end 5.08 -11.43) (stroke (width 0.254) (type default)) (fill (type background)))
    )
    (symbol "SP2_EdgeFinger_1_1"
%s
    )
  )''' % (font(), font(), "\n".join(pins)))

    # Abstract 2x4 connector representation: pin numbering only, no physical view or package.
    pins, pos = [], {}
    for row, (left_num, right_num) in enumerate(((1, 2), (3, 4), (5, 6), (7, 8))):
        y = round(3.81 - row * 2.54, 2)
        for n, x, angle in ((left_num, -7.62, 0), (right_num, 7.62, 180)):
            pins.append('      (pin passive line (at %.2f %.2f %d) (length 2.54) (name "~" %s) (number "%d" %s))'
                        % (x, y, angle, font(), n, font()))
            pos[str(n)] = (x, y)
    pinpos["SP2_2x4_LogicalConnector"] = pos
    out.append('''  (symbol "SP2_2x4_LogicalConnector" (pin_names (offset 1.016) hide) (in_bom yes) (on_board yes)
    (property "Reference" "J" (at 0 8.89 0) %s)
    (property "Value" "2x4 logical connector (TBD)" (at 0 -8.89 0) %s)
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Description" "Abstract 2x4 connector: pin-number representation only; no physical viewing side, footprint, pitch, orientation or mating geometry is implied" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "SP2_2x4_LogicalConnector_0_1"
      (rectangle (start -5.08 6.35) (end 5.08 -6.35) (stroke (width 0.254) (type default)) (fill (type background)))
    )
    (symbol "SP2_2x4_LogicalConnector_1_1"
%s
    )
  )''' % (font(), font(), "\n".join(pins)))

    # Same Sky MSD-4-A: eight card contacts, dedicated CD switch, cover ground.
    same_sky_pin_data = [
        ("1", "DAT2", "bidirectional", -22.86, 7.62, 0),
        ("2", "DAT3/CD", "bidirectional", -22.86, 5.08, 0),
        ("3", "CMD", "input", -22.86, 2.54, 0),
        ("4", "VDD", "power_in", -22.86, 0.00, 0),
        ("5", "CLK", "input", -22.86, -2.54, 0),
        ("6", "VSS", "power_in", -22.86, -5.08, 0),
        ("7", "DAT0", "bidirectional", -22.86, -7.62, 0),
        ("8", "DAT1", "bidirectional", -22.86, -10.16, 0),
        ("9", "CD_SW", "passive", 20.32, -12.70, 180),
        ("10", "COVER_GND", "passive", 20.32, -15.24, 180),
    ]
    pins, pos = [], {}
    for number, name, kind, x, y, angle in same_sky_pin_data:
        pins.append(
            '      (pin %s line (at %.2f %.2f %d) (length 3.81) '
            '(name "%s" %s) (number "%s" %s))'
            % (kind, x, y, angle, name, font(), number, font())
        )
        pos[number] = (x, y)
    pinpos["SameSky_MSD-4-A"] = pos
    out.append('''  (symbol "SameSky_MSD-4-A" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
    (property "Reference" "J" (at 0 17.78 0) %s)
    (property "Value" "Same Sky MSD-4-A" (at 0 -20.32 0) %s)
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "https://www.sameskydevices.com/product/resource/msd-4-a.pdf" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Description" "Same Sky MSD-4-A microSD connector; pins 1-8 are card contacts, pin 9 is the separate card-detect switch terminal, and pin 10 is cover ground. Footprint AllTheFish_SP2:SameSky_MSD-4-A from datasheet rev 1.02 pages 2-3." (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "SameSky_MSD-4-A_0_1"
      (rectangle (start -19.05 13.97) (end 16.51 -16.51) (stroke (width 0.254) (type default)) (fill (type background)))
    )
    (symbol "SameSky_MSD-4-A_1_1"
%s
    )
  )''' % (font(), font(), "\n".join(pins)))

    # A schematic-only power flag marks externally supplied/conditioned rails for ERC.
    pinpos["PWR_FLAG"] = {"1": (0.0, 0.0)}
    out.append("""  (symbol "PWR_FLAG" (power) (pin_numbers hide) (pin_names (offset 0) hide)
    (in_bom no) (on_board no)
    (property "Reference" "#FLG" (at 0 -3.81 0) (effects (font (size 1.27 1.27)) hide))
    (property "Value" "PWR_FLAG" (at 0 3.81 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (property "Description" "ERC marker for an external or conditioned power source" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
    (symbol "PWR_FLAG_0_0"
      (pin power_out line (at 0 0 90) (length 0) hide
        (name "~" (effects (font (size 1.27 1.27))))
        (number "1" (effects (font (size 1.27 1.27))))
      )
    )
    (symbol "PWR_FLAG_0_1"
      (polyline (pts (xy 0 0) (xy 0 1.27) (xy -1.016 1.905) (xy 0 2.54) (xy 1.016 1.905) (xy 0 1.27))
        (stroke (width 0) (type default)) (fill (type none)))
    )
  )""")
    out.append(')')
    return "\n".join(out) + "\n", pinpos


# ---- KiCad library symbols ----------------------------------------------------------------

def lib_symbol(libdir, lib, name):
    """The symbol's text from LIB.kicad_sym, and its pins {number: (x, y)}"""
    t = open(os.path.join(libdir, lib + ".kicad_sym")).read()
    i = t.index('\n  (symbol "%s"' % name) + 1
    j = t.index('\n  )', i) + 4
    block = t[i:j]
    if "(extends" in block.split("\n")[0]:
        raise SystemExit("%s:%s extends another symbol; not supported" % (lib, name))
    pins = {}
    for m in re.finditer(r'\(pin \w+ \w+ \(at ([-0-9.]+) ([-0-9.]+) \d+\).*?\(number "([^"]+)"', block, re.S):
        pins[m.group(3)] = (float(m.group(1)), float(m.group(2)))
    return block, pins


# ---- The design: parts and nets -----------------------------------------------------------

# (ref, lib_id, value, footprint, at (x, y), {pin: net}, extra fields)
# Nets: "" = no connection (a no-connect mark). Values "TBD" wait for a measurement.
F_C0201 = "Capacitor_SMD:C_0201_0603Metric"
F_C0402 = "Capacitor_SMD:C_0402_1005Metric"
F_C0603 = "Capacitor_SMD:C_0603_1608Metric"
F_C0805 = "Capacitor_SMD:C_0805_2012Metric"
F_R0201 = "Resistor_SMD:R_0201_0603Metric"
F_L0201 = "Inductor_SMD:L_0201_0603Metric"
F_L0402 = "Inductor_SMD:L_0402_1005Metric"
F_TP = "TestPoint:TestPoint_Pad_D1.0mm"


def parts():
    P = []

    def add(ref, lib_id, value, fp, at, pins, note="", texts=None):
        P.append(dict(ref=ref, lib_id=lib_id, value=value, fp=fp, at=at, pins=pins, note=note, texts=texts))

    esp = {}
    for n, (name, _) in ESP_PINS.items():
        esp[str(n)] = ""
    esp.update({"2": "VDD3P3", "3": "VDD3P3", "55": "+3V3", "56": "+3V3", "20": "+3V3", "46": "+3V3",
                "29": "VDD_SPI", "57": "GND", "1": "RF_CHIP", "53": "XTAL_N", "54": "XTAL_P",
                "4": "CHIP_PU", "5": "BOOT", "15": "SP2_CS", "16": "SP2_GC_OUT", "17": "SP2_CLK",
                "18": "SP2_GC_IN", "19": "SP2_INT", "38": "SD_D1", "39": "SD_D0", "40": "SD_CLK_MCU",
                "41": "SD_CMD", "42": "SD_D3", "43": "SD_D2", "49": "TXD_MCU", "50": "RXD",
                "25": "USB_DM_MCU", "26": "USB_DP_MCU"})
    add("U1", "AllTheFish_SP2:ESP32-S3FH4R2", "ESP32-S3FH4R2", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP5.6x5.6mm",
        (215.9, 139.7), esp, texts=((0, -72.39), (0, -69.85)))

    # Preserve the exact female MPN and stock footprint used by SD2SP2 Pro 2.0 BOM J2.
    add("J1", "AllTheFish_SP2:SP2_2x4_LogicalConnector", "Samtec SSW-104-22-F-D-VS-K-TR (female 2x4)",
        "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical_SMD",
        (60.96, 60.96), {"1": "SP2_3V3", "2": "GND", "3": "SP2_INT", "4": "SP2_CLK", "5": "SP2_GC_OUT",
                         "6": "SP2_GC_IN", "7": "SP2_CS", "8": "GND"},
        "Exact SD2SP2 Pro 2.0 BOM J2 female connector MPN and KiCad library footprint. Vertical SMT / top-entry; retain the Pro pin-1 orientation and verify the complete two-board transform and physical mating before fabrication.",
        texts=((0, -13.97), (0, 13.97)))

    # Power entry: ESD, a load switch with a controlled rise, bulk after it
    add("D1", "Device:D_TVS", "TVS 3.3V TBD", "Diode_SMD:D_0402_1005Metric", (40.64, 101.6),
        {"1": "GND", "2": "SP2_3V3"}, "ESD at the power entry (Espressif checklist); part TBD")
    add("C1", "Device:C", "1uF", F_C0402, (55.88, 104.14), {"1": "SP2_3V3", "2": "GND"},
        "small: a big capacitor before the switch is SP2's inrush")
    add("U2", "Power_Management:TPS22917DBV", "TPS22917DBV", "Package_TO_SOT_SMD:SOT-23-6", (76.2, 104.14),
        {"1": "SP2_3V3", "2": "GND", "3": "SP2_3V3", "4": "SW_CT", "5": "", "6": "+3V3"},
        "load switch: ON tied to VIN; CT sets the rise (candidate part)", texts=((0, -8.89), (0, 10.16)))
    add("C2", "Device:C", "22nF X7R >=10V", F_C0402, (88.9, 116.84), {"1": "SW_CT", "2": "SP2_3V3"},
        "CT-to-VIN timing capacitor; 22 nF from study/power_entry_ct.py (C3 plus ceramics; hold-up bank on the daughterboard)")
    add("C3", "Device:C", "470uF 6.3V polymer", "Capacitor_Tantalum_SMD:CP_EIA-7343-20_Kemet-V", (101.6, 104.14), {"1": "+3V3", "2": "GND"},
        "bulk: rides through Wi-Fi TX bursts so FIL22 sees closer to average current; polarized, pin 1 = anode")
    add("C5", "Device:C", "10uF", F_C0603, (121.92, 104.14), {"1": "+3V3", "2": "GND"},
        "10 uF before the chip (Espressif PCB layout guide)")

    # RF supply: LC filter to VDD3P3 (pins 2, 3), 10 uF per pin
    add("L1", "Device:L", "2.0nH +-0.1nH >=500mA", F_L0402, (147.32, 60.96), {"1": "+3V3", "2": "VDD3P3"},
        "LC filter on VDD3P3; inductance not given in the checklist")
    add("C6", "Device:C", "10uF", F_C0603, (157.48, 71.12), {"1": "VDD3P3", "2": "GND"}, "pin 2")
    add("C7", "Device:C", "10uF", F_C0603, (165.1, 71.12), {"1": "VDD3P3", "2": "GND"}, "pin 3")
    add("C8", "Device:C", "0.1uF", F_C0201, (172.72, 71.12), {"1": "VDD3P3", "2": "GND"})
    # Other supplies
    add("C9", "Device:C", "0.1uF", F_C0201, (147.32, 86.36), {"1": "+3V3", "2": "GND"}, "VDDA (55, 56)")
    add("C10", "Device:C", "0.1uF", F_C0201, (154.94, 86.36), {"1": "+3V3", "2": "GND"}, "VDD3P3_RTC (20)")
    add("C13", "Device:C", "0.1uF", F_C0201, (162.56, 86.36), {"1": "+3V3", "2": "GND"}, "VDD3P3_CPU (46)")
    add("C14", "Device:C", "0.1uF", F_C0201, (170.18, 86.36), {"1": "VDD_SPI", "2": "GND"}, "VDD_SPI")
    add("C15", "Device:C", "1uF", F_C0402, (177.8, 86.36), {"1": "VDD_SPI", "2": "GND"}, "VDD_SPI")

    # Crystal: 40 MHz +-10 ppm; 24 nH series on XTAL_P; load capacitors tuned on the board
    add("Y1", "Device:Crystal_GND24", "40MHz 10ppm", "Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm",
        (154.94, 205.74), {"1": "XTAL_N", "2": "GND", "3": "XTAL_P_Y", "4": "GND"})
    add("L3", "Device:L", "24nH", F_L0201, (175.26, 195.58), {"1": "XTAL_P", "2": "XTAL_P_Y"},
        "series on XTAL_P (Espressif checklist)")
    add("C16", "Device:C", "TBD", F_C0201, (142.24, 220.98), {"1": "XTAL_N", "2": "GND"}, "load, tuned")
    add("C17", "Device:C", "TBD", F_C0201, (167.64, 220.98), {"1": "XTAL_P_Y", "2": "GND"}, "load, tuned")

    # RF: chip-side CLC (C11 shunt, L2 series, C12 shunt: inferred from 'CLC'), antenna pi + ESD
    add("C11", "Device:C", "1.2-1.8pF", F_C0201, (106.68, 157.48), {"1": "RF_CHIP", "2": "GND"},
        "chip-side CLC (Espressif checklist values)")
    add("L2", "Device:L", "2.0-3.0nH", F_L0201, (116.84, 147.32), {"1": "RF_CHIP", "2": "RF_50"})
    add("C12", "Device:C", "1.2-1.8pF", F_C0201, (127.0, 157.48), {"1": "RF_50", "2": "GND"})
    add("C18", "Device:C", "DNP", F_C0201, (63.5, 157.48), {"1": "RF_50", "2": "GND"},
        "antenna pi, tuned on the board (Johanson eval: 1.0 pF)")
    add("L4", "Device:L", "0R TBD", F_L0201, (73.66, 147.32), {"1": "RF_50", "2": "RF_ANT"},
        "antenna pi series (Johanson eval: 3.9 nH)")
    add("C19", "Device:C", "DNP", F_C0201, (83.82, 157.48), {"1": "RF_ANT", "2": "GND"},
        "antenna pi (Johanson eval: 2.7 nH as the shunt there)")
    add("D2", "Device:D_TVS", "RF ESD TBD", "Diode_SMD:D_0201_0603Metric", (45.72, 167.64),
        {"1": "GND", "2": "RF_ANT"}, "antenna ESD (Espressif checklist); low-capacitance part TBD")
    add("AE1", "Device:Antenna_Chip", "2450AT18A100", "RF_Antenna:Johanson_2450AT18x100", (45.72, 147.32),
        {"1": "RF_ANT", "2": ""}, "Johanson 2450AT18A100: 6.5 x 6.5 mm copper-free corner")

    # Enable, boot, console
    add("R1", "Device:R", "10k", F_R0201, (279.4, 50.8), {"1": "+3V3", "2": "CHIP_PU"}, "EN RC")
    add("C20", "Device:C", "10uF", F_C0603, (289.56, 60.96), {"1": "CHIP_PU", "2": "GND"}, "EN RC")
    add("R2", "Device:R", "10k", F_R0201, (304.8, 50.8), {"1": "+3V3", "2": "BOOT"}, "GPIO0 pull-up")
    add("R3", "Device:R", "499R", F_R0201, (330.2, 71.12), {"1": "TXD_MCU", "2": "TXD"}, "U0TXD series")
    add("R4", "Device:R", "22R", F_R0201, (330.2, 101.6), {"1": "USB_DM_MCU", "2": "USB_DM"}, "optional USB")
    add("R5", "Device:R", "22R", F_R0201, (345.44, 101.6), {"1": "USB_DP_MCU", "2": "USB_DP"}, "optional USB")
    add("R6", "Device:R", "10k DNP", F_R0201, (279.4, 101.6), {"1": "+3V3", "2": "SP2_INT"},
        "INT pull-up, only if the console has none; Swiss gives SP2 no interrupt")

    # Same Sky MSD-4-A from the Pro 2.0 BOM: do not reuse the mismatched Pro J3 footprint.
    # Pin 9 is the separate CD switch terminal and is reserved as SD_CD_SW; no MCU GPIO is
    # allocated yet. Pin 10 is cover ground. The footprint is transcribed from the Same Sky
    # datasheet (study/msd-4-a-land-pattern.json); never infer it from C113206 or the Molex pad.
    add("J2", "AllTheFish_SP2:SameSky_MSD-4-A", "Same Sky MSD-4-A", "AllTheFish_SP2:SameSky_MSD-4-A",
        (330.2, 177.8), {"1": "SD_D2", "2": "SD_D3", "3": "SD_CMD", "4": "+3V3", "5": "SD_CLK",
                         "6": "GND", "7": "SD_D0", "8": "SD_D1", "9": "SD_CD_SW", "10": "GND"},
        "Exact Pro 2.0 BOM MPN. Dedicated CD switch is represented on pin 9 but not routed to an MCU GPIO yet; pin 10 is cover ground. Footprint transcribed from Same Sky datasheet rev 1.02 pages 2-3.")
    add("R7", "Device:R", "33R", F_R0201, (279.4, 152.4), {"1": "SD_CLK_MCU", "2": "SD_CLK"}, "CLK series 22-33 R")
    for k, (ref, net) in enumerate((("R8", "SD_CMD"), ("R9", "SD_D0"), ("R10", "SD_D1"),
                                    ("R11", "SD_D2"), ("R12", "SD_D3"))):
        add(ref, "Device:R", "10k", F_R0201, (264.16 + 10.16 * k, 210.82), {"1": "+3V3", "2": net}, "SD pull-up")
    add("C21", "Device:C", "0.1uF", F_C0201, (355.6, 147.32), {"1": "+3V3", "2": "GND"}, "card")
    add("C22", "Device:C", "10uF", F_C0603, (365.76, 147.32), {"1": "+3V3", "2": "GND"}, "card")

    # ERC source annotations: SP2 contact 1 is the board's external 3.3 V source;
    # L1 feeds the filtered VDD3P3 rail; GND is the common return.
    for ref, net, at in (
        ("#FLG01", "SP2_3V3", (152.4, 241.3)),
        ("#FLG02", "VDD3P3", (177.8, 241.3)),
        ("#FLG03", "GND", (203.2, 241.3)),
    ):
        add(ref, "AllTheFish_SP2:PWR_FLAG", "PWR_FLAG", "", at, {"1": net},
            "ERC source marker; no physical component", texts=((0, -1.905), (0, 3.81)))

    # Test pads: programming over UART0 with GPIO0 (USB optional)
    for k, (ref, net) in enumerate((("TP1", "+3V3"), ("TP2", "GND"), ("TP3", "CHIP_PU"), ("TP4", "BOOT"),
                                    ("TP5", "TXD"), ("TP6", "RXD"), ("TP7", "USB_DM"), ("TP8", "USB_DP"))):
        add(ref, "Connector:TestPoint", net, F_TP, (355.6 + 7.62 * (k % 4), 45.72 + 22.86 * (k // 4)), {"1": net})
    return P


def daughterboard_parts():
    """Passive eight-way pass-through: SP2 edge contacts to same-numbered 2x4 header pins.

    The committed daughterboard sheet has since been edited by hand (Pro footprints, and
    2026-12-22 bulk capacitors C101/C102, 22 uF on SP2_3V3 to SP2_GND_CONTACT_2, and the input
    ideal diode U101 plus hold-up bank R101/C103-C108/U102), so this function no longer
    reproduces it; edit the committed sheet and daughterboard-nets.json. Edge contact 1 is
    SP2_3V3_RAW (into U101); header pin 1 stays SP2_3V3.
    """
    nets = {
        "1": "SP2_3V3", "2": "SP2_GND_CONTACT_2", "3": "SP2_INT", "4": "SP2_CLK",
        "5": "SP2_GC_OUT", "6": "SP2_GC_IN", "7": "SP2_CS", "8": "SP2_GND_CONTACT_8",
    }
    contact_nets = dict(nets, **{"1": "SP2_3V3_RAW"})
    return [
        dict(ref="J1", lib_id="AllTheFish_SP2:SP2_EdgeFinger", value="SP2 edge fingers",
             fp="AllTheFish_SP2:SP2_EdgeFinger_SD2SP2", at=(60.96, 76.20),
             pins=contact_nets, note="Passive insertion daughterboard; reference edge-finger CAD geometry only.",
             texts=((0, -13.97), (0, 13.97))),
        dict(ref="J2", lib_id="AllTheFish_SP2:SP2_2x4_LogicalConnector", value="male right-angle 2x4 header (TBD)",
             fp="", at=(165.10, 76.20), pins=nets,
             note="Male right-angle daughterboard header; exact part/footprint and entry orientation TBD. Logical pin numbering only.",
             texts=((0, -8.89), (0, 8.89))),
    ]


def write_daughterboard_schematic(sym_text, own_pins):
    """Write the passive daughterboard sheet and its source-level net contract."""
    parts = daughterboard_parts()
    lib_blocks, pins_of = {}, {}
    for part in parts:
        name = part["lib_id"].split(":")[1]
        i = sym_text.index('\n  (symbol "%s"' % name) + 1
        block = sym_text[i:sym_text.index('\n  )', i) + 4]
        lib_blocks[part["lib_id"]] = block.replace(
            '(symbol "%s"' % name, '(symbol "%s"' % part["lib_id"], 1
        )
        pins_of[part["lib_id"]] = own_pins[name]
    root = uid("daughterboard", "root")
    out = [
        '(kicad_sch (version 20230121) (generator gen_schematic)',
        '  (uuid %s)' % root,
        '  (paper "A4")',
        '  (title_block (title "AllTheFish SP2 insertion daughterboard - PRELIMINARY") (date "2026-12-19") (rev "0.1")',
        '    (comment 1 "Passive one-to-one schematic only; not a physical connector drawing")',
        '    (comment 2 "J2 is the male right-angle 2x4 header; exact part, footprint and orientation are TBD")',
        '    (comment 3 "J1 uses SD2SP2-derived edge-finger CAD geometry; V1.3 not physically qualified")',
        '    (comment 4 "Preserve curved/arc bay clearance; no mechanical envelope is defined here")',
        '  )', '  (lib_symbols'
    ]
    for block in lib_blocks.values():
        out.append("    " + block.replace("\n", "\n  "))
    out.append('  )')
    nets = {}
    for part in parts:
        x0, y0 = part["at"]
        pins = pins_of[part["lib_id"]]
        (rx, ry), (vx, vy) = part["texts"]
        props = [("Reference", part["ref"], (x0 + rx, y0 + ry)),
                 ("Value", part["value"], (x0 + vx, y0 + vy)),
                 ("Footprint", part["fp"], (x0, y0)),
                 ("Note", part["note"], (x0, y0))]
        out.append('  (symbol (lib_id "%s") (at %.2f %.2f 0) (unit 1) (in_bom yes) (on_board yes) (dnp no)'
                   % (part["lib_id"], x0, y0))
        out.append('    (uuid %s)' % uid("daughterboard", part["ref"]))
        for name, value, (px, py) in props:
            hide = " hide" if name in ("Footprint", "Note") else ""
            out.append('    (property "%s" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))%s))'
                       % (name, value.replace('"', "'"), px, py, hide))
        for number in pins:
            out.append('    (pin "%s" (uuid %s))' %
                       (number, uid("daughterboard", part["ref"], "pin", number)))
        out.append('    (instances (project "AllTheFish_SP2_Daughterboard" (path "/%s" (reference "%s") (unit 1))))'
                   % (root, part["ref"]))
        out.append('  )')
        for number, (px, py) in pins.items():
            x, y = round(x0 + px, 2), round(y0 - py, 2)
            net = part["pins"].get(number, "")
            if not net:
                out.append('  (no_connect (at %.2f %.2f) (uuid %s))'
                           % (x, y, uid("daughterboard", part["ref"], "nc", number)))
                continue
            nets.setdefault(net, []).append("%s.%s" % (part["ref"], number))
            angle = 180 if px < 0 else 0
            justify = "right" if angle == 180 else "left"
            out.append('  (label "%s" (at %.2f %.2f %d) (effects (font (size 1.016 1.016)) (justify %s bottom)) (uuid %s))'
                       % (net, x, y, angle, justify,
                          uid("daughterboard", part["ref"], "label", number)))
    out.extend(['  (sheet_instances (path "/" (page "1")))', ')'])
    open(os.path.join(HERE, "AllTheFish_SP2_Daughterboard.kicad_sch"), "w").write("\n".join(out) + "\n")
    json.dump({name: sorted(pins) for name, pins in sorted(nets.items())},
              open(os.path.join(HERE, "daughterboard-nets.json"), "w"), indent=1)


LIB_OF = {"Device": "Device", "Connector": "Connector", "Power_Management": "Power_Management"}


# ---- Writing the schematic -----------------------------------------------------------------

def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    libdir = sys.argv[1]
    sym_text, own_pins = project_symbols()
    open(os.path.join(HERE, "AllTheFish_SP2.kicad_sym"), "w").write(sym_text)

    P = parts()
    lib_blocks, pins_of = {}, {}
    for p in P:
        lib, name = p["lib_id"].split(":")
        if p["lib_id"] in lib_blocks:
            continue
        if lib == "AllTheFish_SP2":
            t = sym_text
            i = t.index('\n  (symbol "%s"' % name) + 1
            block = t[i:t.index('\n  )', i) + 4]
            pins_of[p["lib_id"]] = own_pins[name]
        else:
            block, pins_of[p["lib_id"]] = lib_symbol(libdir, LIB_OF[lib], name)
        lib_blocks[p["lib_id"]] = block.replace('(symbol "%s"' % name, '(symbol "%s"' % p["lib_id"], 1)

    root = uid("root")
    out = ['(kicad_sch (version 20230121) (generator gen_schematic)',
           '  (uuid %s)' % root, '  (paper "A3")',
           '  (title_block (title "AllTheFish SP2 board - PRELIMINARY") (date "2026-12-15") (rev "0.1")',
           '    (comment 1 "Concept only: not reviewed, not for layout")',
           '    (comment 2 "TBD: waits for a measurement; DNP: kept for tuning")',
           '    (comment 3 "Basis: docs/engineering/board-design.md")',
           '    (comment 4 "Connections: net labels on pin ends")',
           '  )',
           '  (lib_symbols']
    for b in lib_blocks.values():
        out.append("    " + b.replace("\n", "\n  "))
    out.append('  )')

    nets = {}
    for p in P:
        x0, y0 = p["at"]
        pins = pins_of[p["lib_id"]]
        (rx, ry), (vx, vy) = p["texts"] or ((2.54, -6.35), (2.54, 6.35))
        props = [('Reference', p["ref"], (x0 + rx, y0 + ry)), ('Value', p["value"], (x0 + vx, y0 + vy)),
                 ('Footprint', p["fp"], (x0, y0)), ('Note', p["note"], (x0, y0))]
        is_power_flag = p["ref"].startswith("#FLG")
        in_bom = "no" if is_power_flag else "yes"
        on_board = "no" if is_power_flag else "yes"
        out.append('  (symbol (lib_id "%s") (at %.2f %.2f 0) (unit 1) (in_bom %s) (on_board %s) (dnp %s)'
                   % (p["lib_id"], x0, y0, in_bom, on_board, "yes" if "DNP" in p["value"] else "no"))
        out.append('    (uuid %s)' % uid(p["ref"]))
        for k, (name, val, (px, py)) in enumerate(props):
            hide = " hide" if name in ("Footprint", "Note") or (name == "Value" and p["lib_id"].endswith("TestPoint")) or (is_power_flag and name == "Reference") else ""
            out.append('    (property "%s" "%s" (at %.2f %.2f 0) (effects (font (size 1.27 1.27))%s))'
                       % (name, val.replace('"', "'"), px, py, hide))
        for num in pins:
            out.append('    (pin "%s" (uuid %s))' % (num, uid(p["ref"], "pin", num)))
        out.append('    (instances (project "AllTheFish_SP2" (path "/%s" (reference "%s") (unit 1))))' % (root, p["ref"]))
        out.append('  )')
        for num, (px, py) in pins.items():
            x, y = round(x0 + px, 2), round(y0 - py, 2)
            net = p["pins"].get(num, "")
            if not net:
                out.append('  (no_connect (at %.2f %.2f) (uuid %s))' % (x, y, uid(p["ref"], "nc", num)))
                continue
            # KiCad omits schematic-only ERC source markers (on_board=no) from its exported netlist.
            # Keep them in the schematic for ERC, but compare only physical/on-board pins here.
            if not is_power_flag:
                nets.setdefault(net, []).append("%s.%s" % (p["ref"], num))
            ang = 180 if px < 0 else 0
            just = "right" if ang == 180 else "left"
            if p["lib_id"] == "AllTheFish_SP2:SameSky_MSD-4-A" and num == "9":
                # This reserved signal intentionally has only one component pin today.
                # A global label expresses the future cross-sheet net without fabricating
                # a second connection; KiCad 9 reports its single-pin state as a warning.
                out.append('  (global_label "%s" (shape passive) (at %.2f %.2f %d) '
                           '(fields_autoplaced yes) '
                           '(effects (font (size 1.016 1.016)) (justify %s)) '
                           '(uuid %s))'
                           % (net, x, y, ang, just, uid(p["ref"], "label", num)))
            else:
                out.append('  (label "%s" (at %.2f %.2f %d) (effects (font (size 1.016 1.016)) (justify %s bottom)) (uuid %s))'
                           % (net, x, y, ang, just, uid(p["ref"], "label", num)))
        missing = set(p["pins"]) - set(pins)
        if missing:
            raise SystemExit("%s: no pins %s on %s" % (p["ref"], sorted(missing), p["lib_id"]))
    out.append('  (sheet_instances (path "/" (page "1")))')
    out.append(')')
    open(os.path.join(HERE, "AllTheFish_SP2.kicad_sch"), "w").write("\n".join(out) + "\n")
    json.dump({k: sorted(v) for k, v in sorted(nets.items())}, open(os.path.join(HERE, "nets.json"), "w"), indent=1)
    write_daughterboard_schematic(sym_text, own_pins)
    print("%d parts, %d nets" % (len(P), len(nets)))


if __name__ == "__main__":
    main()
