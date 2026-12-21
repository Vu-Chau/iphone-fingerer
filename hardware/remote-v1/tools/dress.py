"""Aesthetic pass on remote-v1.kicad_pcb: chevron touch strip, hidden front refs,
function labels and the logo. Re-runnable: it removes its own earlier graphics first."""
import re, sys, uuid
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chevron
PCB = sys.argv[1]
s = open(PCB, encoding='utf-8').read()
U = lambda: f' (uuid "{uuid.uuid4()}")'
TAG = '5e1f0000-'  # uuid prefix that marks graphics this script owns
O = lambda: f' (uuid "{TAG}{str(uuid.uuid4())[9:]}")'

def blocks(src, head):
    """Yield (start, end) of every top-level '(head' block."""
    i = 0
    while True:
        i = src.find('\n(' + head, i)
        if i < 0: return
        d = 0; j = i + 1
        while True:
            c = src[j]
            if c == '"':
                j += 1
                while src[j] != '"': j += 2 if src[j] == '\\' else 1
            elif c == '(': d += 1
            elif c == ')':
                d -= 1
                if d == 0: break
            j += 1
        yield i + 1, j + 1; i = j

# 1. drop earlier dress graphics
s = re.sub(r'\n\t\(gr_(text|poly|line|circle|rect)[^\n]*' + TAG + r'[^\n]*', '', s)

# 2. footprints
MOVE = {}  # placement lives in board.py
TS_Y = {'TS1': 25.6, 'TS2': 30.6, 'TS3': 35.6, 'TS4': 40.6}
out = []; last = 0
for a, b in list(blocks(s, 'footprint')):
    fp = s[a:b]
    ref = re.search(r'\(property "Reference" "([^"]+)"', fp).group(1)
    front = re.search(r'^\(footprint "[^"]*"\s*\(layer "F\.Cu"\)', fp) is not None
    if ref in MOVE:
        fp = re.sub(r'(\(uuid "[^"]+"\)\s*\(at )[-\d.]+ [-\d.]+', lambda m: m.group(1) + '%g %g' % MOVE[ref], fp, 1)
    if ref in TS_Y:
        net = re.search(r'\(net "[^"]+"\)', fp).group(0)
        head = re.match(r'\(footprint "[^"]*"\s*\(layer "F\.Cu"\)\s*\(uuid "[^"]+"\)\s*\(at [^)]*\)', fp).group(0)
        head = head.replace('TestPoint:TestPoint_Pad_4.0x4.0mm', 'remote-v1:TouchSlider_Chevron_Segment')
        head = re.sub(r'\(at [^)]*\)', '(at 3.25 %g)' % TS_Y[ref], head)
        props = re.findall(r'\n\t\(property .*?\n\t\)', fp, re.S)
        fp = head + ''.join(props) + '\n\t' + chevron.body(U).replace('{NET}', ' ' + net) + '\n\t(embedded_fonts no)\n)'
    if True:  # hide silkscreen refs on both sides: labels say what matters, the Fab layer keeps the refs
        fp = re.sub(r'(\(property "Reference" "[^"]+"\s*\(at [^)]*\)\s*(?:\(unlocked yes\)\s*)?\(layer "[FB]\.SilkS"\))(?!\s*\(hide yes\))',
                    r'\1\n\t\t(hide yes)', fp, 1)
    out.append(s[last:a]); out.append(fp); last = b
s = ''.join(out) + s[last:]

# 3. labels and logo
def text(t, x, y, size=0.8, rot=0, layer='F.SilkS', bold=False, just=''):
    th = round(size * (0.2 if bold else 0.15), 3)
    j = ' '.join(filter(None, [just, 'mirror' if layer.startswith('B.') else '']))
    jj = f' (justify {j})' if j else ''
    return (f'\t(gr_text "{t}" (at {x:g} {y:g} {rot:g}) (layer "{layer}"){O()} '
            f'(effects (font (size {size:g} {size:g}) (thickness {th:g}){" (bold yes)" if bold else ""}){jj}))\n')
def poly(pts, layer='F.SilkS', w=0.15, fill='no'):
    p = ' '.join(f'(xy {x:g} {y:g})' for x, y in pts)
    return f'\t(gr_poly (pts {p}) (stroke (width {w:g}) (type solid)) (fill {fill}) (layer "{layer}"){O()})\n'
g = ''
# wheel slot: the wheel on the encoder shaft dips through the board, as in a mouse
g += (f'\t(gr_rect (start 6.5 25) (end 12.5 37) (stroke (width 0.1) (type default)) (fill no) '
      f'(layer "Edge.Cuts"){O()})\n')
for y0, sgn in ((23.9, -1), (38.1, 1)):  # scroll arrows at the slot ends
    g += poly([(8.7, y0), (10.3, y0), (9.5, y0 + sgn * 0.9)], fill='yes', w=0.1)
# mode switch: positions top to bottom
g += text('MODE', 23.6, 36.4, 0.8, bold=True)
for t, y in (('PAD', 38.2), ('ALL', 41.9), ('WHL', 45.6)):
    g += text(t, 25.4, y, 0.8, just='right')
# buttons, LEDs, reset, debug
g += text('A', 10, 41.9, 1.0, bold=True) + text('B', 20, 41.9, 1.0, bold=True)
g += text('RST', 15, 49.2, 0.8) + text('CHG', 5, 50.8, 0.8) + text('BLE', 25, 50.8, 0.8)
g += text('SWD', 10.9, 57.5, 0.8, just='right')
# wordmark along the right edge, under the status LED
g += text('SWIPER', 27.7, 58.6, 1.4, rot=90, bold=True)
# back: logo, a chevron mark and the build line
g += text('SWIPER', 15, 11, 3.0, layer='B.SilkS', bold=True)
g += text('wireless scroll remote', 15, 14.6, 0.9, layer='B.SilkS')
g += text('rev 1  ·  2026-12  ·  nRF52840', 15, 16.6, 0.8, layer='B.SilkS')
for k in range(3):
    y = 3.4 + k * 1.3
    g += poly([(12.5, y + 1.2), (15, y), (17.5, y + 1.2), (17.5, y + 1.7), (15, y + 0.5), (12.5, y + 1.7)],
              layer='B.SilkS', w=0.05, fill='yes')
i = s.rfind('\n(embedded_fonts')
i = s.rfind(')') if i < 0 else i
s = s[:i].rstrip('\n') + '\n' + g + s[i:]
open(PCB, 'w', encoding='utf-8', newline='\n').write(s)
print('dressed', PCB)
