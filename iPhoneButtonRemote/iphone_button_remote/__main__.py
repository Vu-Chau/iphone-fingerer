import argparse
import asyncio
from contextlib import nullcontext
from datetime import datetime
from pathlib import Path
import sys

from .probe import run_probe


async def wheel_test(
    advertise_seconds: float | None, *, boot_mouse: bool = False, iphone_compat: bool = False,
    iphone_mouse_only: bool = False, wheel_amount: int = 1, window: bool = False, log=print,
) -> int:
    from .actions import ActionRunner, Calibration, TimedReport, compile_action
    from .config import Action, Config, Point
    from .hid import boot_mouse_report, mouse_report, position_report
    from .transport import HidTransport

    transport = HidTransport(
        log, boot_mouse=boot_mouse, iphone_compat=iphone_compat, iphone_mouse_only=iphone_mouse_only,
    )
    runner = ActionRunner(transport)
    position = Point(.25, .35)
    drags = {}
    if iphone_compat or iphone_mouse_only:
        swipe = Action("swipe_up")
        config = Config(swipe_duration_ms=450)
        drags["d"] = compile_action(swipe, config, Calibration(400, 400))
        drags["a"] = compile_action(swipe, config, None, absolute_drag=True)
    controls = {"1": "Scroll up", "2": "Scroll down", "x": "Move right", "y": "Move down"}
    if boot_mouse:
        controls["b"] = "Boot Mouse"
    if iphone_compat or iphone_mouse_only:
        controls.update({"p": "Move pointer", "d": "Relative drag up", "a": "Absolute drag up"})

    def exercise(key):
        nonlocal position
        if key not in controls or runner.running:
            return
        if transport.session_id is None:
            log("No mouse report subscriber yet.")
            return
        using_boot = transport.mouse_protocol == "boot"
        if key in ("1", "2", "d") and using_boot:
            log("This test requires Report Protocol. The phone is using Boot Mouse.")
            return
        if key in drags:
            steps = drags[key]
        else:
            if key == "p":
                report = position_report(position)
                position = Point(1 - position.x, 1 - position.y)
            elif key == "b" or using_boot:
                report = boot_mouse_report(dx=40 if key in ("b", "x") else 0, dy=40 if key == "y" else 0)
            else:
                report = {
                    "1": mouse_report(wheel=wheel_amount), "2": mouse_report(wheel=-wheel_amount),
                    "x": mouse_report(dx=40), "y": mouse_report(dy=40),
                }[key]
            steps = (TimedReport(0, report),)
        if all(transport.supports(item.report.id) for item in steps):
            log(f"Testing {controls[key].lower()}")
            runner.start(steps)
        else:
            log("The phone has not subscribed to the required mouse report.")

    try:
        await transport.start()
        if advertise_seconds is not None:
            await asyncio.sleep(advertise_seconds)
            return 0
        log("Pair in AssistiveTouch > Devices > Bluetooth Devices.")
        log("Focused keys: " + ", ".join(f"{key}: {label}" for key, label in controls.items()) + ", Esc exits.")
        if window:
            from .ui import show_wheel_test

            await show_wheel_test(controls, exercise, lambda: transport.session_id is not None)
            return 0

        import msvcrt

        while True:
            if msvcrt.kbhit():
                key = msvcrt.getwch().lower()
                if key == "\x1b":
                    return 0
                exercise(key)
            await asyncio.sleep(0.025)
    except (OSError, RuntimeError, TimeoutError) as error:
        log(f"Wheel test failed: {error or type(error).__name__}")
        return 1
    finally:
        try:
            await runner.close()
        finally:
            await transport.close()


async def run_controls(args, log=print) -> int:
    from .actions import Calibration, PrintTransport, compile_action
    from .config import Action, Config, load_config

    try:
        if args.config.exists():
            config = load_config(args.config)
        elif args.iphone_compat or args.iphone_mouse_only:
            config = Config(button1=Action("swipe_up"), button2=Action("swipe_down"), swipe_duration_ms=450)
        else:
            config = Config()
        calibration = Calibration(*args.calibration) if args.calibration else None
        if args.dry_run and calibration is None:
            calibration = Calibration(400, 400)
        if args.check_binding:
            action = config.button1 if args.check_binding == "1" else config.button2
            for item in compile_action(action, config, calibration):
                log(f"{item.at_ms:5} ms  dry run report {item.report.id}: {item.report.payload.hex(' ')}")
            return 0
        from .ui import show_controls

        if args.dry_run:
            await show_controls(PrintTransport(log), config, args.config, calibration, dry_run=True, log=log)
        else:
            from .transport import HidTransport

            transport = HidTransport(
                log, positioning=args.experimental_positioning, iphone_compat=args.iphone_compat,
                iphone_mouse_only=args.iphone_mouse_only,
            )
            try:
                await transport.start()
                await show_controls(transport, config, args.config, calibration, dry_run=False, log=log)
            finally:
                await transport.close()
        return 0
    except (OSError, RuntimeError, ValueError, TimeoutError) as error:
        log(f"Remote failed: {error or type(error).__name__}")
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(prog="iPhoneButtonRemote")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("probe", help="Check the Windows BLE HID peripheral path")
    wheel = commands.add_parser("wheel-test", help="Pair an iPhone and send test wheel input")
    wheel.add_argument("--advertise-seconds", type=float, help="Advertise briefly without polling keyboard input")
    wheel.add_argument("--boot-mouse", action="store_true", help="Test Boot Mouse and log iPhone protocol selection")
    wheel_profile = wheel.add_mutually_exclusive_group()
    wheel_profile.add_argument("--iphone-compat", action="store_true", help="Test the composite iPhone HID layout")
    wheel_profile.add_argument("--iphone-mouse-only", action="store_true", help="Test iPhone mouse reports without keyboard channels")
    wheel.add_argument("--wheel-amount", type=int, default=1, metavar="COUNTS", help="Wheel counts per press (1 to 127)")
    wheel.add_argument("--window", action="store_true", help="Open clickable test controls")
    wheel.add_argument("--log-file", type=Path, help="Save report status to this file")
    run = commands.add_parser("run", help="Open the two-button remote")
    run.add_argument("--config", type=Path, default=Path("config.local.json"))
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--check-binding", choices=("1", "2"), help="Print a dry-run binding without opening a window")
    profile = run.add_mutually_exclusive_group()
    profile.add_argument("--experimental-positioning", action="store_true", help="Expose the basic absolute pointer report")
    profile.add_argument("--iphone-compat", action="store_true", help="Use the composite iPhone mouse profile")
    profile.add_argument("--iphone-mouse-only", action="store_true", help="Use iPhone mouse reports without keyboard channels")
    run.add_argument("--calibration", type=float, nargs=2, metavar=("X_COUNTS", "Y_COUNTS"))
    run.add_argument("--log-file", type=Path, help="Save report status to this file")
    args = parser.parse_args()
    if args.command == "probe":
        return asyncio.run(run_probe())
    if args.command == "run":
        if args.check_binding and not args.dry_run:
            parser.error("--check-binding requires --dry-run")
        if not args.dry_run and sys.platform != "win32":
            parser.error("live Bluetooth requires Windows")
    else:
        if sys.platform != "win32":
            parser.error("wheel-test requires Windows")
        if args.advertise_seconds is not None and not 0 < args.advertise_seconds <= 120:
            parser.error("--advertise-seconds must be greater than 0 and at most 120")
        if not 1 <= args.wheel_amount <= 127:
            parser.error("--wheel-amount must be from 1 to 127")
    with (args.log_file.open("w", encoding="utf-8", buffering=1) if args.log_file else nullcontext()) as log_file:
        def log(message):
            if sys.stdout is not None:
                print(message)
            if log_file is not None:
                timestamp = datetime.now().astimezone().isoformat(timespec="milliseconds")
                print(f"{timestamp} {message}", file=log_file)

        if args.command == "run":
            return asyncio.run(run_controls(args, log=log))
        return asyncio.run(wheel_test(
            args.advertise_seconds, boot_mouse=args.boot_mouse, iphone_compat=args.iphone_compat,
            iphone_mouse_only=args.iphone_mouse_only, wheel_amount=args.wheel_amount,
            window=args.window, log=log,
        ))


if __name__ == "__main__":
    raise SystemExit(main())
