"""prune.py board.kicad_pcb drc.json : remove the vias that KiCad's DRC reports as dangling
(stitching vias that landed where one layer has no pour). Run with KiCad's python, then
refill and check again with kicad-cli pcb drc --refill-zones --save-board."""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
drc = json.load(open(sys.argv[2]))
spots = {(round(i['pos']['x'], 3), round(i['pos']['y'], 3))
         for v in drc['violations'] if v['type'] == 'via_dangling' for i in v['items']}
gone = 0
for t in list(b.GetTracks()):
    if t.GetClass() == 'PCB_VIA':
        p = t.GetPosition()
        if (round(pcbnew.ToMM(p.x), 3), round(pcbnew.ToMM(p.y), 3)) in spots:
            b.Remove(t)
            gone += 1
pcbnew.SaveBoard(sys.argv[1], b)
print('removed', gone, 'dangling vias')
