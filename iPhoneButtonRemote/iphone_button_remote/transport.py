import asyncio
from collections.abc import Callable
from uuid import UUID

from .hid import MOUSE_MAP, POSITION_MAP, Report, mouse_report
from .iphone_profile import (
    IPHONE_INPUT_REPORTS, IPHONE_MOUSE_INPUT_REPORTS, IPHONE_MOUSE_REPORT_MAP,
    IPHONE_REPORT_MAP, iphone_wire_report,
)
from .probe import HID_SERVICE, advertise


def assigned_uuid(value: int) -> UUID:
    return UUID(f"0000{value:04x}-0000-1000-8000-00805f9b34fb")


def gatt_buffer(value: bytes):
    from winrt.windows.storage.streams import DataWriter

    # The GATT broker needs a native, marshalable IBuffer rather than a Python buffer wrapper.
    writer = DataWriter()
    try:
        writer.write_bytes(value)
        return writer.detach_buffer()
    finally:
        writer.close()


async def create_characteristic(service, uuid: int, mode: str, value: bytes | None = None):
    from winrt.windows.devices.bluetooth import BluetoothError
    from winrt.windows.devices.bluetooth.genericattributeprofile import (
        GattCharacteristicProperties as Props,
        GattLocalCharacteristicParameters,
        GattProtectionLevel,
    )

    params = GattLocalCharacteristicParameters()
    params.characteristic_properties = {
        "read": Props.READ,
        "report": Props.READ | Props.NOTIFY,
        "command": Props.WRITE_WITHOUT_RESPONSE,
        "protocol": Props.READ | Props.WRITE_WITHOUT_RESPONSE,
        "output": Props.READ | Props.WRITE | Props.WRITE_WITHOUT_RESPONSE,
    }[mode]
    params.read_protection_level = GattProtectionLevel.ENCRYPTION_REQUIRED
    params.write_protection_level = GattProtectionLevel.ENCRYPTION_REQUIRED
    if value is not None:
        params.static_value = gatt_buffer(value)
    result = await service.create_characteristic_async(assigned_uuid(uuid), params)
    if result.error != BluetoothError.SUCCESS:
        raise RuntimeError(f"Characteristic {uuid:04x}: {result.error.name}")
    return result.characteristic


class HidTransport:
    def __init__(
        self, log: Callable[[str], None] = print, *, positioning: bool = False,
        boot_mouse: bool = False, iphone_compat: bool = False, iphone_mouse_only: bool = False,
    ):
        self._log = log
        self._provider = None
        self._reports = {}
        self._listeners = []
        self._peer = None
        self._session_listener = None
        self._selected_clients = {}
        self._notification_stalled = False
        self._epoch = 0
        self._suspended = set()
        self._on_session = lambda _: None
        self._positioning = positioning
        self._boot_mouse = boot_mouse
        self._protocol_modes = {}
        self._iphone_compat = iphone_compat or iphone_mouse_only
        self._iphone_mouse_only = iphone_mouse_only
        self._keyboard_leds = {}

    def supports(self, report_id: int) -> bool:
        client = self._selected_clients.get(report_id)
        return client is not None and int(client.session.session_status) == 1

    @property
    def mouse_protocol(self) -> str:
        if self._protocol_modes.get(self._peer) == 0 or (not self.supports(1) and self.supports(0)):
            return "boot"
        return "report"

    @property
    def session_id(self) -> int | None:
        return self._epoch if self._peer is not None else None

    def set_session_callback(self, callback: Callable[[int | None], None]) -> None:
        self._on_session = callback

    async def start(self) -> None:
        from winrt.windows.devices.bluetooth import BluetoothError
        from winrt.windows.devices.bluetooth.genericattributeprofile import (
            GattLocalDescriptorParameters,
            GattProtectionLevel,
            GattServiceProvider,
        )

        loop = asyncio.get_running_loop()
        try:
            async with asyncio.timeout(12):
                result = await GattServiceProvider.create_async(HID_SERVICE)
                if result.error != BluetoothError.SUCCESS:
                    raise RuntimeError(f"HID creation: {result.error.name}")
                self._provider = result.service_provider
                self._log("HID service created (0x1812)")
                service = self._provider.service
                await create_characteristic(service, 0x2A4A, "read", bytes.fromhex("11 01 00 02"))
                report_map = MOUSE_MAP + POSITION_MAP if self._positioning else MOUSE_MAP
                input_reports = ((1, 1, 4), (2, 2, 4)) if self._positioning else ((1, 1, 4),)
                if self._iphone_mouse_only:
                    report_map = IPHONE_MOUSE_REPORT_MAP
                    input_reports = IPHONE_MOUSE_INPUT_REPORTS
                    self._log("iPhone mouse-only layout: absolute pointer is Report 2, relative mouse is Report 3")
                elif self._iphone_compat:
                    report_map = IPHONE_REPORT_MAP
                    input_reports = IPHONE_INPUT_REPORTS
                    self._log("iPhone compatibility layout: absolute pointer is Report 2, relative mouse is Report 3")
                await create_characteristic(service, 0x2A4B, "read", report_map)
                control = await create_characteristic(service, 0x2A4C, "command")

                async def add_reference(report, wire_id: int, report_type: int):
                    reference = GattLocalDescriptorParameters()
                    reference.read_protection_level = GattProtectionLevel.ENCRYPTION_REQUIRED
                    reference.static_value = gatt_buffer(bytes((wire_id, report_type)))
                    descriptor = await report.create_descriptor_async(assigned_uuid(0x2908), reference)
                    if descriptor.error != BluetoothError.SUCCESS:
                        raise RuntimeError(f"Report {wire_id} reference: {descriptor.error.name}")

                for report_id, wire_id, length in input_reports:
                    report = await create_characteristic(service, 0x2A4D, "report", bytes(length))
                    await add_reference(report, wire_id, 1)
                    self._register_report(loop, report_id, report)

                self._register_request(loop, control, "write", self._hid_write)
                if self._iphone_compat and not self._iphone_mouse_only:
                    leds = await create_characteristic(service, 0x2A4D, "output")
                    await add_reference(leds, 1, 2)
                    self._register_request(loop, leds, "read", self._read_keyboard_leds)
                    self._register_request(loop, leds, "write", self._write_keyboard_leds)
                if self._boot_mouse:
                    boot = await create_characteristic(service, 0x2A33, "report", bytes(3))
                    self._register_report(loop, 0, boot)
                    protocol = await create_characteristic(service, 0x2A4E, "protocol")
                    self._register_request(loop, protocol, "read", self._read_protocol)
                    self._register_request(loop, protocol, "write", self._write_protocol)
                    self._log("Boot Mouse and Report Protocol enabled")

            status, label = await advertise(self._provider, 10, keep_running=True)
            self._log(f"Connectable HID advertising: {label}")
            if status == 1:
                raise RuntimeError("Windows could not start HID advertising")
        except BaseException:
            await self.close()
            raise

    def _register_report(self, loop, report_id: int, characteristic) -> None:
        self._reports[report_id] = characteristic

        def subscriptions_changed(_sender, _args):
            if not loop.is_closed():
                loop.call_soon_threadsafe(self._subscription_changed, report_id)

        token = characteristic.add_subscribed_clients_changed(subscriptions_changed)
        self._listeners.append((characteristic.remove_subscribed_clients_changed, token))

    def _register_request(self, loop, characteristic, kind: str, handle) -> None:
        def received(_sender, args):
            deferral = args.get_deferral()
            try:
                loop.call_soon_threadsafe(lambda: loop.create_task(handle(args, deferral)))
            except RuntimeError:
                deferral.complete()

        token = getattr(characteristic, f"add_{kind}_requested")(received)
        self._listeners.append((getattr(characteristic, f"remove_{kind}_requested"), token))

    async def _read_protocol(self, args, deferral) -> None:
        await self._read_byte(args, deferral, self._protocol_modes, default=1, label="Protocol Mode")

    async def _read_keyboard_leds(self, args, deferral) -> None:
        await self._read_byte(args, deferral, self._keyboard_leds, default=0, label="Keyboard LEDs")

    async def _read_byte(self, args, deferral, values, *, default: int, label: str) -> None:
        try:
            async with asyncio.timeout(2):
                request = await args.get_request_async()
                if request is not None:
                    value = values.get(args.session.device_id.id, default)
                    request.respond_with_value(gatt_buffer(bytes((value,))))
                    self._log(f"{label} read: {value}")
        except (OSError, TimeoutError) as error:
            self._log(f"{label} read failed: {error}")
        finally:
            deferral.complete()

    async def _write_protocol(self, args, deferral) -> None:
        await self._hid_write(args, deferral, kind="protocol")

    async def _write_keyboard_leds(self, args, deferral) -> None:
        await self._hid_write(args, deferral, kind="leds")

    async def _hid_write(self, args, deferral, *, kind: str = "control") -> None:
        from winrt.windows.devices.bluetooth.genericattributeprofile import GattWriteOption
        from winrt.windows.storage.streams import DataReader

        try:
            async with asyncio.timeout(2):
                request = await args.get_request_async()
                if request is None:
                    return
                value = request.value
                if value.length != 1 or request.offset != 0:
                    if request.option == GattWriteOption.WRITE_WITH_RESPONSE:
                        request.respond_with_protocol_error(0x0D)
                    return
                reader = DataReader.from_buffer(value)
                try:
                    command = reader.read_byte()
                finally:
                    reader.close()
                peer = args.session.device_id.id
                if kind == "protocol" and command in (0, 1):
                    self._protocol_modes[peer] = command
                    self._log(f"iPhone selected {'Boot' if command == 0 else 'Report'} Protocol")
                elif kind == "leds":
                    self._keyboard_leds[peer] = command
                    if request.option == GattWriteOption.WRITE_WITH_RESPONSE:
                        request.respond()
                elif kind == "control" and command == 0:
                    self._suspended.add(peer)
                    self._log("HID Control Point: suspend")
                elif kind == "control" and command == 1:
                    self._suspended.discard(peer)
                    self._log("HID Control Point: resume")
        except (OSError, TimeoutError) as error:
            self._log(f"HID {kind} write failed: {error}")
        finally:
            deferral.complete()

    @staticmethod
    def _clients(characteristic) -> dict:
        return {
            client.session.device_id.id: client
            for client in characteristic.subscribed_clients
            if int(client.session.session_status) == 1
        }

    def _refresh_peer(self) -> None:
        if 1 not in self._reports or self._notification_stalled:
            return
        clients_by_report = {report_id: self._clients(report) for report_id, report in self._reports.items()}
        primary = clients_by_report[1] | clients_by_report.get(2, {}) | clients_by_report.get(0, {})
        if self._peer in primary and any(self.supports(report_id) for report_id in (1, 2, 0)):
            for report_id, clients in clients_by_report.items():
                if self._peer in clients:
                    self._selected_clients.setdefault(report_id, clients[self._peer])
                elif self._selected_clients.pop(report_id, None) is not None:
                    self._on_session(self.session_id)
            return
        self._drop_peer()
        self._peer = next(iter(primary), None)
        if self._peer is not None:
            self._selected_clients = {
                report_id: clients[self._peer] for report_id, clients in clients_by_report.items()
                if self._peer in clients
            }
            self._epoch += 1
            epoch = self._epoch
            loop = asyncio.get_running_loop()
            session = primary[self._peer].session

            def session_changed(_sender, event):
                if int(event.status) == 0 and not loop.is_closed():
                    loop.call_soon_threadsafe(self._session_closed, epoch)

            token = session.add_session_status_changed(session_changed)
            self._session_listener = session.remove_session_status_changed, token
            self._log(f"Mouse report subscribed (session {self._epoch})")
            self._on_session(self._epoch)

    def _session_closed(self, epoch: int) -> None:
        if self.session_id == epoch:
            self._drop_peer()
            self._refresh_peer()

    def _drop_peer(self) -> None:
        self._selected_clients.clear()
        if self._session_listener is not None:
            remove, token = self._session_listener
            self._session_listener = None
            try:
                remove(token)
            except OSError as error:
                self._log(f"Session listener cleanup: {error}")
        if self._peer is not None:
            self._suspended.discard(self._peer)
            self._protocol_modes.pop(self._peer, None)
            self._keyboard_leds.pop(self._peer, None)
            self._peer = None
            self._log("Mouse report session ended")
            self._on_session(None)

    def _subscription_changed(self, report_id: int) -> None:
        if report_id not in self._reports:
            return
        clients = self._clients(self._reports[report_id])
        name = self._report_name(report_id)
        self._log(f"{name} subscriptions: {len(clients)}")
        self._refresh_peer()

    async def send(self, report: Report, session_id: int) -> bool:
        characteristic = self._reports.get(report.id)
        if characteristic is None or session_id != self.session_id:
            return False
        if not self.supports(report.id) or self._peer in self._suspended:
            return False
        wire_report = iphone_wire_report(report) if self._iphone_compat else report
        try:
            operation = characteristic.notify_value_for_subscribed_client_async(
                gatt_buffer(wire_report.payload), self._selected_clients[report.id],
            )
            task = asyncio.ensure_future(operation)
            done, _ = await asyncio.wait((task,), timeout=1)
            if not done:
                self._notification_stalled = True
                self._drop_peer()
                task.cancel()
                task.add_done_callback(self._consume_late_result)
                self._log("Windows notification timed out. Restart the remote before sending more input.")
                return False
            result = task.result()
            name = self._report_name(report.id)
            self._log(f"{name}: {wire_report.payload.hex(' ')} ({result.status.name})")
            if (protocol_error := getattr(result, "protocol_error", None)) is not None:
                self._log(f"GATT protocol error: 0x{protocol_error:02x}")
            return result.status.name == "SUCCESS"
        except (OSError, TimeoutError) as error:
            self._log(f"Report {report.id} failed: {error}")
            return False

    def _report_name(self, report_id: int) -> str:
        if report_id == 0:
            return "Boot Mouse"
        if self._iphone_compat:
            return {1: "Relative mouse (Report 3)", 2: "Absolute pointer (Report 2)",
                    3: "Keyboard (Report 1)", 4: "Consumer (Report 4)"}[report_id]
        return f"Report {report_id}"

    @staticmethod
    def _consume_late_result(task) -> None:
        if not task.cancelled():
            task.exception()

    async def close(self) -> None:
        self._drop_peer()
        self._suspended.clear()
        self._protocol_modes.clear()
        self._keyboard_leds.clear()
        self._reports.clear()
        for remove, token in self._listeners:
            try:
                remove(token)
            except OSError as error:
                self._log(f"Event cleanup: {error}")
        self._listeners.clear()
        if self._provider is not None:
            try:
                if int(self._provider.advertisement_status) in (2, 4):
                    self._provider.stop_advertising()
            except OSError as error:
                self._log(f"Advertising cleanup: {error}")
            finally:
                self._provider = None
