"""Save PNG views of swiper-case.FCStd from the FreeCAD GUI into renders/.
Runs in the open FreeCAD window (or through live_link.py) and puts the view back afterwards."""
import os

import FreeCAD as App
import FreeCADGui as Gui
from FreeCAD import Vector as V

HERE = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(HERE, 'renders')
os.makedirs(out, exist_ok=True)
FCSTD = os.path.normcase(os.path.join(HERE, 'swiper-case.FCStd'))
doc = next((d for d in App.listDocuments().values() if os.path.normcase(d.FileName or '') == FCSTD), None)
doc = doc or App.openDocument(FCSTD)
Gui.getDocument(doc.Name).ActiveView  # noqa
Gui.setActiveDocument(doc.Name)
Gui.activateWorkbench('PartWorkbench')
view = Gui.ActiveDocument.ActiveView
Gui.runCommand('Std_ViewIsometric')

COL = {'TopShell': (0.2, 0.22, 0.26), 'BottomShell': (0.32, 0.34, 0.38), 'Wheel': (0.95, 0.55, 0.15)}


def fit(height=None):
    """Fit the visible parts, filling the image (the live window may be a different shape)."""
    Gui.updateGui()
    view.fitAll()
    cam = view.getCameraNode()
    if hasattr(cam, 'height'):
        cam.height.setValue(height or 95.0)
    Gui.updateGui()


for o in doc.Objects:
    if not hasattr(o, 'Shape'):
        continue
    vo = o.ViewObject
    if hasattr(vo, 'Transparency'):
        vo.Transparency = 0
    if o.Name in COL:
        vo.ShapeColor = COL[o.Name]
    elif o.Name.startswith('Cap_'):
        vo.ShapeColor = (0.92, 0.92, 0.92)
    elif o.Name == 'Board':
        vo.ShapeColor = (0.1, 0.45, 0.2)
    elif o.Name.startswith('Ghost_'):
        vo.ShapeColor = (0.75, 0.6, 0.3)


# iso from the front-right-top, front is +x side (wheel side)
view.viewIsometric()
fit()
view.saveImage(os.path.join(out, 'iso-closed.png'), 1600, 1100, 'White')
for o in doc.Objects:
    if hasattr(o, 'ViewObject') and hasattr(o, 'Shape'):
        o.ViewObject.Visibility = o.Name in ('TopShell', 'BottomShell', 'Wheel') or o.Name.startswith('Cap_')
view.viewIsometric()
fit()
view.saveImage(os.path.join(out, 'iso-case.png'), 1600, 1100, 'White')
view.viewTop()
fit()
view.saveImage(os.path.join(out, 'top.png'), 1100, 1600, 'White')
view.viewRight()
fit()
view.saveImage(os.path.join(out, 'right.png'), 1800, 700, 'White')
view.viewFront()
fit()
view.saveImage(os.path.join(out, 'usb-end.png'), 1200, 800, 'White')
# inside: hide top shell, show the board
for o in doc.Objects:
    if hasattr(o, 'ViewObject') and hasattr(o, 'Shape'):
        o.ViewObject.Visibility = o.Name in ('BottomShell', 'Wheel', 'Board') or o.Name.startswith('Cap_') or o.Name.startswith('Ghost_')
view.viewIsometric()
fit()
view.saveImage(os.path.join(out, 'iso-open.png'), 1600, 1100, 'White')
# top shell from below
for o in doc.Objects:
    if hasattr(o, 'ViewObject') and hasattr(o, 'Shape'):
        o.ViewObject.Visibility = o.Name == 'TopShell'
view.viewBottom()
fit()
view.saveImage(os.path.join(out, 'top-shell-inside.png'), 1100, 1600, 'White')
# put the normal view back: everything printed plus the board, case shells see-through
for o in doc.Objects:
    if hasattr(o, 'ViewObject') and hasattr(o, 'Shape'):
        o.ViewObject.Visibility = not o.Name.startswith('Ghost_')
        if o.Name in ('TopShell', 'BottomShell'):
            o.ViewObject.Transparency = 60
view.viewIsometric()
fit()
