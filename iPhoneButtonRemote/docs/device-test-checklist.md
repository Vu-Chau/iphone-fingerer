# Device test checklist

Record the Windows build, adapter and driver, iPhone model, iOS version, AssistiveTouch tracking settings, app, and orientation. Start in Safari with portrait orientation and a long page. Check each directional swipe against a real finger swipe on a page where the intended result is visible.

## Observed on 24 November 2026

| Stage | Result |
|---|---|
| Runtime and adapter | Windows 11 build 26200, native CPython 3.15 x64 and PyWinRT 4.2.0. The USB adapter was present and the radio was on. BLE and the peripheral role both reported true. |
| Service creation | Windows returned success for HID and a separate custom GATT service. Advertisement testing also created a complete mouse GATT database. |
| Connectable advertising | **Started.** Windows reports success for the capability probe, the wheel-test profile, and the extended gesture profile after replacing Python-backed GATT values with native Windows buffers. |
| Phone input | The iPhone discovered and paired. The initial profile reported successful notifications but showed no cursor movement. The Boot Mouse test found no Boot subscription. The user observed both absolute and relative pointer motion with the composite profile. Direct wheel counts produced no visible motion in Safari, and an absolute drag moved only the pointer. Positioning the pointer absolutely and dragging with relative movement moved the Safari page in both directions from the production buttons. |

Before the fix, the user reproduced `0x80070005` in their own PowerShell window. Microsoft's packaged Bluetooth LE Explorer accepted the same connectable advertising request, an unpackaged .NET comparison reached `Started`, and a test package with the Bluetooth capability still produced the Python error. A Python comparison isolated the difference. A service with no static value or a native `DataWriter` buffer reached `Started`. Python bytes assigned directly as a static value produced the access denial. The prototype now uses native buffers for characteristic values, report-reference descriptors, and notifications. It also waits for `Started` if Windows briefly reports `Aborted` with a success error code during startup.

## Edge gesture observed on 25 November 2026

Preset swipes are centered, so increasing **Length (%)** moves the starting point farther from the screen center. On the user's iPhone, **Swipe up** at 100% started at the bottom edge and returned to the Home Screen. This could become a dedicated Home action. A future live scrolling mode should start inside the content area so normal scrolling stays clear of system gesture edges. [Apple's iPhone gestures guide](https://support.apple.com/en-lb/guide/iphone/iphfdf164cac/ios)

## Software verification

- 27 automated checks passed on Windows, including pointer reset in every preset swipe direction, using the configured length and duration, release on cancellation, and cancellation across reconnect.
- A Windows UI smoke test saved new swipe settings, preserved the existing button bindings, and rejected an invalid duration.
- Both dry-run bindings printed their expected wheel reports. The dry-run window constructed and closed, and `pip check` reported no broken requirements.
- Device behavior remains pending for the absolute-positioning report and the calibrated relative movement that follows it. Corner-based positioning is deferred until there is evidence direct positioning fails on the phone.

## Lid-close and reconnect investigation

The user reported that the iPhone stopped responding or responded slowly after closing the laptop lid. The Windows lid-close action is Sleep on battery and on AC power. The existing log contained repeated keyboard LED write errors, with no mouse reports logged on the day of the investigation. The mouse-only diagnostic keeps both tested pointer report layouts and omits the unused keyboard and media channels. A deliberate reconnect comparison on the phone is pending.

## Live device checkpoints

- [ ] Probe shows advertising started or started with incomplete advertisement data. Record the exact status.
- [ ] iPhone discovers the PC through AssistiveTouch. Record displayed name.
- [ ] iPhone pairs. Record the prompt, result and whether the pairing persists after reconnect.
- [x] The composite profile has a relative mouse subscriber. Pointer movement follows both relative and absolute test motions.
- [ ] One press of each button gives one wheel action in both directions.
- [ ] Repeated presses and wheel hold-to-repeat work at the configured intervals.
- [ ] After enabling the extended service and re-pairing, Report 2 has a subscriber. Pointer-only checks reach three widely spaced targets.
- [ ] Saved tap hits a harmless target from three deliberately different pointer starts.
- [x] Both vertical swipe buttons move a long Safari article in the expected directions.
- [x] After Swipe up, Windows sent the release and two distinct absolute positions. The user saw the pointer return to the lower-middle starting point. The earlier single-position reset did not move the pointer back on this phone.
- [x] After Swipe down, the user saw the pointer return to the upper-middle starting point. The left and right reset sequences passed automated tests.
- [ ] Left and right swipes produce the expected behavior in a view with horizontal swipe navigation.
- [x] A recorded diagonal swipe ran directly from Button 1 and flicked Safari. The test recording lasted 32 ms.
- [ ] A curved swipe and a slow swipe run from their assigned buttons. Note saved start, end, timing and visible result.
- [ ] Stop and focus loss stop a held drag or wheel repeat. After a disconnect, reconnect and observe no stale action. A fresh press works.
- [ ] Repeat the gesture tests in a second app and record where pointer behavior differs from touch.

For each failing stage, record the last successful stage, exact Windows error or status, and visible phone behavior. Use `Demonstrated on actual devices`, `Ready for manual device testing`, or `Blocked` for the final feature status.

## Live wheel checkpoints

- [x] Windows dry run emitted two absolute positions, one button press, a small relative step, and a neutral release for one positive notch. It ignored wheel input when disabled, when editing a setting, while checking position or recording, and while another window was focused. Turning off the toggle during a drag released the button.
- [x] On 25 November 2026, the iPhone subscribed to both pointer reports. A single wheel-down notch sent two pointer positions, a press, one `dy=-14` movement with the button held, and a release. Windows reported `SUCCESS` for all five notifications. Visible Safari movement is pending.
- [ ] In the middle of a long Safari article, check that one notch makes a small visible move and several slow notches stop promptly when the wheel stops.
- [ ] Spin quickly and pause. Check for visible coast, then reverse during a drag and again during coast.
- [ ] Keep turning in each direction through a pointer re-center. Confirm that scrolling continues and Safari stays open.
- [ ] Run a preset after live scrolling, then reconnect with the lid open and confirm a fresh turn works after position verification.
