"""Solid-overlap check between the two boards' KiCad STEP exports.

Uses OpenCascade (cadquery-ocp). Inputs: mainboard and daughterboard STEP files
exported by `kicad-cli pcb export step --subst-models --user-origin 0x0mm`.
The daughterboard is moved with the same transform as make_assembly_pcb.py,
for the generic 7.30 mm socket model and for Samtec's 8.51 mm body height.
Prints every overlapping solid pair with its common volume (mm^3) and both
bounding boxes (STEP frame: x, -board_y, z up from the mainboard bottom).
"""
import sys, numpy as np
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.gp import gp_Trsf, gp_Mat, gp_XYZ
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
def solids(path):
    r=STEPControl_Reader(); r.ReadFile(path); r.TransferRoots(); s=r.OneShape()
    ex=TopExp_Explorer(s,TopAbs_SOLID); out=[]
    while ex.More(): out.append(ex.Current()); ex.Next()
    return s,out
def bbox(sh):
    b=Bnd_Box(); BRepBndLib.Add_s(sh,b); a=b.CornerMin(); c=b.CornerMax(); return np.array([a.X(),a.Y(),a.Z()]),np.array([c.X(),c.Y(),c.Z()])
main,ms=solids(sys.argv[1]); dsh,_=solids(sys.argv[2])
for label,lift in (('generic KiCad socket model (7.30 mm body)',0.0),('Samtec drawing body height (8.51 mm, +1.21)',1.21)):
    t=gp_Trsf(); t.SetValues(0,0,1,85.449, -1,0,0,15.9703, 0,-1,0,-100.35+lift)
    d=BRepBuilderAPI_Transform(dsh,t,True).Shape()
    ex=TopExp_Explorer(d,TopAbs_SOLID); ds=[]
    while ex.More(): ds.append(ex.Current()); ex.Next()
    dbx=[bbox(s) for s in ds]
    hits=[]
    for s in ms:
        a,c=bbox(s)
        for (da,dc),q in zip(dbx,ds):
            if np.all(a<dc-1e-3) and np.all(da<c-1e-3):
                v=GProp_GProps(); BRepGProp.VolumeProperties_s(BRepAlgoAPI_Common(s,q).Shape(),v)
                if v.Mass()>1e-4: hits.append((round(v.Mass(),4),tuple(np.round(a,2)),tuple(np.round(c,2)),tuple(np.round(da,2)),tuple(np.round(dc,2))))
    print('\n==',label,'daughterboard solids',len(ds),'mainboard solids',len(ms),'overlaps',len(hits))
    for h in sorted(hits,reverse=True)[:25]: print(' vol mm3',h[0],' main bbox',h[1],h[2],' daughter bbox',h[3],h[4])
