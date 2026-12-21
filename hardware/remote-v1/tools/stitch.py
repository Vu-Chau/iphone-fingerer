"""stitch.py : add ground stitching vias where both layers' GND pour is solid (run with KiCad's python on a
board whose zones are filled; the DRC that follows refills them). Vias 0.6/0.3 mm, at least 5.5 mm apart
and from existing GND vias, 1.2 mm in from the edge, never in rule areas (antenna, touch strip)."""
import sys, math, pcbnew
OX, OY = 133.5, 66
b = pcbnew.LoadBoard(sys.argv[1])
gnd = b.FindNet('GND')
M = pcbnew.FromMM
TAG = 'stitch'
for t in list(b.GetTracks()):          # re-runnable: drop our earlier vias (net-tie group by width tag)
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == gnd.GetNetCode() and t.GetWidth(pcbnew.F_Cu) == M(0.61):
        b.Remove(t)
fills = {L: [] for L in (pcbnew.F_Cu, pcbnew.B_Cu)}
rules = []
for z in b.Zones():
    if z.GetIsRuleArea():
        if z.GetDoNotAllowVias(): rules.append(z)
    elif z.GetNetCode() == gnd.GetNetCode():
        for L in fills: 
            if z.IsOnLayer(L): fills[L].append(z.GetFilledPolysList(L))
def solid(x, y, r):
    for L, ps in fills.items():
        for dx, dy in [(0, 0)] + [(r * math.cos(a), r * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]]:
            v = pcbnew.VECTOR2I(M(x + OX + dx), M(y + OY + dy))
            if not any(p.Contains(v) for p in ps): return False
    return True
vias = [(pcbnew.ToMM(t.GetPosition().x) - OX, pcbnew.ToMM(t.GetPosition().y) - OY) for t in b.GetTracks()
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == gnd.GetNetCode()]
added = 0
for y10 in range(12, 780, 5):
    for x10 in range(12, 290, 5):
        x, y = x10 / 10, y10 / 10
        if any(math.hypot(x - a, y - c) < 5.5 for a, c in vias): continue
        if any(z.GetBoundingBox().Contains(pcbnew.VECTOR2I(M(x + OX), M(y + OY))) for z in rules): continue
        if not solid(x, y, 0.85): continue
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(M(x + OX), M(y + OY)))
        v.SetWidth(M(0.61)); v.SetDrill(M(0.3)); v.SetNet(gnd); b.Add(v)
        vias.append((x, y)); added += 1
pcbnew.SaveBoard(sys.argv[1], b)
print('stitching vias added', added, 'GND vias now', len(vias))
