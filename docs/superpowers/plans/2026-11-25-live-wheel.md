# Live Wheel Scrolling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal** Give the Windows prototype a live mouse wheel that nudges Safari precisely at low speed, follows quick turns, and allows a fast release to coast on the iPhone.

**Architecture** A small wheel accumulator converts signed, timed deltas to bounded relative movement. `ActionRunner` owns the resulting drag from pointer placement through release and serializes it with button actions on the current connection. The focused Tkinter window forwards wheel events while live wheel is enabled.

**Tech stack** Python 3.11+, Tkinter, asyncio, unittest, and the existing Windows PyWinRT HID transport.

**Spec** [Live wheel scrolling for iPhoneButtonRemote](../specs/2026-11-25-live-wheel-design.md)

## Global constraints

- Use the existing absolute-position and relative-drag reports and the existing pairing and calibration checks. Keep the HID service and config schemas intact.
- Use vertical wheel input from the focused Windows prototype, with **Live wheel** off at launch. Preserve the behavior of the existing button bindings and setup widgets.
- Release before repositioning and stay within the content area. iOS supplies any coasting after release. Check visible results on the phone.
- Work on `feature/live-wheel`. Run Python commands from `iPhoneButtonRemote` with the existing venv and stage each task's listed files from the repository root.
- The baseline is 28 passing unit tests and a passing binding dry run. On this Windows host both stalled in the restricted sandbox and ran normally with local loopback available.

## File map

- `iPhoneButtonRemote/iphone_button_remote/live_wheel.py` owns wheel delta shaping and release timing. `iPhoneButtonRemote/tests/test_live_wheel.py` tests it with fixed timestamps.
- `iPhoneButtonRemote/iphone_button_remote/actions.py` owns placement, relative drag, and release within the existing runner. Extend `iPhoneButtonRemote/tests/test_actions.py` for report ordering and cancellation.
- `iPhoneButtonRemote/iphone_button_remote/ui.py` owns opt-in and input routing. `iPhoneButtonRemote/iphone_button_remote/__main__.py` passes the existing log sink through. The app `README.md` and `docs/device-test-checklist.md` carry controls and evidence.

## Review focus

- High-resolution and zero deltas preserve fractions and skip empty presses. Task 1 tests fractional and zero deltas.
- An opposite delta during an in-flight Bluetooth send drops queued old-direction motion. Task 2 tests the next movement after an in-flight report.
- A preset arriving during a wheel drag waits for release. Later wheel events during the preset have no delayed effect. Task 2 tests this handoff.
- Residual deltas after Stop stay suppressed until the wheel goes quiet. Task 2 tests the tail of a spin.
- A disconnect between press and release clears pending work before the new connection can send. Task 2 tests two connection IDs.

---

### Task 1 — Convert wheel deltas into small steps and faster motion

**Files** Create `iPhoneButtonRemote/iphone_button_remote/live_wheel.py` and `iPhoneButtonRemote/tests/test_live_wheel.py`.

**Interface** `WheelMotion()` exposes `push(delta: int, now: float) -> None`, `take_step(limit: int) -> int`, `pending_counts: float`, and `idle_at: float`. Timestamps are monotonic seconds. `take_step` uses up to `limit` whole counts in the pending direction and preserves the unused fraction. Create a fresh instance for each input burst.

- [ ] **Write failing `WheelMotionTests` using these assertions.** `test_small_deltas_accumulate` checks that zero leaves no pending movement and ten deltas of `+1` at 20 ms intervals yield one positive count, with no whole count left after `take_step(32)`. `test_quick_turn_builds_more_motion_and_releases_sooner` checks `+120` at `10.0` produces `14` counts, then a second `+120` at `10.02` produces `35` counts and a deadline close to `10.10`. `test_pending_motion_is_bounded_and_cleared_on_reverse` checks a large positive delta caps at `60`, `take_step(7)` emits `7`, and an immediate `-120` replaces positive pending motion with `-14`.
- [ ] **Check red.** Run `& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_live_wheel.py -v`. Expect the missing module or interface to fail.
- [ ] **Implement `WheelMotion`.** Divide the magnitude of the Windows delta by `120`. Estimate notches per second from the interval since the last matching event, with a 20 ms minimum interval and 180 ms for the first event or a new direction. Multiply notches by `14` counts and a gain of `clamp(notches_per_second / 10, 1, 2.5)`. Limit signed pending motion to `±60` counts. Clear residual motion on reversal or an expired burst. Set `idle_at` to the event time plus `80` ms when gain exceeds `1.4`, otherwise `180` ms. The numbers are initial tuning values. [Windows wheel delta conventions](https://learn.microsoft.com/en-us/windows/win32/learnwin32/other-mouse-operations)
- [ ] **Check green.** Repeat the focused command and require zero failures.
- [ ] **Commit** the two files as `Shape live wheel movement from timed deltas`.

### Task 2 — Send one session-bound drag per turn

**Files** Modify `iPhoneButtonRemote/iphone_button_remote/actions.py:95` and `iPhoneButtonRemote/tests/test_actions.py:9`.

**Interfaces** Consume `WheelMotion`, `Calibration`, `Point`, and the existing `position_report` and `mouse_report`. Extend `ActionRunner.__init__(transport, on_session=lambda _: None, *, log=print)` and `stop(*, suppress_wheel_tail: bool = False) -> None`. Add `feed_wheel(delta: int, calibration: Calibration) -> bool` and `cancel_live_wheel() -> None`. `feed_wheel` returns true for input admitted into the live drag. `cancel_live_wheel` only stops a live drag.

- [ ] **Write failing runner tests.** Extend `FakeTransport` with `supports` and gate selected sends with `asyncio.Event` and explicit timeouts. Use `Calibration(400, 400)` for these report assertions.
  - `test_live_wheel_single_drag_releases_at_idle` checks two same-direction deltas inside the idle window yield two initial positions, one press, positive relative motion, and one neutral release as the final report.
  - `test_live_wheel_requires_whole_movement` checks zero and an isolated `+1` send no press.
  - `test_live_wheel_reverse_discards_queued_movement` gates a positive send, queues more positive input, reverses, and checks that the next movement has negative Y.
  - `test_live_wheel_repositions_before_crossing_margin` drives sustained input in both directions. Decode each absolute Y and relative step. Confirm they stay within `.22` to `.78` within one count of calibration quantization, with release and two pointer-only positions before each re-press.
  - `test_preset_waits_for_live_wheel_release` gates an active wheel send, starts a preset, and checks neutral release precedes the first preset report. Wheel input returns false during the preset and emits no deferred drag. `cancel_live_wheel()` leaves that preset running.
  - `test_live_wheel_stop_suppresses_current_spin` feeds more deltas before the full idle interval, checks that they return false, then checks a new delta after a full gap can start a drag.
  - `test_live_wheel_send_failure_tries_neutral_before_new_action` fails a held movement and its cleanup. Verify the original session got a neutral attempt and a preset can only send its first report after a successful neutral retry.
  - `test_live_wheel_disconnect_drops_pending_movement` disconnects session `1` while a press is in flight and reconnects as `2`. Verify no reports are sent to session `2` until fresh wheel input is received.
- [ ] **Check red.** Run `& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_actions.py -v`. Expect the new wheel tests to fail on the missing runner methods while existing tests still pass.
- [ ] **Integrate the drag into `ActionRunner`'s task ownership.** Route through `_send_at` for current-session and stop checks. Only admit wheel input when reports `1` and `2` are subscribed, vertical calibration gives at least one travel count between the margins, and no button/position action owns the runner. One live task holds a `WheelMotion` instance. A new turn after its deadline queues behind the old task's release. Preserve one sender and existing preset start/stop ordering. Stop with `suppress_wheel_tail=True` keeps ignoring deltas until there has been a quiet interval of the same length as the stopped burst's release interval. A session change clears the stream and its suppression state.
- [ ] **Implement anchored movement inside the live task.** Place at `Point(.50, .22)` for positive movement or `Point(.50, .78)` for negative. Send a nearby point at `x=.48`, `y` offset `.02` toward center, then the anchor 20 ms later. Allow at least 30 ms to settle before press, and 20 ms before the first drag movement. Only press if a whole count of fresh movement is still available. Cap each movement at 32 counts and the estimated remaining travel, using the calibrated vertical range and signed steps actually sent. Send movement reports at least 20 ms apart without catch-up sends after a Bluetooth stall. At a margin, release and re-center if fresh input still points past that margin. Recheck freshness and direction before pressing again. At idle or stop, drop remaining motion and send a neutral release in the original session if the drag may still be held. On a failed send, stop the burst and attempt that release as applicable. If the release fails on a still-active session, require a successful neutral send on that session before another action can move or press. Log re-centers, releases, and any failed cleanup through `log`.
- [ ] **Check green.** Repeat the focused command, then run `& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -v`. Require zero failures in both.
- [ ] **Commit** the two files as `Stream and release session-bound live wheel drags`.

### Task 3 — Wire the Windows controls and test the feel in Safari

**Files** Modify `iPhoneButtonRemote/iphone_button_remote/ui.py:46`, `iPhoneButtonRemote/iphone_button_remote/__main__.py:101`, `iPhoneButtonRemote/README.md`, and `iPhoneButtonRemote/docs/device-test-checklist.md`.

**Interfaces** Consume `ActionRunner.feed_wheel`, `cancel_live_wheel`, and `stop(suppress_wheel_tail=True)`. Extend `show_controls(transport, config, path, calibration, *, dry_run: bool, log=print) -> None` and pass the CLI's `log` through in both modes.

- [ ] **Run the dry-run smoke check against the existing window.** Launch `& .\.venv\Scripts\python.exe -B -m iphone_button_remote run --dry-run --config .\config.example.json`. Use a wheel notch with the window focused and confirm this baseline lacks the toggle and emits no drag reports.
- [ ] **Add the focused input route.** Bind `<MouseWheel>` on the prototype window and pass `event.delta` through unchanged to the runner. Exclude text fields, comboboxes and their popdowns so they keep processing their own wheel events. Check for actual focus, **Live wheel**, position verification, calibration, both subscriptions, no active recording, and no position-check mode before forwarding. Use the existing status line for missing prerequisites. When disabling live wheel, unchecking verification, entering position-check mode, or starting a recording, cancel just the live drag immediately. Keep the existing focus-loss and close paths, and pass `suppress_wheel_tail=True` from the Stop button and Escape. Reset verification on session changes as before. [Tk event bindings](https://www.tcl-lang.org/man/tcl/TkCmd/bind.html)
- [ ] **Repeat the dry-run smoke check with the new control.** Confirm the wheel generates no reports with live wheel off, from a configuration widget, while checking position or recording, or after moving focus away. Enable live wheel and check absolute placement, relative movement and release in the log. Start a drag and check that switching off live wheel or focus loss causes release. Run the full unittest command from Task 2 and require zero failures.
- [ ] **Run the first phone test as soon as the dry run works.** Operate the app on Windows with the existing profile and calibration. Use `run --iphone-compat --calibration 400 400 --config .\config.iphone.local.json --log-file .\.venv\live-wheel-test.log` with the same interpreter. Have the user open a long Safari article midway down and describe the page. Test one notch, slow consecutive notches and stop, fast spin and release, then reverse during a drag and during coast. Compare the phone response with the local log. Adjust the initial gain or idle timings only as needed and rerun related tests after tuning. If the three acceptance behaviors remain inconsistent, record the visible behavior and return for a design decision.
- [ ] **Check sustained scrolling and handoff.** Scroll long enough to re-center in both directions with Safari still open. Use a preset immediately afterward. Stop, reconnect with the lid open, reverify positioning, and try a fresh turn. If practical, check one other scrollable app. Record any pending device test separately from what was observed.
- [ ] **Document and commit.** Update the README with opt-in and existing verification steps, and add separate Windows and iPhone observations to the device checklist. Stage the four changed files and commit `Enable live wheel scrolling in the Windows prototype`. If hardware tuning changed earlier task files, stage and commit those separately as `Tune live wheel response on the test iPhone` after verification.
