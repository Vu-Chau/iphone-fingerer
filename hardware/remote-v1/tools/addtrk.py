"""addtrk.py board.kicad_pcb net width layer x1,y1 x2,y2 ... ; 'via' as a point marks a via at the previous point.
Coordinates are board mm (origin at board corner); OX/OY added."""
import sys, pcbnew
OX, OY = 133.5, 66
b = pcbnew.LoadBoard(sys.argv[1]); net = b.FindNet(sys.argv[2]); w = pcbnew.FromMM(float(sys.argv[3]))
layer = {'F': pcbnew.F_Cu, 'B': pcbnew.B_Cu}[sys.argv[4]]
prev = None
for tok in sys.argv[5:]:
    if tok == 'via':
        v = pcbnew.PCB_VIA(b); v.SetPosition(prev); v.SetDrill(pcbnew.FromMM(0.3)); v.SetWidth(pcbnew.FromMM(0.6))
        v.SetNet(net); b.Add(v); continue
    x, y = map(float, tok.split(','))
    p = pcbnew.VECTOR2I(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))
    if prev is not None:
        t = pcbnew.PCB_TRACK(b); t.SetStart(prev); t.SetEnd(p); t.SetWidth(w); t.SetLayer(layer); t.SetNet(net); b.Add(t)
    prev = p
pcbnew.SaveBoard(sys.argv[1], b); print('ok')
