"""Composite HID descriptor derived from YueChen's MIT-licensed iPhone Use."""

from .hid import Report


# Descriptor arrays from Sources/iPhoneUse/Bluetooth/HIDReports.swift, in
# the order used by the Windows compatibility reference. See LICENSE-iPhoneUse.
# Keyboard, Report 1. Eight input bytes and one LED output byte.
KEYBOARD_MAP = bytes.fromhex(
    "05 01 09 06 a1 01 85 01 05 07 19 e0 29 e7 15 00 25 01"
    " 75 01 95 08 81 02 95 01 75 08 81 01 95 06 75 08 15 00 25 65"
    " 05 07 19 00 29 65 81 00 95 05 75 01 05 08 19 01 29 05 91 02"
    " 95 01 75 03 91 01 c0"
)
# Absolute pointer, Report 2. Button byte followed by two 16-bit axes.
ABSOLUTE_MAP = bytes.fromhex(
    "05 01 09 02 a1 01 85 02 09 01 a1 00 05 09 19 01 29 03 15 00 25 01"
    " 95 03 75 01 81 02 95 01 75 05 81 01 05 01 09 30 09 31"
    " 16 00 00 26 ff 7f 75 10 95 02 81 02 c0 c0"
)
# Relative mouse, Report 3. Button byte and signed X, Y and wheel.
RELATIVE_MAP = bytes.fromhex(
    "05 01 09 02 a1 01 85 03 09 01 a1 00 05 09 19 01 29 03 15 00 25 01"
    " 95 03 75 01 81 02 95 01 75 05 81 01 05 01 09 30 09 31 09 38"
    " 15 81 25 7f 75 08 95 03 81 06 c0 c0"
)
# Consumer input, Report 4. One 16-bit usage.
CONSUMER_MAP = bytes.fromhex("05 0c 09 01 a1 01 85 04 15 00 26 ff 03 19 00 2a ff 03 75 10 95 01 81 00 c0")

# Internal route, ID advertised in the Report Reference, payload length.
IPHONE_MOUSE_INPUT_REPORTS = ((2, 2, 5), (1, 3, 4))
IPHONE_INPUT_REPORTS = ((3, 1, 8), *IPHONE_MOUSE_INPUT_REPORTS, (4, 4, 2))
IPHONE_MOUSE_REPORT_MAP = ABSOLUTE_MAP + RELATIVE_MAP
IPHONE_REPORT_MAP = KEYBOARD_MAP + IPHONE_MOUSE_REPORT_MAP + CONSUMER_MAP


def iphone_wire_report(report: Report) -> Report:
    if report.id == 1:
        return Report(3, report.payload)
    if report.id == 2 and len(report.payload) == 4:
        return Report(2, b"\x00" + report.payload)
    return report
