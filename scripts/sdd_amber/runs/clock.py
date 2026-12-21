"""Time for the run engine. Tests replace the clock with :func:`set_now` to measure durations deterministically."""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable, Optional

_OVERRIDE = []  # type: list


def now() -> datetime:
    """The current local time with offset, whole seconds."""
    if _OVERRIDE:
        return _OVERRIDE[-1]()
    return datetime.now().astimezone().replace(microsecond=0)


def set_now(function: Optional[Callable[[], datetime]]) -> None:
    """Install a clock function (``None`` restores the real clock)."""
    del _OVERRIDE[:]
    if function is not None:
        _OVERRIDE.append(function)


class FakeClock:
    """A clock for tests: starts at ``start`` and moves only with :meth:`advance`."""

    def __init__(self, start: Optional[datetime] = None) -> None:
        self.current = (start or datetime(2026, 12, 21, 9, 0, 0).astimezone()).replace(microsecond=0)

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: int) -> None:
        self.current = self.current + timedelta(seconds=seconds)


def iso(moment: datetime) -> str:
    return moment.replace(microsecond=0).isoformat()


def now_iso() -> str:
    return iso(now())


def parse(text: Optional[str]) -> Optional[datetime]:
    if not text:
        return None
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        return None
    return value if value.tzinfo is not None else value.astimezone()


def seconds_between(start: Optional[str], end: Optional[str]) -> int:
    """Whole seconds from ``start`` to ``end`` (0 when one is missing or the order is wrong)."""
    first, second = parse(start), parse(end)
    if first is None or second is None:
        return 0
    return max(0, int((second - first).total_seconds()))


def today() -> str:
    return now().date().isoformat()
