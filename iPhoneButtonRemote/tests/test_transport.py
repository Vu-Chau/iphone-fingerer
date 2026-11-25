import unittest
from types import SimpleNamespace
from unittest.mock import patch

from iphone_button_remote.hid import boot_mouse_report, mouse_report
from iphone_button_remote.transport import HidTransport


class TransportTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        buffer_patch = patch("iphone_button_remote.transport.gatt_buffer", side_effect=lambda value: value)
        buffer_patch.start()
        self.addCleanup(buffer_patch.stop)

    async def test_boot_only_subscriber_can_receive_movement_but_no_wheel(self):
        transport = HidTransport(boot_mouse=True)
        sent = []
        client = SimpleNamespace(session=SimpleNamespace(session_status=1))

        async def notify(payload, target):
            sent.append((payload, target))
            return SimpleNamespace(status=SimpleNamespace(name="SUCCESS"))

        transport._epoch, transport._peer = 1, "phone"
        transport._selected_clients = {0: client}
        transport._reports[0] = SimpleNamespace(notify_value_for_subscribed_client_async=notify)
        self.assertEqual(transport.mouse_protocol, "boot")
        self.assertTrue(await transport.send(boot_mouse_report(dx=40), 1))
        self.assertFalse(await transport.send(mouse_report(wheel=1), 1))
        self.assertEqual(sent, [(bytes.fromhex("00 28 00"), client)])

    async def test_no_wheel_request_without_matching_subscription(self):
        transport = HidTransport()
        transport._reports[2] = SimpleNamespace(subscribed_clients=[object()])
        self.assertFalse(await transport.send(mouse_report(wheel=1), 1))

    async def test_targets_only_current_session_and_checks_result(self):
        transport = HidTransport()
        client = SimpleNamespace(session=SimpleNamespace(
            device_id=SimpleNamespace(id="phone"), session_status=1,
        ))
        calls = []

        async def notify(payload, target):
            calls.append((payload, target))
            return SimpleNamespace(status=SimpleNamespace(name="UNREACHABLE"), protocol_error=None)

        transport._reports[1] = SimpleNamespace(
            subscribed_clients=[client], notify_value_for_subscribed_client_async=notify,
        )
        self.assertFalse(await transport.send(mouse_report(wheel=1), 1))
        transport._epoch, transport._peer = 2, "phone"
        transport._selected_clients = {1: client}
        self.assertFalse(await transport.send(mouse_report(wheel=1), 1))
        self.assertEqual(calls, [])
        self.assertFalse(await transport.send(mouse_report(wheel=1), 2))
        self.assertEqual(calls, [(bytes.fromhex("00 00 00 01"), client)])

    async def test_closed_peer_cannot_use_replacement_subscription(self):
        transport = HidTransport()
        calls = []
        device = SimpleNamespace(id="phone")
        closed = SimpleNamespace(session=SimpleNamespace(device_id=device, session_status=0))
        replacement = SimpleNamespace(session=SimpleNamespace(device_id=device, session_status=1))

        async def notify(payload, target):
            calls.append(target)
            return SimpleNamespace(status=SimpleNamespace(name="SUCCESS"))

        transport._epoch, transport._peer = 2, "phone"
        transport._selected_clients = {1: closed}
        transport._reports[1] = SimpleNamespace(
            subscribed_clients=[replacement], notify_value_for_subscribed_client_async=notify,
        )
        self.assertFalse(await transport.send(mouse_report(wheel=1), 2))
        self.assertEqual(calls, [])
