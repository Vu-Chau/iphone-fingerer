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
        self.on_send = None

    def supports(self, report_id):
        return report_id in (1, 2)

    def set_session_callback(self, callback):
        self.callback = callback

    async def send(self, report, session_id):
        self.sent.append((session_id, report))
        self.first.set()
        if self.on_send is not None:
            return await self.on_send(report, session_id)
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


class LiveWheelTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.transport = FakeTransport()
        self.runner = ActionRunner(self.transport)
        self.calibration = Calibration(400, 400)

    async def asyncTearDown(self):
        await self.runner.close()

    def feed(self, delta):
        return self.runner.feed_wheel(delta, self.calibration)

    def reports(self):
        return [report for _, report in self.transport.sent]

    async def wait_until(self, condition):
        async with asyncio.timeout(2):
            while not condition():
                await asyncio.sleep(.005)

    @staticmethod
    def dy(report):
        return int.from_bytes(report.payload[2:3], signed=True) if report.id == 1 else 0

    async def test_live_wheel_single_drag_releases_at_idle(self):
        self.assertTrue(self.feed(120))
        await self.wait_until(lambda: any(map(self.dy, self.reports())))
        self.assertTrue(self.feed(120))
        await self.wait_until(lambda: not self.runner.running)
        reports = self.reports()
        self.assertEqual([report.id for report in reports[:2]], [2, 2])
        self.assertNotEqual(reports[0], reports[1])
        self.assertEqual(reports[1], position_report(Point(.5, .26)))
        self.assertEqual(reports[2], mouse_report(buttons=1))
        self.assertGreaterEqual(len(reports[3:-1]), 2)
        for report in reports[3:-1]:
            self.assertGreater(self.dy(report), 0)
            self.assertEqual(report, mouse_report(buttons=1, dy=self.dy(report)))
        self.assertEqual(reports[-1], mouse_report())

    async def test_live_wheel_requires_whole_movement(self):
        self.assertFalse(self.feed(0))
        self.feed(1)
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.reports(), [])

    async def test_single_fast_wheel_event_moves_before_releasing_on_slow_transport(self):
        async def slow_send(_report, _session):
            await asyncio.sleep(.015)
            return True

        self.transport.on_send = slow_send
        self.assertTrue(self.feed(480))
        await self.wait_until(lambda: not self.runner.running)
        reports = self.reports()
        self.assertGreaterEqual(len(reports), 5)
        self.assertEqual(reports[2], mouse_report(buttons=1))
        self.assertGreater(self.dy(reports[3]), 0)
        self.assertEqual(reports[-1], mouse_report())

    async def test_live_wheel_can_reverse_while_the_first_press_is_in_flight(self):
        resume = asyncio.Event()

        async def gate_press(report, _session):
            if report == mouse_report(buttons=1):
                await asyncio.wait_for(resume.wait(), 2)
            return True

        self.transport.on_send = gate_press
        self.feed(120)
        await self.wait_until(lambda: mouse_report(buttons=1) in self.reports())
        self.feed(-120)
        resume.set()
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.reports()[3], mouse_report(buttons=1, dy=-14))

    async def test_live_wheel_reverse_discards_queued_movement(self):
        resume = asyncio.Event()

        async def gate(report, _session):
            if self.dy(report) > 0:
                await asyncio.wait_for(resume.wait(), 2)
            return True

        self.transport.on_send = gate
        self.feed(120)
        await self.wait_until(lambda: any(map(self.dy, self.reports())))
        self.feed(480)
        self.feed(-120)
        resume.set()
        await self.wait_until(lambda: not self.runner.running)
        moves = [self.dy(report) for report in self.reports() if self.dy(report)]
        self.assertGreater(moves[0], 0)
        self.assertEqual(moves[1:], [-14])

    async def test_live_wheel_repositions_before_crossing_margin(self):
        for direction in (1, -1):
            with self.subTest(direction=direction):
                self.transport.sent.clear()
                for _ in range(25):
                    self.feed(direction * 480)
                    await asyncio.sleep(.025)
                await self.wait_until(lambda: not self.runner.running)
                self.assertGreaterEqual(self.reports().count(mouse_report(buttons=1)), 2)
                held = False
                for report in self.reports():
                    if report.id == 2:
                        self.assertFalse(held)
                        y = 400 * int.from_bytes(report.payload[2:], "little") / 32767
                    else:
                        held = bool(report.payload[0])
                        y += self.dy(report)
                    self.assertGreaterEqual(y, 87)
                    self.assertLessEqual(y, 313)
                self.assertFalse(held)

    async def test_preset_waits_for_live_wheel_release(self):
        resume = asyncio.Event()
        preset = mouse_report(wheel=1)

        async def gate(report, _session):
            if self.dy(report):
                await asyncio.wait_for(resume.wait(), 2)
            return True

        self.transport.on_send = gate
        self.feed(120)
        await self.wait_until(lambda: any(map(self.dy, self.reports())))
        self.assertTrue(self.runner.start((TimedReport(0, preset),)))
        self.assertFalse(self.feed(-120))
        self.runner.cancel_live_wheel()
        resume.set()
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.reports()[-2:], [mouse_report(), preset])

    async def test_live_wheel_stop_suppresses_current_spin(self):
        self.feed(120)
        await self.wait_until(lambda: any(map(self.dy, self.reports())))
        self.runner.stop(suppress_wheel_tail=True)
        for _ in range(3):
            self.assertFalse(self.feed(120))
            await asyncio.sleep(.04)
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.reports().count(mouse_report(buttons=1)), 1)
        await asyncio.sleep(.19)
        self.assertTrue(self.feed(120))
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.reports().count(mouse_report(buttons=1)), 2)

    async def test_live_wheel_send_failure_tries_neutral_before_new_action(self):
        async def fail_move_and_release(report, _session):
            return not self.dy(report) and report != mouse_report()

        self.transport.on_send = fail_move_and_release
        self.feed(120)
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.reports()[-1], mouse_report())
        self.transport.on_send = None
        preset = mouse_report(wheel=1)
        self.runner.start((TimedReport(0, preset),))
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.reports()[-3:], [mouse_report(), mouse_report(), preset])

    async def test_live_wheel_disconnect_drops_pending_movement(self):
        async def disconnect_at_press(report, session):
            if report == mouse_report(buttons=1) and session == 1:
                self.transport.session_id = None
                self.transport.callback(None)
                self.transport.session_id = 2
                self.transport.callback(2)
            return True

        self.transport.on_send = disconnect_at_press
        self.feed(120)
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual([session for session, _ in self.transport.sent], [1, 1, 1])
        self.assertTrue(self.feed(120))
        await self.wait_until(lambda: not self.runner.running)
        self.assertEqual(self.transport.sent[-1], (2, mouse_report()))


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
