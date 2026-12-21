"""place.py board.kicad_pcb routes.json : add maze.py's tracks and vias to a board (run with KiCad's python).
Removes any tracks and vias already on the board first, so it can be run again."""
import sys, json, pcbnew
OX, OY = 133.5, 66
b = pcbnew.LoadBoard(sys.argv[1])
r = json.load(open(sys.argv[2]))
for t in list(b.GetTracks()):
    b.Remove(t)
P = lambda xy: pcbnew.VECTOR2I(pcbnew.FromMM(xy[0] + OX), pcbnew.FromMM(xy[1] + OY))
for t in r['tracks']:
    s = pcbnew.PCB_TRACK(b)
    s.SetStart(P(t['a'])); s.SetEnd(P(t['b'])); s.SetWidth(pcbnew.FromMM(t['w']))
    s.SetLayer(pcbnew.F_Cu if t['layer'] == 'F' else pcbnew.B_Cu); s.SetNet(b.FindNet(t['net']))
    b.Add(s)
for v in r['vias']:
    s = pcbnew.PCB_VIA(b)
    s.SetPosition(P(v['at'])); s.SetDrill(pcbnew.FromMM(0.3)); s.SetWidth(pcbnew.FromMM(0.6))
    s.SetNet(b.FindNet(v['net']))
    b.Add(s)
pcbnew.SaveBoard(sys.argv[1], b)
print('placed', len(r['tracks']), 'tracks', len(r['vias']), 'vias')
