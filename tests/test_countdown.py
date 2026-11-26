import pytest

from selfie_cam.countdown import Countdown, State


def test_counts_down_and_fires_once():
    c = Countdown(duration=3, cooldown=2)
    assert c.trigger(10.0)
    assert [c.seconds_left(t) for t in (10.0, 10.5, 11.2, 12.9)] == [3, 3, 2, 1]
    assert not c.poll(12.99)
    assert c.poll(13.0)
    assert not c.poll(13.5)  # only fires once
    assert c.seconds_left(13.5) == 0


def test_trigger_ignored_while_counting_and_cooling_down():
    c = Countdown(duration=3, cooldown=2)
    assert c.trigger(0.0)
    assert not c.trigger(1.0)  # already counting: does not restart the timer
    assert c.seconds_left(1.0) == 2
    assert c.poll(3.0)
    assert c.state(4.0) is State.COOLDOWN
    assert not c.trigger(4.0)
    assert c.state(5.0) is State.IDLE
    assert c.trigger(5.0)


def test_cancel():
    c = Countdown()
    c.trigger(0.0)
    c.cancel()
    assert not c.active
    assert not c.poll(10.0)


def test_rejects_negative_values():
    with pytest.raises(ValueError):
        Countdown(duration=-1)
