# iPhoneButtonRemote Design

The prototype tests whether two physical buttons could control existing iPhone apps before the user buys or designs hardware. Windows supplies the two simulated buttons and advertises a Bluetooth Low Energy HID mouse. The iPhone uses AssistiveTouch. Safari is the first test surface.

## Controls and bindings

- Two focused Windows keys simulate the remote. Use `1` and `2` by default. Each button has one active binding at a time.
- Either button can run wheel up/down, swipe up/down/left/right, a saved tap, or a recorded swipe. Setup selects or records the action and assigns it to a button. Pressing that button runs its binding.
- Record a swipe by drawing on a Windows touch area representing the iPhone screen. Save the normalized positions and elapsed times from press through release. A recorded swipe starts from its saved location, independent of the pointer's starting position. A saved tap uses the same coordinate system. Use one fixed portrait orientation for the first tests.
- Wheel amount and direction inversion are configurable. Optional hold-to-repeat applies to wheel bindings, with configurable initial delay and interval. Directional swipe distance and duration are configurable. Saved taps and swipes run once per press.
- `Esc` stops current input immediately. Focus loss and disconnect also cancel pending work. Release a held mouse button if the original connection still permits it. Reconnect requires a fresh press. Dry run prints intended reports without opening a Bluetooth connection.

## Approaches

- **Direct positioning first.** After visible wheel scrolling, test HID coordinates for moving the pointer to a saved start or tap point. Use a button press, calibrated relative motion, and release for dragging. Probe the direct-positioning report independently on the phone. This is the proposed default for predictable starting positions.
- **Calibrated movement from a corner.** If iOS ignores direct positioning, test moving to a known corner, then using measured relative steps. This can add delay and depends on the iPhone tracking settings. Enable saved actions only after the chosen method passes a repeatability test on the phone.

## Feasibility and evidence

- Start with a diagnostic that checks Windows and runtime versions, adapter and radio, BLE peripheral capability, HID service creation, and connectable advertisement status. Compare a temporary custom service only if it helps isolate a HID service error.
- Then verify discovery, encrypted pairing, report subscription, per-client notification status, and visible movement separately. Safari wheel scrolling must be observed before testing the gesture extension. Log app results separately from Windows results.
- Test the four directions on Safari content that responds to the corresponding finger gesture. Verify a saved tap from three different pointer starts and replay a curved path and a slow path using only the assigned buttons. Check stop, focus loss, disconnect and reconnect. An existing Bluetooth mouse is optional for baseline comparisons.
- Aim for app-independent input. Each app's response to a mouse drag is a device test. Saved taps address positions, so the target must be at the saved spot when the action runs. The prototype uses public Bluetooth and accessibility behavior without jailbreak, private iOS APIs, or an iPhone companion app.
- Use Python with PyWinRT. Separate report encoding, action scheduling, and the Bluetooth transport. The action and report behavior validated here can guide a later microcontroller implementation with GPIO buttons. Firmware, hardware design, screen mirroring, remote desktop, accounts, and a polished UI are outside this project.
- Report whether behavior was demonstrated on the actual devices, is ready for manual testing, or is blocked by an identified capability or platform limitation. Document exact setup and recovery commands, tests executed, and any hardware checks still outstanding.
