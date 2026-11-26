"""Non-blocking shutter sound.

The original script called ``playsound`` on the camera thread, which froze the
video preview while the sound played. Here the sound plays in the background,
and the app keeps working if no audio backend is installed.
"""

from __future__ import annotations

import logging
from pathlib import Path

log = logging.getLogger(__name__)

SHUTTER_SOUND = Path(__file__).parent / "assets" / "camera-beep.mp3"


class Shutter:
    def __init__(self, enabled: bool = True, sound: Path = SHUTTER_SOUND) -> None:
        self._sound = sound
        self._play = None
        if not enabled:
            return
        try:
            from playsound3 import playsound
        except ImportError:
            log.warning(
                "playsound3 is not installed; shutter sound disabled (pip install playsound3)"
            )
            return
        self._play = playsound

    def click(self) -> None:
        if self._play is None:
            return
        try:
            self._play(str(self._sound), block=False)
        except Exception as exc:  # audio problems must never stop the camera
            log.warning("Could not play shutter sound: %s", exc)
            self._play = None
