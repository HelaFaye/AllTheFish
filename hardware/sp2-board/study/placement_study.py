#!/usr/bin/env python3
"""Placement study for the AllTheFish SP2 board: does the bare ESP32-S3FH4R2 and everything around
it fit SD2SP2 V1.2a's outline, on the inside face only?

Writes placement-study.kicad_pcb next to this file: the envelope board (../AllTheFish_SP2.kicad_pcb)
with each part group drawn as its courtyard (F.Fab), the antenna's unknown ground clearance
(Dwgs.User) and labels. It is a study, not a layout: no footprints are placed, nothing is routed.
Sizes are KiCad library courtyards (kicad-footprints at eccfd9e); see docs/engineering/board-design.md.
Run it, then check it: python3 placement_study.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# KiCad library courtyards, mm (kicad-footprints eccfd9e)
CY = {"0201": (1.4, 0.7), "0402": (1.82, 0.92), "0603": (2.96, 1.46), "0805": (3.4, 1.96)}

# Board areas (board coordinates as SD2SP2 V1.2a: x right, y down; inserting edge at y 120)
OUTLINE = [(63, 100.5), (83.75, 100.5), (83.75, 105.5), (99.5, 105.5), (99.5, 120), (63, 120)]
FINGER = (72.5, 113, 85.5, 120)            # finger and slots: no parts
SOCKET = (86.5, 109.8, 98.0, 116.96)       # microSD socket pads and body (V1.2a)
UNDER_CARD = (86.5, 105.5, 98.0, 109.8)    # under an inserted card: no parts
VIA_FREE_Y = 116.25                        # no vias below this (D3)
CONTACT_TOP = 112.4                        # top of the finger contacts
CONTACTS = (74.75, 112.4, 83.25, 120)      # the eight contact pads (both faces)
# CLK (contact 4) and GC_IN (contact 6) are on B and must reach the chip on F. They can't pass
# between the F contacts (0.5 mm gaps), and Espressif wants unbroken ground on B under the chip,
# so their vias go in a row between the chip and the contacts: a 0.45-0.5 mm via pad plus
# clearance on each side. Proposal, to confirm with the fab's via rules.
VIA_ROW = 0.9

# Part groups: (name, x0, y0, x1, y1, contents [(package, count)], note)
U1 = (75.47, 103.2, 83.73, 111.46)         # QFN56 courtyard, body centre (79.6, 107.33)
GROUPS = [
    ("U1 ESP32-S3FH4R2", *U1, [], "QFN56 7x7, EPAD 5.7; pin 1 (LNA_IN) top-left; EXI pins 15-19 bottom-left"),
    ("Y1 40 MHz + load C + 24 nH", 77.6, 100.6, 83.6, 103.2, [("2016", 1), ("0201", 6)], ">= 2 mm from XTAL pins 53/54; far from antenna; also VDD3P3_CPU (46) and VDDA (55, 56) caps"),
    ("RF match CLC (chip side)", 73.6, 102.8, 75.4, 104.6, [("0201", 3)], "0201 zigzag at LNA_IN"),
    ("ANT1 2450AT18A100", 63.4, 100.7, 68.0, 103.0, [("ant", 1)], "in a 6.5 x 6.5 mm ground-free corner, as on Johanson's evaluation board"),
    ("Antenna pi match + ESD", 69.6, 100.6, 72.4, 102.6, [("0201", 4)], "pi slots (Johanson recommends) + ESD, just outside the clearance"),
    ("VDD3P3 LC + 2x10uF", 70.4, 105.2, 75.4, 108.2, [("0603", 2), ("0402", 1), ("0201", 4)], "pins 2-3; LC filter per checklist"),
    ("EN RC, GPIO0 pull-up, U0TXD 499R", 70.9, 102.8, 73.5, 104.9, [("0201", 3), ("0402", 1)], "moved out of the antenna corner"),
    ("Power entry: TVS, C1, load switch, C2 CT, C3-C5 bulk", 66.5, 108.4, 75.4, 112.3, [("0402", 3), ("sw", 1), ("0603", 1), ("0805", 2)], "D1, C1 input bypass, C2 CT timing capacitor, U2, C3-C5; bulk TBD from SP2 measurement"),
    ("microSD pull-ups, CLK R, 0.1uF, 10uF; VDD_SPI, RTC caps", 83.8, 105.6, 86.4, 112.8, [("0201", 9), ("0402", 1), ("0603", 1)], "GPIO33-38 (pins 38-43) face the socket; VDD_SPI is pin 29; RTC (pin 20) is bottom-centre with no room beside it"),
    ("Test pads x6", 63.4, 113.3, 72.3, 115.9, [("tp", 6)], "3V3, GND, EN, GPIO0, TXD, RXD"),
    ("Test pads x2 (USB D-/D+)", 63.4, 108.0, 66.3, 112.8, [("tp", 2)], "USB series R near here, not near the chip"),
]
SIZES = dict(CY, **{"2016": (3.0, 2.6), "ant": (4.6, 2.3), "sw": (2.2, 2.2), "tp": (1.5, 1.5)})
# Johanson 2450AT18A100E-AEC detail specification (12/22/2017), p. 2: characterised in a
# 6.5 x 6.5 mm ground-free corner of an evaluation board with 39.5 x 20 mm of ground
ANT_CLEAR = (63.0, 100.5, 69.5, 107.0)


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def inside_outline(r):
    x0, y0, x1, y1 = r
    if x0 < 63 or x1 > 99.5 or y0 < 100.5 or y1 > 120:
        return False
    return not (x1 > 83.75 and y0 < 105.5)   # the notch


def check():
    problems = []
    for name, *r, contents, _ in GROUPS:
        r = tuple(r)
        if not inside_outline(r):
            problems.append("%s leaves the outline" % name)
        for keep, what in ((FINGER, "the finger"), (CONTACTS, "the contacts"), (SOCKET, "the socket"),
                           (UNDER_CARD, "the card")):
            if overlap(r, keep):
                problems.append("%s overlaps %s" % (name, what))
        need = sum(SIZES[p][0] * SIZES[p][1] * n for p, n in contents)
        have = (r[2] - r[0]) * (r[3] - r[1])
        if contents and need > have + 1e-9:
            problems.append("%s: courtyards %.1f mm2 > block %.1f mm2" % (name, need, have))
    for name, *r, _, _ in GROUPS:
        if not name.startswith("ANT1") and overlap(tuple(r), ANT_CLEAR):
            problems.append("%s is inside the antenna's ground-free corner" % name)
    if CONTACT_TOP - U1[3] < VIA_ROW - 1e-9:
        problems.append("U1 is %.2f mm from the contacts; the CLK/GC_IN via row needs %.2f"
                        % (CONTACT_TOP - U1[3], VIA_ROW))
    for i, a in enumerate(GROUPS):
        for b in GROUPS[i + 1:]:
            if overlap(tuple(a[1:5]), tuple(b[1:5])):
                problems.append("%s overlaps %s" % (a[0], b[0]))
    return problems


def report():
    print("%-44s %12s %10s %6s" % ("group", "block mm2", "parts mm2", "fill"))
    tot_b = tot_p = 0
    for name, x0, y0, x1, y1, contents, _ in GROUPS:
        b = (x1 - x0) * (y1 - y0)
        p = sum(SIZES[k][0] * SIZES[k][1] * n for k, n in contents) or b
        tot_b += b; tot_p += p
        print("%-44s %12.1f %10.1f %5.0f%%" % (name, b, p, 100 * p / b))
    print("%-44s %12.1f %10.1f" % ("total", tot_b, tot_p))
    print("U1 courtyard to the top of the contacts: %.2f mm" % (CONTACT_TOP - U1[3]))
    print("antenna ground-free corner: %.1f x %.1f mm (Johanson's evaluation board: 6.5 x 6.5)"
          % (ANT_CLEAR[2] - ANT_CLEAR[0], ANT_CLEAR[3] - ANT_CLEAR[1]))


def board():
    env = open(os.path.join(HERE, "..", "AllTheFish_SP2.kicad_pcb")).read().rstrip().rstrip(")")
    out = [env]
    def rect(r, layer, w=0.08):
        return ('  (gr_rect (start %.2f %.2f) (end %.2f %.2f) (stroke (width %s) (type solid)) (fill none) (layer "%s"))'
                % (r[0], r[1], r[2], r[3], w, layer))
    def text(s, x, y, layer, size=0.45):
        return ('  (gr_text "%s" (at %.2f %.2f) (layer "%s") (effects (font (size %s %s) (thickness 0.06))))'
                % (s, x, y, layer, size, size))
    for i, (name, x0, y0, x1, y1, _, _) in enumerate(GROUPS, 1):
        out.append(rect((x0, y0, x1, y1), "F.Fab"))
        out.append(text(str(i), (x0 + x1) / 2, (y0 + y1) / 2, "F.Fab", 0.8))
    out.append(rect(ANT_CLEAR, "Dwgs.User", 0.15))
    out.append(text("antenna: no copper, both layers (6.5 x 6.5)", 66.2, 99.6, "Dwgs.User"))
    out.append(rect(UNDER_CARD, "Dwgs.User", 0.15))
    out.append(text("under the card: no parts", 92.2, 107.6, "Dwgs.User"))
    out.append(")")
    txt = "\n".join(out) + "\n"
    open(os.path.join(HERE, "placement-study.kicad_pcb"), "w").write(txt)


if __name__ == "__main__":
    report()
    p = check()
    print("\n".join("PROBLEM: " + x for x in p) if p else "no overlaps; every group inside the outline and clear of the finger, socket and card")
    board()
    sys.exit(1 if p else 0)
