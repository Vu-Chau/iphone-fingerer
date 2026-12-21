"""islands.py board.kicad_pcb : join ground-pour islands that nothing connects to the main pour.
Run with KiCad's python on a board whose zones are filled (kicad-cli pcb drc --refill-zones
--save-board). It groups the filled pieces of the 'GND pour' on both layers by what joins them
(ground vias, through-hole ground pads, ground tracks, ground pads), then puts one via in each
group that is not part of the main ground, at a spot that lies well inside that island and
inside main ground on the other layer. A via fully inside both fills clears everything else,
because the fill already keeps its clearance. Refill and run DRC again afterwards."""
import sys, math, pcbnew
OX, OY = 133.5, 66
b = pcbnew.LoadBoard(sys.argv[1])
gnd = b.FindNet('GND').GetNetCode()
LAY = (pcbnew.F_Cu, pcbnew.B_Cu)
mm = pcbnew.FromMM

frags = []                                                  # (layer index, SHAPE_POLY_SET of one piece)
for z in b.Zones():
    if z.GetZoneName() == 'GND pour':
        for li, L in enumerate(LAY):
            ps = z.GetFilledPolysList(L)
            for i in range(ps.OutlineCount()):
                one = pcbnew.SHAPE_POLY_SET()
                one.AddOutline(ps.Outline(i))
                for h in range(ps.HoleCount(i)):
                    one.AddHole(ps.Hole(i, h))
                frags.append((li, one))
parent = list(range(len(frags)))


def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


def join(ids):
    ids = [find(i) for i in ids]
    for i in ids[1:]:
        parent[i] = ids[0]


def where(p, li):
    return [n for n, (l, ps) in enumerate(frags) if l == li and ps.Contains(p)]


for t in b.GetTracks():
    if t.GetNetCode() != gnd:
        continue
    if t.GetClass() == 'PCB_VIA':
        join(where(t.GetPosition(), 0) + where(t.GetPosition(), 1))
    else:
        li = LAY.index(t.GetLayer()) if t.GetLayer() in LAY else None
        if li is not None:
            join(where(t.GetStart(), li) + where(t.GetEnd(), li))
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetCode() != gnd:
            continue
        hit = []
        for li, L in enumerate(LAY):
            if p.IsOnLayer(L):
                poly = p.GetEffectivePolygon(L, pcbnew.ERROR_OUTSIDE)
                pts = [poly.Outline(0).CPoint(k) for k in range(poly.Outline(0).PointCount())]
                for q in pts + [p.GetPosition()]:
                    hit += where(q, li)
        join(hit)
groups = {}
for n in range(len(frags)):
    groups.setdefault(find(n), []).append(n)
area = lambda n: abs(frags[n][1].Area())
main = find(max((n for n in range(len(frags)) if frags[n][0] == 0), key=area))


def deep(p, li, ids, r):
    """p and a ring of radius r around it are inside one of these fill pieces on layer li."""
    ring = [p] + [pcbnew.VECTOR2I(int(p.x + r * math.cos(a)), int(p.y + r * math.sin(a)))
                  for a in [k * math.pi / 6 for k in range(12)]]
    return any(all(frags[n][1].Contains(q) for q in ring) for n in ids if frags[n][0] == li)


mains = groups[main]
added = 0
for root, ids in groups.items():
    if root == main:
        continue
    done = False
    for n in sorted(ids, key=area, reverse=True):
        li, ps = frags[n]
        bb = ps.BBox()
        step = mm(0.1)
        for y in range(bb.GetTop(), bb.GetBottom(), step):
            for x in range(bb.GetLeft(), bb.GetRight(), step):
                p = pcbnew.VECTOR2I(x, y)
                if deep(p, li, [n], mm(0.32)) and deep(p, 1 - li, mains, mm(0.32)):
                    v = pcbnew.PCB_VIA(b)
                    v.SetPosition(p); v.SetDrill(mm(0.3)); v.SetWidth(mm(0.6)); v.SetNetCode(gnd)
                    b.Add(v)
                    print('via joins island at (%.2f, %.2f) %s' % (pcbnew.ToMM(x) - OX, pcbnew.ToMM(y) - OY, 'FB'[li]))
                    added += 1
                    done = True
                    break
            if done:
                break
        if done:
            break
    if not done:
        bb = frags[ids[0]][1].BBox()
        print('no spot for island near (%.2f, %.2f)' % (pcbnew.ToMM(bb.Centre().x) - OX, pcbnew.ToMM(bb.Centre().y) - OY))
pcbnew.SaveBoard(sys.argv[1], b)
print(len(groups) - 1, 'islands,', added, 'vias added')
