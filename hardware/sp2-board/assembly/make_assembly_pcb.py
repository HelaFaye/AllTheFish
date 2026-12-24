"""Build a KiCad assembly view: the mainboard with the daughterboard STEP attached.

Run with KiCad 9 pcbnew Python. The daughterboard is not a PCB in this file:
it is the daughterboard's own KiCad STEP export (board plus every placed part),
carried as the 3D model of a board-only footprint ASSY1. Render it with
`kicad-cli pcb render` or open it in KiCad's 3D viewer.

Placement is the provisional connector mating transform from
study/common-mating-datum.json (J1 socket apertures on the J2 header posts,
same-number pins, 5.84 mm Amphenol mating length). --socket-lift-mm 1.21 moves
the daughterboard up by the difference between Samtec's 8.51 mm body drawing
and the generic 7.30 mm KiCad socket model. Neither is a measured fit.

Derivation (mainboard STEP frame: x, -board_y, z up from the board bottom):
  main = A * daughter + b,  A = [[0,0,1],[-1,0,0],[0,-1,0]]
  b = (85.449, 15.9703, -100.35 + lift)
KiCad expresses A as model rotation (90, 0, 90). The model offset z is
relative to the mainboard top surface, so it is b_z - 2.0 mm.
"""
import argparse
import pcbnew

ROTATION_DEG = (90.0, 0.0, 90.0)
OFFSET_MM = (85.449, 15.9703, -102.35)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mainboard_pcb")
    ap.add_argument("daughterboard_step", help="path as KiCad should resolve it, e.g. ${KIPRJMOD}/x.step")
    ap.add_argument("out_pcb")
    ap.add_argument("--socket-lift-mm", type=float, default=0.0)
    a = ap.parse_args()
    board = pcbnew.LoadBoard(a.mainboard_pcb)
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("ASSY1")
    fp.SetValue("Daughterboard, provisional mating transform")
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    fp.SetBoardOnly(True)
    fp.SetExcludedFromBOM(True)
    fp.SetExcludedFromPosFiles(True)
    model = pcbnew.FP_3DMODEL()
    model.m_Filename = a.daughterboard_step
    model.m_Rotation = pcbnew.VECTOR3D(*ROTATION_DEG)
    model.m_Offset = pcbnew.VECTOR3D(OFFSET_MM[0], OFFSET_MM[1], OFFSET_MM[2] + a.socket_lift_mm)
    model.m_Scale = pcbnew.VECTOR3D(1, 1, 1)
    fp.Models().push_back(model)
    board.Add(fp)
    board.SetFileName(a.out_pcb)
    pcbnew.SaveBoard(a.out_pcb, board)
    print("saved", a.out_pcb)


if __name__ == "__main__":
    main()
