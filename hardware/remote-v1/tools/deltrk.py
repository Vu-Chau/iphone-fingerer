"""deltrk.py board net x,y ... : delete tracks/vias of net touching any of these board-mm points."""
import sys, pcbnew
OX, OY = 133.5, 66
b = pcbnew.LoadBoard(sys.argv[1]); net = sys.argv[2]
pts = [tuple(map(float, t.split(','))) for t in sys.argv[3:]]
near = lambda p: any(abs(pcbnew.ToMM(p.x) - OX - x) < 0.02 and abs(pcbnew.ToMM(p.y) - OY - y) < 0.02 for x, y in pts)
gone = [t for t in b.GetTracks() if t.GetNetname() == net and (near(t.GetStart()) or near(t.GetEnd()))]
for t in gone: b.Remove(t)
pcbnew.SaveBoard(sys.argv[1], b); print('removed', len(gone))
