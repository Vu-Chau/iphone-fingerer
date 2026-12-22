"""jlc.py : write JLCPCB assembly files for the parts JLCPCB solders (run with KiCad's python):
  ../../production/pcb/jlc-bom.csv  (Comment, Designator, Footprint, LCSC Part #)
  ../../production/pcb/jlc-cpl.csv  (Designator, Mid X, Mid Y, Layer, Rotation)
JLCPCB places each part with its own (LCSC/EasyEDA) footprint, so for every part this fits that footprint's
pads onto ours (rotation in 90 degree steps plus an offset, pad numbers checked for polarised parts) and
writes the rotation and centre JLCPCB needs. Coordinates are in the Gerber frame (x, -y of the board file).
Hand-soldered and left out: U1 SuperMini (through-hole), J2 plug on the back, J4 battery pads, TS1-4 copper.
Holes count in the fit too, so a part with near-symmetric pads (the slide switches) cannot come out 180 degrees off."""
import os, json, math, csv, urllib.request, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', '..', 'production', 'pcb')
LCSC = {'R12': 'C22935', 'R13': 'C22935', 'R20': 'C22935', 'R21': 'C22935', 'R22': 'C22935', 'R23': 'C22935',
        'R30': 'C4190', 'R31': 'C21190', 'D1': 'C2286', 'D2': 'C965807', 'Q1': 'C15127',
        'SW1': 'C231329', 'SW2': 'C231329', 'SW4': 'C231329', 'SW6': 'C231329', 'SW7': 'C231329', 'SW8': 'C231329',
        'SW9': 'C318884', 'SW10': 'C318884', 'ENC1': 'C41430892', 'SW5': 'C223853', 'SW11': 'C223853'}
POLAR = {'D1', 'D2', 'Q1', 'ENC1', 'SW5', 'SW11'}       # pad numbers must line up, not just pad positions
# LCSC pad number -> our pad number where they differ: KT-0603R (C2286) numbers its anode 1, but our LED
# footprint has the cathode on pad 1 (XL-1608UBC-04, C965807, already has K = 1). AO3401A matches (1 G, 2 S, 3 D).
# K3-1346S (C223853): the LCSC footprint numbers the pins from the other end (its pin 1 sits by the peg
# between pins 1 and 2; ours, from the datasheet, has that peg between pins 3 and 4), so map by position.
PADMAP = {'C2286': {'1': '2', '2': '1'}, 'C223853': {'1': '4', '2': '3', '3': '2', '4': '1'}}
COMMENT = {'C22935': '1M', 'C4190': '2.2k', 'C21190': '1k', 'C2286': 'LED red', 'C965807': 'LED blue',
           'C15127': 'AO3401A', 'C231329': 'B3U-1000P', 'C318884': 'TS-1187A-B-A-B', 'C41430892': 'SIQ-02FVS3',
           'C223853': 'K3-1346S-L1'}
MIL = 0.254
cache = {}

def part(c):
    """EasyEDA's library data for an LCSC part. Downloaded once into easyeda/, which git ignores because the data isn't ours."""
    path = os.path.join(HERE, 'easyeda', c + '.json')
    if not os.path.exists(path):
        url = f'https://easyeda.com/api/products/{c}/components?version=6.4.19.5'
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'iphone-swiper-remote/1.0'}), timeout=30) as r:
            data = r.read()
        if not json.loads(data).get('success'):
            raise RuntimeError(f'EasyEDA has no data for {c}')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
    with open(path, encoding='utf-8') as f:
        return json.load(f)

def easyeda(c):
    if c not in cache and c in ('C22935', 'C4190', 'C21190'):   # plain 0603 resistors: two pads 1.6 mm apart
        cache[c] = [('1', -0.8, 0.0), ('2', 0.8, 0.0)]
    if c not in cache:
        r = part(c)['result']['packageDetail']['dataStr']
        ox, oy = float(r['head']['x']), float(r['head']['y'])
        pads = []
        for s in r['shape']:
            f = s.split('~')
            if f[0] == 'PAD':
                n = PADMAP.get(c, {}).get(f[8], f[8])
                pads.append((n, (float(f[2]) - ox) * MIL, (float(f[3]) - oy) * MIL))
            elif f[0] == 'HOLE':
                pads.append(('H', (float(f[1]) - ox) * MIL, (float(f[2]) - oy) * MIL))
        cache[c] = pads
    return cache[c]

def rot(x, y, a):                # KiCad: +a turns counter-clockwise on screen (y down)
    r = math.radians(a)
    return x * math.cos(r) + y * math.sin(r), -x * math.sin(r) + y * math.cos(r)

b = pcbnew.LoadBoard(os.path.join(HERE, '..', 'remote-v1.kicad_pcb'))
rows, groups = [], {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref not in LCSC: continue
    assert not fp.IsFlipped(), ref + ' must be on top'
    K = []
    for p in fp.Pads():
        v = p.GetFPRelativePosition()
        K.append((p.GetNumber() or 'H', pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)))
    E = easyeda(LCSC[ref])
    best = None
    for th in (0, 90, 180, 270):
        R = [(n,) + rot(x, y, th) for n, x, y in E]
        cx = sum(p[1] for p in K) / len(K) - sum(p[1] for p in R) / len(R)
        cy = sum(p[2] for p in K) / len(K) - sum(p[2] for p in R) / len(R)
        err = 0
        for n, x, y in R:
            cand = [k for k in K if k[0] == n] if ref in POLAR or n == 'H' else [k for k in K if k[0] != 'H']
            err = max(err, min(math.hypot(x + cx - kx, y + cy - ky) for _, kx, ky in cand))
        if best is None or err < best[0] - 1e-6:
            best = (err, th, cx, cy)
    err, th, cx, cy = best
    assert err < 0.3, f'{ref}: footprint does not match LCSC {LCSC[ref]} (best {err:.2f} mm)'
    phi = fp.GetOrientationDegrees()
    pos = fp.GetPosition()
    dx, dy = rot(cx, cy, phi)
    X = pcbnew.ToMM(pos.x) + dx
    Y = pcbnew.ToMM(pos.y) + dy
    rows.append([ref, f'{X:.3f}mm', f'{-Y:.3f}mm', 'Top', f'{(th + phi) % 360:.0f}'])
    print(f'{ref:5s} {LCSC[ref]:8s} fit {err:.3f} mm, JLC rotation {(th + phi) % 360:.0f}')
    key = (COMMENT[LCSC[ref]], fp.GetFPID().GetLibItemName().wx_str(), LCSC[ref])
    groups.setdefault(key, []).append(ref)
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'jlc-cpl.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']); w.writerows(sorted(rows))
with open(os.path.join(OUT, 'jlc-bom.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
    for (v, fpn, c), refs in sorted(groups.items(), key=lambda g: g[0][2]):
        w.writerow([v, ','.join(sorted(refs, key=lambda r: (r.rstrip('0123456789'), int(r[len(r.rstrip('0123456789')):])))), fpn, c])
print('wrote', len(rows), 'placements,', len(groups), 'BOM lines')
