import asyncio
import unittest

from iphone_button_remote.actions import ActionRunner, Calibration, PrintTransport
from iphone_button_remote.config import Action, Config, Point, Sample
from iphone_button_remote.controls import RemoteInputs


class RemoteInputsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.reports = []
        transport = PrintTransport(self.reports.append)
        self.runner = ActionRunner(transport, log=lambda _: None)
        self.inputs = RemoteInputs(transport, self.runner, Config(), Calibration(400, 400))

    async def asyncTearDown(self):
        await self.runner.close()

    async def wait_for_idle(self):
        async with asyncio.timeout(2):
            while self.runner.running:
                await asyncio.sleep(.005)

    async def test_button_id_runs_its_binding_once_until_release(self):
        self.inputs.config = Config(button2=Action("tap", (Sample(0, Point(.5, .5)),)))
        self.inputs.position_verified = True
        self.assertTrue(self.inputs.press(2))
        self.assertFalse(self.inputs.press(2))
        await self.wait_for_idle()
        self.assertFalse(self.inputs.press(2))
        self.inputs.release(2)
        self.assertTrue(self.inputs.press(2))
        self.inputs.release(2)
        await self.wait_for_idle()
        self.assertEqual(self.reports, [
            "Dry run report 2: 00 40 00 40",
            "Dry run report 1: 01 00 00 00",
            "Dry run report 1: 00 00 00 00",
        ] * 2)

    async def test_release_stops_a_repeating_button(self):
        self.inputs.config = Config(repeat_enabled=True, repeat_delay_ms=25, repeat_interval_ms=25)
        self.inputs.press(1)
        async with asyncio.timeout(2):
            while len(self.reports) < 2:
                await asyncio.sleep(.005)
        self.inputs.release(1)
        await self.wait_for_idle()
        self.assertEqual(self.reports, ["Dry run report 1: 00 00 00 01"] * 2)

    async def test_signed_notch_uses_the_live_drag(self):
        self.inputs.position_verified = True
        self.assertTrue(self.inputs.turn_wheel(-1))
        await self.wait_for_idle()
        self.assertEqual(self.reports[2:], [
            "Dry run report 1: 01 00 00 00",
            "Dry run report 1: 01 00 f2 00",
            "Dry run report 1: 00 00 00 00",
        ])

    def test_wheel_requires_verified_positioning(self):
        with self.assertRaisesRegex(ValueError, "Check pointer positioning"):
            self.inputs.turn_wheel(1)
        self.assertFalse(self.runner.running)
