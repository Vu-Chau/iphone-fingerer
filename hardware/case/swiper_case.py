"""Parametric 3D-printable case for the swiper remote (FreeCAD 26.x).

Headless:   freecadcmd swiper_case.py
            builds swiper-case.FCStd, stl/*.stl, swiper-case.step and checks the case
            against the board's 3D model.
In FreeCAD: open swiper-case.FCStd, change a value in the Params sheet, then run this file
            (Macro > Macros... > swiper_case.py > Execute). Everything rebuilds from the sheet
            in the open window. live_link.py lets Claude do the same in your open window.

Frame: millimetres, x to the right, y from the USB end (0) to the antenna end (78),
z = 0 at the underside of the board, so the board top is at z = pcb_t.
Positions of parts are given in KiCad board coordinates (x right, y down from the antenna
end) and converted with kp().
"""
import json
import math
import os

import FreeCAD as App
import Part
from FreeCAD import Vector as V

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:  # run from a macro without __file__
    HERE = os.path.dirname(App.ActiveDocument.FileName)

DOC_NAME = 'SwiperCase'
FCSTD = os.path.join(HERE, 'swiper-case.FCStd')
BOARD_STEP = os.path.join(HERE, 'board', 'remote-v2.step')
PARTS_JSON = os.path.join(HERE, 'board', 'board-parts.json')

# name, value (mm), what it is. These become the Params sheet.
DEFAULTS = [
    ('pcb_w', 30.0, 'Board width'),
    ('pcb_l', 78.0, 'Board length'),
    ('pcb_t', 1.6, 'Board thickness'),
    ('pcb_r', 6.0, 'Board corner radius'),
    ('clr', 0.3, 'Gap from the board edge to the inner wall'),
    ('wall', 1.8, 'Side wall thickness'),
    ('deck_gap', 4.9, 'Board top to the underside of the top deck (SuperMini model 4.45 + room for the bridged deck to sag)'),
    ('case_r', 4.0, 'Outer corner radius. Small enough that a square 30 mm cell fits in the corners'),
    ('deck_t', 1.4, 'Top deck thickness'),
    ('floor_t', 1.6, 'Floor thickness'),
    ('top_fillet', 2.0, 'Rounding of the top edges'),
    ('bottom_chamfer', 1.0, 'Chamfer on the bottom edge (prints cleaner than a fillet)'),
    ('lip_h', 1.6, 'Height of the joining lip on the bottom shell'),
    ('lip_t', 0.8, 'Thickness of the joining lip'),
    ('fit', 0.2, 'Clearance between lip and rebate (FDM: 0.2 per side)'),
    ('snap', 0.4, 'Height of the snap bumps on the lip (0 for none)'),
    ('dial_x', 26.5, 'Thumb dial centre x (KiCad board mm)'),
    ('dial_y', 13.0, 'Thumb dial centre y (KiCad board mm)'),
    ('dial_d', 14.38, 'Thumb dial knob diameter (LCSC model)'),
    ('dial_h', 4.0, 'Top of the dial knob above the board (LCSC model: knob 1.7 to 4.0)'),
    ('dial_knob_t', 2.3, 'Knob rim thickness (LCSC model)'),
    ('dial_base_h', 1.7, 'Height of the dial base above the board (it reaches 0.35 mm past the edge)'),
    ('dial_ledge', 1.3, 'Ledge under the dial overhang, height above the board'),
    ('dial_gap', 0.4, 'Air gap around the dial knob'),
    ('dial_tyre', 1.5, 'Rubber tyre on the dial rim, radial thickness (1.5 mm O-ring or TPU band; 0 for none)'),
    ('thumb_recess', 1.5, 'Depth of the thumb recess around the dial window'),
    ('strip_x1', 6.2, 'Right edge of the touch-strip shelf (KiCad x)'),
    ('strip_y0', 4.0, 'Top end of the touch-strip shelf (KiCad y)'),
    ('strip_y1', 26.2, 'Bottom end of the touch-strip shelf (KiCad y)'),
    ('strip_skin', 0.8, 'Plastic over the touch pads'),
    ('strip_slope', 0.0, 'Slope of the groove inner wall, degrees from vertical (0 = straight)'),
    ('ramp_t', 0.8, 'Inner wall under the groove ramp: thickness at its foot on the board'),
    ('groove_y0', -3.0, 'Top end of the groove (KiCad y); past the case end, so it runs out through the top'),
    ('strip_end_t', 1.0, 'Wall closing the bottom end of the groove'),
    ('mark_w', 0.6, 'Width of the engraved border around the touch area'),
    ('mark_d', 0.2, 'Depth of the engraved border (leaves 0.6 mm over the pads)'),
    ('label_h', 3.0, 'Cap height of the engraved labels'),
    ('label_sh', 2.2, 'Cap height of the switch labels (WHL/PAD, ON/OFF), which sit by the edges'),
    ('label_d', 0.4, 'Depth of the engraved labels and icons'),
    ('label_dy', 6.0, 'Labels sit this far below the A and B button centres'),
    ('a_x', 8.0, 'A button centre x (KiCad)'),
    ('b_x', 22.0, 'B button centre x (KiCad)'),
    ('bolt_x', 15.0, 'Charge icon centre x (KiCad), by the USB-C end'),
    ('bolt_y', 75.0, 'Charge icon centre y (KiCad)'),
    ('groove_y1', 33.5, 'Bottom end of the groove, just above the A button (KiCad y)'),
    ('cap_clr', 0.25, 'Gap around each button cap in its hole (FDM: 0.25 so caps slide freely)'),
    ('cap_proud', 1.2, 'How far the button caps stand above the deck'),
    ('flange', 0.4, 'Retaining flange around each cap, under the deck'),
    ('rib_hang', 2.5, 'How far the stiffening ribs hang below the deck'),
    ('flange_gap', 0.4, 'Gap between a cap flange and the deck underside, so deck sag cannot press a switch'),
    ('flange_t', 0.8, 'Flange thickness'),
    ('usb_w', 9.6, 'USB-C opening width'),
    ('usb_h', 3.8, 'USB-C opening height'),
    ('usb_z', 2.85, 'USB-C centre above the carrier top (SuperMini PCB 1.2 + half the 3.3 shell)'),
    ('sw_y', 29.3, 'Mode switch SW5 lever centre (KiCad y), right edge; lever travels y 27.3 to 31.3'),
    ('pw_y', 62.0, 'Power switch SW11 lever centre (KiCad y), left edge; lever travels y 60 to 64, OFF at 64'),
    ('sw_len', 6.3, 'Lever slot length: 4 mm travel + 1.5 mm lever + 0.4 mm each side'),
    ('sw_h', 2.3, 'Lever slot height: 1.5 mm lever + 0.4 mm each side'),
    ('sw_z', 2.3, 'Lever centre height above the board'),
    ('sw_body_h', 3.4, 'Switch body height; a boss holds it down 0.2 mm above'),
    ('rib_out', 2.0, 'Guard ribs beside the power-switch lever: how far they stand out from the wall'),
    ('usb_pk_w', 12.6, 'Pocket in the end face for the USB-C plug overmold: width'),
    ('usb_pk_h', 7.0, 'USB-C plug pocket height (opens through the top edge)'),
    ('usb_pk_r', 3.0, 'USB-C plug pocket corner radius'),
    ('usb_wall', 0.3, 'Plastic left in front of the USB-C receptacle inside the pocket'),
    ('led_d', 1.6, 'Light hole over each LED'),
    ('reset_d', 1.6, 'Pin hole under the reset button'),
    ('bat_w', 30.0, 'Battery pocket across the board: any cell up to 30 x 40 x 6.7 (503035, 402030, PiJuice 25x40x6.7)'),
    ('bat_l', 40.0, 'Battery pocket along the board (the cell must end by board y 42, for the antenna)'),
    ('bat_t', 6.7, 'Battery pocket depth (thickest candidate 6.7 mm; foam under and beside smaller cells)'),
    ('bat_y', 1.0, 'Battery pocket top end (KiCad y); the pocket runs to y 41. Cells are soldered to J4'),
    ('bat_stop_h', 4.0, 'Rib across the pocket floor at the cell end, so the cell cannot slide into J2'),
    ('crush', 0.25, 'Crush ribs on the inner walls: how far they stand proud (board clearance is clr)'),
    ('bat_gap', 1.0, 'Gap between the tallest back-side part over the cell and the cell (add Kapton or foam)'),
    ('bat_swell', 0.3, 'Allowance for cell swelling'),
    ('j2_h', 5.5, 'JST-PH side-entry socket height under the board (no 3D model; JLCPCB lists 5.5)'),
    ('j2_x0', 10.4, 'JST-PH socket left edge (KiCad x)'),
    ('j2_x1', 19.6, 'JST-PH socket right edge (KiCad x)'),
    ('j2_y0', 50.9, 'JST-PH socket top edge, opening towards the cell (KiCad y)'),
    ('j2_y1', 61.1, 'JST-PH socket bottom edge (KiCad y)'),
    ('reset_x', 15.0, 'Reset button (front, double-tap for the bootloader) x'),
    ('reset_y', 39.6, 'Reset button y'),
    ('dpad_x', 15.0, 'D-pad centre x'),
    ('dpad_y', 29.0, 'D-pad centre y'),
    ('ab_y', 39.0, 'A and B button centre y (A at x 8, B at x 22)'),
    ('led_y', 3.6, 'Status LEDs y (red D1 at x 11.5, blue D2 at x 14.6)'),
    ('sm_x0', 6.0, 'SuperMini left edge'),
    ('sm_x1', 24.0, 'SuperMini right edge'),
    ('sm_y0', 45.0, 'SuperMini antenna end'),
    ('sm_h', 4.5, 'SuperMini height above the carrier (1.2 PCB + 3.3 USB-C)'),
    ('win_y0', 58.0, 'Thin window over the SuperMini LEDs: top end (KiCad y)'),
    ('win_y1', 72.0, 'Thin window: bottom end'),
    ('win_skin', 0.6, 'Plastic left in the thin window (lets the LEDs glow through)'),
]

P = {}  # current parameter values


def kp(x, y, z=0.0):
    """KiCad board coordinates to the case frame."""
    return V(x, P['pcb_l'] - y, z)


def rbox(x0, y0, w, h, r, z0, hz):
    """Box with rounded vertical edges."""
    b = Part.makeBox(w, h, hz, V(x0, y0, z0))
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    if r > 0.01:
        b = b.makeFillet(r, [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1e-6])
    return b


def outline(off, z0, z1):
    """The board outline grown by off, as a prism from z0 to z1."""
    return rbox(-off, -off, P['pcb_w'] + 2 * off, P['pcb_l'] + 2 * off, P['pcb_r'] + off, z0, z1 - z0)


def edges_at(shape, z):
    return [e for e in shape.Edges if all(abs(v.Point.z - z) < 1e-6 for v in e.Vertexes)]


def cyl(r, z0, z1, c):
    return Part.makeCylinder(r, z1 - z0, V(c.x, c.y, z0))


def fuse_all(shapes):
    s = shapes[0]
    for t in shapes[1:]:
        s = s.fuse(t)
    return s.removeSplitter()


# Button caps: name, cap centre (KiCad), shape, switch centre, switch top above board, nub diameter
CAPS = []  # filled by make_caps() from the Params


def make_caps():
    """Button caps: name, cap centre (KiCad), shape, switch centre, switch top above board, nub diameter."""
    dx, dy, ay = P['dpad_x'], P['dpad_y'], P['ab_y']
    CAPS[:] = [
        ('OK', (dx, dy), ('circ', 3.2), (dx, dy), 1.6, 1.2),
        ('Up', (dx, dy - 4.3), ('rect', 3.2, 2.8), (dx, dy - 4.0), 1.6, 1.2),
        ('Down', (dx, dy + 4.3), ('rect', 3.2, 2.8), (dx, dy + 4.0), 1.6, 1.2),
        ('Left', (dx - 4.9, dy), ('rect', 2.8, 3.2), (dx - 4.6, dy), 1.6, 1.2),
        ('Right', (dx + 4.9, dy), ('rect', 2.8, 3.2), (dx + 4.6, dy), 1.6, 1.2),
        ('A', (8.0, ay), ('circ', 6.0), (8.0, ay), 1.5, 2.5),
        ('B', (22.0, ay), ('circ', 6.0), (22.0, ay), 1.5, 2.5),
    ]


def cap_outline(cap, grow, z0, z1):
    _, (cx, cy), shp, *_ = cap
    c = kp(cx, cy)
    if shp[0] == 'circ':
        return cyl(shp[1] / 2 + grow, z0, z1, c)
    w, h = shp[1] + 2 * grow, shp[2] + 2 * grow
    return rbox(c.x - w / 2, c.y - h / 2, w, h, 0.5 + grow, z0, z1 - z0)


# pause after each build step when run in the FreeCAD window, e.g. SWIPER_STEP_SECONDS=5
STEP_SECONDS = float(os.environ.get('SWIPER_STEP_SECONDS', '0'))


def step(label, *shapes):
    """Show an intermediate stage in the open FreeCAD window, then pause."""
    if not (App.GuiUp and STEP_SECONDS > 0):
        return
    doc = App.ActiveDocument
    obj = doc.getObject('BuildStep')
    if obj is None:
        obj = doc.addObject('Part::Feature', 'BuildStep')
    obj.Shape = Part.makeCompound(list(shapes)) if len(shapes) > 1 else shapes[0]
    obj.Label = 'Building: ' + label
    for o in doc.Objects:
        if hasattr(o, 'Shape') and hasattr(o, 'ViewObject') and o.ViewObject:
            o.ViewObject.Visibility = o.Name in ('BuildStep', 'Board')
            if o.Name == 'Board':
                o.ViewObject.Transparency = 0
    obj.ViewObject.ShapeColor = (0.2, 0.22, 0.26)
    obj.ViewObject.Transparency = 25
    doc.recompute()
    pause(label)


_BOARD = {}


def board_shape():
    if 'shape' not in _BOARD and os.path.exists(BOARD_STEP):
        _BOARD['shape'] = Part.read(BOARD_STEP)
    return _BOARD.get('shape')


def back_depth():
    """Deepest back-side part (below the board) over the battery pocket, mm below the board."""
    x0, x1 = P['pcb_w'] / 2 - P['bat_w'] / 2, P['pcb_w'] / 2 + P['bat_w'] / 2
    y0, y1 = P['pcb_l'] - P['bat_y'] - P['bat_l'], P['pcb_l'] - P['bat_y']
    d = 0.0
    b = board_shape()
    if b is not None:
        for s in b.Solids:
            bb = s.BoundBox
            if bb.ZMin < -0.05 and bb.XMax > x0 and bb.XMin < x1 and bb.YMax > y0 and bb.YMin < y1:
                d = max(d, -bb.ZMin)
    # JST-PH, no 3D model
    jy0, jy1 = P['pcb_l'] - P['j2_y1'], P['pcb_l'] - P['j2_y0']
    if P['j2_x1'] > x0 and P['j2_x0'] < x1 and jy1 > y0 and jy0 < y1:
        d = max(d, P['j2_h'])
    return d


FONT = r'C:/Windows/Fonts/arialbd.ttf'


def text_solid(txt, cx, cy, cap, z0, hz, align='c'):
    """Engraving solid for txt at (cx, cy) in case coordinates, cap height cap; align
    'c' centres it on cx, 'l' starts it at cx, 'r' ends it at cx."""
    size = cap / 0.716  # Arial cap height is about 0.716 of the em
    wires = Part.makeWireString(txt, FONT, size)
    faces = []
    for ch in wires:
        ws = sorted(ch, key=lambda w: -abs(Part.Face(w).Area))
        done = []
        for w in ws:
            f = Part.Face(w)
            inner = [d for d in done if d.common(f).Area > 1e-6]
            if inner:  # a hole (e.g. the inside of A or B)
                o = inner[0]
                done.remove(o)
                done.append(o.cut(f))
            else:
                done.append(f)
        faces += done
    sh = Part.makeCompound(faces)
    bb = sh.BoundBox
    x = {'c': cx - (bb.XMin + bb.XMax) / 2, 'l': cx - bb.XMin, 'r': cx - bb.XMax}[align]
    sh.translate(V(x, cy - (bb.YMin + bb.YMax) / 2, z0))
    return fuse_all([f.extrude(V(0, 0, hz)) for f in sh.Faces])


def bolt_solid(cx, cy, h, z0, hz):
    """Charge (lightning bolt) icon, h tall, centred on (cx, cy)."""
    k = h / 3.4
    pts = [(0.5, 1.7), (-1.0, -0.15), (-0.05, -0.15), (-0.5, -1.7), (1.0, 0.25), (0.05, 0.25), (0.5, 1.7)]
    w = Part.makePolygon([V(cx + x * k, cy + y * k, z0) for x, y in pts])
    return Part.Face(w).extrude(V(0, 0, hz))


def engravings(z0, hz):
    L = P['pcb_l']
    cap = P['label_h']
    out = [text_solid('A', P['a_x'], L - (P['ab_y'] + P['label_dy']), cap, z0, hz),
           text_solid('B', P['b_x'], L - (P['ab_y'] + P['label_dy']), cap, z0, hz),
           bolt_solid(P['bolt_x'], L - P['bolt_y'], 3.4, z0, hz),
           # mode switch ends (WHL toward the dial, PAD toward the USB; the middle is ALL)
           text_solid('WHL', 29.4, L - (P['sw_y'] - 6.0), P['label_sh'], z0, hz, 'r'),
           text_solid('PAD', 29.4, L - (P['sw_y'] + 3.6), P['label_sh'], z0, hz, 'r'),
           # power switch: OFF at the USB end, ON otherwise
           text_solid('ON', 0.6, L - (P['pw_y'] - 5.0), P['label_sh'], z0, hz, 'l'),
           text_solid('OFF', 0.6, L - (P['pw_y'] + 5.0), P['label_sh'], z0, hz, 'l')]
    return fuse_all(out)


def build():
    make_caps()
    T = P['pcb_t']
    W, L = P['pcb_w'], P['pcb_l']
    o = P['clr'] + P['wall']
    zbt = -(back_depth() + P['bat_gap'])          # top of the battery pocket
    fg = max(-zbt + P['bat_t'] + P['bat_swell'],   # board underside to floor top
             P['j2_h'] + 0.6)                      # and room for the JST socket
    P['floor_gap'] = fg
    zb = -(fg + P['floor_t'])                      # bottom of the case
    zu = T + P['deck_gap']                         # underside of the deck
    zt = zu + P['deck_t']                          # top of the deck
    dc = kp(P['dial_x'], P['dial_y'])              # dial axis
    rd = P['dial_d'] / 2 + P['dial_tyre'] + P['dial_gap']
    zd1 = T + P['dial_h'] + P['dial_gap']          # window top
    zd0 = max(T + 0.2, zd1 - P['dial_knob_t'] - 2 * P['dial_gap'] - 0.6)  # window bottom
    z_top = zt

    # ---- outside -------------------------------------------------------------------
    body = rbox(-o, -o, W + 2 * o, L + 2 * o, P['case_r'], zb, zt - zb)
    body = body.makeFillet(P['top_fillet'], edges_at(body, zt))
    body = body.makeChamfer(P['bottom_chamfer'], edges_at(body, zb))
    step('3. Outer body: board outline plus walls, rounded top, chamfered bottom', body)

    # ---- inside --------------------------------------------------------------------
    cavity = [outline(P['clr'], -fg, zu)]
    # battery pocket, a little wider than the board
    by0 = L - (P['bat_y'] + P['bat_l']) - 0.6
    bw = max(P['bat_w'] + 0.8, W + 2 * P['clr'])
    cavity.append(Part.makeBox(bw, P['bat_l'] + 1.2, fg - 0.01, V(W / 2 - bw / 2, by0, -fg)))
    # dial knob: this also opens the window in the right-hand wall
    dial_cut = cyl(rd, zd0, zd1, dc)
    # ledge under the knob's overhang past the board edge (it supports the thumb side of the
    # window and keeps the wall below the knob)
    xl = W + P['clr'] + 0.3
    zl = T + P['dial_ledge']
    dial_cut = cyl(rd, zl, zd1, dc).fuse(
        cyl(rd, zd0, zl + 0.01, dc).common(Part.makeBox(xl - (dc.x - rd - 1), 2 * rd + 2, zl - zd0 + 1,
                                                        V(dc.x - rd - 1, dc.y - rd - 1, zd0 - 0.5)))).removeSplitter()
    cavity.append(dial_cut)
    # the dial's 1.7 mm base reaches past the board edge: a pocket in the wall for it
    dial_base = Part.makeBox(P['clr'] + 0.35, 15.0, P['dial_base_h'] + 0.5, V(W - 0.1, dc.y - 7.5, T - 0.21))
    cavity.append(dial_base)
    cavity = fuse_all(cavity)
    # the deck stays solid down to the board over the touch strip
    sy0, sy1 = L - P['strip_y1'], L - P['strip_y0']
    cavity = cavity.cut(Part.makeBox(P['strip_x1'] + P['clr'], sy1 - sy0, P['deck_gap'], V(-P['clr'] - 0.01, sy0, T)))
    shell = body.cut(cavity)
    step('4. Hollowed out: room for the board, the battery pocket and the dial', shell)

    # touch-strip groove: 0.8 mm of plastic over the pads, open to the left edge and out
    # through the top end, with a straight inner wall and a straight end wall by the A button
    tan_s = math.tan(math.radians(P['strip_slope']))
    xs, zs = P['strip_x1'], T + P['strip_skin']
    gy0, gy1 = L - P['groove_y1'], L - P['groove_y0']
    gp = [V(-o - 1, 0, zs), V(xs, 0, zs), V(xs + (zt + 1 - zs) * tan_s, 0, zt + 1), V(-o - 1, 0, zt + 1)]
    groove = Part.Face(Part.makePolygon(gp + [gp[0]])).extrude(V(0, gy1 - gy0, 0)).translated(V(0, gy0, 0))
    # solid fill under and beside the groove: the floor sits on the pads, the inner wall
    # rises to the deck and the bottom end is closed, so it never opens into the case
    xr = xs + (zu - zs) * tan_s
    fp = [V(-P['clr'], 0, T), V(xs + P['ramp_t'], 0, T), V(xr + P['ramp_t'] + 0.4, 0, zu + 0.01),
          V(-P['clr'], 0, zu + 0.01)]
    e = P['strip_end_t']
    fill = Part.Face(Part.makePolygon(fp + [fp[0]])).extrude(V(0, gy1 - gy0 + e, 0)).translated(V(0, gy0 - e, 0))
    shell = shell.fuse(fill.common(body)).removeSplitter().cut(groove)
    # engraved border on the groove floor marking the touch area (pads x 0.76 to 5.84,
    # y 4.56 to 25.74); over the pads it only thins the skin, which does no harm
    mx0, mx1, my0, my1, mw = -0.3, 5.6, 4.0, 26.3, P['mark_w']
    mark = rbox(mx0, L - my1, mx1 - mx0, my1 - my0, 1.0, zs - P['mark_d'], P['mark_d'] + 0.5).cut(
        rbox(mx0 + mw, L - my1 + mw, mx1 - mx0 - 2 * mw, my1 - my0 - 2 * mw, 0.4, zs - 1, 2))
    shell = shell.cut(mark)
    # engraved labels on the top: A and B under their buttons, a charge bolt by the USB-C end
    labels = engravings(zt - P['label_d'], P['label_d'] + 1)
    if labels:
        shell = shell.cut(labels)
    step('5. Touch-strip groove: 0.8 mm over the pads, straight walls, open at the left edge and the top', shell)

    # posts that clamp the board from above
    posts = [Part.makeBox(1.6, 1.6, P['deck_gap'] + 0.2, kp(x, y, T) - V(0.8, 0.8, 0))
             for x, y in [(2.5, 2.5), (27.5, 2.5), (1.2, 40), (28.8, 40), (1.2, 51.5), (28.8, 60), (2.5, 75.5), (27.5, 75.5)]]
    shell = shell.fuse(fuse_all(posts).cut(groove))
    # ribs hanging under the deck cut its printed bridge from about 30 mm to under 20 mm, so it
    # sags less over the SuperMini and the D-pad; they stop clear of the parts below
    hang = []
    for x, spans in ((4.6, ((44.0, 76.0),)), (25.4, ((22.0, 34.0), (44.0, 76.0)))):
        for ky0, ky1 in spans:
            hang.append(Part.makeBox(1.2, ky1 - ky0, P['rib_hang'] + 0.01, V(x - 0.6, L - ky1, zu - P['rib_hang'])))
    shell = shell.fuse(fuse_all(hang))
    step('6. Eight posts that clamp the board from above', shell)

    # button holes, LED holes
    holes = [cap_outline(c, P['cap_clr'], zu - 0.5, zt + 1) for c in CAPS]
    holes += [cyl(P['led_d'] / 2, zu - 0.5, zt + 1, kp(x, P['led_y'])) for x in (11.5, 14.6)]
    # thin window in the top over the SuperMini's own LEDs
    wy0, wy1 = L - P['win_y1'], L - P['win_y0']
    holes.append(rbox(P['sm_x0'] + 3, wy0, P['sm_x1'] - P['sm_x0'] - 6, wy1 - wy0, 2.0,
                      zu + P['win_skin'], zt + 1 - zu - P['win_skin']))
    # USB-C opening in the end wall
    uz = T + P['usb_z']
    usb = Part.makeBox(P['usb_w'], o + 1.5, P['usb_h'], V(15.0 - P['usb_w'] / 2, -o - 1, uz - P['usb_h'] / 2))
    usb = usb.makeFillet(P['usb_h'] / 2 - 0.01, [e for e in usb.Edges if abs(e.tangentAt(e.FirstParameter).y) > 0.99])
    holes.append(usb)
    # pocket in the outer face so the plug's overmold reaches full insertion; it leaves
    # usb_wall of plastic in front of the receptacle and opens through the top edge
    pd = o - P['clr'] - P['usb_wall']
    pk = Part.makeBox(P['usb_pk_w'], pd + 1, zt + 1 - (uz - P['usb_pk_h'] / 2),
                      V(15.0 - P['usb_pk_w'] / 2, -o - 1, uz - P['usb_pk_h'] / 2))
    pk = pk.makeFillet(P['usb_pk_r'], [e for e in pk.Edges if abs(e.tangentAt(e.FirstParameter).y) > 0.99
                                        and abs(e.Vertexes[0].Point.z - (uz - P['usb_pk_h'] / 2)) < 1e-6])
    holes.append(pk)
    # notches for the two side-slide switch levers (K3-1346S-L1): mode on the right wall,
    # power on the left wall; each lever sticks out past the wall, so no recess is needed
    def lever_slot(x0, ky):
        c = kp(0, ky)
        # open down to the split line, so the top shell drops on over the lever
        return Part.makeBox(o + 2, P['sw_len'], P['sw_z'] + P['sw_h'] / 2 + 0.01, V(x0, c.y - P['sw_len'] / 2, T - 0.01))
    sw_slot = lever_slot(W - 0.5, P['sw_y'])
    pw_slot = lever_slot(-o - 1.5, P['pw_y'])
    holes += [sw_slot, pw_slot]
    # thumb recess on the right side around the dial window
    xo = W + o
    dx = xo - P['thumb_recess'] - dc.x
    half = math.sqrt(max(rd * rd - dx * dx, 1.0))
    zr0 = T + P['dial_ledge']
    thumb_rec = rbox(xo - P['thumb_recess'], dc.y - half, 5, 2 * half, 1.5, zr0, zd1 + 1.2 - zr0)
    holes.append(thumb_rec)
    # reset pin hole in the deck, over the front reset button
    holes.append(cyl(P['reset_d'] / 2, zu - 0.5, zt + 1, kp(P['reset_x'], P['reset_y'])))

    shell = shell.cut(fuse_all(holes))
    # guard ribs either side of the power-switch lever, so it is not knocked on or off
    ribs = []
    for ky0, ky1 in ((57.6, 58.8), (65.2, 66.4)):
        r = Part.makeBox(P['rib_out'] + 0.2, ky1 - ky0, P['sw_z'] + P['sw_h'] / 2 + 0.6,
                         V(-o - P['rib_out'], L - ky1, T))
        r = r.makeFillet(0.5, [e for e in r.Edges if abs(e.tangentAt(e.FirstParameter).z) > 0.99
                               and e.Vertexes[0].Point.x < -o - P['rib_out'] + 0.01])
        ribs.append(r)
    # bosses that hold each switch body down, 0.2 mm above it
    zb0 = T + P['sw_body_h'] + 0.2
    for bx, ky in ((W - 3.0, P['sw_y']), (0.5, P['pw_y'])):
        ribs.append(Part.makeBox(2.5, 8.0, zu - zb0 + 0.01, V(bx, L - ky - 4.0, zb0)))
    shell = shell.fuse(fuse_all(ribs)).removeSplitter()
    step('7. Openings: buttons, LEDs, LED window, USB-C, dial window, mode switch, reset pin', shell)

    # ---- split into two shells -------------------------------------------------------
    big = 400
    top = shell.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, T)))
    bot = shell.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, T - big)))

    # ledges under the board: along both long edges above the battery, and full height at the ends
    led = []
    for (x0, x1) in [(-P['clr'], 1.0), (W - 1.0, W + P['clr'])]:
        led.append(Part.makeBox(x1 - x0, L + 2 * P['clr'], -zbt, V(x0, -P['clr'], zbt)))
        for (y0, y1) in [(-P['clr'], P['bat_y'] - 0.5), (P['bat_y'] + P['bat_l'] + 0.6, L + P['clr'])]:
            if y1 > y0:
                led.append(Part.makeBox(x1 - x0, y1 - y0, fg, kp(x0, y1, -fg)))
    led.append(Part.makeBox(14.0, 1.3, fg, kp(8.0, 1.0, -fg)))
    bot = bot.fuse(fuse_all(led).common(outline(P['clr'] + 0.01, -fg - 0.1, 0)))
    # crush ribs on the bottom shell's inner walls locate the board without rattle; one stop at
    # the antenna end takes the push of a USB plug
    cr = P['crush']
    crush = [Part.makeBox(cr + 0.1, 1.0, T, V(-P['clr'] - 0.1, L - ky - 0.5, 0)) for ky in (40.0, 72.0)]
    crush += [Part.makeBox(cr + 0.1, 1.0, T, V(W + P['clr'] - cr, L - ky - 0.5, 0)) for ky in (40.0, 70.0)]
    crush.append(Part.makeBox(1.0, cr + 0.1, T, V(19.5, L + P['clr'] - cr, 0)))
    bot = bot.fuse(fuse_all(crush))
    # a rib across the battery pocket floor stops the cell sliding into J2; gaps beside J2
    # let the leads through to J4
    bstop = Part.makeBox(10.0, 0.8, P['bat_stop_h'], V(10.0, L - (P['bat_y'] + P['bat_l']) - 1.4, -fg))
    bot = bot.fuse(bstop.common(outline(P['clr'] + 0.01, -fg - 0.1, 0))).removeSplitter()
    step('8. Split at the board top into two shells, with ledges under the board', top, bot)

    # joining lip on the bottom shell, rebate in the top shell
    lip = outline(P['clr'] + P['lip_t'], T - 0.01, T + P['lip_h']).cut(outline(P['clr'], T - 1, T + P['lip_h'] + 1))
    reb = outline(P['clr'] + P['lip_t'] + P['fit'], T - 0.01, T + P['lip_h'] + P['fit']).cut(
        outline(P['clr'], T - 1, T + P['lip_h'] + 1))
    bumps = []
    if P['snap'] > 0:
        r = 0.6
        x_out = -P['clr'] - P['lip_t']
        # side bumps at KiCad y, clear of the groove, switch notches and dial recess
        for x, kys in ((x_out - P['snap'] + r, (45.0, 72.0)), (W - x_out + P['snap'] - r, (40.0, 60.0))):
            for ky in kys:
                bumps.append(Part.makeCylinder(r, 6, V(x, L - ky - 3, T + P['lip_h'] / 2), V(0, 1, 0)))
        # one on the antenna-end wall
        ye = L - x_out + P['snap'] - r
        bumps.append(Part.makeCylinder(r, 6, V(17.0, ye, T + P['lip_h'] / 2), V(1, 0, 0)))
    cut_back = [usb, pk, sw_slot, pw_slot, dial_cut, dial_base, thumb_rec]  # keep the USB, switch and dial openings clear of the lip
    # no lip beside the touch strip: there the top shell is solid down to the board
    strip_zone = Part.makeBox(P['strip_x1'] + o + 2, gy1 - gy0 + 2, P['lip_h'] + 2, V(-o - 1, gy0 - 1, T - 0.5))
    cut_back.append(strip_zone)
    cb = fuse_all(cut_back)
    for c in cut_back:  # one at a time: a single cut by the fused set misses some
        lip = lip.cut(c)
    reb = reb.cut(strip_zone)
    if bumps:
        b = fuse_all(bumps).cut(cb).cut(outline(P['clr'] + P['lip_t'] - 0.01, T - 1, T + 5))
        if b.Solids:
            lip = lip.fuse(b)
            reb = reb.fuse(b)
    lip_parts = [q for q in lip.Solids if q.Volume > 0.5]  # drop slivers left by the cut-backs
    bot = bot.fuse(lip_parts).removeSplitter()
    top = top.cut(reb).removeSplitter()
    # pry notch at the split on the USB end, clear of the plug pocket, to open the case
    top = top.cut(Part.makeBox(3.0, 1.5, 0.6, V(24.0, -o - 0.5, T - 0.01)))
    step('9. Joining lip with snap bumps on the bottom, rebate in the top', top, bot)

    # ---- caps ----------------------------------------------------------------------
    caps = {}
    for c in CAPS:
        name, _, _, (sx, sy), sw_top, nub = c
        zf1 = zu - P['flange_gap']
        zf0 = zf1 - P['flange_t']
        cap = cap_outline(c, 0, zf0, zt + P['cap_proud'])
        try:
            cap = cap.makeFillet(0.3, edges_at(cap, zt + P['cap_proud']))
        except Exception:
            pass
        cap = cap.fuse(cap_outline(c, P['flange'], zf0, zf1))
        cap = cap.fuse(cyl(nub / 2, T + sw_top, zf0 + 0.01, kp(sx, sy)))
        caps[name] = cap.removeSplitter()

    step('10. Seven button caps: OK, four arrows, A and B', top, bot, *caps.values())
    return dict(top=top, bot=bot, caps=caps,
                info=dict(zb=zb, zt=zt, zbt=zbt, fg=fg, dc=(dc.x, dc.y), zd=(zd0, zd1)))


def ghosts():
    """Stand-ins for parts whose 3D models KiCad does not ship, plus the battery."""
    T = P['pcb_t']
    g = {}
    # the dial, switch and SuperMini are in the board's STEP now
    for x in (8.0, 22.0):
        g['TS1187A_%d' % x] = Part.makeBox(5.1, 5.1, 1.5, kp(x - 2.55, P['ab_y'] + 2.55, T))
    g['JST_PH'] = Part.makeBox(P['j2_x1'] - P['j2_x0'], P['j2_y1'] - P['j2_y0'], P['j2_h'],
                               kp(P['j2_x0'], P['j2_y1'], -P['j2_h']))
    ztop = -(back_depth() + P['bat_gap'])
    cells = {'Cell_503035': (30, 35, 5), 'Cell_402030': (20, 30, 4), 'Cell_PiJuice': (25, 40, 6.7)}
    pick = os.environ.get('SWIPER_CELL', 'Cell_503035')
    w, l, t = cells[pick]
    g[pick] = Part.makeBox(w, l, t, kp(P['pcb_w'] / 2 - w / 2, P['bat_y'] + l, ztop - t))
    return g


# ---- document --------------------------------------------------------------------------------

def params_from(doc):
    sh = doc.getObject('Params')
    if sh is None:
        sh = doc.addObject('Spreadsheet::Sheet', 'Params')
        sh.set('A1', 'Parameter')
        sh.set('B1', 'mm')
        sh.set('C1', 'What it is')
        for i, (k, v, d) in enumerate(DEFAULTS, start=2):
            sh.set('A%d' % i, k)
            sh.set('B%d' % i, str(v))
            sh.setAlias('B%d' % i, k)
            sh.set('C%d' % i, d)
        sh.setColumnWidth('A', 110)
        sh.setColumnWidth('C', 520)
        doc.recompute()
    else:  # add any parameter that a newer version of this script introduced
        names = {sh.getAlias('B%d' % i) for i in range(2, 200)}
        row = 2
        while sh.getContents('A%d' % row):
            row += 1
        for k, v, d in DEFAULTS:
            if k not in names:
                sh.set('A%d' % row, k)
                sh.set('B%d' % row, str(v))
                sh.setAlias('B%d' % row, k)
                sh.set('C%d' % row, d)
                row += 1
        doc.recompute()
    for k, v, _ in DEFAULTS:
        P[k] = float(sh.get(k))


def put(doc, name, shape, label=None, group=None, color=None, alpha=0):
    obj = doc.getObject(name)
    if obj is None:
        obj = doc.addObject('Part::Feature', name)
        if group is not None:
            group.addObject(obj)
    obj.Shape = shape
    if label:
        obj.Label = label
    if App.GuiUp and color:
        obj.ViewObject.ShapeColor = color
        obj.ViewObject.Transparency = alpha
    return obj


def group(doc, name, label):
    g = doc.getObject(name)
    if g is None:
        g = doc.addObject('App::DocumentObjectGroup', name)
    g.Label = label
    return g


def check(board, shapes):
    """Report board parts that touch the case."""
    parts = json.load(open(PARTS_JSON))['parts'] if os.path.exists(PARTS_JSON) else []
    hits = []
    for name, sh in shapes.items():
        for s in board.Solids:
            if not s.BoundBox.intersect(sh.BoundBox):
                continue
            v = s.common(sh).Volume
            if v > 0.05:
                c = s.BoundBox.Center
                kx, ky = c.x, P['pcb_l'] - c.y
                near = min(parts, key=lambda q: (q['x'] - kx) ** 2 + (q['y'] - ky) ** 2)['ref'] if parts else '?'
                hits.append((name, near, round(kx, 1), round(ky, 1), round(c.z, 1), round(v, 2)))
    return hits


def pause(label):
    """Status message and a pause in the open FreeCAD window (slow build only)."""
    if not (App.GuiUp and STEP_SECONDS > 0):
        return
    import time
    import FreeCADGui as Gui
    App.Console.PrintMessage('Building: %s\n' % label)
    Gui.getMainWindow().statusBar().showMessage('Building: ' + label)
    end = time.time() + STEP_SECONDS
    while time.time() < end:
        Gui.updateGui()
        time.sleep(0.03)


def main():
    # reuse the document if it is already open (live FreeCAD window), otherwise open or create it
    doc = next((d for d in App.listDocuments().values()
                if os.path.normcase(os.path.abspath(d.FileName or '')) == os.path.normcase(FCSTD)), None)
    fresh = App.GuiUp and os.environ.get('SWIPER_FRESH') == '1'
    if fresh:  # start from a blank document (SWIPER_KEEP=1 keeps the old Params values)
        keep = {}
        if doc is not None and os.environ.get('SWIPER_KEEP') == '1':
            params_from(doc)
            keep = dict(P)
        if doc is not None:
            App.closeDocument(doc.Name)
        doc = App.newDocument(DOC_NAME)
        import FreeCADGui as Gui
        Gui.ActiveDocument.ActiveView.viewIsometric()
        pause('0. A blank document')
        params_from(doc)
        sh = doc.getObject('Params')
        for k, v in keep.items():
            if abs(v - P[k]) > 1e-9:
                sh.set(sh.getCellFromAlias(k), str(v))
        doc.recompute()
        params_from(doc)
        pause('1. The Params sheet: every size of the case, editable')
        g_ref = group(doc, 'Reference', 'Board and parts (reference only)')
        put(doc, 'Board', board_shape(), 'Board (KiCad STEP, rev 2)', g_ref, (0.1, 0.45, 0.2), 0)
        doc.recompute()
        Gui.SendMsgToActiveView('ViewFit')
        pause('2. The rev 2 board from KiCad, with all its parts')
    elif doc is None:
        doc = App.openDocument(FCSTD) if os.path.exists(FCSTD) else App.newDocument(DOC_NAME)
    params_from(doc)
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.setActiveDocument(doc.Name)
        if STEP_SECONDS > 0 and not fresh:  # rebuild the case parts so each step is seen
            for o in list(doc.Objects):
                if o.Name in ('TopShell', 'BottomShell', 'Wheel', 'BuildStep') or o.Name.startswith('Cap_'):
                    doc.removeObject(o.Name)
            Gui.ActiveDocument.ActiveView.viewIsometric()
            Gui.SendMsgToActiveView('ViewFit')
    r = build()
    if doc.getObject('BuildStep'):
        doc.removeObject('BuildStep')

    g_case = group(doc, 'Case', 'Case (printed parts)')
    g_caps = group(doc, 'Caps', 'Button caps')
    g_ref = group(doc, 'Reference', 'Board and parts (reference only)')
    if g_caps not in g_case.Group:
        g_case.addObject(g_caps)
    put(doc, 'TopShell', r['top'], 'Top shell', g_case, (0.18, 0.2, 0.24), 0)
    put(doc, 'BottomShell', r['bot'], 'Bottom shell', g_case, (0.18, 0.2, 0.24), 0)
    for old in ('Wheel', 'Ghost_Encoder_PEC11R', 'Ghost_Battery_LJ402030', 'Ghost_Cell_403048'):
        if doc.getObject(old):
            doc.removeObject(old)
    for k, s in r['caps'].items():
        put(doc, 'Cap_' + k, s, 'Cap ' + k, g_caps, (0.9, 0.9, 0.9), 0)

    board = put(doc, 'Board', board_shape(), 'Board (KiCad STEP, rev 2)', g_ref, (0.1, 0.45, 0.2), 0)
    for k, s in ghosts().items():
        put(doc, 'Ghost_' + k, s, k + ' (stand-in)', g_ref, (0.6, 0.6, 0.65), 50)
    doc.recompute()

    # exports
    stl = os.path.join(HERE, 'stl')
    os.makedirs(stl, exist_ok=True)
    import Mesh
    import MeshPart
    out = {'top-shell': r['top'], 'bottom-shell': r['bot']}
    old = os.path.join(stl, 'wheel.stl')
    if os.path.exists(old):
        os.remove(old)
    out.update({'cap-' + k.lower(): s for k, s in r['caps'].items()})
    for k, s in out.items():
        m = MeshPart.meshFromShape(Shape=s, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)
        m.write(os.path.join(stl, k + '.stl'))
    Part.makeCompound(list(out.values())).exportStep(os.path.join(HERE, 'swiper-case.step'))
    if doc.FileName:
        doc.save()
    else:
        doc.saveAs(FCSTD)
    if App.GuiUp:
        for o in doc.Objects:
            if hasattr(o, 'Shape') and o.ViewObject:
                o.ViewObject.Visibility = not o.Name.startswith('Ghost_')
        Gui.getMainWindow().statusBar().showMessage('Case built')
        Gui.updateGui()

    # report
    i = r['info']
    print('CASE size: %.1f x %.1f x %.1f mm' % (P['pcb_w'] + 2 * (P['clr'] + P['wall']),
                                               P['pcb_l'] + 2 * (P['clr'] + P['wall']), i['zt'] - i['zb']))
    end = P['bat_y'] + P['bat_l']
    if end > P['j2_y0'] - 0.3:
        print('WARNING battery ends at y %.1f, into the JST socket at %.1f' % (end, P['j2_y0']))
    print('BATTERY y %.1f to %.1f, cell soldered to J4' % (P['bat_y'], end))
    print('BATTERY pocket top %.1f mm below the board (deepest part over it %.1f mm), floor at %.1f mm'
          % (-i['zbt'], back_depth(), -i['fg']))
    stick = i['dc'][0] + P['dial_d'] / 2 + P['dial_tyre'] - (P['pcb_w'] + P['clr'] + P['wall'])
    print('DIAL with a %.1f mm tyre sticks out %.2f mm past the side wall, %.2f mm from the thumb recess; '
          'window z %.1f to %.1f above the board'
          % (P['dial_tyre'], stick, stick + P['thumb_recess'], i['zd'][0] - P['pcb_t'], i['zd'][1] - P['pcb_t']))
    for k, s in out.items():
        print('PART %-14s %6.2f cm3, valid=%s, solids=%d' % (k, s.Volume / 1000, s.isValid(), len(s.Solids)))
    shapes = {'top': r['top'], 'bottom': r['bot']}
    shapes.update({'cap ' + k: s for k, s in r['caps'].items()})
    if board is not None:
        hits = check(board.Shape, shapes)
        print('CHECK board parts touching the case: %d' % len(hits))
        for h in hits:
            print('  HIT %s vs %s near (%.1f, %.1f) z=%.1f, %.2f mm3' % h)
    for k, s in ghosts().items():
        for n, sh in shapes.items():
            v = s.common(sh).Volume
            if v > 0.05:
                print('  GHOST %s vs %s, %.2f mm3' % (k, n, v))


main()
