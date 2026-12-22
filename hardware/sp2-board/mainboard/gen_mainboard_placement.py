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
    # Power entry next to the receptacle.
    "D1": (87.6, 72.8, 0), "C1": (90.4, 72.8, 0), "U2": (97.2, 64.8, 90), "C2": (99.9, 64.8, 90),
    # C3/C4: 470 uF polymer bulk (7343-20) in the band between the receptacle and the ESP32.
    "C3": (84.8, 76.6, 0), "C4": (95.8, 76.6, 0), "C5": (99.9, 70.6, 90),
    "R6": (93.0, 72.8, 0),
    # ESP32-S3 and decoupling.
    "U1": (83.0, 88.0, 0),
    "L1": (79.2, 81.8, 0), "C6": (76.4, 81.8, 90), "C7": (76.4, 85.0, 90), "C8": (78.4, 83.6, 0),
    "C9": (78.2, 86.4, 90), "C10": (82.0, 83.2, 0), "C13": (87.9, 85.8, 90),
    "C14": (87.9, 88.0, 90), "C15": (87.9, 90.2, 90),
    "R1": (88.6, 81.6, 0), "C20": (91.0, 81.6, 0), "R2": (88.6, 80.2, 0),
    # Crystal.
    "Y1": (86.6, 95.2, 0), "C16": (84.4, 95.2, 90), "C17": (88.8, 95.2, 90), "L3": (88.8, 97.4, 90),
    # RF path: matching network just above the antenna no-ground corner; antenna feed (pad 1)
    # points toward the ground plane (+270 deg puts pad 1 at -y).
    "C11": (78.0, 90.2, 90), "L2": (78.0, 91.7, 90), "C12": (78.0, 93.2, 90), "L4": (79.6, 93.9, 0),
    "C18": (76.6, 92.6, 90), "C19": (76.6, 94.1, 90), "D2": (81.8, 93.6, 0), "R3": (88.6, 93.0, 0),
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
