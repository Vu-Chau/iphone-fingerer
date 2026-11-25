import math


SLOW_RELEASE_S = 0.180
FAST_RELEASE_S = 0.080


class WheelMotion:
    def __init__(self) -> None:
        self.pending_counts = 0.0
        self.idle_at = -math.inf
        self.release_interval = SLOW_RELEASE_S
        self.last_input_at = -math.inf
        self._direction = 0

    def push(self, delta: int, now: float) -> None:
        if not delta:
            return
        direction = 1 if delta > 0 else -1
        if direction == self._direction and now < self.idle_at:
            interval = max(now - self.last_input_at, 0.020)
        else:
            interval = SLOW_RELEASE_S
            self.pending_counts = 0.0

        notches = abs(delta) / 120
        gain = min(2.5, max(1.0, notches / interval / 10))
        self.pending_counts = max(-60.0, min(60.0, self.pending_counts + direction * 14 * notches * gain))
        self.release_interval = FAST_RELEASE_S if gain > 1.4 else SLOW_RELEASE_S
        self.idle_at = now + self.release_interval
        self.last_input_at = now
        self._direction = direction

    def take_step(self, limit: int) -> int:
        counts = max(-limit, min(limit, int(self.pending_counts)))
        self.pending_counts -= counts
        return counts
