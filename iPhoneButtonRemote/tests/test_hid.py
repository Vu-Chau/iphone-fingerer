import unittest

from iphone_button_remote.hid import Report, boot_mouse_report, mouse_report
from iphone_button_remote.iphone_profile import (
    IPHONE_INPUT_REPORTS, IPHONE_MOUSE_INPUT_REPORTS, IPHONE_MOUSE_REPORT_MAP,
    IPHONE_REPORT_MAP, iphone_wire_report,
)


class ReportTests(unittest.TestCase):
    def test_mouse_only_profile_keeps_both_mouse_reports(self):
        self.assertEqual(IPHONE_MOUSE_INPUT_REPORTS, ((2, 2, 5), (1, 3, 4)))
        self.assertEqual(len(IPHONE_MOUSE_REPORT_MAP), 108)
        self.assertEqual(IPHONE_MOUSE_REPORT_MAP, IPHONE_REPORT_MAP[65:173])
    def test_iphone_profile_matches_its_report_references_and_payloads(self):
        self.assertEqual(len(IPHONE_REPORT_MAP), 198)
        self.assertEqual(IPHONE_INPUT_REPORTS, ((3, 1, 8), (2, 2, 5), (1, 3, 4), (4, 4, 2)))
        self.assertEqual(iphone_wire_report(mouse_report(wheel=-1)), Report(3, bytes.fromhex("00 00 00 ff")))
        self.assertEqual(
            iphone_wire_report(Report(2, bytes.fromhex("00 20 ff 7f"))),
            Report(2, bytes.fromhex("00 00 20 ff 7f")),
        )
        absolute_press = Report(2, bytes.fromhex("01 00 20 ff 7f"))
        self.assertEqual(iphone_wire_report(absolute_press), absolute_press)
    def test_boot_mouse_has_three_bytes_without_report_id(self):
        self.assertEqual(boot_mouse_report(1, 40, -40), Report(0, bytes.fromhex("01 28 d8")))
    def test_signed_wheel_without_embedded_id(self):
        self.assertEqual(mouse_report(wheel=-2), Report(1, bytes.fromhex("00 00 00 fe")))
        self.assertEqual(mouse_report(dx=3, dy=-4, buttons=1).payload, bytes.fromhex("01 03 fc 00"))

    def test_reject_invalid_report(self):
        with self.assertRaises(ValueError):
            mouse_report(dx=-128)
        with self.assertRaises(ValueError):
            mouse_report(buttons=8)
