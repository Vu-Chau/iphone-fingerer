"""pour.py board : GND pour on both layers below the antenna keep-out (board y >= 5), plus a
rule area that keeps the pour away from the touch strip (run with KiCad's python; fill with
kicad-cli pcb drc --refill-zones --save-board).
Safe to run again: existing zones with these names are updated in place, not recreated
(removing or replacing zones through the Python API crashes KiCad 10)."""
import sys, pcbnew
OX, OY = 133.5, 66
b = pcbnew.LoadBoard(sys.argv[1])
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)


def set_outline(z, pts):
    # edit the zone's own outline: SetOutline() would take ownership of a Python-owned
    # polygon and crash SaveBoard later
    o = z.Outline()
    o.RemoveAllContours()
    o.NewOutline()
    for x, y in pts:
        o.Append(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))


def zone(name):
    for z in b.Zones():
        if z.GetZoneName() == name:
            return z
    z = pcbnew.ZONE(b); z.SetZoneName(name); b.Add(z)
    return z


z = zone('GND pour')
z.SetLayerSet(ls)
z.SetNet(b.FindNet('GND'))
z.SetLocalClearance(pcbnew.FromMM(0.25)); z.SetMinThickness(pcbnew.FromMM(0.25))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)   # SMD pads solid, through-hole with spokes
set_outline(z, ((0, 5), (30, 5), (30, 80), (0, 80)))

# no ground under or around the touch strip: it would swamp the finger's small capacitance
k = zone('Touch keep-out')
k.SetLayerSet(ls); k.SetIsRuleArea(True)
k.SetDoNotAllowZoneFills(True); k.SetDoNotAllowTracks(False); k.SetDoNotAllowVias(False)
k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
set_outline(k, ((0, 21.5), (6.8, 21.5), (6.8, 45), (0, 45)))

# no tracks or vias under the module's antenna (board y < 4.4); the pour already starts at y 5
a = zone('Antenna keep-out')
a.SetLayerSet(ls); a.SetIsRuleArea(True)
a.SetDoNotAllowZoneFills(False); a.SetDoNotAllowTracks(True); a.SetDoNotAllowVias(True)
a.SetDoNotAllowPads(False); a.SetDoNotAllowFootprints(False)
set_outline(a, ((0, 0), (30, 0), (30, 4.4), (0, 4.4)))

# battery glued flat to the back: no back-side parts across y 20.2 to 69.8 (cell up to 30 x 48 mm)
c = zone('Battery zone')
lb = pcbnew.LSET(); lb.AddLayer(pcbnew.B_Cu)
c.SetLayerSet(lb); c.SetIsRuleArea(True)
c.SetDoNotAllowZoneFills(False); c.SetDoNotAllowTracks(False); c.SetDoNotAllowVias(False)
c.SetDoNotAllowPads(False); c.SetDoNotAllowFootprints(True)   # front parts' holes are flat, so pads are allowed
set_outline(c, ((0, 20.2), (30, 20.2), (30, 69.8), (0, 69.8)))

# filled by kicad-cli pcb drc --refill-zones --save-board (ZONE_FILLER crashes here in KiCad 10)
pcbnew.SaveBoard(sys.argv[1], b)
print('poured')
