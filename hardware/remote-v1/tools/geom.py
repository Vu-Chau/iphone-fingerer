"""geom.py board.kicad_pcb out.json : dump copper geometry for maze.py (run with KiCad's python).
Board mm, origin at the board's top-left corner. Pads as polygons per copper layer,
holes, existing tracks and vias, rule-area keep-outs that forbid tracks, and the edge outline."""
import sys, json, pcbnew
OX, OY = 133.5, 66
mm = lambda v: round(pcbnew.ToMM(v), 4)
b = pcbnew.LoadBoard(sys.argv[1])
LAY = {pcbnew.F_Cu: 'F', pcbnew.B_Cu: 'B'}
def poly(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        out.append([[mm(o.CPoint(j).x) - OX, mm(o.CPoint(j).y) - OY] for j in range(o.PointCount())])
    return out
pads = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        for L, n in LAY.items():
            if p.IsOnLayer(L):
                pads.append(dict(ref=fp.GetReference(), pad=p.GetNumber(), net=p.GetNetname(), layer=n,
                                 polys=poly(p.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)),
                                 at=[mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY]))
        if p.HasHole():
            pads.append(dict(ref=fp.GetReference(), pad=p.GetNumber(), net=p.GetNetname() or '', layer='hole',
                             at=[mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY],
                             r=mm(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
tracks = []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        tracks.append(dict(kind='via', net=t.GetNetname(), at=[mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY],
                           r=mm(t.GetWidth(pcbnew.F_Cu)) / 2))
    else:
        tracks.append(dict(kind='track', net=t.GetNetname(), layer=LAY.get(t.GetLayer(), '?'), w=mm(t.GetWidth()),
                           a=[mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY], b=[mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY]))
keep = []
zones = list(b.Zones()) + [z for fp in b.GetFootprints() for z in fp.Zones()]
for z in zones:
    if z.GetIsRuleArea() and z.GetDoNotAllowTracks():
        for L, n in LAY.items():
            if z.IsOnLayer(L):
                keep.append(dict(layer=n, polys=poly(z.Outline())))
edge = b.GetBoardEdgesBoundingBox()
json.dump(dict(pads=pads, tracks=tracks, keepouts=keep,
               edge=[mm(edge.GetX()) - OX, mm(edge.GetY()) - OY, mm(edge.GetWidth()), mm(edge.GetHeight())]),
          open(sys.argv[2], 'w'))
print(len(pads), 'pads', len(tracks), 'tracks', len(keep), 'keepouts')
