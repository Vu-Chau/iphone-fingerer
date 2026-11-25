import asyncio
from dataclasses import dataclass
import math

from .config import Action, Config, Point, Sample
from .hid import Report, absolute_pointer_report, mouse_report, position_report


@dataclass(frozen=True, slots=True)
class TimedReport:
    at_ms: int
    report: Report


@dataclass(frozen=True, slots=True)
class Calibration:
    counts_x: float
    counts_y: float

    def __post_init__(self):
        if any(not 0 < value <= 32767 for value in (self.counts_x, self.counts_y)):
            raise ValueError("Calibration counts must be greater than 0 and at most 32767")


def compile_action(
    action: Action, config: Config, calibration: Calibration | None, *, absolute_drag: bool = False,
) -> tuple[TimedReport, ...]:
    if action.kind.startswith("wheel_"):
        sign = 1 if action.kind == "wheel_up" else -1
        amount = sign * config.wheel_amount * (-1 if config.invert_wheel else 1)
        return (TimedReport(0, mouse_report(wheel=amount)),)
    if action.kind == "tap":
        return (
            TimedReport(0, position_report(action.points[0].point)),
            TimedReport(50, mouse_report(buttons=1)),
            TimedReport(90, mouse_report()),
        )
    if calibration is None and not absolute_drag:
        raise ValueError("Calibrate pointer movement before swiping")

    samples = action.points
    is_preset_swipe = action.kind != "recorded_swipe"
    if is_preset_swipe:
        dx, dy = {
            "swipe_up": (0, -1), "swipe_down": (0, 1),
            "swipe_left": (-1, 0), "swipe_right": (1, 0),
        }[action.kind]
        span = config.swipe_distance / 2
        segments = max(1, math.ceil(config.swipe_duration_ms / 20))
        samples = tuple(
            Sample(
                round(config.swipe_duration_ms * index / segments),
                Point(.5 + dx * span * (2 * index / segments - 1),
                      .5 + dy * span * (2 * index / segments - 1)),
            )
            for index in range(segments + 1)
        )

    start = samples[0].point
    if absolute_drag:
        return (
            TimedReport(0, position_report(start)),
            *(TimedReport(50 + sample.at_ms, absolute_pointer_report(sample.point, buttons=1))
              for sample in samples),
            TimedReport(50 + samples[-1].at_ms, absolute_pointer_report(samples[-1].point)),
        )

    start_position = position_report(start)
    reports = [TimedReport(0, start_position), TimedReport(50, mouse_report(buttons=1))]
    x_prev = y_prev = time_prev = 0
    for sample in samples[1:]:
        x = round((sample.point.x - start.x) * calibration.counts_x)
        y = round((sample.point.y - start.y) * calibration.counts_y)
        dx, dy = x - x_prev, y - y_prev
        chunks = math.ceil(max(abs(dx), abs(dy)) / 127)
        for index in range(1, chunks + 1):
            chunk_x = round(dx * index / chunks) - round(dx * (index - 1) / chunks)
            chunk_y = round(dy * index / chunks) - round(dy * (index - 1) / chunks)
            time_ms = time_prev + round((sample.at_ms - time_prev) * index / chunks)
            reports.append(TimedReport(50 + time_ms, mouse_report(1, chunk_x, chunk_y)))
        x_prev, y_prev, time_prev = x, y, sample.at_ms
    release_ms = 50 + samples[-1].at_ms
    reports.append(TimedReport(release_ms, mouse_report()))
    if is_preset_swipe:
        # iOS can ignore a repeat of the last absolute position after a relative drag.
        nearby = Point(
            start.x + (.02 if start.x < .5 else -.02),
            start.y + (.02 if start.y < .5 else -.02),
        )
        reports.append(TimedReport(release_ms + 100, position_report(nearby)))
        reports.append(TimedReport(release_ms + 170, start_position))
    return tuple(reports)


class ActionRunner:
    def __init__(self, transport, on_session=lambda _: None):
        self._transport = transport
        self._task = None
        self._stopped = asyncio.Event()
        self._repeat_stopped = asyncio.Event()

        def session_changed(session):
            self.stop()
            on_session(session)

        transport.set_session_callback(session_changed)

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def start(self, sequence: tuple[TimedReport, ...], *, repeat: tuple[int, int] | None = None) -> bool:
        session = self._transport.session_id
        if not sequence or session is None:
            return False
        self.stop()
        previous = self._task
        self._stopped = asyncio.Event()
        self._repeat_stopped = asyncio.Event()
        self._task = asyncio.create_task(
            self._run_after(previous, sequence, repeat, session, self._stopped, self._repeat_stopped)
        )
        return True

    def stop(self) -> None:
        self._stopped.set()
        self.stop_repeat()

    def stop_repeat(self) -> None:
        self._repeat_stopped.set()

    async def close(self) -> None:
        self.stop()
        if self._task is not None:
            await self._task

    async def _send_at(self, deadline: float, report: Report, session: int, stopped: asyncio.Event) -> bool:
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining > 0 and not stopped.is_set():
            try:
                await asyncio.wait_for(stopped.wait(), remaining)
            except TimeoutError:
                pass
        if stopped.is_set() or self._transport.session_id != session:
            return False
        return await self._transport.send(report, session)

    async def _run_after(
        self, previous, sequence, repeat, session: int, stopped: asyncio.Event, repeat_stopped: asyncio.Event,
    ) -> None:
        if previous is not None:
            await previous
        if stopped.is_set() or self._transport.session_id != session:
            return
        loop = asyncio.get_running_loop()
        start = loop.time()
        held_release = None
        try:
            for item in sequence:
                report = item.report
                release = None
                if report.id == 1:
                    release = mouse_report()
                elif report.id == 2 and len(report.payload) == 5:
                    release = Report(2, b"\x00" + report.payload[1:])
                if release is not None and report.payload[0] and held_release is None:
                    held_release = release
                if not await self._send_at(start + item.at_ms / 1000, item.report, session, stopped):
                    return
                start = max(start, loop.time() - item.at_ms / 1000)
                if release is not None:
                    held_release = release if report.payload[0] else None
            if repeat is not None:
                delay, interval = repeat
                deadline = start + delay / 1000
                while await self._send_at(deadline, sequence[0].report, session, repeat_stopped):
                    deadline = max(deadline + interval / 1000, loop.time() + interval / 1000)
        finally:
            if held_release is not None and self._transport.session_id == session:
                await self._transport.send(held_release, session)


class PrintTransport:
    session_id = 1

    def __init__(self, log=print):
        self._log = log

    def set_session_callback(self, callback):
        pass

    def supports(self, report_id: int) -> bool:
        return report_id in (1, 2)

    async def send(self, report: Report, session_id: int) -> bool:
        self._log(f"Dry run report {report.id}: {report.payload.hex(' ')}")
        return True
