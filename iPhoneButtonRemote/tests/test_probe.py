import asyncio
import unittest

from iphone_button_remote.probe import advertising_exit, wait_for_advertising


class ProbeTests(unittest.TestCase):
    def test_advertising_statuses(self):
        self.assertEqual(advertising_exit("Started"), 0)
        self.assertEqual(advertising_exit("Aborted"), 1)
        self.assertEqual(advertising_exit("StartedWithoutAllAdvertisementData"), 2)


class AdvertisingStartupTests(unittest.IsolatedAsyncioTestCase):
    async def test_transient_abort_does_not_hide_successful_start(self):
        changes = asyncio.Queue()
        changes.put_nowait(("Aborted", "SUCCESS"))
        changes.put_nowait(("Started", "SUCCESS"))
        self.assertEqual(await wait_for_advertising(changes, "Aborted", 1), (0, "Started (BluetoothError=SUCCESS)"))

    async def test_explicit_platform_error_remains_a_failure(self):
        changes = asyncio.Queue()
        changes.put_nowait(("Aborted", "DISABLED_BY_POLICY"))
        self.assertEqual(await wait_for_advertising(changes, "Created", 1), (1, "Aborted (BluetoothError=DISABLED_BY_POLICY)"))
