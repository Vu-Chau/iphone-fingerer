# iPhoneButtonRemote

Use two Windows buttons and a virtual or physical mouse wheel to test a future Bluetooth remote on an iPhone. Either button can be bound to wheel scrolling, a directional swipe, a saved tap, or a swipe you draw on Windows. The iPhone receives Bluetooth mouse input through AssistiveTouch.

**Device status.** The iPhone paired with the composite profile. Both vertical swipe buttons moved a Safari article, and a recorded diagonal swipe replayed from its assigned button. Direct Bluetooth wheel counts produced no visible change in Safari. See the [device checklist and observed results](docs/device-test-checklist.md).

## PowerShell setup

From this project folder in an ordinary Windows PowerShell window:

```powershell
Set-Location 'C:\CodeProject\iphone-fingering\iPhoneButtonRemote'
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-win.txt
.\.venv\Scripts\python.exe -m iphone_button_remote probe
```

An existing project virtual environment can run the last command directly. If the `py` launcher is unavailable, run the same `-m venv .venv` command with the path to the installed native Windows CPython executable. The verified install used CPython 3.15 x64 and PyWinRT 4.2.0. PyWinRT exposes the Windows Bluetooth APIs directly and this route uses the desktop Python already on the host. [PyWinRT installation](https://pywinrt.readthedocs.io/en/latest/installing/)

## First device test

1. Optionally pair a Bluetooth mouse first and see whether Safari reacts to its wheel and drag. Disconnect the baseline mouse before testing this prototype.
2. Start `.\.venv\Scripts\python.exe -u -m iphone_button_remote wheel-test`. Wait for Windows to report that connectable advertising started.
3. On iPhone, open **Settings > Accessibility > Touch > AssistiveTouch**. Turn it on. Under **Devices > Bluetooth Devices**, select the entry for the Windows computer and confirm any pairing prompt.
4. Open a long page in Safari and scroll to somewhere in the middle. Focus the Windows console and tap **1** once, then **2** once. Record both visible directions, along with the Windows subscription and report logs. Press **Esc** to stop and exit.

The phone chooses the advertised display name. An encrypted read or write can prompt Windows-managed pairing. The program does not set a PIN or store Bluetooth keys. A notification result shows what Windows reported for that subscriber. Visible movement on the phone is the input test. [Apple pairing steps](https://support.apple.com/en-au/111775)

If the phone subscribes and Windows reports success but `x` and `y` move no pointer, stop the test and forget the laptop on the iPhone so it can read the changed HID profile. Restart with `wheel-test --boot-mouse`, then pair through AssistiveTouch. Try `x`, then `b` to explicitly test the Boot Mouse report when subscribed. Record any `Protocol Mode`, `Boot Mouse subscriptions`, and movement results. Boot Mouse carries button and pointer movement data. The wheel still needs Report Protocol.

If the phone uses Report Protocol and still shows no movement, try the composite profile. Forget the existing laptop pairing before switching profiles, then run `.\.venv\Scripts\python.exe -u -m iphone_button_remote wheel-test --iphone-compat` and pair through AssistiveTouch. Press `p` twice to test absolute positioning without clicking, then `x` and `1` for relative motion and wheel input. Paste the `Absolute pointer (Report 2)` and `Relative mouse (Report 3)` lines and note which keys visibly worked. This test includes keyboard and consumer reports in its descriptor but the controls send only pointer input. The composite descriptor is derived from YueChen's MIT-licensed iPhone Use. [License](LICENSE-iPhoneUse) · [Upstream descriptor](https://github.com/YueChen-C/iPhone-use/blob/main/Sources/iPhoneUse/Bluetooth/HIDReports.swift)

Add `--window` for clickable diagnostics and `--log-file .\wheel-test.log` to save Windows report results. With the composite profile, **Relative drag up** (`d`) moves the pointer with the mouse button held and **Absolute drag up** (`a`) holds the button while sending screen positions. Both start near the lower middle of the screen. Compare with a finger swipe in the same content. **Scroll up** and **Scroll down** send wheel counts, and `--wheel-amount 6` makes the test motion larger.

## Bind the two buttons

```powershell
if (-not (Test-Path .\config.local.json)) {
    Copy-Item .\config.example.json .\config.local.json
}
.\.venv\Scripts\python.exe -m iphone_button_remote run --dry-run
.\.venv\Scripts\python.exe -m iphone_button_remote run --dry-run --check-binding 1
```

The first command opens the controls and prints reports to the console. The second prints a binding without a window. Omit `--dry-run` to connect the controls to an iPhone.

- Choose Button **1** or **2** in setup. Choose a direction and click **Bind preset**.
- For **Saved tap**, click the target location in the portrait drawing area.
- For **Recorded swipe**, draw the path in that area, beginning at the intended start. Mouse-down starts recording and mouse-up saves it with its timings. The selected button runs the recorded swipe when pressed.
- The application saves bindings to `config.local.json`. Edit that file while the application is closed to change `wheel_amount`, `invert_wheel`, repeat timing, or swipe distance and duration. `--config` selects a different file. Hold-to-repeat is available for wheel bindings only.
- With the window focused, use **1**, **2**, or the onscreen buttons to run a binding. **Esc**, **Stop**, and focus loss stop pending work. The app attempts to release a held button on the original connection.

## Experimental gestures on the phone

The composite profile worked for both vertical swipe bindings on the tested iPhone. To open it with a separate local configuration, run:

```powershell
.\.venv\Scripts\python.exe -u -m iphone_button_remote run --iphone-compat --calibration 400 400 --config .\config.iphone.local.json
```

For a new configuration, Button 1 starts as Swipe up and Button 2 as Swipe down. The app moves to the saved start using absolute positioning, then drags using relative movement. After a directional swipe, it releases the button, moves to a nearby point, then returns to the exact starting point. Sending two different coordinates avoids repeating the absolute position from before the drag.

Under **Preset swipe settings**, enter **Length (%)** and **Duration (ms)**, then click **Apply**. Length is the intended fraction of the screen dimension along the swipe direction. A shorter duration makes the same swipe faster. Both buttons use these settings for directional presets. Recorded swipes retain the path and timing you drew.

After confirming pointer positioning, tick **Enable taps and swipes after checking**. Keep the existing pairing when switching from the composite diagnostic to these controls. Use the same portrait orientation and pointer sensitivity for recorded paths.

### Live wheel

Turn off **Check position without clicking** after confirming the pointer, then enable **Live wheel** in the **Virtual wheel** panel. Drag the ridged wheel up or down. Use **Step up** or **Step down** for one notch, or focus the wheel and press the up or down arrow. A physical mouse wheel also works over the main controls or the drawing area while the Windows app is focused.

Wheel up moves toward the start of the page and wheel down moves toward the end. The app sends relative drags between points inside the screen. Slow turns request smaller movements, while fast turns request larger movements and a quicker release so the phone can coast if the app supports it.

Live wheel starts off in each new window. After reconnecting, check pointer positioning again. Use **Stop (Esc)** to release the drag and ignore the tail of a wheel spin. Use **Live wheel** in the dry-run window to inspect the same reports locally.

### Mapping remote hardware

The on-screen buttons and keyboard keys call `RemoteInputs.press(button_id)` and `RemoteInputs.release(button_id)`. A hardware input source can send the same debounced press and release events with IDs `1` and `2` for the two existing bindings. A repeated press while a button is held is ignored.

Both wheels call `RemoteInputs.turn_wheel(notches)`. An encoder can report `+1` per detent toward the start of the page and `-1` toward the end. Deliver turns as they happen so their timing carries the user's speed. The existing action runner applies the bindings and converts wheel input into drags. If the remote later runs on a standalone Bluetooth microcontroller, the same input events and gesture behavior can guide its firmware.

### Alternate positioning profile

If comparing the basic absolute-positioning profile, stop the app and forget the existing pairing before changing the report map. The phone may cache the old service. Use the AssistiveTouch device entry, or the device's information button under **Settings > Bluetooth** if it also appears there. Remove the old pairing on Windows if needed, then pair again through AssistiveTouch.

```powershell
.\.venv\Scripts\python.exe -u -m iphone_button_remote run --experimental-positioning
```

Turn on **Check position without clicking**. Click three spaced points in the drawing area, and compare each pointer position on the iPhone. Keep the iPhone in portrait. Enable taps and swipes only if those checks land correctly. Try a saved tap on a harmless target from three different pointer starts.

To measure relative movement for swipes, exit the controls and use the **x** and **y** keys in `wheel-test`. They send +40 counts horizontally or vertically. Measure the movement as a fraction of the full screen width or height, starting away from edges. Divide 40 by each observed fraction and repeat for a consistent estimate at the same iPhone tracking setting. Re-pair when switching report profiles. Pass the resulting counts to the experimental command:

```powershell
.\.venv\Scripts\python.exe -u -m iphone_button_remote run --experimental-positioning --calibration 400 600
```

`400 600` are examples. Use the measured values from your phone. Confirm that pointer dragging triggers the same app behavior as a real swipe in each direction. Record the outcome separately for each app. A saved tap addresses a position, so check that the intended control is still at that position. The prototype currently uses direct positioning for the start of a tap or a swipe. Calibrated movement from a corner is a fallback to evaluate if direct positioning fails the phone test.

## Troubleshooting by stage

| Observation | Next check |
|---|---|
| WinRT imports fail | Use native Windows CPython and install the pinned wheels in the project venv. |
| Adapter unavailable or radio off | Check **Settings > Bluetooth & devices** and Device Manager. Confirm the terminal session can access the radio. |
| Peripheral role is false | Check the manufacturer's driver and adapter support. A Bluetooth version label cannot establish the peripheral role. |
| Advertising denied for HID and custom GATT | Use the current project code. On the test laptop, Windows rejected Python-backed static GATT buffers, and native Windows buffers resolved the same `0x80070005` result. If the current code still fails, compare with Bluetooth LE Explorer's Virtual Peripheral mode and check Windows advertising policy or driver behavior. [Windows Bluetooth policy](https://learn.microsoft.com/en-us/windows/client-management/mdm/policy-csp-bluetooth) · [Microsoft Bluetooth LE sample and Explorer links](https://learn.microsoft.com/en-us/samples/microsoft/windows-universal-samples/bluetoothle/) |
| Started with incomplete advertisement data | Try actual AssistiveTouch discovery and log the outcome separately. Also check for other services advertising at the same time. |
| Phone sees the PC but pairing fails | Verify the device was selected through AssistiveTouch. Clear a stale pairing and retry if the report map changed. |
| Paired but no wheel subscription | Check the log for Report 1 and confirm the iPhone is using the report-protocol mouse characteristics. |
| Report says success but Safari stays still | Try a known scrollable page and compare with the optional baseline mouse. Note whether the pointer appears and whether both signs behave the same. |
| Gesture misses the target | Recheck portrait orientation, pointer positioning, tracking speed, and measured calibration before attempting another tap or drag. |
| iPhone input stalls after closing the laptop lid | Close the remote and disconnect its AssistiveTouch device before closing the lid. For a controlled reconnect test with the laptop open, `run --iphone-mouse-only` offers the same pointer reports without the keyboard and media channels. Switching profiles requires a fresh pairing. Pass `--log-file` to record timestamps for connection and input events. |

If Windows cannot provide connectable advertising, a second Windows machine with a verified peripheral-capable path is a software-first comparison. If one is available, a standard Bluetooth mouse can validate the phone's pointer behavior while the Windows path is investigated. A BLE HID microcontroller would bypass that Windows peripheral dependency. Its GPIO inputs could invoke the same tested report sequences for wheel movement, button state, and pointer motion, with separate per-device verification of coordinates.

## Automated checks

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m iphone_button_remote run --dry-run --config .\config.example.json --check-binding 2
```

The transport is based on the public Windows GATT APIs and Bluetooth HID service documentation. The primary mouse report map and Windows implementation were written for this prototype. The Windows reference implementation was inspected for encryption, report reference, and protocol behavior. It serves Report Protocol by default. Boot Mouse has no wheel field. The full profile also specifies a Battery Service and Device Information Service with PnP ID. The prototype omits its own Battery Service, and Windows reserves Device Information Service, so availability of a suitable PnP ID is unverified. [Microsoft GATT API](https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/gatt-server) · [Bluetooth HID over GATT](https://www.bluetooth.com/specifications/specs/hid-over-gatt-profile-hogp/) · [Reference source](https://github.com/Heresyouyou/Windows_iPhone_touch)
