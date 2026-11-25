from dataclasses import asdict, dataclass
import json
import math
import os
from pathlib import Path
import tempfile


@dataclass(frozen=True, slots=True)
class Point:
    x: float
    y: float


@dataclass(frozen=True, slots=True)
class Sample:
    at_ms: int
    point: Point


@dataclass(frozen=True, slots=True)
class Action:
    kind: str
    points: tuple[Sample, ...] = ()


PRESETS = (
    "wheel_up", "wheel_down", "swipe_up", "swipe_down",
    "swipe_left", "swipe_right", "tap", "recorded_swipe",
)


@dataclass(frozen=True, slots=True)
class Config:
    button1: Action = Action("wheel_up")
    button2: Action = Action("wheel_down")
    version: int = 1
    wheel_amount: int = 1
    invert_wheel: bool = False
    repeat_enabled: bool = False
    repeat_delay_ms: int = 400
    repeat_interval_ms: int = 120
    swipe_distance: float = 0.5
    swipe_duration_ms: int = 300


def validate_action(action: Action) -> None:
    if action.kind not in PRESETS:
        raise ValueError(f"Unknown binding: {action.kind}")
    samples = action.points
    if action.kind == "tap":
        if len(samples) != 1:
            raise ValueError("A saved tap needs one point")
    elif action.kind == "recorded_swipe":
        if not 2 <= len(samples) <= 500 or len({sample.point for sample in samples}) < 2:
            raise ValueError("A recorded swipe needs a path of 2 to 500 points")
    elif samples:
        raise ValueError("A preset binding cannot contain saved points")
    previous = 0
    for index, sample in enumerate(samples):
        if type(sample.at_ms) is not int or not previous <= sample.at_ms <= 10000:
            raise ValueError("Gesture sample times must be ordered and in 0..10000 ms")
        if index == 0 and sample.at_ms != 0:
            raise ValueError("A gesture must start at 0 ms")
        previous = sample.at_ms
        for coordinate in (sample.point.x, sample.point.y):
            if type(coordinate) not in (int, float) or not math.isfinite(coordinate) or not 0 <= coordinate <= 1:
                raise ValueError("Gesture positions must be between 0 and 1")


def make_swipe(samples: tuple[Sample, ...]) -> Action:
    action = Action("recorded_swipe", samples)
    validate_action(action)
    return action


def validate_config(config: Config) -> None:
    if type(config.version) is not int or config.version != 1:
        raise ValueError("Unsupported configuration version")
    for name, lower, upper in (
        ("wheel_amount", 1, 127), ("repeat_delay_ms", 1, 10000),
        ("repeat_interval_ms", 25, 10000), ("swipe_duration_ms", 25, 10000),
    ):
        value = getattr(config, name)
        if type(value) is not int or not lower <= value <= upper:
            raise ValueError(f"{name} must be an integer from {lower} to {upper}")
    if type(config.invert_wheel) is not bool or type(config.repeat_enabled) is not bool:
        raise ValueError("Wheel inversion and repeat settings must be true or false")
    if type(config.swipe_distance) not in (int, float) or not 0 < config.swipe_distance <= 1:
        raise ValueError("swipe_distance must be greater than 0 and at most 1")
    validate_action(config.button1)
    validate_action(config.button2)


def load_config(path: Path) -> Config:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in ("button1", "button2"):
            if key in data:
                raw = data[key]
                data[key] = Action(raw["kind"], tuple(
                    Sample(sample["at_ms"], Point(**sample["point"]))
                    for sample in raw.get("points", [])
                ))
        config = Config(**data)
        validate_config(config)
        return config
    except (TypeError, AttributeError, KeyError) as error:
        raise ValueError(f"Invalid configuration in {path}: {error}") from error


def save_config(path: Path, config: Config) -> None:
    validate_config(config)
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False,
    ) as temp:
        tmp_path = Path(temp.name)
        try:
            json.dump(asdict(config), temp, indent=2, allow_nan=False)
            temp.write("\n")
            temp.close()
            os.replace(tmp_path, path)
        finally:
            tmp_path.unlink(missing_ok=True)
