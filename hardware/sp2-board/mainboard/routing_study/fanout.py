"""Routing-study pre-pass: plane fan-out vias and a board-edge keepout (scratch copy only).

usage: fanout.py IN.kicad_pcb OUT.kicad_pcb
Each SMD pad on GND or +3V3 gets a 0.5/0.3 mm via on the nearest free spot, joined by a 0.2 mm
stub; U1's exposed pad gets a 3 x 3 via array. Then 0.5 mm strips along every Edge.Cuts segment
become rule areas (no tracks, no vias) so the Specctra export carries the edge clearance.
"""
import math
import sys
import pcbnew

MM = 1e6
VIA_D, VIA_DRILL, TRACK_W, CLR, HOLE_CLR, EDGE = 0.5, 0.3, 0.2, 0.15, 0.25, 0.5
PLANES = ("GND", "+3V3")

b = pcbnew.LoadBoard(sys.argv[1])
MODE = sys.argv[3] if len(sys.argv) > 3 else "all"     # ep: U1 exposed-pad array only; rest: all but it
nets = {n: b.FindNet(n) for n in PLANES}
v = lambda x, y: pcbnew.VECTOR2I(int(round(x * MM)), int(round(y * MM)))

# Edge segments and the board polygon, for "inside by EDGE" checks.
edges = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        s, e = d.GetStart(), d.GetEnd()
        edges.append(((s.x / MM, s.y / MM), (e.x / MM, e.y / MM)))
outline = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(outline)


def seg_dist(p, a, c):
    ax, ay = a; cx, cy = c; px, py = p
    dx, dy = cx - ax, cy - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def inside(x, y, margin):
    return outline.Contains(v(x, y)) and min(seg_dist((x, y), a, c) for a, c in edges) >= margin


# Vias are forbidden in rule areas that say so (the antenna corner).
no_via = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]

COPPER = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]


def obstacles():
    out = []
    for f in b.GetFootprints():
        for p in f.Pads():
            out.append(p)
    for t in b.GetTracks():
        out.append(t)
    return out


def clear(item_shape_fn, net, layers, extra=()):
    """True if a candidate (shape per layer) keeps CLR from every other net's copper."""
    for o in obstacles() + list(extra):
        if o.GetNetCode() == net.GetNetCode():
            continue
        for L in layers:
            if not o.IsOnLayer(L):
                continue
            if o.GetEffectiveShape(L).Collide(item_shape_fn(L), int(CLR * MM)):
                return False
    return True


def hole_ok(x, y):
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            if math.hypot(p.x / MM - x, p.y / MM - y) < VIA_DRILL + HOLE_CLR:
                return False
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetDrillSize().x > 0:
                q = p.GetPosition()
                if math.hypot(q.x / MM - x, q.y / MM - y) < (VIA_DRILL + p.GetDrillSize().x / MM) / 2 + HOLE_CLR:
                    return False
    return True


def make_via(x, y, net):
    via = pcbnew.PCB_VIA(b)
    via.SetPosition(v(x, y)); via.SetWidth(int(VIA_D * MM)); via.SetDrill(int(VIA_DRILL * MM))
    via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); via.SetNet(net); via.SetLocked(True)
    return via


def make_track(x0, y0, x1, y1, net):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(v(x0, y0)); t.SetEnd(v(x1, y1)); t.SetWidth(int(TRACK_W * MM))
    t.SetLayer(pcbnew.F_Cu); t.SetNet(net); t.SetLocked(True)
    return t


def via_allowed(x, y):
    if not inside(x, y, EDGE + VIA_D / 2):
        return False
    for z in no_via:
        if z.Outline().Contains(v(x, y)):
            return False
    return hole_ok(x, y)


added = []
failed = []
for f in b.GetFootprints():
    for p in f.Pads():
        net = p.GetNetname()
        if net not in PLANES or p.GetDrillSize().x > 0:
            continue
        ref = f.GetReference()
        pos = p.GetPosition(); px, py = pos.x / MM, pos.y / MM
        netobj = nets[net]
        is_ep = ref == "U1" and p.GetNumber() == "57"
        if (MODE == "ep" and not is_ep) or (MODE == "rest" and is_ep):
            continue
        if is_ep:                                            # exposed pad: via array inside it
            for i in (-1.2, 0.0, 1.2):
                for j in (-1.2, 0.0, 1.2):
                    via = make_via(px + i, py + j, netobj)
                    b.Add(via); added.append(("U1.57", px + i, py + j))
            continue
        sx, sy = p.GetSize().x / MM, p.GetSize().y / MM
        reach = max(sx, sy) / 2
        best = None
        for k in range(0, 40):                               # 0.05 mm steps out to ~2 mm
            r = reach + VIA_D / 2 + CLR + 0.05 * k
            for a in range(0, 360, 15):
                x = px + r * math.cos(math.radians(a)); y = py + r * math.sin(math.radians(a))
                if not via_allowed(x, y):
                    continue
                via = make_via(x, y, netobj)
                tr = make_track(px, py, x, y, netobj)
                if not clear(lambda L: via.GetEffectiveShape(L), netobj, COPPER):
                    continue
                if not clear(lambda L: tr.GetEffectiveShape(L), netobj, [pcbnew.F_Cu]):
                    continue
                best = (via, tr, x, y)
                break
            if best:
                break
        if best:
            b.Add(best[0]); b.Add(best[1]); added.append(("%s.%s" % (ref, p.GetNumber()), best[2], best[3]))
        else:
            failed.append("%s.%s" % (ref, p.GetNumber()))

if MODE == "ep":
    pcbnew.SaveBoard(sys.argv[2], b); print("ep vias", len(added)); sys.exit(0)

# Edge keepout strips: a rule area 2 x EDGE wide centred on each Edge.Cuts segment.
for i, ((x0, y0), (x1, y1)) in enumerate(edges):
    L = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / L * EDGE, (x1 - x0) / L * EDGE
    ux, uy = (x1 - x0) / L * EDGE, (y1 - y0) / L * EDGE
    pts = [(x0 - ux + nx, y0 - uy + ny), (x1 + ux + nx, y1 + uy + ny),
           (x1 + ux - nx, y1 + uy - ny), (x0 - ux - nx, y0 - uy - ny)]
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); [ls.AddLayer(l) for l in COPPER]; z.SetLayerSet(ls)
    z.SetZoneName("STUDY_EDGE_KEEPOUT_%d" % i)
    o = z.Outline(); o.NewOutline()
    for x, y in pts:
        o.Append(v(x, y))
    b.Add(z)

pcbnew.SaveBoard(sys.argv[2], b)
print("fanout vias", len(added), "failed", failed, "edge strips", len(edges))
