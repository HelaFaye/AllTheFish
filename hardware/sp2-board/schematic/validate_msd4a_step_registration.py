#!/usr/bin/env python3
"""Check that KiCad places the Same Sky MSD-4-A STEP model on its footprint.

Two steps, both run inside KiCad's Python environment in CI:

  make-board  writes a scratch board holding only the MSD-4-A footprint, so
              `kicad-cli pcb export step` can place its linked model.
  validate    reads that export, applies KiCad's component placement to the
              model-frame peg and terminal-foot centres recorded in
              study/msd-4-a-land-pattern.json, and requires them to land on the
              footprint's NPTH and SMD lands, with the body above the board.

This checks 3D-model registration only, not fit, mating or qualification.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD_DIR = HERE.parent
sys.path.insert(0, str(HERE))
from validate_j2_step_registration import parse_axis_placements, transform_point  # noqa: E402

DIMS = BOARD_DIR / "study" / "msd-4-a-land-pattern.json"
LIBRARY = BOARD_DIR / "AllTheFish_SP2.pretty"
MODEL = BOARD_DIR / "AllTheFish_SP2.3dshapes" / "Same_Sky_MSD-4-A.step"
POSITION_MM = (100.0, 100.0)
MODEL_TO_FOOTPRINT_X = 7.47  # footprint x = model x - 7.47
MODEL_TO_FOOTPRINT_Y = 4.0  # footprint y = model z + 4.00


def make_board(path: Path) -> None:
    import pcbnew

    board = pcbnew.BOARD()
    fp = pcbnew.FootprintLoad(str(LIBRARY), "SameSky_MSD-4-A", True)
    if fp is None:
        raise SystemExit("could not load SameSky_MSD-4-A")
    fp.SetReference("J2")
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(POSITION_MM[0]), pcbnew.FromMM(POSITION_MM[1])))
    board.Add(fp)
    x0, y0, x1, y1 = POSITION_MM[0] - 15, POSITION_MM[1] - 20, POSITION_MM[0] + 15, POSITION_MM[1] + 15
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])))
        seg.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(b[0]), pcbnew.FromMM(b[1])))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(pcbnew.FromMM(0.1))
        board.Add(seg)
    pcbnew.SaveBoard(str(path), board)
    print(f"Wrote scratch board {path} with J2 = SameSky_MSD-4-A at {POSITION_MM}")


def footprint_features(board_path: Path):
    import pcbnew

    board = pcbnew.LoadBoard(str(board_path))
    fp = next(f for f in board.GetFootprints() if str(f.GetReference()) == "J2")
    holes, lands = [], []
    for pad in fp.Pads():
        pos = pad.GetPosition()
        # KiCad's STEP export frame: x as on the PCB, y negated.
        xy = (pcbnew.ToMM(pos.x), -pcbnew.ToMM(pos.y))
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            holes.append(xy)
        else:
            size = pad.GetSize()
            lands.append((str(pad.GetNumber()), xy, pcbnew.ToMM(size.x), pcbnew.ToMM(size.y)))
    return holes, lands


def model_points(dims: dict):
    cross = dims["vendor_step_crosscheck"]
    pegs = [(p["x"], 0.0, p["z"]) for p in cross["measured"]["pegs_model_mm"]]
    feet = []
    for foot in cross["terminal_feet_footprint_mm"]:
        fx = (foot["x"][0] + foot["x"][1]) / 2 + MODEL_TO_FOOTPRINT_X
        fz = (foot["y"][0] + foot["y"][1]) / 2 - MODEL_TO_FOOTPRINT_Y
        feet.append((foot["pad"], (fx, 0.0, fz)))
    top = (7.5, cross["measured"]["height_above_board_mm"], -7.0)
    return pegs, feet, top


def validate(board_path: Path, step_path: Path, tolerance: float) -> None:
    dims = json.loads(DIMS.read_text(encoding="utf-8"))
    digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
    if digest != dims["vendor_step_crosscheck"]["step_sha256"]:
        raise SystemExit(f"model hash {digest} does not match the recorded crosscheck")
    holes, lands = footprint_features(board_path)
    pegs, feet, top = model_points(dims)
    exported = step_path.read_text(encoding="utf-8", errors="ignore")
    best = None
    for _id, origin, axis_z, axis_x in parse_axis_placements(exported):
        if math.hypot(origin[0] - POSITION_MM[0], origin[1] + POSITION_MM[1]) > 30:
            continue
        placed = [transform_point(p, origin, axis_z, axis_x) for p in pegs]
        err = max(min(math.hypot(p[0] - h[0], p[1] - h[1]) for h in holes) for p in placed)
        if best is None or err < best[0]:
            best = (err, origin, axis_z, axis_x)
    if best is None:
        raise SystemExit("no component placement near J2 in the exported STEP")
    err, origin, axis_z, axis_x = best
    print(f"Placement origin {tuple(round(v, 6) for v in origin)}, axis {axis_z}, ref {axis_x}")
    print(f"Peg-to-NPTH maximum XY residual: {err:.6f} mm")
    if err > tolerance:
        raise SystemExit(f"MSD-4-A model pegs miss the NPTH by {err:.6f} mm (> {tolerance} mm)")
    inside = 0
    for pad, point in feet:
        p = transform_point(point, origin, axis_z, axis_x)
        hits = [
            l for l in lands
            if l[0] == pad and abs(p[0] - l[1][0]) <= l[2] / 2 and abs(p[1] - l[1][1]) <= l[3] / 2
        ]
        if not hits:
            raise SystemExit(f"terminal foot for pad {pad} at {p[:2]} is outside its land")
        inside += 1
    base = transform_point((7.5, 0.0, -7.0), origin, axis_z, axis_x)
    raised = transform_point(top, origin, axis_z, axis_x)
    if raised[2] - base[2] < 1.5:
        raise SystemExit(f"model body is not above the board: dz = {raised[2] - base[2]:.3f} mm")
    print(f"Terminal feet inside their lands: {inside}/{len(feet)}; body top {raised[2] - base[2]:.3f} mm above the seating plane")
    print("Scope: 3D-model registration to the footprint only; not fit, mating or physical qualification.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    mk = sub.add_parser("make-board")
    mk.add_argument("--board", type=Path, required=True)
    va = sub.add_parser("validate")
    va.add_argument("--board", type=Path, required=True)
    va.add_argument("--step", type=Path, required=True)
    va.add_argument("--tolerance-mm", type=float, default=0.01)
    args = parser.parse_args()
    if args.cmd == "make-board":
        make_board(args.board)
    else:
        validate(args.board, args.step, args.tolerance_mm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
