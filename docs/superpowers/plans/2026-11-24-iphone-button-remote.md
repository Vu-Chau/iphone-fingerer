# iPhoneButtonRemote Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Test whether two configurable Bluetooth buttons can scroll, swipe, and run saved taps and custom swipes on the user's iPhone before any hardware purchase.

**Architecture:** Start with a standalone WinRT capability probe. Bring up a mouse report service and verify visible wheel movement before adding the two-button interface and gesture positioning. Keep HID bytes, action timing, and Bluetooth lifecycle separate so report behavior can later be reproduced on a microcontroller.

**Tech Stack:** Windows, CPython 3.15 x64, PyWinRT, asyncio, Tkinter, JSON, unittest, PowerShell, iPhone AssistiveTouch.

**Spec:** `docs/superpowers/specs/2026-11-24-iphone-button-remote-design.md`

## Global Constraints

- Two focused Windows keys simulate the remote. Use `1` and `2` by default. Each button has one active binding at a time.
- Use one fixed portrait orientation for the first tests.
- Dry run prints intended reports without opening a Bluetooth connection.
- Safari wheel scrolling must be observed before testing the gesture extension.
- The prototype uses public Bluetooth and accessibility behavior without jailbreak, private iOS APIs, or an iPhone companion app.
- Firmware, hardware design, screen mirroring, remote desktop, accounts, and a polished UI are outside this project.
- Document exact setup and recovery commands, tests executed, and any hardware checks still outstanding.

## Review Focus

- Windows starts advertising with incomplete data. Surface that result separately from a successful discovery test. Task 1.
- The phone subscribes to a different characteristic or no report at all. Gate wheel reports on an actual wheel-report subscriber. Task 2.
- Stop or disconnect arrives during a held gesture. Release only on the original live session and discard all pending movement. Task 3.
- A binding points to an incomplete or invalid recording. Preserve the last saved configuration and report the reason. Task 4.
- Replaying from a different starting location misses the target. Verify direct positioning or calibrated homing before enabling saved actions on a device profile. Task 5.

---

## File Structure

Paths below are relative to `iPhoneButtonRemote/` unless prefixed by `docs/`.

| File | Responsibility |
|---|---|
| `pyproject.toml`, `requirements-win.txt`, `.gitignore` | Project metadata, pinned Windows dependencies, local files |
| `iphone_button_remote/probe.py` | Windows, adapter, WinRT and advertising diagnostics |
| `iphone_button_remote/hid.py` | Descriptor, report IDs, encoders |
| `iphone_button_remote/transport.py` | Local HID service, Windows pairing protection, subscribed sessions, notifications |
| `iphone_button_remote/actions.py` | Timed report sequences, repeat, stop and disconnect |
| `iphone_button_remote/config.py` | Binding definitions, gesture validation, atomic config save |
| `iphone_button_remote/ui.py` | Focused controls, recording and binding setup |
| `iphone_button_remote/__main__.py` | `probe`, `wheel-test`, and `run` commands |
| `config.example.json`, `README.md`, `docs/device-test-checklist.md` | Reproducible setup, configuration and device evidence |
| `tests/test_probe.py`, `tests/test_hid.py`, `tests/test_transport.py`, `tests/test_actions.py`, `tests/test_config.py` | Diagnostic classification, byte-level reports, lifecycle, persistence |

Run commands from `iPhoneButtonRemote` using `& .\.venv\Scripts\python.exe`. Use standard `unittest` and fakes for deterministic tests. Initialize version control only if requested or available in the execution workspace. Each commit step applies to a Git checkout.

### Task 1: Runnable Windows capability probe

**Files:** `pyproject.toml`, `requirements-win.txt`, `.gitignore`, `iphone_button_remote/__init__.py`, `iphone_button_remote/__main__.py`, `iphone_button_remote/probe.py`, `tests/test_probe.py`, `README.md`.

**Interfaces:** `async run_probe(timeout_s: float = 10.0) -> int`, exit `0` for started, `1` for failure and `2` for partial advertising. `advertising_exit(status: str) -> int` classifies the platform-reported status.

- [ ] Verify desktop CPython, interpreter architecture, venv, pip and wheel resolution. Document the PowerShell bootstrap `py -3.15 -m venv .venv`, with the detected desktop interpreter as a direct-path alternative, followed by `& .\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-win.txt`. Pin a resolved compatible set providing `Windows.Devices.Bluetooth`, `GenericAttributeProfile`, `Radios`, `Storage.Streams` and `Foundation.Metadata` if used. PyPI provides a CPython 3.15 Windows x64 runtime wheel and Python 3.15 GATT projection. [Runtime wheels](https://pypi.org/project/winrt-runtime/) · [GATT projection](https://pypi.org/project/winrt-Windows.Devices.Bluetooth.GenericAttributeProfile/)
- [ ] Write `test_advertising_statuses` with `assertEqual(advertising_exit("Started"), 0)`, `assertEqual(advertising_exit("Aborted"), 1)`, and `assertEqual(advertising_exit("StartedWithoutAllAdvertisementData"), 2)`.
- [ ] Run `& .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_probe.py -v` and observe failure at the absent probe module.
- [ ] Implement `run_probe` and command `probe`. Read Windows build, executable and runtime versions, adapter availability, radio state, `IsLowEnergySupported`, and `IsPeripheralRoleSupported`. Create service `00001812-0000-1000-8000-00805f9b34fb` and, if creation succeeds, start `IsConnectable=True` and `IsDiscoverable=True` advertising. Subscribe to advertisement changes before start, include raw status and `BluetoothError` or HRESULT, and stop in `finally`. Bound waiting with `timeout_s`; record an inconclusive timeout as failure. When HID creation fails after adapter checks, optionally probe one nonstandard service separately and report both results. Log packaging identity when available and explain the Bluetooth capability required for a packaged run. [Microsoft GATT server](https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/gatt-server) · [Advertisement statuses](https://learn.microsoft.com/en-us/uwp/api/windows.devices.bluetooth.genericattributeprofile.gattserviceprovideradvertisementstatus)
- [ ] Rerun the test. Run `& .\.venv\Scripts\python.exe -m iphone_button_remote probe` on the available Windows host and capture actual output. Continue transport bring-up on a host with a working peripheral path. If hardware is inaccessible, record the limitation and give the local command. If the error is access or policy, distinguish app identity, OS policy and driver checks before declaring an adapter blocker.
- [ ] Commit the probe, setup and diagnostic tests if Git is available.

### Task 2: Encrypted wheel input and first phone test

**Files:** `iphone_button_remote/hid.py`, `iphone_button_remote/transport.py`, `iphone_button_remote/__main__.py`, `tests/test_hid.py`, `tests/test_transport.py`, `README.md`, `docs/device-test-checklist.md`.

**Interfaces:** `Report(id: int, payload: bytes)`; `mouse_report(buttons: int = 0, dx: int = 0, dy: int = 0, wheel: int = 0) -> Report`; `HidTransport` with `async start() -> None`, `async close() -> None`, `session_id: int | None`, `async send(report: Report, session_id: int) -> bool`, and `set_session_callback(callback: Callable[[int | None], None]) -> None`. A session ID identifies the selected peer and subscription epoch. `send` returns whether Windows reported success for that specific peer on the requested report characteristic.

- [ ] Write `test_signed_wheel_without_embedded_id` with `assertEqual(mouse_report(wheel=-2), Report(1, bytes.fromhex("00 00 00 fe")))` and `assertEqual(mouse_report(dx=3, dy=-4, buttons=1).payload, bytes.fromhex("01 03 fc 00"))`. Write `test_no_wheel_request_without_matching_subscription` with a fake transport adapter where an unrelated characteristic has a subscriber, and assert `send(mouse_report(wheel=1), session_id)` returns `False` and records zero notification calls. Include exact subscriber selection and negative notification-result tests.
- [ ] Run `& .\.venv\Scripts\python.exe -m unittest discover -s tests -v` and observe failures for the missing encoders and transport.
- [ ] Build a report-protocol mouse descriptor with ID `1`, three button bits and padding, and signed `-127..127` X, Y and wheel bytes. Reject invalid encoder inputs. Compare descriptor field lengths and usages with the encoder tests. [USB HID example](https://www.usb.org/sites/default/files/hid1_11.pdf)
- [ ] Implement `HidTransport` with `0x1812`, HID Information `0x2A4A`, Report Map `0x2A4B`, write-without-response HID Control Point `0x2A4C`, and read/notify input Report `0x2A4D`, with Report Reference descriptor `0x2908` set to `[1, 1]`. Require encryption on applicable reads and writes. Let Windows generate the client configuration descriptor. Respond only to writes that require replies, use the request deferral through asynchronous handling, and release it in `finally`. Start report protocol only. If device evidence requires Boot mode, implement a real per-peer Protocol Mode and Boot Mouse characteristic and clearly report that Boot has no wheel field. Check the adopted profile requirements against Windows-owned services, including DIS. Record any profile gaps and avoid claiming conformance. [Bluetooth HID over GATT](https://www.bluetooth.com/specifications/specs/hid-over-gatt-profile-hogp/) · [Microsoft GATT server](https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/gatt-server)
- [ ] Marshal WinRT events to the owning event loop. Select a single subscribed peer during the pairing test, route notifications to that peer, and reject stale IDs. Log advertised status, report subscriptions, visible pairing status if available, notification results, and disconnect or unsubscribe. Include report ID and status, and use a session counter for reconnect. A successful Windows send remains distinct from a visible action.
- [ ] Add `wheel-test` with focused console `1` for one positive wheel report, `2` for one negative report, and `Esc` to exit. Record the source review and license: the reference identifies MIT terms for upstream report data, with no repository-wide license visible in the root listing. Build original code and descriptor from the specifications. [Windows reference code](https://github.com/Heresyouyou/Windows_iPhone_touch/blob/main/ios_screen/hogp.py) · [Reference license section](https://github.com/Heresyouyou/Windows_iPhone_touch#license)
- [ ] Rerun all tests, then run `& .\.venv\Scripts\python.exe -m iphone_button_remote wheel-test`. Pair through Settings > Accessibility > Touch > AssistiveTouch > Devices > Bluetooth Devices. Log discovery, pairing, report subscription, notification result, then visible Safari movement for both signs. Request iPhone model and iOS version at this checkpoint. If any stage fails, record the first failing stage and diagnose it before extending live gestures. [Apple pairing steps](https://support.apple.com/en-au/111775)
- [ ] Commit the wheel feasibility deliverable and checklist if Git is available.

### Task 3: Action timing and cancellation

**Files:** `iphone_button_remote/actions.py`, `tests/test_actions.py`, `iphone_button_remote/__main__.py`.

**Interfaces:** `TimedReport(at_ms: int, report: Report)` stores a deadline relative to the start. `ActionRunner(transport: HidTransport)` with `start(sequence: tuple[TimedReport, ...], *, repeat: tuple[int, int] | None = None) -> bool`, `stop() -> None`, and `async close() -> None`. `repeat` is `(initial_delay_ms, interval_ms)`. The two-button UI owns binding lookup; the runner owns report ordering and cancellation.

- [ ] Write `test_stop_during_drag_releases_original_peer` with a press accepted on session `1`, a movement due at `500` ms, and stop before that deadline. Assert transmissions are exactly `(1, pressed)` then `(1, neutral)`. Write `test_disconnect_cannot_release_or_replay_into_replacement_peer` with a disconnect and session `2` appearing before the next report. Assert that the replacement peer receives zero reports until `start` is called again. Write `test_repeat_delays` with initial delay `400`, interval `120`, and expected dispatch times `[0, 400, 520]`. Use a fake clock or controllable waits.
- [ ] Run `& .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_actions.py -v` and verify the missing runner fails the test.
- [ ] Implement `ActionRunner` with a monotonic clock, one active sequence, epoch capture, one in-flight report, and cancellation of all future waits. Serialize cleanup behind the current send with a bounded timeout; if a press might have been delivered, attempt a neutral report when the captured session remains live. Handle button-up separately from operating-system autorepeat events. Releasing a wheel key stops repetition. The UI will call `stop` on focus loss, Escape, or a conflicting press. Add a print transport with an inert local session for `--dry-run`; it must import no WinRT APIs and send nothing on Bluetooth.
- [ ] Rerun all tests. Confirm a dry-run sequence and its neutral cleanup show the expected report bytes, and the tests observe no reports from canceled sequences on a new session.
- [ ] Commit the runner and lifecycle tests if Git is available.

### Task 4: Bind the two buttons and record gestures

**Files:** `iphone_button_remote/config.py`, `iphone_button_remote/ui.py`, `iphone_button_remote/__main__.py`, `config.example.json`, `tests/test_config.py`, `README.md`.

**Interfaces:** `Point(x: float, y: float)` in `[0, 1]`; `Sample(at_ms: int, point: Point)`; `Action(kind: str, points: tuple[Sample, ...] = ())`; `Config` contains two `Action` bindings plus wheel and gesture settings; `load_config(path: Path) -> Config`; `save_config(path: Path, config: Config) -> None`; `make_swipe(samples: tuple[Sample, ...]) -> Action`.

- [ ] Write `test_custom_swipe_keeps_start_end_and_timing` with samples at `0`, `80`, `240` ms and assert the result retains all three points and timestamps. Write `test_invalid_binding_preserves_saved_config` with a blank swipe and a point at `x=1.1`, expecting `ValueError` and unchanged file bytes. Assert one-point swipes and decreasing timestamps are rejected, and that two bindings can round-trip independently.
- [ ] Run `& .\.venv\Scripts\python.exe -m unittest discover -s tests -p test_config.py -v` and observe failure for missing configuration code.
- [ ] Implement version `1` JSON with keys `button1`, `button2`, `wheel_amount`, `invert_wheel`, `repeat_enabled`, `repeat_delay_ms`, `repeat_interval_ms`, `swipe_distance`, and `swipe_duration_ms`. Use binding kinds `wheel_up`, `wheel_down`, `swipe_up`, `swipe_down`, `swipe_left`, `swipe_right`, `tap`, and `recorded_swipe`. Default to wheel up/down, amount `1`, inversion and repeat off, repeat `400/120` ms, swipe distance `0.5` of the relevant screen dimension over `300` ms. Reject nonfinite or out-of-range coordinates, fewer than two distinct swipe points, times outside `0..10000` ms, a first timestamp other than `0`, backwards timestamps, and more than `500` samples. A tap stores one point at `0` ms. Validate both bindings before atomically replacing a saved file in the same directory.
- [ ] Implement Tkinter `run` with two focused simulators, keyboard `1` and `2`, and Escape. In setup, choose a binding, click a point to save a tap, or draw a swipe in a portrait area and assign it to a button. Capture the press and release endpoints even when throttling intermediate points. Use a single asyncio/WinRT worker, thread-safe UI requests and main-thread-only Tk updates. Release/cancel on focus loss. Expose wheel actions live after Task 2; report that live positioning still needs validation for the gesture actions. A saved recording runs from its bound button.
- [ ] Run all tests and `& .\.venv\Scripts\python.exe -m iphone_button_remote run --dry-run --config .\config.example.json`. Check both wheel directions, rebinding, configuration reload, mouse and keyboard triggering, focus loss and Escape.
- [ ] Commit the focused controls and configuration if Git is available.

### Task 5: Repeatable positioning and swipe delivery

**Files:** `iphone_button_remote/hid.py`, `iphone_button_remote/transport.py`, `iphone_button_remote/actions.py`, `iphone_button_remote/ui.py`, `tests/test_hid.py`, `tests/test_actions.py`, `docs/device-test-checklist.md`.

**Interfaces:** `position_report(point: Point) -> Report`; `Calibration(counts_x: float, counts_y: float)` stores measured counts per screen width and height at the test tracking speed; `compile_action(action: Action, config: Config, calibration: Calibration | None) -> tuple[TimedReport, ...]`. Add a gesture report profile and use it after wheel feasibility is recorded. The wheel report ID and payload stay the same in both profiles.

- [ ] Write `test_absolute_position_bytes` with `assertEqual(position_report(Point(0, 1)), Report(2, bytes.fromhex("00 00 ff 7f")))`. Write `test_recorded_swipe_moves_to_start_before_press` for samples `(0, .25, .25)`, `(80, .50, .25)`, `(240, .50, .50)` and calibration `(400, 400)`. Assert ordered reports position to `(.25, .25)`, press, apply `(100, 0)` then `(0, 100)` with the button held, then release. Assert the two moves are separated by `160` ms and the first follows the press by `80` ms. Test large deltas split into valid bytes while preserving total movement and elapsed duration. Test a tap with no nonzero drag reports.
- [ ] Run all tests and observe failure for missing gesture interfaces.
- [ ] Add an absolute HID position input `2` with two unsigned little-endian 16-bit fields, logical range `0..32767`, and reference `[2, 1]`. Send an unpressed position report first, with a `50` ms positioning delay before the relative button press. Build centered directional paths from configured distance and duration, preserving start and end. Use recorded sample offsets and quantized cumulative positions to avoid rounding drift. Schedule release after the final movement. A saved tap presses and releases at its saved point with a `40` ms hold. Dry run prints both channels. Use a clearly labelled device-confirmation step before allowing positioning actions to click from a new profile. Document forgetting and re-pairing the device when the report map changes.
- [ ] Verify pointer motion to three visible Safari targets from different start positions before testing clicks. Measure relative X/Y movement at the intended tracking speed, save calibration for the iPhone in portrait, and test tap and drag repeatability. If direct position reports are ignored, implement a calibrated corner approach using bounded unpressed steps before measured offsets, and enable it only after the same repeatability test. If neither route is repeatable, report the failed positioning stage and retain the verified wheel functions.
- [ ] Run all tests, then verify gestures on the iPhone. Use Safari content with a visible response to finger swipes in each direction. Run each direction through Button 1 or 2 by changing its binding. Verify one saved tap from three starting positions, a curved recording, and a slow recording. Compare the visible outcome with the finger baseline. Run stop during drag, disconnect and reconnect with no stale input. If the app interprets pointer drag differently, record that distinction for that app.
- [ ] Commit the gesture extension and device evidence if Git is available.

### Task 6: Reproducible handoff

**Files:** `README.md`, `config.example.json`, `docs/device-test-checklist.md`.

**Interfaces:** Supports clean PowerShell setup, `probe`, `wheel-test`, `run --dry-run --config`, live `run --config`, and the `unittest` command.

- [ ] Write exact bootstrap, commands, focus and stop behavior, optional standard mouse baseline, AssistiveTouch setup, manual checklist and app compatibility guidance. Include `Radio off`, `peripheral role unsupported`, `DisabledByPolicy` or access errors, advertising without all data, no discovery, no pairing, pair with no subscription, successful notification without effect, and missed positioning as separate troubleshooting entries. Include a short note mapping buttons to GPIO and the tested reports to a future BLE HID peripheral.
- [ ] Follow the written commands from a clean environment, including `& .\.venv\Scripts\python.exe -m unittest discover -s tests -v` and a dry run. Keep a stage-by-stage result table with observed evidence, pending device checks, and the exact blocker if any. Use one of `Demonstrated on actual devices`, `Ready for manual device testing`, or `Blocked` for each feature with different evidence.
- [ ] Commit the finished handoff if Git is available.
