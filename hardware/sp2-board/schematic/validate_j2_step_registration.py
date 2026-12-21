#!/usr/bin/env python3
"""Validate exported Amphenol J2 STEP post centres against KiCad pad centres.

This is a geometric registration check only. It does not validate electrical
pin-number orientation, housing clearance, cross-vendor mating, contact
engagement, or physical qualification.
"""
from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from typing import Iterable

NUMBER = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?"
POINT_RE = re.compile(
    rf"#(?P<id>\d+)\s*=\s*CARTESIAN_POINT\s*\(\s*'[^']*'\s*,\s*"
    rf"\(\s*(?P<x>{NUMBER})\s*,\s*(?P<y>{NUMBER})\s*,\s*(?P<z>{NUMBER})\s*\)\s*\)\s*;",
    re.IGNORECASE,
)
DIRECTION_RE = re.compile(
    rf"#(?P<id>\d+)\s*=\s*DIRECTION\s*\(\s*'[^']*'\s*,\s*"
    rf"\(\s*(?P<x>{NUMBER})\s*,\s*(?P<y>{NUMBER})\s*,\s*(?P<z>{NUMBER})\s*\)\s*\)\s*;",
    re.IGNORECASE,
)
AXIS_RE = re.compile(
    r"#(?P<id>\d+)\s*=\s*AXIS2_PLACEMENT_3D\s*\(\s*'[^']*'\s*,\s*"
    r"#(?P<origin>\d+)\s*,\s*#(?P<axis>\d+)\s*,\s*#(?P<ref>\d+)\s*\)\s*;",
    re.IGNORECASE,
)
Vec3 = tuple[float, float, float]


def norm(v: Vec3) -> float:
    return math.sqrt(sum(x * x for x in v))


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def unit(v: Vec3) -> Vec3:
    length = norm(v)
    if length == 0:
        raise ValueError("STEP placement has a zero-length direction")
    return tuple(x / length for x in v)


def parse_points(text: str) -> list[Vec3]:
    return [
        (float(m.group("x")), float(m.group("y")), float(m.group("z")))
        for m in POINT_RE.finditer(text)
    ]


def parse_directions(text: str) -> dict[int, Vec3]:
    return {
        int(m.group("id")): (float(m.group("x")), float(m.group("y")), float(m.group("z")))
        for m in DIRECTION_RE.finditer(text)
    }


def parse_axis_placements(text: str) -> list[tuple[int, Vec3, Vec3, Vec3]]:
    points = {
        int(m.group("id")): (float(m.group("x")), float(m.group("y")), float(m.group("z")))
        for m in POINT_RE.finditer(text)
    }
    directions = parse_directions(text)
    result = []
    for m in AXIS_RE.finditer(text):
        origin_id, axis_id, ref_id = (int(m.group(key)) for key in ("origin", "axis", "ref"))
        if origin_id in points and axis_id in directions and ref_id in directions:
            result.append((
                int(m.group("id")), points[origin_id],
                unit(directions[axis_id]), unit(directions[ref_id]),
            ))
    return result


def source_tail_tip_centres(source_step: str) -> list[Vec3]:
    """Extract the eight terminal tail-tip centres from the native Amphenol STEP.

    The supplier solid contains many vertices on the terminal-tip plane. The
    eight electrical post centres are the intersections of x={3.86, 6.40},
    y={-1.27, -3.81, -6.35, -8.89}, z=-4.705 mm.
    """
    tips = {
        tuple(round(value, 6) for value in point)
        for point in parse_points(source_step)
        if abs(point[2] + 4.705) <= 1e-5
        and min(abs(point[0] - value) for value in (3.86, 6.4)) <= 1e-5
        and min(abs(point[1] - value) for value in (-1.27, -3.81, -6.35, -8.89)) <= 1e-5
    }
    if len(tips) != 8:
        raise ValueError(
            "Expected eight Amphenol tail-tip centres on vendor STEP "
            f"grid x={{3.86, 6.40}}, y={{-1.27, -3.81, -6.35, -8.89}}, z=-4.705 mm; found {{len(tips)}}"
        )
    return [tuple(float(value) for value in point) for point in sorted(tips)]


def component_placement(
    exported_step: str,
    pads_xy: list[tuple[float, float]],
) -> tuple[Vec3, Vec3, Vec3]:
    """Find the board-space J2 transform in KiCad's STEP assembly export."""
    pad_x = [point[0] for point in pads_xy]
    pad_y = [point[1] for point in pads_xy]
    candidates = []
    for _id, origin, axis_z, axis_x in parse_axis_placements(exported_step):
        if not (min(pad_x) - 30 <= origin[0] <= max(pad_x) + 30):
            continue
        if not (min(pad_y) - 30 <= origin[1] <= max(pad_y) + 30):
            continue
        if abs(axis_z[2] - 1) > 1e-5 or abs(axis_z[0]) > 1e-5 or abs(axis_z[1]) > 1e-5:
            continue
        if abs(axis_x[0]) > 1e-5 or abs(axis_x[1] + 1) > 1e-5 or abs(axis_x[2]) > 1e-5:
            continue
        candidates.append((origin, axis_z, axis_x))
    if len(candidates) != 1:
        raise ValueError(f"Expected one board-space J2 STEP transform, found {len(candidates)}")
    return candidates[0]


def transform_point(point: Vec3, origin: Vec3, axis_z: Vec3, axis_x: Vec3) -> Vec3:
    axis_y = unit(cross(axis_z, axis_x))
    return tuple(
        origin[i] + point[0] * axis_x[i] + point[1] * axis_y[i] + point[2] * axis_z[i]
        for i in range(3)
    )


def compare_grids(
    model_xy: Iterable[tuple[float, float]],
    pad_xy: Iterable[tuple[float, float]],
) -> tuple[float, list[tuple[tuple[float, float], tuple[float, float], float]]]:
    """Pair the 2x4 point grids by row then column; do not infer electrical pin IDs."""
    model_sorted = sorted(model_xy, key=lambda point: (point[1], point[0]))
    pads_sorted = sorted(pad_xy, key=lambda point: (point[1], point[0]))
    if len(model_sorted) != 8 or len(pads_sorted) != 8:
        raise ValueError(f"Expected 8 model tails and 8 pads; got {len(model_sorted)} and {len(pads_sorted)}")
    matches = []
    for model_point, pad_point in zip(model_sorted, pads_sorted):
        error = math.hypot(model_point[0] - pad_point[0], model_point[1] - pad_point[1])
        matches.append((model_point, pad_point, error))
    return max(match[2] for match in matches), matches


def load_j2_pads(board_path: Path) -> tuple[list[tuple[float, float]], list[str]]:
    try:
        import pcbnew
    except ImportError as exc:  # pragma: no cover - KiCad CI environment
        raise RuntimeError("Run inside KiCad's Python environment; pcbnew is required") from exc

    board = pcbnew.LoadBoard(str(board_path))
    j2 = next((fp for fp in board.GetFootprints() if str(fp.GetReference()) == "J2"), None)
    if j2 is None:
        raise ValueError("J2 footprint not found in board")
    pads = []
    for pad in j2.Pads():
        position = pad.GetPosition()
        pads.append((
            str(pad.GetNumber()),
            (float(pcbnew.ToMM(position.x)), -float(pcbnew.ToMM(position.y))),
        ))
    pads.sort(key=lambda item: int(item[0]) if item[0].isdigit() else item[0])
    if len(pads) != 8:
        raise ValueError(f"Expected exactly 8 J2 pads; found {len(pads)}")
    return [entry[1] for entry in pads], [entry[0] for entry in pads]


def validate(board_path: Path, source_model_path: Path, exported_step_path: Path, tolerance_mm: float) -> float:
    pads_xy, pad_numbers = load_j2_pads(board_path)
    source = source_model_path.read_text(encoding="utf-8")
    exported = exported_step_path.read_text(encoding="utf-8")
    tips = source_tail_tip_centres(source)
    origin, axis_z, axis_x = component_placement(exported, pads_xy)
    model_points = [transform_point(point, origin, axis_z, axis_x) for point in tips]
    maximum_error, matches = compare_grids(
        [(point[0], point[1]) for point in model_points],
        pads_xy,
    )
    print(f"J2 pads: {', '.join(pad_numbers)}")
    print("KiCad pad centres in exported STEP XY frame (mm):")
    for number, point in zip(pad_numbers, pads_xy):
        print(f"  pad {number}: ({point[0]:.6f}, {point[1]:.6f})")
    print(f"STEP component origin: ({origin[0]:.6f}, {origin[1]:.6f}, {origin[2]:.6f}) mm")
    print("Amphenol bent-tail tip centre -> KiCad drilled-pad centre (mm):")
    for model_point, pad_point, error in matches:
        print(
            f"  ({model_point[0]:.6f}, {model_point[1]:.6f}) -> "
            f"({pad_point[0]:.6f}, {pad_point[1]:.6f}) : {error:.6f}"
        )
    print(f"Unordered tail-grid registration: 8/8; maximum XY residual {maximum_error:.6f} mm")
    if maximum_error > tolerance_mm:
        raise ValueError(
            f"J2 STEP tail grid misregistered: {maximum_error:.6f} mm exceeds "
            f"{tolerance_mm:.6f} mm"
        )
    print("Scope: unordered bent-tail-to-hole grid coincidence only; not pin-indexed electrical mapping, mating-post polarity, housing fit, mating, or physical qualification.")
    return maximum_error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", type=Path, required=True)
    parser.add_argument("--source-model", type=Path, required=True)
    parser.add_argument("--assembly-step", type=Path, required=True)
    parser.add_argument("--tolerance-mm", type=float, default=0.02)
    args = parser.parse_args()
    validate(args.board, args.source_model, args.assembly_step, args.tolerance_mm)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        raise SystemExit(f"ERROR: {error}") from error
