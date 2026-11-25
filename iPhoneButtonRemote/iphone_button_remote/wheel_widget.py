from collections.abc import Callable
import tkinter as tk


class VirtualWheel(tk.Canvas):
    """Turn a mouse drag into the same signed notches as a rotary encoder."""

    _notch_px = 16

    def __init__(self, parent, turn: Callable[[float], None]) -> None:
        super().__init__(parent, width=82, height=88, background="#27323d",
                         highlightthickness=2, highlightbackground="#657380",
                         highlightcolor="#276ac1", cursor="sb_v_double_arrow", takefocus=True)
        self._turn = turn
        self._last_y: int | None = None
        self._pending_px = 0
        self._offset = 0
        self._draw()
        self.bind("<ButtonPress-1>", self._begin)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<ButtonRelease-1>", lambda _: self.cancel_drag())
        self.bind("<Up>", lambda _: self.step(1))
        self.bind("<Down>", lambda _: self.step(-1))

    def _draw(self) -> None:
        self.delete("ribs")
        for rib in range(7):
            y = (rib * 16 + self._offset) % 112 - 12
            if 6 < y < 86:
                self.create_line(13, y, 72, y, width=3, fill="#8896a3", tags="ribs")
                self.create_line(15, y + 4, 70, y + 4, fill="#101820", tags="ribs")

    def step(self, notches: int) -> None:
        self._offset -= notches * (self._notch_px - 2)
        self._draw()
        self._turn(notches)

    def cancel_drag(self) -> None:
        self._last_y = None
        self._pending_px = 0

    def _begin(self, event) -> None:
        self.focus_set()
        self._last_y = event.y
        self._pending_px = 0

    def _drag(self, event) -> None:
        if self._last_y is None:
            return
        movement = self._last_y - event.y
        self._last_y = event.y
        if self._pending_px * movement < 0:
            self._pending_px = 0
        self._pending_px += movement
        notches = int(self._pending_px / self._notch_px)
        if notches:
            self._pending_px -= notches * self._notch_px
            self.step(notches)
