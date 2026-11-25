from dataclasses import dataclass
import struct


@dataclass(frozen=True, slots=True)
class Report:
    id: int
    payload: bytes


# Generic Desktop Mouse: three buttons, five padding bits, relative X/Y/wheel.
MOUSE_MAP = bytes.fromhex(
    "05 01 09 02 a1 01 85 01 09 01 a1 00"
    " 05 09 19 01 29 03 15 00 25 01 75 01 95 03 81 02"
    " 75 05 95 01 81 01"
    " 05 01 09 30 09 31 09 38 15 81 25 7f 75 08 95 03 81 06 c0 c0"
)

# A second mouse collection carries unsigned absolute X/Y coordinates.
POSITION_MAP = bytes.fromhex(
    "05 01 09 02 a1 01 85 02 09 01 a1 00 09 30 09 31"
    " 15 00 26 ff 7f 75 10 95 02 81 02 c0 c0"
)


def mouse_report(buttons: int = 0, dx: int = 0, dy: int = 0, wheel: int = 0) -> Report:
    if not 0 <= buttons <= 7 or any(not -127 <= value <= 127 for value in (dx, dy, wheel)):
        raise ValueError("Mouse report outside descriptor range")
    return Report(1, struct.pack("<Bbbb", buttons, dx, dy, wheel))


def boot_mouse_report(buttons: int = 0, dx: int = 0, dy: int = 0) -> Report:
    return Report(0, mouse_report(buttons, dx, dy).payload[:3])


def position_report(point) -> Report:
    return Report(2, struct.pack("<HH", round(point.x * 32767), round(point.y * 32767)))


def absolute_pointer_report(point, buttons: int = 0) -> Report:
    if not 0 <= buttons <= 7:
        raise ValueError("Mouse buttons outside descriptor range")
    return Report(2, bytes((buttons,)) + position_report(point).payload)
