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
def drop_own(src):
    """Remove every top-level gr_* item carrying TAG, whether KiCad wrote it on one line or many."""
    out, i = [], 0
    for m in re.finditer(r'\n\t\(gr_(?:text|poly|line|circle|rect|arc)\b', src):
        if m.start() < i: continue
        d, j = 0, m.start() + 2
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
        if TAG in src[m.start():j + 1]:
            out.append(src[i:m.start()]); i = j + 1
    return ''.join(out) + src[i:]
s = drop_own(s)

# 2. footprints
import board  # noqa: shares the page offset
OX, OY = board.OX, board.OY
MOVE = {}  # placement lives in board.py
TS_Y = {'TS1': 25.6, 'TS2': 30.6, 'TS3': 35.6, 'TS4': 40.6}
out = []; last = 0
for a, b in list(blocks(s, 'footprint')):
    fp = s[a:b]
    ref = re.search(r'\(property "Reference" "([^"]+)"', fp).group(1)
    done = 'remote-v1:TouchSlider' in fp[:80]  # already a chevron pad: leave it
    front = re.search(r'^\(footprint "[^"]*"\s*\(layer "F\.Cu"\)', fp) is not None
    if ref in MOVE:
        fp = re.sub(r'(\(uuid "[^"]+"\)\s*\(at )[-\d.]+ [-\d.]+', lambda m: m.group(1) + '%g %g' % MOVE[ref], fp, 1)
    if ref in TS_Y and not done:
        net = re.search(r'\(net "[^"]+"\)', fp).group(0)
        head = re.match(r'\(footprint "[^"]*"\s*\(layer "F\.Cu"\)\s*\(uuid "[^"]+"\)\s*\(at [^)]*\)', fp).group(0)
        head = head.replace('TestPoint:TestPoint_Pad_4.0x4.0mm', 'remote-v1:TouchSlider_Chevron_Segment')
        head = re.sub(r'\(at [^)]*\)', '(at %g %g)' % (3.25 + OX, TS_Y[ref] + OY), head)
        props = re.findall(r'\n\t\(property .*?\n\t\)', fp, re.S)
        fp = head + ''.join(props) + '\n\t' + chevron.body(U).replace('{NET}', ' ' + net) + '\n\t(embedded_fonts no)\n)'
    if True:  # hide silkscreen refs on both sides: labels say what matters, the Fab layer keeps the refs
        fp = re.sub(r'(\(property "Reference" "[^"]+"\s*\(at [^)]*\)\s*(?:\(unlocked yes\)\s*)?\(layer "[FB]\.SilkS"\))(?!\s*\(hide yes\))',
                    r'\1\n\t\t(hide yes)', fp, 1)
    out.append(s[last:a]); out.append(fp); last = b
s = ''.join(out) + s[last:]

# 3. labels and logo (board coordinates; OX, OY move them onto the page)
def text(t, x, y, size=1.0, rot=0, layer='F.SilkS', bold=False, just=''):
    th = max(0.15, round(size * (0.2 if bold else 0.15), 3))   # JLCPCB legend: >= 1.0 mm tall, >= 0.15 mm lines
    j = ' '.join(filter(None, [just, 'mirror' if layer.startswith('B.') else '']))
    jj = f' (justify {j})' if j else ''
    return (f'\t(gr_text "{t}" (at {x + OX:g} {y + OY:g} {rot:g}) (layer "{layer}"){O()} '
            f'(effects (font (size {size:g} {size:g}) (thickness {th:g}){" (bold yes)" if bold else ""}){jj}))\n')
def poly(pts, layer='F.SilkS', w=0.15, fill='no'):
    p = ' '.join(f'(xy {x + OX:g} {y + OY:g})' for x, y in pts)
    return f'\t(gr_poly (pts {p}) (stroke (width {w:g}) (type solid)) (fill {fill}) (layer "{layer}"){O()})\n'
def rect(x0, y0, x1, y1, layer='F.SilkS', w=0.15):
    return (f'\t(gr_rect (start {x0 + OX:g} {y0 + OY:g}) (end {x1 + OX:g} {y1 + OY:g}) (stroke (width {w:g}) '
            f'(type default)) (fill no) (layer "{layer}"){O()})\n')
def circle(cx, cy, r, layer='F.SilkS', w=0.15):
    return (f'\t(gr_circle (center {cx + OX:g} {cy + OY:g}) (end {cx + r + OX:g} {cy + OY:g}) (stroke (width {w:g}) '
            f'(type default)) (fill no) (layer "{layer}"){O()})\n')
def tri(x, y, d, s=0.8):
    """Filled arrowhead with its tip at (x, y), pointing d = up/down/left/right."""
    v = {'up': [(x, y), (x - s, y + s), (x + s, y + s)], 'down': [(x, y), (x - s, y - s), (x + s, y - s)],
         'left': [(x, y), (x + s, y - s), (x + s, y + s)], 'right': [(x, y), (x - s, y - s), (x - s, y + s)]}[d]
    return poly(v, fill='yes', w=0.1)
g = ''
# touch strip (left edge): frame and label
g += rect(0.6, 4.2, 5.9, 26.0) + text('SWIPE', 3.25, 27.4, 1.0, bold=True)
# side dial (right edge): SCROLL with arrows, beside the dial body
WY = 13
g += text('SCROLL', 14, WY, 1.0, rot=90, bold=True) + tri(14, WY - 4.6, 'up', 0.6) + tri(14, WY + 4.6, 'down', 0.6)
# D-pad: ring and direction arrows around the five buttons
CX, CY = 15, 29
g += circle(CX, CY, 7.4)
g += tri(CX, CY - 6.8, 'up', 0.6) + tri(CX, CY + 6.8, 'down', 0.6)
g += tri(CX - 6.9, CY, 'left', 0.6) + tri(CX + 6.9, CY, 'right', 0.6)
# mode switch, right edge under the dial: positions along the slide, then the name
g += text('PAD  ALL  WHL', 23.9, 29.3, 1.0, rot=90)
# power switch: slid to the pin-1 end (towards +y) is off
g += text('ON', 1.9, 54.2, 1.0)
g += text('OFF', 2.2, 69.8, 1.0)
g += text('MODE', 28.8, 39.4, 1.0, rot=90, bold=True)
# custom buttons and reset
g += text('A', 8, 35.35, 1.0, bold=True) + text('B', 22, 35.35, 1.0, bold=True) + text('RST', 15, 42.2, 1.0)
# back: battery plug J2 and bare-lead pads J4 behind the module; logo and build line in the battery
# zone above, where only flat silkscreen goes (the cell is glued over it)
g += text('+', 12.2, 59.9, 1.0, layer='B.SilkS', bold=True)   # J2 pin 1 at x 14 (mirrored on the back)
g += text('+', 10.1, 64.5, 1.0, layer='B.SilkS', bold=True) + text('-', 19.9, 64.5, 1.0, layer='B.SilkS', bold=True)  # J4 pad 1 (+) at x 12.75
g += text('BAT', 15, 67.4, 1.0, layer='B.SilkS')
g += text('SWIPER', 15, 24, 3.0, layer='B.SilkS', bold=True)
g += text('wireless scroll remote', 15, 27.6, 1.0, layer='B.SilkS')
g += text('rev 3  ·  2026-12  ·  SuperMini', 15, 29.6, 1.0, layer='B.SilkS')
# the cell must end by y 42, clear of the antenna (keep-out from y 41.8)
g += text('battery glued here, ends at the line', 15, 39.6, 1.0, layer='B.SilkS')
g += poly([(2, 41.2), (28, 41.2), (28, 41.4), (2, 41.4)], layer='B.SilkS', w=0.05, fill='yes')
for k in range(3):
    y = 15.4 + k * 1.3
    g += poly([(12.5, y + 1.2), (15, y), (17.5, y + 1.2), (17.5, y + 1.7), (15, y + 0.5), (12.5, y + 1.7)],
              layer='B.SilkS', w=0.05, fill='yes')
i = s.rfind('\n(embedded_fonts')
i = s.rfind(')') if i < 0 else i
s = s[:i].rstrip('\n') + '\n' + g + s[i:]
# library footprints draw silk at 0.12 mm; JLCPCB prints 0.15 mm reliably
s = re.sub(r'\(width 0\.1[0-4]?\d*\)(\s*\(type \w+\)\s*\)\s*(?:\(fill \w+\)\s*)?\(layer "[FB]\.SilkS"\))', r'(width 0.15)\1', s)
open(PCB, 'w', encoding='utf-8', newline='\n').write(s)
print('dressed', PCB)
