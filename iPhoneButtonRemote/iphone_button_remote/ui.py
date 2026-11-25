import asyncio
from dataclasses import replace
import time
import tkinter as tk
from tkinter import ttk

from .actions import ActionRunner, TimedReport, compile_action
from .config import Action, PRESETS, Point, Sample, make_swipe, save_config
from .hid import position_report


LABELS = dict(zip(PRESETS, (
    "Scroll up", "Scroll down", "Swipe up", "Swipe down", "Swipe left", "Swipe right",
    "Saved tap", "Recorded swipe",
), strict=True))


async def show_wheel_test(controls, exercise, connected) -> None:
    root = tk.Tk()
    root.title("iPhoneButtonRemote Test")
    panel = ttk.Frame(root, padding=14)
    panel.grid()
    status = tk.StringVar()
    ttk.Label(panel, textvariable=status).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
    closed = False

    def close():
        nonlocal closed
        closed = True

    for index, (key, label) in enumerate(controls.items()):
        button = ttk.Button(panel, text=label, command=lambda key=key: exercise(key))
        button.grid(row=1 + index // 2, column=index % 2, padx=4, pady=3, sticky="ew")
        root.bind(f"<KeyPress-{key}>", lambda _, key=key: exercise(key))
    root.bind("<Escape>", lambda _: close())
    root.protocol("WM_DELETE_WINDOW", close)
    try:
        while not closed:
            status.set("Mouse reports subscribed" if connected() else "Connect the iPhone through AssistiveTouch")
            root.update()
            await asyncio.sleep(.025)
    finally:
        root.destroy()


async def show_controls(transport, config, path, calibration, *, dry_run: bool, log=print) -> None:
    root = tk.Tk()
    root.title("iPhoneButtonRemote")
    panel = ttk.Frame(root, padding=12)
    panel.grid(sticky="nsew")
    text = tk.StringVar()
    verified = tk.BooleanVar(value=dry_run)
    live_wheel = tk.BooleanVar(value=False)

    def session_changed(session):
        verified.set(dry_run)
        text.set("Dry run" if dry_run else "Mouse reports subscribed" if session else "Pair in AssistiveTouch")

    session_changed(transport.session_id)
    runner = ActionRunner(transport, session_changed, log=log)
    active_button = None
    keys_held = set()
    closed = False
    recording = []
    started_at = None

    def action_for(number):
        return config.button1 if number == "1" else config.button2

    def press(number):
        nonlocal active_button
        if number in keys_held:
            return
        keys_held.add(number)
        if active_button is not None:
            runner.stop()
            active_button = None
        action = action_for(number)
        try:
            sequence = compile_action(action, config, calibration)
            if any(not transport.supports(item.report.id) for item in sequence):
                text.set("Required iPhone report subscription is missing")
                return
            if not action.kind.startswith("wheel_") and not verified.get():
                text.set("Check pointer positioning before enabling taps or swipes")
                return
            repeat = None
            if action.kind.startswith("wheel_") and config.repeat_enabled:
                repeat = config.repeat_delay_ms, config.repeat_interval_ms
            if runner.start(sequence, repeat=repeat):
                active_button = number
                text.set(f"Button {number}: {LABELS[action.kind]}")
            else:
                text.set("No subscriber or action still stopping")
        except ValueError as error:
            text.set(str(error))

    def release(number):
        nonlocal active_button
        keys_held.discard(number)
        if number == active_button:
            action = action_for(number)
            if action.kind.startswith("wheel_") and config.repeat_enabled:
                runner.stop_repeat()
            active_button = None

    def stop(*, suppress_wheel_tail=False):
        nonlocal active_button, started_at
        runner.stop(suppress_wheel_tail=suppress_wheel_tail)
        active_button = None
        started_at = None
        recording.clear()
        text.set("Stopped")

    def close():
        nonlocal closed
        stop()
        closed = True

    def focus_check():
        if root.focus_displayof() is None:
            stop()

    def key_press(event, number):
        if event.widget not in (length_input, duration_input):
            press(number)

    def wheel(event):
        if not live_wheel.get() or verify_mode.get() or started_at is not None:
            return
        try:
            focus = root.focus_displayof()
            target = root.winfo_containing(event.x_root, event.y_root)
        except KeyError:
            return  # A native combobox popdown is handled by Tk.
        if focus is None or focus.winfo_toplevel() != root:
            return
        if any(widget is not None and widget.winfo_class() in ("Entry", "TEntry", "TCombobox")
               for widget in (event.widget, focus, target)):
            return
        if calibration is None:
            text.set("Calibrate pointer movement before using live wheel")
        elif not verified.get():
            text.set("Check pointer positioning before using live wheel")
        elif not all(map(transport.supports, (1, 2))):
            text.set("Required iPhone report subscription is missing")
        elif runner.feed_wheel(event.delta, calibration):
            text.set("Live wheel")
        return "break"

    labels = {number: tk.StringVar() for number in ("1", "2")}
    for column, number in enumerate(labels):
        control = ttk.Button(panel, textvariable=labels[number])
        control.grid(row=0, column=column, padx=3, pady=4, sticky="ew")
        control.bind("<ButtonPress-1>", lambda _, number=number: press(number))
        control.bind("<ButtonRelease-1>", lambda _, number=number: release(number))
        root.bind(f"<KeyPress-{number}>", lambda event, number=number: key_press(event, number))
        root.bind(f"<KeyRelease-{number}>", lambda _, number=number: release(number))
    ttk.Button(panel, text="Stop (Esc)", command=lambda: stop(suppress_wheel_tail=True)).grid(row=0, column=2, padx=3)

    setup = ttk.LabelFrame(panel, text="Button setup", padding=8)
    setup.grid(row=1, column=0, columnspan=3, pady=8, sticky="ew")
    button = tk.StringVar(value="1")
    mode = tk.StringVar(value=LABELS[config.button1.kind])
    ttk.Label(setup, text="Button").grid(row=0, column=0, sticky="w")
    binding = ttk.Combobox(setup, state="readonly", values=("1", "2"), textvariable=button, width=3)
    binding.grid(row=0, column=1, sticky="w")
    binding.bind("<<ComboboxSelected>>", lambda _: mode.set(LABELS[action_for(button.get()).kind]))
    ttk.Combobox(
        setup, state="readonly", values=tuple(LABELS.values()), textvariable=mode,
    ).grid(row=0, column=2, sticky="ew")
    surface = tk.Canvas(setup, width=150, height=267, background="#f1f3f5", highlightthickness=1)
    surface.grid(row=2, column=0, columnspan=3, pady=5)
    verify_mode = tk.BooleanVar(value=False)

    def update_labels():
        for number, label in labels.items():
            label.set(f"{number}: {LABELS[action_for(number).kind]}")

    def selected_kind():
        return next(kind for kind, label in LABELS.items() if label == mode.get())

    def save_settings(updated, confirmation):
        nonlocal config
        try:
            save_config(path, updated)
        except (OSError, ValueError) as error:
            text.set(str(error))
            return
        stop()
        config = updated
        text.set(confirmation)
        update_labels()

    def save(action):
        target = button.get()
        updated = replace(config, **{f"button{target}": action})
        save_settings(updated, f"Button {target} bound to {LABELS[action.kind]}")

    def bind_preset():
        kind = selected_kind()
        if kind in ("tap", "recorded_swipe"):
            text.set("Click a tap location or draw a swipe in the phone area")
        else:
            save(Action(kind))

    ttk.Button(setup, text="Bind preset", command=bind_preset).grid(row=1, column=2, sticky="e")
    ttk.Checkbutton(setup, text="Check position without clicking", variable=verify_mode,
                    command=lambda: verify_mode.get() and runner.cancel_live_wheel()).grid(
        row=3, column=0, columnspan=3, sticky="w",
    )
    ttk.Checkbutton(setup, text="Enable taps and swipes after checking", variable=verified,
                    command=lambda: not verified.get() and runner.cancel_live_wheel()).grid(
        row=4, column=0, columnspan=3, sticky="w",
    )

    swipe_settings = ttk.LabelFrame(panel, text="Preset swipe settings", padding=8)
    swipe_settings.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(0, 8))
    length = tk.StringVar(value=format(config.swipe_distance * 100, ".12g"))
    duration = tk.StringVar(value=str(config.swipe_duration_ms))
    ttk.Label(swipe_settings, text="Length (%)").grid(row=0, column=0, sticky="w")
    length_input = ttk.Entry(swipe_settings, textvariable=length, width=7)
    length_input.grid(row=1, column=0, padx=(0, 8), sticky="w")
    ttk.Label(swipe_settings, text="Duration (ms)").grid(row=0, column=1, sticky="w")
    duration_input = ttk.Entry(swipe_settings, textvariable=duration, width=9)
    duration_input.grid(row=1, column=1, padx=(0, 8), sticky="w")

    def apply_swipe_settings():
        try:
            percent = float(length.get())
            milliseconds = int(duration.get())
            if not 0 < percent <= 100 or not 25 <= milliseconds <= 10000:
                raise ValueError
        except ValueError:
            text.set("Use a length above 0% through 100% and a duration of 25 to 10000 ms.")
            return
        updated = replace(config, swipe_distance=percent / 100, swipe_duration_ms=milliseconds)
        save_settings(updated, f"Preset swipes saved at {percent:g}% and {milliseconds} ms")

    ttk.Button(swipe_settings, text="Apply", command=apply_swipe_settings).grid(row=1, column=2)
    ttk.Label(swipe_settings, text="Shorter duration is faster.").grid(row=2, column=0, columnspan=3, sticky="w")
    for entry in (length_input, duration_input):
        entry.bind("<Return>", lambda _: apply_swipe_settings())
    ttk.Checkbutton(panel, text="Live wheel", variable=live_wheel,
                    command=lambda: not live_wheel.get() and runner.cancel_live_wheel()).grid(
        row=3, column=0, columnspan=3, sticky="w", pady=(0, 4),
    )
    ttk.Label(panel, textvariable=text, wraplength=390).grid(row=4, column=0, columnspan=3, sticky="w")

    def point(event):
        x = min(1.0, max(0.0, event.x / (surface.winfo_width() - 1)))
        y = min(1.0, max(0.0, event.y / (surface.winfo_height() - 1)))
        return Point(x, y)

    def down(event):
        nonlocal started_at
        target = point(event)
        if verify_mode.get():
            if transport.supports(2) and runner.start((TimedReport(0, position_report(target)),)):
                text.set("Check the pointer moved to the matching spot on the phone")
            else:
                text.set("Position report unavailable or an action is still active")
            return
        if selected_kind() == "tap":
            save(Action("tap", (Sample(0, target),)))
            surface.delete("path")
            surface.create_oval(event.x - 3, event.y - 3, event.x + 3, event.y + 3, fill="#2458aa", tags="path")
        elif selected_kind() == "recorded_swipe":
            runner.cancel_live_wheel()
            started_at = time.monotonic()
            recording[:] = [Sample(0, target)]
            surface.delete("path")

    def drag(event):
        if started_at is None:
            return
        elapsed = round(1000 * (time.monotonic() - started_at))
        if len(recording) >= 499 or elapsed > 10000 or elapsed - recording[-1].at_ms < 20:
            return
        last = recording[-1].point
        recording.append(Sample(elapsed, point(event)))
        surface.create_line(last.x * (surface.winfo_width() - 1), last.y * (surface.winfo_height() - 1),
                            event.x, event.y, fill="#2458aa", width=2, tags="path")

    def up(event):
        nonlocal started_at
        if started_at is None:
            return
        elapsed = round(1000 * (time.monotonic() - started_at))
        started_at = None
        try:
            save(make_swipe((*recording, Sample(elapsed, point(event)))))
        except ValueError as error:
            text.set(str(error))
        finally:
            recording.clear()

    surface.bind("<ButtonPress-1>", down)
    surface.bind("<B1-Motion>", drag)
    surface.bind("<ButtonRelease-1>", up)
    root.bind("<MouseWheel>", wheel)
    root.bind("<Escape>", lambda _: stop(suppress_wheel_tail=True))
    root.bind("<FocusOut>", lambda _: root.after_idle(focus_check))
    root.protocol("WM_DELETE_WINDOW", close)
    update_labels()
    try:
        while not closed:
            root.update()
            await asyncio.sleep(.015)
    finally:
        await runner.close()
        root.destroy()
