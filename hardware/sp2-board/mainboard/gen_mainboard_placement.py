#!/usr/bin/env python3
"""Generate the preliminary AllTheFish SP2 mainboard placement study.

Run inside KiCad 9's Python (pcbnew), for example in the pinned CI image:

    python3 hardware/sp2-board/mainboard/gen_mainboard_placement.py \
        --footprint-dir /usr/share/kicad/footprints

It writes hardware/sp2-board/AllTheFish_SP2_Mainboard.kicad_pcb (and pcbnew writes the
matching .kicad_pro, which holds the net-class clearance; commit both) from:
  * the pinned SD2SP2 Pro 2.0 outer-board outline (copied below verbatim),
  * the mainboard schematic's reference -> footprint assignments, and
  * schematic/nets.json for pad nets (so KiCad shows the ratsnest).

PRELIMINARY PLACEMENT STUDY - NOT FOR FABRICATION. No tracks or zones are
routed. AGENTS.md forbids production layout while the P0 connector,
out-of-band control, power-domain and interface blockers remain open.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
BOARD_DIR = HERE.parent
SCHEMATIC = BOARD_DIR / "schematic" / "AllTheFish_SP2.kicad_sch"
NETS = BOARD_DIR / "schematic" / "nets.json"
PROJECT_LIB = BOARD_DIR / "AllTheFish_SP2.pretty"
OUTPUT = BOARD_DIR / "AllTheFish_SP2_Mainboard.kicad_pcb"

# SD2SP2 Pro 2.0 outer board Edge.Cuts, silverstee1/SD2SP2-Pro@ea0657616986a5dfb90fe1a38fafc9c63941c21b,
# "SD2SP2-Pro 2.0/Kicad/Outer/Gamecube_SD2SP2PRO.kicad_pcb" (seven gr_line segments, mm).
PRO_OUTER_EDGE = [
    ((74.064286, 54.67), (95.564286, 54.67)),
    ((95.564286, 54.67), (102.1, 61.97)),
    ((102.1, 61.97), (102.1, 79.78)),
    ((102.1, 79.78), (110.564286, 79.78)),
    ((110.564286, 79.78), (110.564286, 101.0)),
    ((110.564286, 101.0), (74.064286, 101.0)),
    ((74.064286, 101.0), (74.064286, 54.67)),
]

# (x, y, rotation deg). J1 and J2 follow the Pro outer J2 and J3 placements; the rest is
# a first floorplan for courtyard/fit checking only.
PLACEMENT = {
    # SP2 receptacle: Pro outer J2 position and 0 deg board-local rotation.
    "J1": (89.064, 65.0, 0),
    # microSD: Pro outer J3 at (95.8, 87.8, 90) uses the same land pattern; our origin is the
    # hole line, (-2.25, 10.75) in Pro J3's frame, so the card face is flush with the +x edge.
    "J2": (106.55, 90.05, 90),
    # Power entry next to the receptacle; CHIP_PU/BOOT RC (R1, C20, R2) by their test points TP3/TP4.
    "D1": (88.0, 72.8, 0), "C1": (90.4, 72.8, 0), "U2": (97.2, 64.8, 90), "C2": (99.9, 64.8, 90),
    # C3: 470 uF polymer bulk (7343-20) on the receptacle side (the former C4 spot), which keeps the
    # corridor beside the strip free for the SP2/USB lines. The hold-up bank (C103-C108) is on the
    # daughterboard; C4 was removed 2026-12-22.
    "C3": (95.8, 76.6, 0), "C5": (99.9, 70.6, 90),
    "R6": (93.0, 72.8, 0),
    # ESP32-S3 behind the daughterboard, rotated 90 deg so its GPIO side (pins 15-28) faces the
    # daughterboard strip and the RF/VDD3P3 corner (pins 1-3) and crystal pins (53/54) face the
    # antenna corner. Decoupling by pin group: VDD3P3 (pins 2/3) below, VDDA (55/56) and
    # VDD3P3_CPU (46) on the left, VDD_SPI (29) and VDD3P3_RTC (20) along the top.
    "U1": (81.0, 82.0, 90),
    "L1": (84.2, 88.0, 90), "C6": (81.3, 87.7, 90), "C7": (82.9, 87.7, 90), "C8": (80.0, 87.0, 90),
    "C9": (75.5, 80.6, 90), "C10": (75.5, 84.6, 90),
    # C13 (VDD3P3_RTC, pin 20) sits under the daughterboard edge, in the C13 notch window below, above
    # the GPIO pins so it does not block their exits toward the strip.
    "C13": (85.7, 77.9, 90),
    "C14": (82.6, 77.2, 0), "C15": (80.6, 77.3, 0),
    "R1": (82.2, 57.6, 90), "C20": (82.7, 60.4, 0), "R2": (83.6, 57.6, 90),
    # Crystal on the left of the RF column, next to XTAL pins 53/54.
    "Y1": (75.9, 88.5, 90), "C16": (75.2, 91.0, 90), "C17": (76.6, 91.0, 90), "L3": (75.4, 86.3, 0),
    # RF path from pin 1 (78.4, 85.44): series parts L2 and L4 in a column at x 78.4, shunt parts beside
    # it with pin 1 on the column (C11 on RF_CHIP; C12/C18 on RF_50; C19 and ESD D2 on RF_ANT), then the
    # antenna in the no-ground corner; antenna feed (pad 1) points toward the ground plane (+270 deg).
    "C11": (78.72, 86.8, 0), "L2": (78.4, 88.0, 270), "C12": (78.72, 89.2, 0), "C18": (78.08, 89.9, 180),
    "L4": (78.4, 91.1, 270), "C19": (78.72, 92.3, 0), "D2": (78.08, 93.1, 0), "R3": (88.6, 93.0, 0),
    "AE1": (77.3, 98.4, 270),
    # SD card series and pull-up resistors, between U1 and the card contacts.
    "R7": (92.8, 88.0, 90), "R8": (92.8, 84.8, 90), "R9": (92.8, 86.4, 90), "R10": (92.8, 89.6, 90),
    "R11": (92.8, 91.2, 90), "R12": (92.8, 92.8, 90), "C21": (93.4, 82.0, 0), "C22": (93.6, 95.0, 90),
    # Test points and USB series resistors in the upper-left area.
    "TP1": (76.4, 57.6, 0), "TP2": (79.4, 57.6, 0), "TP3": (76.4, 60.6, 0), "TP4": (79.4, 60.6, 0),
    "TP5": (76.4, 63.6, 0), "TP6": (79.4, 63.6, 0), "TP7": (76.4, 66.6, 0), "TP8": (79.4, 66.6, 0),
    "R4": (82.2, 66.0, 90), "R5": (82.2, 68.0, 90),
}

# Antenna no-ground corner: 6.5 x 6.5 mm, as on Johanson's 2450AT18A100-EB1SMA evaluation board
# (datasheet 2450AT18A100E-AEC, 12/22/2017, page 2), with the feed end toward the ground plane.
# Vias and copper pours are excluded on all copper layers (tracks are allowed for the antenna
# feed); the matching network sits just outside. Matching values must be re-tuned on this board.
ANTENNA_KEEPOUT = [(74.064286, 94.5), (80.564286, 94.5), (80.564286, 101.0), (74.064286, 101.0)]


# Daughterboard edge strip (derived, hardware/sp2-board/assembly/README.md): under the provisional
# mating transform the 1.2 mm daughterboard stands on mainboard x 85.45-86.65, y 58.09-94.59 with
# its top edge resting on the board. Mainboard parts may sit under that edge only inside a
# daughterboard top-edge notch; daughterboard x maps to mainboard y as y = x_d - 15.9703.
# Notch windows (mainboard y): J1's lands under the Pro's 0.5 mm step (daughterboard x
# 75.56-87.56) and C13 under a 0.6 mm notch (daughterboard x 92.90-94.95). Footprints and pads
# are kept out of the rest of the strip.
DAUGHTERBOARD_TO_MAINBOARD_Y = -15.9703
DAUGHTERBOARD_STRIP = (85.2, 57.8, 86.9, 94.9)
DAUGHTERBOARD_NOTCH_WINDOWS = [
    # The step spans mainboard y 59.59-71.59; J1's pads (y 60.69-69.31) and generic body (from
    # y 59.92) are inside it, but its courtyard starts at 59.35, so the window opens at 59.3.
    ("J1_PRO_STEP", 59.3, 87.564286 + DAUGHTERBOARD_TO_MAINBOARD_Y),
    ("C13_NOTCH", 92.9 + DAUGHTERBOARD_TO_MAINBOARD_Y, 94.95 + DAUGHTERBOARD_TO_MAINBOARD_Y),
]


def strip_keepouts():
    x0, y0, x1, y1 = DAUGHTERBOARD_STRIP
    out, y = [], y0
    for _name, wy0, wy1 in sorted(DAUGHTERBOARD_NOTCH_WINDOWS, key=lambda w: w[1]):
        if wy0 > y:
            out.append((x0, y, x1, wy0))
        y = max(y, wy1)
    if y < y1:
        out.append((x0, y, x1, y1))
    return [(f"DAUGHTERBOARD_EDGE_STRIP_{i}", r) for i, r in enumerate(out, 1)]


def schematic_parts() -> dict[str, str]:
    text = SCHEMATIC.read_text(encoding="utf-8")
    parts = {}
    for m in re.finditer(r'\n  \(symbol \(lib_id "[^"]+"\)(.*?)\n  \)', text, re.S):
        body = m.group(1)
        ref = re.search(r'\(property "Reference" "([^"]+)"', body)
        fp = re.search(r'\(property "Footprint" "([^"]*)"', body)
        if ref and not ref.group(1).startswith("#") and fp and fp.group(1):
            parts[ref.group(1)] = fp.group(1)
    return parts


def vec(x: float, y: float):
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def build(footprint_dir: Path, output: Path) -> None:
    parts = schematic_parts()
    missing = sorted(set(parts) - set(PLACEMENT))
    extra = sorted(set(PLACEMENT) - set(parts))
    if missing or extra:
        raise SystemExit(f"placement table out of step with schematic: missing {missing}, extra {extra}")
    nets = json.loads(NETS.read_text(encoding="utf-8"))
    pad_net = {}
    for net, pins in nets.items():
        for pin in pins:
            pad_net[pin] = net

    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(2.0))
    # Provisional fabricator assumption: 0.15 mm default clearance, so KiCad 0201/0.4 mm QFN pads pass.
    ds.m_NetSettings.GetDefaultNetclass().SetClearance(pcbnew.FromMM(0.15))
    net_items = {}
    for net in sorted(nets):
        item = pcbnew.NETINFO_ITEM(board, net)
        board.Add(item)
        net_items[net] = item

    for a, b in PRO_OUTER_EDGE:
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(vec(*a))
        seg.SetEnd(vec(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(pcbnew.FromMM(0.05))
        board.Add(seg)

    for ref in sorted(parts, key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))):
        nickname, name = parts[ref].split(":", 1)
        lib = PROJECT_LIB if nickname == "AllTheFish_SP2" else footprint_dir / f"{nickname}.pretty"
        fp = pcbnew.FootprintLoad(str(lib), name, True)
        if fp is None:
            raise SystemExit(f"{ref}: cannot load {parts[ref]} from {lib}")
        fp.SetFPID(pcbnew.LIB_ID(nickname, name))
        fp.SetReference(ref)
        x, y, rot = PLACEMENT[ref]
        board.Add(fp)
        fp.SetPosition(vec(x, y))
        fp.SetOrientationDegrees(rot)
        # Dense placement: carry reference designators on F.Fab rather than silkscreen.
        reftext = fp.Reference()
        reftext.SetLayer(pcbnew.F_Fab)
        reftext.SetTextSize(vec(0.5, 0.5))
        reftext.SetTextThickness(pcbnew.FromMM(0.08))
        for pad in fp.Pads():
            num = str(pad.GetNumber())
            net = pad_net.get(f"{ref}.{num}")
            if net is None and ref == "U1" and num in ("57", "EP", ""):
                net = "GND"  # exposed pad
            if net is not None:
                pad.SetNet(net_items[net])

    zone = pcbnew.ZONE(board)
    zone.SetIsRuleArea(True)
    # Tracks stay allowed so the 50 ohm feed can reach the antenna pad, as in Johanson's layout;
    # vias and copper pour are excluded so the corner stays free of ground.
    zone.SetDoNotAllowTracks(False)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowCopperPour(True)
    zone.SetDoNotAllowFootprints(False)
    zone.SetZoneName("ANTENNA_NO_GROUND_6P5MM")
    lset = pcbnew.LSET()
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        lset.AddLayer(layer)
    zone.SetLayerSet(lset)
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in ANTENNA_KEEPOUT:
        outline.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(zone)

    for name, (x0, y0, x1, y1) in strip_keepouts():
        strip = pcbnew.ZONE(board)
        strip.SetIsRuleArea(True)
        strip.SetDoNotAllowTracks(False)
        strip.SetDoNotAllowVias(False)
        strip.SetDoNotAllowPads(True)
        strip.SetDoNotAllowCopperPour(False)
        strip.SetDoNotAllowFootprints(True)
        strip.SetZoneName(name)
        strip.SetLayer(pcbnew.F_Cu)
        so = strip.Outline()
        so.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            so.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        board.Add(strip)

    # Inner planes: In1.Cu solid GND reference under the RF/digital layer, In2.Cu +3V3. Both are
    # marked as power layers so Specctra export hands them to the autorouter as planes. The
    # antenna rule area above keeps both pours out of the no-ground corner.
    outline_pts = [a for a, _b in PRO_OUTER_EDGE]
    for layer, net in ((pcbnew.In1_Cu, "GND"), (pcbnew.In2_Cu, "+3V3")):
        board.SetLayerType(layer, pcbnew.LT_POWER)
        plane = pcbnew.ZONE(board)
        plane.SetLayer(layer)
        plane.SetNet(net_items[net])
        plane.SetZoneName(f"PLANE_{net.replace('+', 'P')}")
        plane.SetMinThickness(pcbnew.FromMM(0.2))
        plane.SetLocalClearance(pcbnew.FromMM(0.2))
        plane.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        poly = plane.Outline()
        poly.NewOutline()
        for x, y in outline_pts:
            poly.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        board.Add(plane)

    note = pcbnew.PCB_TEXT(board)
    note.SetText("PRELIMINARY PLACEMENT STUDY - NOT FOR FABRICATION")
    note.SetLayer(pcbnew.Cmts_User)
    note.SetPosition(vec(92.3, 52.6))
    note.SetTextSize(vec(1.0, 1.0))
    board.Add(note)

    pcbnew.SaveBoard(str(output), board)
    # Fill the planes on a reloaded copy: filling a freshly built in-memory BOARD crashes pcbnew 9.0.9.
    board = pcbnew.LoadBoard(str(output))
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.SaveBoard(str(output), board)
    print(f"Wrote {output}: {len(parts)} footprints, {len(nets)} nets, 4 copper layers, 2.0 mm")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--footprint-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.footprint_dir, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
