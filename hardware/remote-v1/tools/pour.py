"""pour.py board : GND pour on both layers below the antenna keep-out (board y >= 5), then fill."""
import sys, pcbnew
OX, OY = 133.5, 66
b = pcbnew.LoadBoard(sys.argv[1])
H = b.GetBoardEdgesBoundingBox().GetHeight()
for z in list(b.Zones()):
    if z.GetZoneName() == 'GND pour': b.Remove(z)
z = pcbnew.ZONE(b)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
z.SetNet(b.FindNet('GND')); z.SetZoneName('GND pour')
z.SetLocalClearance(pcbnew.FromMM(0.25)); z.SetMinThickness(pcbnew.FromMM(0.25))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
o = z.Outline(); o.NewOutline()
for x, y in ((0, 5), (30, 5), (30, 80), (0, 80)):
    o.Append(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))
b.Add(z)
# no ground under or around the touch strip: it would swamp the finger's small capacitance
for k in list(b.Zones()):
    if k.GetZoneName() == 'Touch keep-out': b.Remove(k)
k = pcbnew.ZONE(b); k.SetLayerSet(ls); k.SetIsRuleArea(True); k.SetZoneName('Touch keep-out')
k.SetDoNotAllowZoneFills(True); k.SetDoNotAllowTracks(False); k.SetDoNotAllowVias(False)
k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
ko = k.Outline(); ko.NewOutline()
for x, y in ((0, 21.5), (6.8, 21.5), (6.8, 45), (0, 45)):
    ko.Append(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))
b.Add(k)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b); print('poured')
