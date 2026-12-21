"""rebuild.py board.kicad_pcb : bring a board in line with remote-v1.netlist.json and board.py
(run with KiCad's python). Removes all tracks and vias, swaps in any footprint whose library
name changed, drops parts no longer in the netlist, moves every part to its board.py place and
re-assigns every pad's net. Zones and dress graphics are left for pour.py and dress.py."""
import sys, os, json, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util
_s = importlib.util.spec_from_file_location('board_place', os.path.join(HERE, 'board.py'))
board = importlib.util.module_from_spec(_s); _s.loader.exec_module(board)
SYS = os.environ['LOCALAPPDATA'].replace('\\', '/') + '/Programs/KiCad/10.0/share/kicad/footprints'
b = pcbnew.LoadBoard(sys.argv[1])
spec = json.load(open(os.path.join(HERE, 'remote-v1.netlist.json')))
parts = {p['ref']: p for p in spec['parts']}
pinnet = {pin: n for n, pins in spec['nets'].items() for pin in pins}
for n in sorted(set(pinnet.values())):
    if b.FindNet(n) is None:
        b.Add(pcbnew.NETINFO_ITEM(b, n))
nonet = b.FindNet('')


def libpath(lib):
    return os.path.join(HERE, '..', 'remote-v1.pretty') if lib == 'remote-v1' else f'{SYS}/{lib}.pretty'


keep = []
for fp in list(b.GetFootprints()):
    ref = fp.GetReference()
    want = parts.get(ref, {}).get('footprint')
    if ref not in parts or ref in os.environ.get('RELOAD', '').split(',') or (want and want != fp.GetFPIDAsString() and not ref.startswith('TS')):
        b.Delete(fp)
    else:
        keep.append(fp)
have = {f.GetReference() for f in keep}
for ref, p in parts.items():
    if ref in have:
        continue
    lib, name = p['footprint'].split(':')
    fp = pcbnew.FootprintLoad(libpath(lib), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref); fp.SetValue(p['comment'])
    b.Add(fp); keep.append(fp)
    print('added', ref, p['footprint'])
for fp in keep:
    ref = fp.GetReference()
    x, y, rot, side = board.P[ref]
    if (side == 'bottom') != fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + board.OX), pcbnew.FromMM(y + board.OY)))
    fp.SetValue(parts[ref]['comment'])
    fp.Reference().SetVisible(False)
    for pad in fp.Pads():
        n = pinnet.get(f'{ref}.{pad.GetNumber()}')
        pad.SetNet(b.FindNet(n) if n else nonet)
for t in list(b.GetTracks()):
    b.Remove(t)
pcbnew.SaveBoard(sys.argv[1], b)
print('rebuilt', len(keep), 'footprints')
