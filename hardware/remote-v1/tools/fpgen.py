"""fpgen.py : write the E73 module, the SIQ-02FVS3 dial and the MSK13C02 and K3-1346S slide switch footprints
into remote-v1.pretty.

Pad positions and sizes come from the JLCEDA/EasyEDA official library (https://easyeda.com,
https://lceda.cn/), parts C356849, C41430892/C2925423 and C2681567, read 21 December 2026.
EasyEDA works in 10 mil units; each footprint here is re-centred and rotated as noted."""
import os, uuid
U = 0.254
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'remote-v1.pretty')
SRC = 'Pad layout from the JLCEDA/EasyEDA official library (easyeda.com, lceda.cn)'


def uid():
    return f'(uuid "{uuid.uuid4()}")'


def f(v):
    return ('%.4f' % v).rstrip('0').rstrip('.')


def pad(num, x, y, w, h, ang=0, kind='smd', layers='"F.Cu" "F.Paste" "F.Mask"'):
    a = f' {f(ang)}' if ang else ''
    return f'\t(pad "{num}" {kind} rect (at {f(x)} {f(y)}{a}) (size {f(w)} {f(h)}) (layers {layers}) {uid()})\n'


def hole(x, y, d):
    return (f'\t(pad "" np_thru_hole circle (at {f(x)} {f(y)}) (size {f(d)} {f(d)}) (drill {f(d)}) '
            f'(layers "*.Cu" "*.Mask") {uid()})\n')


def line(x0, y0, x1, y1, layer, w=0.1):
    return (f'\t(fp_line (start {f(x0)} {f(y0)}) (end {f(x1)} {f(y1)}) (stroke (width {w}) (type solid)) '
            f'(layer "{layer}") {uid()})\n')


def box(x0, y0, x1, y1, layer, w=0.1):
    return (line(x0, y0, x1, y0, layer, w) + line(x1, y0, x1, y1, layer, w) +
            line(x1, y1, x0, y1, layer, w) + line(x0, y1, x0, y0, layer, w))


def circ(cx, cy, r, layer, w=0.1):
    return (f'\t(fp_circle (center {f(cx)} {f(cy)}) (end {f(cx + r)} {f(cy)}) (stroke (width {w}) (type solid)) '
            f'(fill no) (layer "{layer}") {uid()})\n')


MODELS = {'Dial_SIQ-02FVS3', 'Switch_Slide_MSK13C02', 'Switch_Slide_K3-1346S'}   # STEP stand-ins built by tools/models.py


def model(name):
    return (f'\t(model "${{KIPRJMOD}}/3d/{name}.step"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n'
            f'\t\t(rotate (xyz 0 0 0))\n\t)\n') if name in MODELS else ''


def write(name, descr, body, ref='U', ref_at=(0, 0), val_at=(0, 0)):
    s = (f'(footprint "{name}"\n\t(version 20241229)\n\t(generator "claude_fpgen")\n\t(layer "F.Cu")\n'
         f'\t(descr "{descr}")\n\t(attr smd)\n'
         f'\t(property "Reference" "{ref}**" (at {f(ref_at[0])} {f(ref_at[1])} 0) (layer "F.SilkS") {uid()} '
         f'(effects (font (size 1 1) (thickness 0.15))))\n'
         f'\t(property "Value" "{name}" (at {f(val_at[0])} {f(val_at[1])} 0) (layer "F.Fab") {uid()} '
         f'(effects (font (size 1 1) (thickness 0.15))))\n'
         + body + '\t(embedded_fonts no)\n' + model(name) + ')\n')
    open(os.path.join(OUT, name + '.kicad_mod'), 'w', encoding='utf-8', newline='\n').write(s)
    print('wrote', name)


# ---- Ebyte E73-2G4M08S1C (nRF52840), 13 x 18 mm. Rotated 180 degrees from EasyEDA so the
# antenna end points up (-y). Outer pads are castellated; inner pads sit under the module.
E73 = {  # num: (x, y) in EasyEDA units
    1: (4025.6115, 3055.181), 2: (4025.6115, 3050.181), 3: (4025.5925, 3045.279), 4: (4025.6115, 3040.181),
    5: (4025.6115, 3035.181), 6: (4025.6115, 3030.181), 7: (4025.6115, 3025.181), 8: (4025.6115, 3020.181),
    9: (4025.6115, 3015.181), 10: (4025.6115, 3010.181),
    11: (4017.5015, 2999.945), 12: (4015.0015, 3008.213), 13: (4012.5015, 2999.945), 14: (4010.0015, 3008.213),
    15: (4007.5015, 2999.945), 16: (4005.0015, 3008.213), 17: (4002.5015, 2999.945), 18: (4000.0015, 3008.213),
    19: (3997.5015, 2999.945), 20: (3995.0015, 3008.213), 21: (3992.5015, 2999.945), 22: (3990.0015, 3008.213),
    23: (3987.5015, 2999.945), 24: (3985.0015, 3008.213), 25: (3982.5015, 2999.945),
    26: (3974.3915, 3010.181), 27: (3974.3915, 3015.181), 28: (3982.6585, 3017.681), 29: (3974.3915, 3020.181),
    30: (3982.6585, 3022.681), 31: (3974.3915, 3025.181), 32: (3982.6585, 3027.681), 33: (3974.3915, 3030.181),
    34: (3982.6585, 3032.681), 35: (3974.3915, 3035.181), 36: (3982.6585, 3037.681), 37: (3974.3915, 3040.181),
    38: (3982.6585, 3042.681), 39: (3974.3915, 3045.181), 40: (3982.6585, 3047.681), 41: (3974.3915, 3050.181),
    42: (3982.6595, 3052.681), 43: (3974.3915, 3055.181)}
CX, CY = 4000.0, 3035.433
body = ''
for n, (X, Y) in E73.items():
    x, y = -(X - CX) * U, -(Y - CY) * U
    if abs(X - 3974.39) < 0.1 or abs(X - 4025.61) < 0.1:
        w, h = 2.0, 0.9            # side castellation, long across the edge
    elif abs(Y - 2999.945) < 0.1:
        w, h = 0.9, 2.0            # end castellation
    else:
        w, h = 0.9, 0.9            # inner pad under the module
    body += pad(n, x, y, w, h)
body += box(-6.5, -9, 6.5, 9, 'F.Fab') + line(-6.5, -5.5, 6.5, -5.5, 'F.Fab')
body += box(-7.25, -9.25, 7.25, 9.75, 'F.CrtYd', 0.05)
body += line(-6.6, -9.1, 6.6, -9.1, 'F.SilkS', 0.15)
body += (f'\t(fp_text user "ANTENNA" (at 0 -7.3 0) (layer "F.Fab") {uid()} '
         f'(effects (font (size 0.8 0.8) (thickness 0.12))))\n')
write('Ebyte_E73-2G4M08S1C', 'Ebyte E73-2G4M08S1C nRF52840 module, 13x18 mm, PCB antenna at -y. ' + SRC,
      body, 'U', (0, -10.3), (0, 0))

# ---- SIQ-02FVS3 flat thumb dial, about 14.4 mm knob. Origin at the knob centre, body towards -x,
# the knob rim reaching 7.2 mm towards +x so it can overhang the board edge.
# Pads from the library entry of the part we order, C41430892 (HanElectricity): four signal pads, two rear
# mounting tabs and two 1.6 mm locating holes (HOLE radius 3.1496 x 10 mil). The knob centre is 4.5 mm
# from the hole line (maker's drawing). Rev 3 had used the C2925423 (Mitsumi) entry, which has four more
# tabs and smaller holes; the footprint review caught it on 21 December 2026.
SIQ = {'A': (3990.984, 3041.962, 5.1181, 5.5118), 'S': (4000.925, 3041.962, 5.1181, 5.5118),
       'C': (4012.539, 3041.962, 5.1181, 5.5118), 'B': (4022.48, 3041.962, 5.1181, 5.5118),
       '1': (3985.472, 3017.158, 4.7244, 5.1181), '2': (4027.992, 3017.158, 4.7244, 5.1181)}
HY = 3029.757
KX, KY = (3994.921 + 4018.543) / 2, HY - 4.5 / U
body = ''
for n, (X, Y, w, h) in SIQ.items():
    body += pad(n, -(Y - KY) * U, (X - KX) * U, h * U, w * U)
for X in (3994.921, 4018.543):
    body += hole(-(HY - KY) * U, (X - KX) * U, 1.6)
body += circ(0, 0, 7.2, 'F.Fab') + box(-7.2, -5.2, 0, 5.2, 'F.Fab')
import math
a0 = math.asin(6.1 / 7.45)          # where the knob circle meets the body's long sides
pts = [(-8.6, 6.1), (-8.6, -6.1)] + [(7.45 * math.cos(t), 7.45 * math.sin(t)) for t in
       [-(math.pi - a0) + k * (2 * (math.pi - a0)) / 48 for k in range(49)]]
body += ('\t(fp_poly (pts ' + ' '.join(f'(xy {f(x)} {f(y)})' for x, y in pts) +
         f') (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd") {uid()})\n')
write('Dial_SIQ-02FVS3', 'SIQ-02FVS3 flat thumb dial encoder with push, 15 detents, knob centre at origin, '
      'rim towards +x. ' + SRC, body, 'ENC', (-4, 0), (-4, 1.5))

# ---- MSK13C02 SP3T side slide switch. Origin at the body centre, lever towards +x
# (put the body's +x edge on the board edge so the lever overhangs).
MX, MY = 4008.6615, 3010.74
MSK = [('1', 3996.85, 3003.737, 2.3622, 7.0866), ('2', 4002.756, 3003.737, 2.3622, 7.0866),
       ('3', 4014.567, 3003.737, 2.3622, 7.0866), ('4', 4020.472, 3003.737, 2.3622, 7.0866),
       ('5', 3987.795, 3005.906, 3.5433, 3.1496), ('6', 4029.528, 3005.906, 3.5433, 3.1496),
       ('5', 3987.795, 3015.748, 3.5433, 3.1496), ('6', 4029.528, 3015.748, 3.5433, 3.1496)]
body = ''
for n, X, Y, w, h in MSK:
    body += pad(n, (Y - MY) * U, -(X - MX) * U, h * U, w * U)
for X, Y in ((3998.819, 3010.827), (4018.504, 3010.827)):
    body += hole((Y - MY) * U, -(X - MX) * U, 0.5)
x0, x1 = (3005.24 - MY) * U, (3016.24 - MY) * U
body += box(x0, -4.95, x1, 4.95, 'F.Fab') + box(x1, -0.5, x1 + 2.0, 0.5, 'F.Fab')
body += box(x0 - 0.9, -5.6, x1 + 2.2, 5.6, 'F.CrtYd', 0.05)
write('Switch_Slide_MSK13C02', 'MSK13C02 SP3T side slide switch, lever towards +x, pin 3 common. ' + SRC,
      body, 'SW', (-3, 0, ), (0, 6.5))
print('body +x edge at', f(x1))

# ---- K3-1346S-L1 SP3T side slide switch (Korean Hroparts, LCSC C223853), 13 x 3.5 x 3.5 mm body,
# 1.5 x 1.5 mm lever reaching 4 mm out, 2 mm travel a step; pin 2 is common (it joins 1, 3 or 4).
# Pads and pegs from the EasyEDA library part (pads 1.2 x 1.75 mm at 2-4-2 mm pitch, two 0.9 mm pegs 3 and
# 5 mm either side of centre) and the maker's drawing (pegs at the body's mid-depth, 1.75 mm from the front,
# pad ends 3.75 mm behind them). Footprint pad numbers are as wired here: pad 2 sits on the common leg;
# the lever at -y joins pad 1, centre pad 3, +y pad 4 (footprint review, 21 December 2026). Origin at the centre of the body's lever-side face, lever towards +x: put the origin on the
# board edge. The pads are cut 0.25 mm short at their outer end to stay clear of neighbours.
body = ''
for n, u in (('1', -4), ('2', -2), ('3', 2), ('4', 4)):
    body += pad(n, -4.5, u, 1.5, 1.2)
for u in (3, -5):     # pegs 3 and 5 mm either side of centre, at the body's mid-depth (footprint review)
    body += hole(-1.75, u, 0.9)
body += box(-3.5, -6.5, 0, 6.5, 'F.Fab') + box(0, -0.75, 4.0, 0.75, 'F.Fab')
body += box(-5.6, -6.6, 4.3, 6.6, 'F.CrtYd', 0.05)
write('Switch_Slide_K3-1346S', 'K3-1346S-L1 SP3T side slide switch, 13 mm body, 4 mm lever towards +x, '
      'pin 2 common, origin on the lever-side body face. ' + SRC, body, 'SW', (-2, -7.6), (-2, 7.6))
