"""Countdown timer that decides when a photo should be taken.

The timer is a small state machine driven by explicit timestamps, so it does
not depend on the wall clock and can be unit tested without a camera.
"""

from __future__ import annotations

import math
from enum import Enum, auto


class State(Enum):
    IDLE = auto()
    COUNTING = auto()
    COOLDOWN = auto()


class Countdown:
    """Counts down for ``duration`` seconds after a trigger, then fires once.

    After firing, new triggers are ignored for ``cooldown`` seconds so that a
    palm that is still in view does not immediately start another countdown.
    """

    def __init__(self, duration: float = 3.0, cooldown: float = 2.0) -> None:
        if duration < 0 or cooldown < 0:
            raise ValueError("duration and cooldown must be non-negative")
        self.duration = duration
        self.cooldown = cooldown
        self._state = State.IDLE
        self._started_at = 0.0
        self._fired_at = 0.0

    def state(self, now: float) -> State:
        if self._state is State.COOLDOWN and now - self._fired_at >= self.cooldown:
            self._state = State.IDLE
        return self._state

    @property
    def active(self) -> bool:
        """True while counting down (independent of the current time)."""
        return self._state is State.COUNTING

    def trigger(self, now: float) -> bool:
        """Start a countdown. Returns False if one is running or cooling down."""
        if self.state(now) is not State.IDLE:
            return False
        self._state = State.COUNTING
        self._started_at = now
        return True

    def seconds_left(self, now: float) -> int:
        """Whole seconds left to show on screen (3, 2, 1), or 0 when not counting."""
        if self._state is not State.COUNTING:
            return 0
        return max(0, math.ceil(self.duration - (now - self._started_at)))

    def poll(self, now: float) -> bool:
        """Return True exactly once, when the countdown has finished."""
        if self._state is State.COUNTING and now - self._started_at >= self.duration:
            self._state = State.COOLDOWN
            self._fired_at = now
            return True
        return False

    def cancel(self) -> None:
        self._state = State.IDLE
