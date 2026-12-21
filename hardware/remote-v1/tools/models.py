"""models.py : build simple, dimensionally faithful STEP stand-ins for parts with no KiCad model.
Run with FreeCAD:  FreeCADCmd.exe tools/models.py   (writes remote-v1/3d/*.step)
Model axes follow KiCad: origin = footprint origin, +x right, +y = footprint -y (up), +z out of the board.
Sources: SIQ-02FVS3 and MSK13C02 envelopes from the LCSC/EasyEDA 3D models (dial 14.38 mm across,
4.0 mm tall; switch 1.5 mm tall); SuperMini from the Pro Micro form factor and a standard 16-pin USB-C
receptacle (8.94 x 7.35 x 3.26 mm): estimates until the real board is measured."""
import os, Part, FreeCAD as App
V = App.Vector
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '3d')
os.makedirs(OUT, exist_ok=True)

def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))

def save(name, shapes):
    s = shapes[0]
    for t in shapes[1:]:
        s = s.fuse(t)
    s.exportStep(os.path.join(OUT, name + '.step'))
    print('wrote', name)

# SIQ-02FVS3 thumb dial, measured from LCSC's 3D model for C41430892: base 11.4 x 10.6 mm, 1.7 mm tall,
# reaching 7.54 mm towards -x (away from the edge) and 3.85 mm towards +x; knob 14.38 mm across and
# 2.3 mm thick, from 1.7 to 4.0 mm above the board, centred on the footprint origin
save('Dial_SIQ-02FVS3', [box(-7.54, 3.85, -5.3, 5.3, 0, 1.7), Part.makeCylinder(7.19, 2.3, V(0, 0, 1.7))])

# MSK13C02 side slide switch: body x -1.40..1.40 (footprint), 9.9 mm long, 1.5 mm tall; lever 2 mm past +x
save('Switch_Slide_MSK13C02', [box(-1.403, 1.397, -4.95, 4.95, 0, 1.5), box(1.397, 3.397, -0.5, 0.5, 0.25, 1.25)])

# K3-1346S-L1 side slide switch, from the maker's drawing: body 3.5 deep x 13 long x 3.4 tall behind
# the origin (lever-side face); lever 1.5 x 1.5 mm, 4 mm out, centred 2.3 mm above the board (middle position)
save('Switch_Slide_K3-1346S', [box(-3.5, 0, -6.5, 6.5, 0, 3.4), box(0, 4.0, -0.75, 0.75, 1.55, 3.05)])

# nRF52840 SuperMini, soldered flat: board 18 x 33.02 x 1.2, parts up to 1 mm, USB-C at the footprint's
# -y end (model +y), its shell overhanging the board edge by 0.3 mm
yt, yb = 17.78, -15.24              # model y of the USB end and the antenna end
save('nRF52840_SuperMini', [box(-9, 9, yb, yt, 0, 1.2), box(-6.5, 6.5, yb + 2, yt - 8, 1.2, 2.2),
                            box(-4.47, 4.47, yt - 7.05, yt + 0.3, 1.2, 4.46)])
