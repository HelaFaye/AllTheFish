"""Routing study: join the connections Freerouting left open, on B.Cu (scratch copy only).

usage: finish.py IN.kicad_pcb OUT.kicad_pcb NET:REF.PAD:REF.PAD [...]
For each pair: a via beside each pad (F.Cu stub, as fanout.py does), then an A* path on a
0.05 mm grid over B.Cu between the two vias, kept CLR from every other net's copper and
EDGE from the board edge. DRC on the result is the check; this script only proposes copper.
"""
import heapq
import math
import sys

import numpy as np
from PIL import Image, ImageDraw
import pcbnew

MM = 1e6
G = 0.05                        # grid, mm
VIA_D, VIA_DRILL, TRACK_W, CLR, HOLE_CLR, EDGE = 0.5, 0.3, 0.2, 0.15, 0.25, 0.5
F_COST = 3.0                    # F.Cu steps cost more: long runs go to B.Cu, F.Cu stays for escapes
MARGIN = 0.01

b = pcbnew.LoadBoard(sys.argv[1])
import os
RESERVE = [tuple(map(float, p.split(','))) for p in os.environ.get('RESERVE', '').split(';') if p]
v = lambda x, y: pcbnew.VECTOR2I(int(round(x * MM)), int(round(y * MM)))
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = math.floor(bb.GetX() / MM) - 1.0, math.floor(bb.GetY() / MM) - 1.0     # whole mm: pin centres fall on the grid
NX, NY = int(bb.GetWidth() / MM / G) + 40, int(bb.GetHeight() / MM / G) + 40
outline = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outline)
edges = [((d.GetStart().x / MM, d.GetStart().y / MM), (d.GetEnd().x / MM, d.GetEnd().y / MM))
         for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]


def to_px(x, y):
    # PIL pixel k spans [k, k+1): cell k (the point X0 + k G) is its centre, k + 0.5
    return ((x - X0) / G + 0.5, (y - Y0) / G + 0.5)


def raster(layer, inflate, skip_net):
    """True where a point (centre of a feature of half-width w) would be within CLR of
    another net's copper on layer; inflate = CLR + w + MARGIN."""
    img = Image.new("1", (NX, NY), 0); dr = ImageDraw.Draw(img)
    items = [p for f in b.GetFootprints() for p in f.Pads()] + list(b.GetTracks())
    for it in items:
        if it.GetNetCode() == skip_net or not it.IsOnLayer(layer):
            continue
        ps = pcbnew.SHAPE_POLY_SET()
        it.TransformShapeToPolygon(ps, layer, int(inflate * MM), int(0.005 * MM), pcbnew.ERROR_OUTSIDE)
        for i in range(ps.OutlineCount()):
            ol = ps.Outline(i)
            pts = [to_px(ol.CPoint(k).x / MM, ol.CPoint(k).y / MM) for k in range(ol.PointCount())]
            if len(pts) >= 3:
                dr.polygon(pts, fill=1)
    for rx, ry in RESERVE:                       # future via sites (another net's fan-out)
        cx, cy = to_px(rx, ry); r = (VIA_D / 2 + inflate) / G
        dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=1)
    a = np.array(img, dtype=bool)
    w = inflate - CLR - MARGIN
    return a | edge_mask(EDGE + w + MARGIN)


_inside = None


def edge_mask(dmin):
    """True outside the board or within dmin of its edge (vectorised)."""
    global _inside
    xs = X0 + np.arange(NX) * G; ys = Y0 + np.arange(NY) * G
    XX, YY = np.meshgrid(xs, ys)
    if _inside is None:
        img = Image.new("1", (NX, NY), 0); dr = ImageDraw.Draw(img)
        ol = outline.Outline(0)
        dr.polygon([to_px(ol.CPoint(k).x / MM, ol.CPoint(k).y / MM) for k in range(ol.PointCount())], fill=1)
        _inside = np.array(img, dtype=bool)
    d = np.full(XX.shape, 1e9)
    for (ax, ay), (cx, cy) in edges:
        dx, dy = cx - ax, cy - ay
        t = np.clip(((XX - ax) * dx + (YY - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.minimum(d, np.hypot(XX - ax - t * dx, YY - ay - t * dy))
    return (~_inside) | (d < dmin)
    return a


def seg_d(p, a, c):
    ax, ay = a; cx, cy = c; px, py = p; dx, dy = cx - ax, cy - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def holes_ok(x, y):
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            if math.hypot(p.x / MM - x, p.y / MM - y) < VIA_DRILL + HOLE_CLR:
                return False
    return True


no_via = [z for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]


def via_spot(pad, netcode, f_via, b_via, f_trk):
    """Nearest via site beside pad whose F.Cu stub and both via lands are clear."""
    q = pad.GetPosition(); px, py = q.x / MM, q.y / MM
    reach = max(pad.GetSize().x, pad.GetSize().y) / MM / 2
    for k in range(60):
        r = reach + VIA_D / 2 + CLR + 0.05 * k
        for a in range(0, 360, 10):
            x = px + r * math.cos(math.radians(a)); y = py + r * math.sin(math.radians(a))
            i, j = int(round((x - X0) / G)), int(round((y - Y0) / G))
            if not (0 <= i < NX and 0 <= j < NY) or f_via[j, i] or b_via[j, i]:
                continue
            if any(z.Outline().Contains(v(x, y)) for z in no_via) or not holes_ok(x, y):
                continue
            # stub from the pad centre to the via along F.Cu: every grid point outside the pad clear
            ok = True
            n = int(r / G) + 1
            for s in range(n + 1):
                sx, sy = px + (x - px) * s / n, py + (y - py) * s / n
                if pad.HitTest(v(sx, sy)):
                    continue
                if f_trk[int(round((sy - Y0) / G)), int(round((sx - X0) / G))]:
                    ok = False; break
            if ok:
                return x, y
    return None


def astar(grid, start, goal):
    sx, sy = start; gx, gy = goal
    moves = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1),
             (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    openh = [(0, 0, (sx, sy), None)]
    came = {}; cost = {(sx, sy): 0}
    while openh:
        _, c, cur, prev = heapq.heappop(openh)
        if cur in came:
            continue
        came[cur] = prev
        if cur == (gx, gy):
            path = [cur]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            return path[::-1]
        for dx, dy, w in moves:
            nx, ny = cur[0] + dx, cur[1] + dy
            if not (0 <= nx < NX and 0 <= ny < NY) or grid[ny, nx]:
                continue
            turn = 0.0
            if prev is not None and (cur[0] - prev[0], cur[1] - prev[1]) != (dx, dy):
                turn = 0.5                                   # fewer bends
            nc = c + w + turn
            if nc < cost.get((nx, ny), 1e18):
                cost[(nx, ny)] = nc
                h = math.hypot(gx - nx, gy - ny)
                heapq.heappush(openh, (nc + h, nc, (nx, ny), cur))
    return None


def simplify(path):
    out = [path[0]]
    for k in range(1, len(path) - 1):
        d0 = (path[k][0] - out[-1][0], path[k][1] - out[-1][1])
        d1 = (path[k + 1][0] - path[k][0], path[k + 1][1] - path[k][1])
        n0 = (np.sign(d0[0]), np.sign(d0[1])); n1 = (np.sign(d1[0]), np.sign(d1[1]))
        if n0 != n1:
            out.append(path[k])
    out.append(path[-1])
    return out


def add_via(x, y, net):
    t = pcbnew.PCB_VIA(b); t.SetPosition(v(x, y)); t.SetWidth(int(VIA_D * MM)); t.SetDrill(int(VIA_DRILL * MM))
    t.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); t.SetNet(net); t.SetLocked(True); b.Add(t)


def add_track(x0, y0, x1, y1, layer, net):
    t = pcbnew.PCB_TRACK(b); t.SetStart(v(x0, y0)); t.SetEnd(v(x1, y1)); t.SetWidth(int(TRACK_W * MM))
    t.SetLayer(layer); t.SetNet(net); t.SetLocked(True); b.Add(t)


def via_ok_mask(f_via, b_via):
    m = ~(f_via | b_via)
    img = Image.new("1", (NX, NY), 0); dr = ImageDraw.Draw(img)
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            q = t.GetPosition(); cx, cy = to_px(q.x / MM, q.y / MM); r = (VIA_DRILL + HOLE_CLR + MARGIN) / G
            dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=1)
    for z in no_via:
        ol = z.Outline().Outline(0)
        dr.polygon([to_px(ol.CPoint(k).x / MM, ol.CPoint(k).y / MM) for k in range(ol.PointCount())], fill=1)
    return m & ~np.array(img, dtype=bool)


def astar2(fgrid, bgrid, vok, start, goal, via_cost=30.0, f_cost=None):
    f_cost = F_COST if f_cost is None else f_cost
    """A* over (i, j, layer) with layer 0 = F.Cu, 1 = B.Cu; layer changes only where vok."""
    grids = (fgrid, bgrid)
    moves = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1),
             (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
    s = (start[0], start[1], 0); gl = (goal[0], goal[1], 0)
    openh = [(0.0, 0.0, s, None, (0, 0))]
    came = {}; cost = {s: 0.0}
    while openh:
        _, c, cur, prev, d = heapq.heappop(openh)
        if cur in came:
            continue
        came[cur] = prev
        if cur == gl:
            path = [cur]
            while came[path[-1]] is not None:
                path.append(came[path[-1]])
            return path[::-1]
        i, j, L = cur
        nbrs = []
        for dx, dy, w in moves:
            nx, ny = i + dx, j + dy
            if 0 <= nx < NX and 0 <= ny < NY and not grids[L][ny, nx]:
                nbrs.append(((nx, ny, L), w * (f_cost if L == 0 else 1.0) + (0.5 if d != (dx, dy) and d != (0, 0) else 0), (dx, dy)))
        if vok[j, i]:
            nbrs.append(((i, j, 1 - L), via_cost, (0, 0)))
        for st, w, dd in nbrs:
            nc = c + w
            if nc < cost.get(st, 1e18):
                cost[st] = nc
                h = math.hypot(goal[0] - st[0], goal[1] - st[1]) + (via_cost if st[2] == 1 else 0)
                heapq.heappush(openh, (nc + h, nc, st, cur, dd))
    return None


def emit(path, net):
    """Path of (i, j, layer) -> tracks per layer run and vias at layer changes."""
    runs = [[path[0]]]
    for p in path[1:]:
        if p[2] != runs[-1][-1][2]:
            add_via(X0 + p[0] * G, Y0 + p[1] * G, net)
            runs.append([p])
        else:
            runs[-1].append(p)
    total = 0.0; nseg = 0
    for run in runs:
        pts = simplify([(p[0], p[1]) for p in run])
        layer = pcbnew.F_Cu if run[0][2] == 0 else pcbnew.B_Cu
        for (i0, j0), (i1, j1) in zip(pts, pts[1:]):
            add_track(X0 + i0 * G, Y0 + j0 * G, X0 + i1 * G, Y0 + j1 * G, layer, net)
            total += math.hypot(i1 - i0, j1 - j0) * G; nseg += 1
    return len(runs) - 1, total, nseg


def pad_cell(pad):
    q = pad.GetPosition()
    return int(round((q.x / MM - X0) / G)), int(round((q.y / MM - Y0) / G)), q


for spec in sys.argv[3:]:
    parts = spec.split(":")
    netname, pa, pb = parts[:3]
    fc = float(parts[3]) if len(parts) > 3 and parts[3] else None      # per-net F.Cu step cost (e.g. 10: leave F.Cu at once)
    vc = float(parts[4]) if len(parts) > 4 and parts[4] else 30.0     # per-net via cost (e.g. 1000: stay on F.Cu)
    vmin = float(parts[5]) if len(parts) > 5 else 0.0                # no via nearer than this to the first pad (mm): staggers neighbours' vias
    net = b.FindNet(netname); code = net.GetNetCode()
    pads = []
    for s_ in (pa, pb):
        r, n = s_.split(".")
        pads.append(b.FindFootprintByReference(r).FindPadByNumber(n))
    f_via = raster(pcbnew.F_Cu, CLR + VIA_D / 2 + MARGIN, code)
    b_via = raster(pcbnew.B_Cu, CLR + VIA_D / 2 + MARGIN, code)
    f_trk = raster(pcbnew.F_Cu, CLR + TRACK_W / 2 + MARGIN, code)
    b_trk = raster(pcbnew.B_Cu, CLR + TRACK_W / 2 + MARGIN, code)
    vok = via_ok_mask(f_via, b_via)
    (si, sj, sq), (gi, gj, gq) = pad_cell(pads[0]), pad_cell(pads[1])
    # the pads' own cells are free on F.Cu (only other nets are rasterised); snap ends onto the pad centres
    if vmin > 0:
        jj, ii = np.mgrid[0:NY, 0:NX]
        vok = vok & (np.hypot(ii - si, jj - sj) * G >= vmin)
    path = astar2(f_trk, b_trk, vok, (si, sj), (gi, gj), via_cost=vc, f_cost=fc)
    if not path:
        print(netname, "no path"); continue
    nv, L, ns = emit(path, net)
    print(netname, "routed: %d vias, %.1f mm, %d segments" % (nv, L, ns))

pcbnew.SaveBoard(sys.argv[2], b)
