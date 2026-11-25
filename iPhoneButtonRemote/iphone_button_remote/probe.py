import asyncio
import ctypes
from importlib.metadata import version
import platform
import sys
from uuid import UUID


HID_SERVICE = UUID("00001812-0000-1000-8000-00805f9b34fb")
CONTROL_SERVICE = UUID("3b1f3ee5-7c56-4cc8-9d31-fec3b0840f7d")
ADVERTISEMENT_STATES = {
    0: "Created", 1: "Stopped", 2: "Started", 3: "Aborted",
    4: "StartedWithoutAllAdvertisementData",
}


def advertising_exit(status: str) -> int:
    return {"Started": 0, "StartedWithoutAllAdvertisementData": 2}.get(status, 1)


async def wait_for_advertising(changes: asyncio.Queue, initial_status: str, timeout_s: float) -> tuple[int, str]:
    code = advertising_exit(initial_status)
    if code != 1:
        return code, initial_status

    last_status = initial_status
    try:
        async with asyncio.timeout(timeout_s):
            while True:
                status, error = await changes.get()
                last_status = f"{status} (BluetoothError={error})"
                code = advertising_exit(status)
                if code != 1 or (status == "Aborted" and error != "SUCCESS"):
                    return code, last_status
    except TimeoutError:
        return 1, f"Timed out waiting for advertising (last status: {last_status})"


async def advertise(provider, timeout_s: float, *, keep_running: bool = False) -> tuple[int, str]:
    from winrt.windows.devices.bluetooth.genericattributeprofile import (
        GattServiceProviderAdvertisingParameters,
    )

    loop = asyncio.get_running_loop()
    changes = asyncio.Queue()
    active = True

    def receive(status, error):
        if active:
            changes.put_nowait((status, error))

    def changed(sender, event):
        if not loop.is_closed():
            status = ADVERTISEMENT_STATES.get(int(event.status), event.status.name)
            loop.call_soon_threadsafe(receive, status, event.error.name)

    token = provider.add_advertisement_status_changed(changed)
    started = False
    try:
        params = GattServiceProviderAdvertisingParameters()
        params.is_connectable = True
        params.is_discoverable = True
        provider.start_advertising(params)
        current = provider.advertisement_status
        initial_status = ADVERTISEMENT_STATES.get(int(current), current.name)
        code, detail = await wait_for_advertising(changes, initial_status, timeout_s)
        started = code != 1
        return code, detail
    finally:
        active = False
        try:
            provider.remove_advertisement_status_changed(token)
        finally:
            if not (started and keep_running):
                if int(provider.advertisement_status) in (2, 4):
                    provider.stop_advertising()


async def run_probe(timeout_s: float = 10.0) -> int:
    print(f"OS: {platform.platform()}")
    print(f"Python: {sys.version.split()[0]} ({platform.machine()}), {sys.executable}")
    if sys.platform != "win32":
        print("Run this probe on the Windows computer with the Bluetooth adapter.")
        return 1

    package_length = ctypes.c_uint32()
    package_result = ctypes.windll.kernel32.GetCurrentPackageFullName(
        ctypes.byref(package_length), None
    )
    identity = {122: "packaged", 15700: "unpackaged"}.get(package_result, package_result)
    print(f"Windows package identity: {identity}")

    try:
        from winrt.windows.devices.bluetooth import BluetoothAdapter, BluetoothError
        from winrt.windows.devices.bluetooth.genericattributeprofile import GattServiceProvider
        from winrt.windows.devices.radios import RadioState
        from .transport import create_characteristic
    except (ImportError, OSError) as error:
        print(f"WinRT unavailable: {error}")
        print("Install requirements-win.txt in a native Windows CPython virtual environment.")
        return 1

    print(f"PyWinRT runtime: {version('winrt-runtime')}")
    stage = "adapter discovery"
    try:
        async with asyncio.timeout(timeout_s):
            adapter = await BluetoothAdapter.get_default_async()
        if adapter is None:
            print("Default adapter unavailable. Check Bluetooth in Windows Settings, Device Manager, and whether this session can access the radio.")
            return 1
        print(f"Adapter: {adapter.device_id}")
        print(f"BLE supported: {adapter.is_low_energy_supported}")
        print(f"Peripheral role supported: {adapter.is_peripheral_role_supported}")
        stage = "radio query"
        async with asyncio.timeout(timeout_s):
            radio = await adapter.get_radio_async()
        print(f"Radio: {radio.state.name if radio else 'unavailable'}")
        if radio is None or radio.state != RadioState.ON:
            print("Enable the Bluetooth radio in Windows Settings and run the probe again.")
            return 1
        if not adapter.is_low_energy_supported or not adapter.is_peripheral_role_supported:
            print("This adapter/driver does not report BLE peripheral support.")
            return 1

        stage = "HID service creation"
        async with asyncio.timeout(timeout_s):
            hid = await GattServiceProvider.create_async(HID_SERVICE)
        print(f"HID service creation: {hid.error.name}")
        code = 1
        if hid.error == BluetoothError.SUCCESS:
            stage = "HID characteristic creation"
            async with asyncio.timeout(timeout_s):
                await create_characteristic(hid.service_provider.service, 0x2A4A, "read", bytes.fromhex("11 01 00 02"))
            stage = "HID advertising"
            try:
                code, status = await advertise(hid.service_provider, timeout_s)
            except OSError as error:
                status = str(error)
            print(f"Connectable HID service advertising: {status}")
        if code == 1:
            stage = "custom service comparison"
            async with asyncio.timeout(timeout_s):
                custom = await GattServiceProvider.create_async(CONTROL_SERVICE)
            print(f"Custom service creation: {custom.error.name}")
            if custom.error == BluetoothError.SUCCESS:
                async with asyncio.timeout(timeout_s):
                    await create_characteristic(custom.service_provider.service, 0x2A56, "read", b"\x00")
                try:
                    _, status = await advertise(custom.service_provider, timeout_s)
                except OSError as error:
                    status = str(error)
                print(f"Custom service advertising: {status}")
            print("Check Windows Bluetooth policy, driver support, and the bluetooth device capability if packaged.")
            return 1

        print("Next device check: discovery through AssistiveTouch requires the full mouse service.")
        return code
    except (OSError, RuntimeError, TimeoutError) as error:
        raw_hresult = getattr(error, "winerror", None)
        hresult = f" (HRESULT 0x{raw_hresult & 0xFFFFFFFF:08X})" if isinstance(raw_hresult, int) else ""
        print(f"{stage} failed: {error or type(error).__name__}{hresult}")
        return 1
