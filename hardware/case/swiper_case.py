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
BOARD_STEP = os.path.join(HERE, 'board', 'remote-v1-fr.step')
PARTS_JSON = os.path.join(HERE, 'board', 'board-parts.json')

# name, value (mm), what it is. These become the Params sheet.
DEFAULTS = [
    ('pcb_w', 30.0, 'Board width'),
    ('pcb_l', 78.0, 'Board length'),
    ('pcb_t', 1.6, 'Board thickness'),
    ('pcb_r', 6.0, 'Board corner radius'),
    ('clr', 0.3, 'Gap from the board edge to the inner wall'),
    ('wall', 1.8, 'Side wall thickness'),
    ('deck_gap', 3.6, 'Board top to the underside of the top deck (USB-C is 3.26 tall)'),
    ('deck_t', 1.6, 'Top deck thickness'),
    ('floor_gap', 5.8, 'Board underside to the top of the floor (battery and JST connector)'),
    ('floor_t', 1.6, 'Floor thickness'),
    ('top_fillet', 2.0, 'Rounding of the top edges'),
    ('bottom_chamfer', 1.0, 'Chamfer on the bottom edge (prints cleaner than a fillet)'),
    ('lip_h', 1.6, 'Height of the joining lip on the bottom shell'),
    ('lip_t', 0.8, 'Thickness of the joining lip'),
    ('fit', 0.15, 'Clearance between lip and rebate'),
    ('snap', 0.3, 'Height of the snap bumps on the lip (0 for none)'),
    ('wheel_x', 22.0, 'Wheel shaft x (KiCad board mm)'),
    ('wheel_y', 30.5, 'Wheel shaft y (KiCad board mm)'),
    ('wheel_d', 22.0, 'Wheel diameter'),
    ('wheel_t', 5.0, 'Wheel thickness'),
    ('wheel_z', 11.8, 'Wheel underside above the board top (bushing top is at 11.5)'),
    ('wheel_gap', 0.4, 'Air gap around the wheel'),
    ('pod_wall', 1.2, 'Wall of the wheel housing'),
    ('thumb_recess', 1.5, 'Depth of the thumb recess around the wheel window'),
    ('knurl_n', 36, 'Grooves around the wheel rim'),
    ('enc_body_h', 6.5, 'PEC11R body height above the board'),
    ('enc_bush_h', 5.0, 'PEC11R bushing (M7) height above the body'),
    ('enc_flat_z', 14.5, 'Where the shaft flat starts, above the board top'),
    ('shaft_cut', 16.8, 'Trim the encoder shaft to this height above the board top'),
    ('strip_x1', 6.2, 'Right edge of the touch-strip shelf (KiCad x)'),
    ('strip_y0', 22.0, 'Top end of the touch-strip shelf (KiCad y)'),
    ('strip_y1', 44.2, 'Bottom end of the touch-strip shelf (KiCad y)'),
    ('strip_skin', 0.8, 'Plastic over the touch pads'),
    ('strip_slope', 30.0, 'Slope of the shelf side wall, degrees from vertical'),
    ('cap_clr', 0.2, 'Gap around each button cap in its hole'),
    ('cap_proud', 1.2, 'How far the button caps stand above the deck'),
    ('flange', 0.5, 'Retaining flange around each cap, under the deck'),
    ('flange_t', 0.8, 'Flange thickness'),
    ('usb_w', 9.6, 'USB-C opening width'),
    ('usb_h', 3.8, 'USB-C opening height'),
    ('usb_z', 1.63, 'USB-C centre above the board top'),
    ('sw_y', 45.3, 'Mode switch slot centre (KiCad y). Placeholder until the MSK13C02 footprint is drawn'),
    ('sw_len', 8.0, 'Mode switch slot length'),
    ('sw_h', 2.4, 'Mode switch slot height'),
    ('led_d', 1.6, 'Light hole over each LED'),
    ('reset_d', 1.6, 'Pin hole under the reset button'),
    ('bat_l', 30.0, 'Battery length (across the board)'),
    ('bat_w', 20.0, 'Battery width'),
    ('bat_t', 4.0, 'Battery thickness'),
    ('bat_y', 26.0, 'Battery top edge (KiCad y)'),
    ('bat_gap', 1.4, 'Board underside to the battery (clears SOT-23 parts)'),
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
CAPS = [
    ('OK', (15.0, 47.0), ('circ', 3.2), (15.0, 47.0), 1.6, 1.2),
    ('Up', (15.0, 42.7), ('rect', 3.2, 2.8), (15.0, 43.0), 1.6, 1.2),
    ('Down', (15.0, 51.3), ('rect', 3.2, 2.8), (15.0, 51.0), 1.6, 1.2),
    ('Left', (10.1, 47.0), ('rect', 2.8, 3.2), (10.4, 47.0), 1.6, 1.2),
    ('Right', (19.9, 47.0), ('rect', 2.8, 3.2), (19.6, 47.0), 1.6, 1.2),
    ('A', (8.0, 57.0), ('circ', 6.0), (8.0, 57.0), 1.5, 2.5),
    ('B', (22.0, 57.0), ('circ', 6.0), (22.0, 57.0), 1.5, 2.5),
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


def build():
    T = P['pcb_t']
    W, L = P['pcb_w'], P['pcb_l']
    o = P['clr'] + P['wall']
    zb = -(P['floor_gap'] + P['floor_t'])          # bottom of the case
    zu = T + P['deck_gap']                         # underside of the deck
    zt = zu + P['deck_t']                          # top of the deck
    wc = kp(P['wheel_x'], P['wheel_y'])            # wheel axis
    rw = P['wheel_d'] / 2
    zw0 = T + P['wheel_z']                         # wheel underside
    zw1 = zw0 + P['wheel_t']
    r_pod = rw + P['wheel_gap'] + P['pod_wall']
    z_pod = zw1 + P['wheel_gap'] + P['deck_t']     # top of the wheel housing

    # ---- outside -------------------------------------------------------------------
    body = outline(o, zb, zt)
    body = body.makeFillet(P['top_fillet'], edges_at(body, zt))
    body = body.makeChamfer(P['bottom_chamfer'], edges_at(body, zb))
    step('3. Outer body: board outline plus walls, rounded top, chamfered bottom', body)

    pod = cyl(r_pod, zt - 1, z_pod, wc)
    pod = pod.makeFillet(min(2.5, P['pod_wall'] + P['wheel_gap'] + 1.0), edges_at(pod, z_pod))
    pod = pod.common(outline(o, zb, z_pod + 1))
    # keep the housing clear of the D-pad caps
    keep = fuse_all([cap_outline(c, P['cap_clr'] + 0.3, zb, z_pod + 1) for c in CAPS])
    pod = pod.cut(keep)
    body = body.fuse(pod)
    step('4. Wheel housing on top, kept clear of the D-pad', body)

    # ---- inside --------------------------------------------------------------------
    cavity = [outline(P['clr'], -P['floor_gap'], zu)]
    # battery bay, a little wider than the board
    by0 = L - (P['bat_y'] + P['bat_w']) - 0.6
    cavity.append(Part.makeBox(W + 2 * P['clr'] + 0.8, P['bat_w'] + 1.2, P['floor_gap'] - 0.01,
                               V(-P['clr'] - 0.4, by0, -P['floor_gap'])))
    # encoder body, bushing and shaft
    cavity.append(Part.makeBox(14.0, 14.0, P['enc_body_h'] + 0.4, V(wc.x - 7, wc.y - 7, T)))
    cavity.append(cyl(4.5, T, T + P['enc_body_h'] + P['enc_bush_h'] + 0.3, wc))
    cavity.append(cyl(3.6, T, zw0, wc))
    # wheel: this also opens the window in the right-hand wall
    cavity.append(cyl(rw + P['wheel_gap'], zw0 - P['wheel_gap'], zw1 + P['wheel_gap'], wc))
    cavity = fuse_all(cavity)
    # the deck stays solid down to the board over the touch strip
    sy0, sy1 = L - P['strip_y1'], L - P['strip_y0']
    cavity = cavity.cut(Part.makeBox(P['strip_x1'] + P['clr'], sy1 - sy0, P['deck_gap'], V(-P['clr'] - 0.01, sy0, T)))
    shell = body.cut(cavity)
    step('5. Hollowed out: room for the board, battery bay, encoder and wheel', shell)

    # touch-strip shelf: lowered to strip_skin above the pads, with a sloped inner side
    zs = T + P['strip_skin']
    hz = zt + 1 - zs
    run = math.tan(math.radians(P['strip_slope'])) * hz
    pts = [V(-o - 1, sy0, zs), V(P['strip_x1'], sy0, zs), V(P['strip_x1'] + run, sy0, zs + hz),
           V(-o - 1, sy0, zs + hz), V(-o - 1, sy0, zs)]
    shelf = Part.Face(Part.makePolygon(pts)).extrude(V(0, sy1 - sy0, 0)).cut(pod)
    shell = shell.cut(shelf)
    step('6. Touch-strip shelf: 0.8 mm of plastic over the pads', shell)

    # posts that clamp the board from above
    posts = [Part.makeBox(1.6, 1.6, P['deck_gap'] + 0.2, kp(x, y, T) - V(0.8, 0.8, 0))
             for x, y in [(1.2, 5), (28.8, 5), (1.2, 52), (28.8, 58), (1.5, 75.5), (28.5, 75.5)]]
    shell = shell.fuse(fuse_all(posts))
    step('7. Six posts that clamp the board from above', shell)

    # button holes, LED holes
    holes = [cap_outline(c, P['cap_clr'], zu - 0.5, z_pod + 1) for c in CAPS]
    holes += [cyl(P['led_d'] / 2, zu - 0.5, zt + 1, kp(x, 62.5)) for x in (5.0, 25.0)]
    # USB-C opening in the end wall
    uz = T + P['usb_z']
    usb = Part.makeBox(P['usb_w'], o + 1.5, P['usb_h'], V(15.0 - P['usb_w'] / 2, -o - 1, uz - P['usb_h'] / 2))
    usb = usb.makeFillet(P['usb_h'] / 2 - 0.01, [e for e in usb.Edges if abs(e.tangentAt(e.FirstParameter).y) > 0.99])
    holes.append(usb)
    # mode switch slot, with a shallow thumb recess around it
    sc = kp(W, P['sw_y'])
    holes.append(Part.makeBox(o + 2, P['sw_len'], P['sw_h'], V(W - 0.5, sc.y - P['sw_len'] / 2, T + 0.2)))
    rec = rbox(W + o - 0.7, sc.y - P['sw_len'] / 2 - 2, 3, P['sw_len'] + 4, 1.5, T - 1.0, P['sw_h'] + 2.4)
    holes.append(rec)
    # thumb recess on the right side around the wheel window
    xo = W + o
    rr = rw + P['wheel_gap']
    dx = xo - P['thumb_recess'] - wc.x
    half = math.sqrt(max(rr * rr - dx * dx, 1.0)) + 2.0
    holes.append(rbox(xo - P['thumb_recess'], wc.y - half, 5, 2 * half, 1.5,
                      zw0 - 1.5, zw1 - zw0 + 3.0))
    # reset pin hole
    holes.append(cyl(P['reset_d'] / 2, zb - 1, -P['floor_gap'] + 0.1, kp(25.0, 67.45)))
    shell = shell.cut(fuse_all(holes))
    step('8. Openings: buttons, LEDs, USB-C, mode switch, thumb recess, reset pin', shell)

    # ---- split into two shells -------------------------------------------------------
    big = 400
    top = shell.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, T)))
    bot = shell.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, T - big)))

    # ledges under the board edge (none under the battery, which carries the middle)
    led = []
    for (x0, x1) in [(-P['clr'], 1.0), (W - 1.0, W + P['clr'])]:
        for (y0, y1) in [(-P['clr'], 17.0), (49.0, L + P['clr'])]:
            led.append(Part.makeBox(x1 - x0, y1 - y0, P['floor_gap'], kp(x0, y1, -P['floor_gap'])))
    for (x0, x1) in [(8.0, 22.0)]:
        led.append(Part.makeBox(x1 - x0, 1.3, P['floor_gap'], kp(x0, 1.0, -P['floor_gap'])))
    bot = bot.fuse(fuse_all(led).common(outline(P['clr'] + 0.01, -P['floor_gap'] - 0.1, 0)))
    step('9. Split at the board top into two shells, with ledges under the board', top, bot)

    # joining lip on the bottom shell, rebate in the top shell
    lip = outline(P['clr'] + P['lip_t'], T - 0.01, T + P['lip_h']).cut(outline(P['clr'], T - 1, T + P['lip_h'] + 1))
    reb = outline(P['clr'] + P['lip_t'] + P['fit'], T - 0.01, T + P['lip_h'] + P['fit']).cut(
        outline(P['clr'], T - 1, T + P['lip_h'] + 1))
    bumps = []
    if P['snap'] > 0:
        r = 0.6
        x_out = -P['clr'] - P['lip_t']
        for yy in (L * 0.25, L * 0.7):
            for x in (x_out - P['snap'] + r, W - x_out + P['snap'] - r):
                bumps.append(Part.makeCylinder(r, 6, V(x, yy - 3, T + P['lip_h'] / 2), V(0, 1, 0)))
    cut_back = [usb, holes[-3]]  # keep the USB and switch openings clear of the lip
    # no lip beside the touch strip: there the top shell is solid down to the board
    strip_zone = Part.makeBox(P['strip_x1'] + o + 2, sy1 - sy0 + 2, P['lip_h'] + 2, V(-o - 1, sy0 - 1, T - 0.5))
    cut_back.append(strip_zone)
    lip = lip.cut(fuse_all(cut_back))
    reb = reb.cut(strip_zone)
    if bumps:
        b = fuse_all(bumps)
        lip = lip.fuse(b.cut(outline(P['clr'] + P['lip_t'] - 0.01, T - 1, T + 5)))
        reb = reb.fuse(fuse_all([s.scale(1.0) for s in bumps]).cut(outline(P['clr'] + P['lip_t'] - 0.01, T - 1, T + 5)))
    bot = bot.fuse(lip).removeSplitter()
    top = top.cut(reb).removeSplitter()
    step('10. Joining lip with snap bumps on the bottom, rebate in the top', top, bot)

    # ---- wheel ---------------------------------------------------------------------
    wheel = cyl(rw, zw0, zw1, wc)
    n = int(P['knurl_n'])
    grooves = [cyl(0.45, zw0 - 1, zw1 + 1, V(wc.x + (rw + 0.1) * math.cos(2 * math.pi * i / n),
                                              wc.y + (rw + 0.1) * math.sin(2 * math.pi * i / n), 0))
               for i in range(n)]
    wheel = wheel.cut(fuse_all(grooves))
    bore = cyl(3.08, zw0 - 1, zw1 + 1, wc)
    flat_z = max(T + P['enc_flat_z'], zw0)
    # D-flat: the shaft is 4.5 across the flat, so the flat face is 1.5 from the axis
    bore = bore.cut(Part.makeBox(5, 8, zw1 + 2 - flat_z, V(wc.x + 1.55, wc.y - 4, flat_z)))
    wheel = wheel.cut(bore)
    step('11. Knurled wheel with a D bore for the encoder shaft', top, bot, wheel)

    # ---- caps ----------------------------------------------------------------------
    caps = {}
    for c in CAPS:
        name, _, _, (sx, sy), sw_top, nub = c
        zf1 = zu - 0.1
        zf0 = zf1 - P['flange_t']
        cap = cap_outline(c, 0, zf0, zt + P['cap_proud'])
        try:
            cap = cap.makeFillet(0.3, edges_at(cap, zt + P['cap_proud']))
        except Exception:
            pass
        cap = cap.fuse(cap_outline(c, P['flange'], zf0, zf1))
        cap = cap.fuse(cyl(nub / 2, T + sw_top, zf0 + 0.01, kp(sx, sy)))
        caps[name] = cap.removeSplitter()

    step('12. Seven button caps: OK, four arrows, A and B', top, bot, wheel, *caps.values())
    return dict(top=top, bot=bot, wheel=wheel, caps=caps,
                info=dict(zb=zb, zt=zt, z_pod=z_pod, r_pod=r_pod, wc=(wc.x, wc.y)))


def ghosts():
    """Stand-ins for parts whose 3D models KiCad does not ship, plus the battery."""
    T = P['pcb_t']
    wc = kp(P['wheel_x'], P['wheel_y'])
    g = {}
    enc = Part.makeBox(12.5, 13.4, P['enc_body_h'], V(wc.x - 6.25, wc.y - 6.7, T))
    enc = enc.fuse(cyl(3.5, T, T + P['enc_body_h'] + P['enc_bush_h'], wc))
    enc = enc.fuse(cyl(3.0, T, T + P['shaft_cut'], wc))
    g['Encoder_PEC11R'] = enc
    g['USB_C'] = Part.makeBox(8.94, 7.35, 3.26, kp(15.0 - 4.47, 78.6, T) + V(0, 0, 0))
    for x in (8.0, 22.0):
        g['TS1187A_%d' % x] = Part.makeBox(5.1, 5.1, 1.5, kp(x - 2.55, 57.0 + 2.55, T))
    g['JST_PH'] = Part.makeBox(8.0, 6.0, 5.5, kp(15.0 - 4.0, 51.8 + 3.0, -5.5))
    by = P['bat_y']
    g['Battery_LJ402030'] = Part.makeBox(P['bat_l'], P['bat_w'], P['bat_t'],
                                         kp(P['pcb_w'] / 2 - P['bat_l'] / 2, by + P['bat_w'], -P['bat_gap'] - P['bat_t']))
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
    if fresh:  # start from a blank document, keeping any values already edited in Params
        keep = {}
        if doc is not None:
            params_from(doc)
            keep = dict(P)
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
        put(doc, 'Board', Part.read(BOARD_STEP), 'Board (KiCad STEP, copy A)', g_ref, (0.1, 0.45, 0.2), 0)
        doc.recompute()
        Gui.SendMsgToActiveView('ViewFit')
        pause('2. The board from KiCad, copy A, with all its parts')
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
    put(doc, 'Wheel', r['wheel'], 'Wheel', g_case, (0.95, 0.55, 0.15), 0)
    for k, s in r['caps'].items():
        put(doc, 'Cap_' + k, s, 'Cap ' + k, g_caps, (0.9, 0.9, 0.9), 0)

    board = doc.getObject('Board')
    if board is None and os.path.exists(BOARD_STEP):
        board = put(doc, 'Board', Part.read(BOARD_STEP), 'Board (KiCad STEP, copy A)', g_ref, (0.1, 0.45, 0.2), 0)
    for k, s in ghosts().items():
        put(doc, 'Ghost_' + k, s, k + ' (stand-in)', g_ref, (0.6, 0.6, 0.65), 50)
    doc.recompute()

    # exports
    stl = os.path.join(HERE, 'stl')
    os.makedirs(stl, exist_ok=True)
    import Mesh
    import MeshPart
    out = {'top-shell': r['top'], 'bottom-shell': r['bot'], 'wheel': r['wheel']}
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
    print('CASE size: %.1f x %.1f mm, %.1f mm thick at the deck, %.1f mm at the wheel housing'
          % (P['pcb_w'] + 2 * (P['clr'] + P['wall']), P['pcb_l'] + 2 * (P['clr'] + P['wall']),
             i['zt'] - i['zb'], i['z_pod'] - i['zb']))
    stick = i['wc'][0] + P['wheel_d'] / 2 - (P['pcb_w'] + P['clr'] + P['wall'])
    print('WHEEL sticks out %.2f mm past the side wall, %.2f mm from the thumb recess' % (stick, stick + P['thumb_recess']))
    for k, s in out.items():
        print('PART %-14s %6.2f cm3, valid=%s, solids=%d' % (k, s.Volume / 1000, s.isValid(), len(s.Solids)))
    shapes = {'top': r['top'], 'bottom': r['bot'], 'wheel': r['wheel']}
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
