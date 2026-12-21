"""Export print-ready case files to production/case/.

Run inside FreeCAD after swiper_case.py has built the case (it reads TopShell,
BottomShell and Cap_* from the open SwiperCase document). Writes:
  - one STL per part, already turned to its print orientation, sitting on z = 0
  - swiper-case-plate.3mf: every part laid out on one 256 x 256 mm plate
    (Bambu Lab P1S / P2S), so Bambu Studio opens it ready to slice
  - PRINT.md: settings and checks
"""
import os
import zipfile
import FreeCAD as App
import MeshPart

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'production', 'case'))
PLATE = 256.0
GAP = 6.0


def oriented(name, shape):
    s = shape.copy()
    if name.startswith('cap-'):  # caps print upside down, flat top on the plate
        s.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
    b = s.BoundBox
    s.translate(App.Vector(-b.XMin, -b.YMin, -b.ZMin))
    return s


def mesh(shape):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)


def write_3mf(path, items):
    """items: list of (name, mesh, (x, y)) placed on the plate."""
    objs, build = [], []
    for i, (name, m, (x, y)) in enumerate(items, 1):
        pts, tris = m.Topology
        v = ''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % (p.x, p.y, p.z) for p in pts)
        t = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % f for f in tris)
        objs.append('<object id="%d" name="%s" type="model"><mesh><vertices>%s</vertices>'
                    '<triangles>%s</triangles></mesh></object>' % (i, name, v, t))
        build.append('<item objectid="%d" transform="1 0 0 0 1 0 0 0 1 %.3f %.3f 0"/>' % (i, x, y))
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             '<metadata name="Title">Swiper case</metadata>'
             '<resources>%s</resources><build>%s</build></model>' % (''.join(objs), ''.join(build)))
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct)
        z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', model)


def main():
    doc = App.ActiveDocument
    parts = {'top-shell': doc.getObject('TopShell').Shape, 'bottom-shell': doc.getObject('BottomShell').Shape}
    for o in doc.Objects:
        if o.Name.startswith('Cap_'):
            parts['cap-' + o.Name[4:].lower()] = o.Shape
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.stl'):
            os.remove(os.path.join(OUT, f))
    items, x, y, row_h = [], 20.0, 20.0, 0.0
    for name in ['top-shell', 'bottom-shell'] + sorted(k for k in parts if k.startswith('cap-')):
        s = oriented(name, parts[name])
        if not (s.isValid() and len(s.Solids) == 1):
            raise RuntimeError('%s is not a single valid solid' % name)
        m = mesh(s)
        m.write(os.path.join(OUT, name + '.stl'))
        b = s.BoundBox
        if x + b.XLength > PLATE - 20:
            x, y, row_h = 20.0, y + row_h + GAP, 0.0
        items.append((name, m, (x, y)))
        print('EXPORT %-13s %5.1f x %5.1f x %5.1f mm at (%.0f, %.0f), %d triangles'
              % (name, b.XLength, b.YLength, b.ZLength, x, y, m.CountFacets))
        x += b.XLength + GAP
        row_h = max(row_h, b.YLength)
    if y + row_h > PLATE - 10:
        raise RuntimeError('parts do not fit on one plate')
    write_3mf(os.path.join(OUT, 'swiper-case-plate.3mf'), items)
    print('EXPORT done:', OUT)


main()
