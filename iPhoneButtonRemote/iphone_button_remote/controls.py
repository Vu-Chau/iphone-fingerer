from .actions import ActionRunner, Calibration, compile_action
from .config import Action, Config


BUTTON_IDS = (1, 2)


class RemoteInputs:
    """Accept button edges and wheel notches independently of the input device."""

    def __init__(self, transport, runner: ActionRunner, config: Config, calibration: Calibration | None) -> None:
        self.config = config
        self.position_verified = False
        self._transport = transport
        self._runner = runner
        self._calibration = calibration
        self._pressed: set[int] = set()
        self._active_button: int | None = None

    def action_for(self, button_id: int) -> Action:
        if button_id not in BUTTON_IDS:
            raise ValueError(f"Unknown remote button {button_id}")
        return self.config.button1 if button_id == 1 else self.config.button2

    def press(self, button_id: int) -> bool:
        action = self.action_for(button_id)
        if button_id in self._pressed:
            return False
        self._pressed.add(button_id)
        if self._active_button is not None:
            self.stop()

        sequence = compile_action(action, self.config, self._calibration)
        if any(not self._transport.supports(item.report.id) for item in sequence):
            raise ValueError("Required iPhone report subscription is missing")
        is_wheel_binding = action.kind.startswith("wheel_")
        if not is_wheel_binding and not self.position_verified:
            raise ValueError("Check pointer positioning before enabling taps or swipes")
        repeat = None
        if is_wheel_binding and self.config.repeat_enabled:
            repeat = self.config.repeat_delay_ms, self.config.repeat_interval_ms
        if not self._runner.start(sequence, repeat=repeat):
            return False
        self._active_button = button_id
        return True

    def release(self, button_id: int) -> None:
        self._pressed.discard(button_id)
        if button_id == self._active_button:
            self._runner.stop_repeat()
            self._active_button = None

    def turn_wheel(self, notches: float) -> bool:
        """Positive notches scroll toward the start of a page."""
        if self._calibration is None:
            raise ValueError("Calibrate pointer movement before using live wheel")
        if not self.position_verified:
            raise ValueError("Check pointer positioning before using live wheel")
        if not all(map(self._transport.supports, (1, 2))):
            raise ValueError("Required iPhone report subscription is missing")
        return self._runner.feed_wheel(notches, self._calibration)

    def stop(self, *, suppress_wheel_tail: bool = False) -> None:
        self._runner.stop(suppress_wheel_tail=suppress_wheel_tail)
        self._active_button = None

    def reset_buttons(self) -> None:
        self._pressed.clear()
        self._active_button = None
