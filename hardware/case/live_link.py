"""Live link for an open FreeCAD window (run once inside FreeCAD: Macro > Macros... > live_link.py).

It watches hardware/case/.live/ every half second. When a file named cmd.py appears there it
runs it inside this FreeCAD window, writes what it printed (and any error) to out.txt, and
deletes cmd.py. That lets Claude rebuild the case, recompute and take screenshots in the window
you already have open, instead of starting and closing FreeCAD each time.
Run it again to stop it.
"""
import contextlib
import io
import os
import traceback

import FreeCAD as App
from PySide import QtCore

LIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.live')
os.makedirs(LIVE, exist_ok=True)
CMD = os.path.join(LIVE, 'cmd.py')
OUT = os.path.join(LIVE, 'out.txt')


def _poll():
    if not os.path.exists(CMD):
        return
    src = open(CMD, encoding='utf-8').read()
    os.remove(CMD)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(src, CMD, 'exec'), {'__name__': '__live__', '__file__': CMD})
            print('LIVE OK')
        except Exception:
            traceback.print_exc(file=buf)
            print('LIVE ERROR')
    with open(OUT + '.tmp', 'w', encoding='utf-8') as f:
        f.write(buf.getvalue())
    os.replace(OUT + '.tmp', OUT)


timer = getattr(App, '_swiper_live_timer', None)
if timer is not None:
    timer.stop()
    App._swiper_live_timer = None
    App.Console.PrintMessage('Swiper live link stopped\n')
else:
    timer = QtCore.QTimer()
    timer.timeout.connect(_poll)
    timer.start(500)
    App._swiper_live_timer = timer
    App.Console.PrintMessage('Swiper live link running, watching %s\n' % LIVE)
