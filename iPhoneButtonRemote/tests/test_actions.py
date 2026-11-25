import asyncio
import unittest

from iphone_button_remote.actions import ActionRunner, Calibration, TimedReport, compile_action
from iphone_button_remote.config import Action, Config, Point, Sample
from iphone_button_remote.hid import Report, mouse_report, position_report


class FakeTransport:
    def __init__(self):
        self.session_id = 1
        self.sent = []
        self.first = asyncio.Event()

    def set_session_callback(self, callback):
        self.callback = callback

    async def send(self, report, session_id):
        self.sent.append((session_id, report))
        self.first.set()
        return True


class ActionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.transport = FakeTransport()
        self.runner = ActionRunner(self.transport)
        self.pressed = mouse_report(buttons=1)
        self.drag = (TimedReport(0, self.pressed), TimedReport(500, mouse_report(buttons=1, dy=10)))

    async def test_stop_during_drag_releases_original_peer(self):
        self.assertTrue(self.runner.start(self.drag))
        await asyncio.wait_for(self.transport.first.wait(), 1)
        self.runner.stop()
        await self.runner.close()
        self.assertEqual(self.transport.sent, [(1, self.pressed), (1, mouse_report())])

    async def test_disconnect_never_releases_or_replays_into_new_peer(self):
        self.runner.start(self.drag)
        await asyncio.wait_for(self.transport.first.wait(), 1)
        self.transport.session_id = None
        self.transport.callback(None)
        self.transport.session_id = 2
        self.transport.callback(2)
        await self.runner.close()
        self.assertEqual(self.transport.sent, [(1, self.pressed)])

    async def test_repeat_stops(self):
        wheel = mouse_report(wheel=1)
        self.runner.start((TimedReport(0, wheel),), repeat=(25, 25))
        async with asyncio.timeout(1):
            while len(self.transport.sent) < 3:
                await asyncio.sleep(.005)
        self.runner.stop()
        await self.runner.close()
        self.assertEqual(self.transport.sent, [(1, wheel)] * 3)

    async def test_new_press_runs_after_old_button_is_released(self):
        self.runner.start(self.drag)
        await asyncio.wait_for(self.transport.first.wait(), 1)
        wheel = mouse_report(wheel=-1)
        self.assertTrue(self.runner.start((TimedReport(0, wheel),)))

        async def wait_for_new_press():
            while len(self.transport.sent) < 3:
                await asyncio.sleep(.005)

        await asyncio.wait_for(wait_for_new_press(), 1)
        await self.runner.close()
        self.assertEqual(self.transport.sent, [(1, self.pressed), (1, mouse_report()), (1, wheel)])

    async def test_quick_release_keeps_first_wheel_report(self):
        wheel = mouse_report(wheel=1)
        self.runner.start((TimedReport(0, wheel),), repeat=(25, 25))
        self.runner.stop_repeat()
        await asyncio.wait_for(self.transport.first.wait(), 1)
        await self.runner.close()
        self.assertEqual(self.transport.sent, [(1, wheel)])

    async def test_stopping_absolute_drag_releases_at_last_sent_position(self):
        pressed = Report(2, bytes.fromhex("01 00 20 00 60"))
        later = Report(2, bytes.fromhex("01 00 20 00 20"))
        self.runner.start((TimedReport(0, pressed), TimedReport(500, later)))
        await asyncio.wait_for(self.transport.first.wait(), 1)
        await self.runner.close()
        self.assertEqual(self.transport.sent, [
            (1, pressed), (1, Report(2, bytes.fromhex("00 00 20 00 60"))),
        ])


class GestureTests(unittest.TestCase):
    def test_swipe_up_returns_pointer_to_start_after_releasing(self):
        sequence = compile_action(Action("swipe_up"), Config(), Calibration(400, 400))
        self.assertEqual(sequence[0], TimedReport(0, Report(2, bytes.fromhex("00 40 ff 5f"))))
        self.assertEqual(sequence[-3:], (
            TimedReport(350, mouse_report()),
            TimedReport(450, position_report(Point(.48, .73))),
            TimedReport(520, sequence[0].report),
        ))

    def test_all_other_directional_swipes_reset_at_full_length(self):
        cases = (
            ("swipe_down", Point(.5, 0), Point(.48, .02)),
            ("swipe_left", Point(1, .5), Point(.98, .48)),
            ("swipe_right", Point(0, .5), Point(.02, .48)),
        )
        for kind, start, nearby in cases:
            with self.subTest(kind=kind):
                sequence = compile_action(Action(kind), Config(swipe_distance=1), Calibration(400, 400))
                self.assertEqual(sequence[0], TimedReport(0, position_report(start)))
                self.assertEqual(sequence[-3:], (
                    TimedReport(350, mouse_report()),
                    TimedReport(450, position_report(nearby)),
                    TimedReport(520, position_report(start)),
                ))

    def test_preset_swipe_uses_configured_length_and_duration(self):
        config = Config(swipe_distance=.3, swipe_duration_ms=600)
        sequence = compile_action(Action("swipe_down"), config, Calibration(400, 400))
        self.assertEqual(sequence[0].report, position_report(Point(.5, .35)))
        movement = sum(int.from_bytes(item.report.payload[2:3], signed=True) for item in sequence[2:-3])
        self.assertEqual(movement, 120)
        self.assertEqual(sequence[-3], TimedReport(650, mouse_report()))

    def test_absolute_drag_keeps_button_held_across_the_saved_path(self):
        action = Action("recorded_swipe", (
            Sample(0, Point(.5, .75)), Sample(100, Point(.5, .25)),
        ))
        sequence = compile_action(action, Config(), None, absolute_drag=True)
        self.assertEqual(sequence, (
            TimedReport(0, Report(2, bytes.fromhex("00 40 ff 5f"))),
            TimedReport(50, Report(2, bytes.fromhex("01 00 40 ff 5f"))),
            TimedReport(150, Report(2, bytes.fromhex("01 00 40 00 20"))),
            TimedReport(150, Report(2, bytes.fromhex("00 00 40 00 20"))),
        ))
    def test_recorded_swipe_moves_to_start_before_press(self):
        action = Action("recorded_swipe", (
            Sample(0, Point(.25, .25)), Sample(80, Point(.5, .25)), Sample(240, Point(.5, .5)),
        ))
        sequence = compile_action(action, Config(), Calibration(400, 400))
        self.assertEqual(sequence, (
            TimedReport(0, Report(2, bytes.fromhex("00 20 00 20"))),
            TimedReport(50, mouse_report(buttons=1)),
            TimedReport(130, mouse_report(buttons=1, dx=100)),
            TimedReport(290, mouse_report(buttons=1, dy=100)),
            TimedReport(290, mouse_report()),
        ))

    def test_tap_has_no_drag(self):
        tap = Action("tap", (Sample(0, Point(0, 1)),))
        sequence = compile_action(tap, Config(), None)
        self.assertEqual(sequence[0].report, Report(2, bytes.fromhex("00 00 ff 7f")))
        self.assertEqual(sequence[1:], (
            TimedReport(50, mouse_report(buttons=1)), TimedReport(90, mouse_report()),
        ))

    def test_large_movement_preserves_distance_and_end_time(self):
        swipe = Action("recorded_swipe", (Sample(0, Point(.25, .5)), Sample(100, Point(.75, .5))))
        sequence = compile_action(swipe, Config(), Calibration(400, 400))
        self.assertEqual(sequence[2:], (
            TimedReport(100, mouse_report(buttons=1, dx=100)),
            TimedReport(150, mouse_report(buttons=1, dx=100)),
            TimedReport(150, mouse_report()),
        ))
