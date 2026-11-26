"""The camera loop: read frames, detect triggers, count down, and save photos."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from selfie_cam.countdown import Countdown
from selfie_cam.detectors import Box, PalmDetector
from selfie_cam.sound import Shutter
from selfie_cam.storage import save_image
from selfie_cam.voice import VoiceTrigger

log = logging.getLogger(__name__)

WINDOW = "Selfie Cam"
KEY_ESC, KEY_SPACE = 27, 32


@dataclass
class Settings:
    camera_index: int = 0
    output_dir: Path = Path("captures")
    countdown: float = 3.0
    cooldown: float = 2.0
    mirror: bool = True
    # A palm must be seen in this many consecutive frames before it counts,
    # which filters out one-frame false detections.
    palm_frames: int = 3


def draw_text(frame: np.ndarray, text: str, org: tuple[int, int], scale: float = 1.0) -> None:
    """White text with a dark outline, readable on any background."""
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(frame, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), 2, cv2.LINE_AA)


def draw_countdown(frame: np.ndarray, seconds: int) -> None:
    h, w = frame.shape[:2]
    text = str(seconds)
    scale = h / 120
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 2)
    draw_text(frame, text, ((w - tw) // 2, (h + th) // 2), scale)


def draw_boxes(frame: np.ndarray, boxes: list[Box]) -> None:
    for b in boxes:
        cv2.rectangle(frame, (b.x, b.y), (b.x + b.w, b.y + b.h), (255, 128, 0), 3)


class SelfieApp:
    def __init__(
        self,
        settings: Settings,
        detector: PalmDetector,
        voice: VoiceTrigger | None = None,
        shutter: Shutter | None = None,
    ) -> None:
        self.settings = settings
        self.detector = detector
        self.voice = voice
        self.shutter = shutter or Shutter(enabled=False)
        self.countdown = Countdown(settings.countdown, settings.cooldown)
        self._palm_streak = 0
        self._message = ""
        self._message_until = 0.0
        self._flash_until = 0.0

    def _notify(self, message: str, now: float, seconds: float = 2.0) -> None:
        print(message)
        self._message, self._message_until = message, now + seconds

    def _request_photo(self, reason: str, now: float) -> None:
        if self.countdown.trigger(now):
            self._notify(f"{reason} - taking picture in {self.settings.countdown:g}s", now)

    def process(self, frame: np.ndarray, now: float, manual: bool = False) -> np.ndarray:
        """Handle one frame and return the annotated frame to display.

        The photo is saved from the untouched frame, so detection boxes and
        countdown text never end up in the picture.
        """
        if self.settings.mirror:
            frame = cv2.flip(frame, 1)
        clean = frame.copy()

        palms = self.detector.detect(frame)
        self._palm_streak = self._palm_streak + 1 if palms else 0

        if manual:
            self._request_photo("Space pressed", now)
        # Only the moment the palm is first confirmed counts, so holding a palm
        # up takes one photo; lower and raise it again for another.
        if self._palm_streak == self.settings.palm_frames:
            self._request_photo("Palm detected", now)
        if self.voice is not None and self.voice.triggered.is_set():
            self.voice.triggered.clear()
            self._request_photo("Voice command", now)

        if self.countdown.poll(now):
            path = save_image(clean, self.settings.output_dir)
            self.shutter.click()
            self._flash_until = now + 0.15
            self._notify(f"Saved {path}", now)

        display = frame
        draw_boxes(display, palms)
        seconds = self.countdown.seconds_left(now)
        if seconds:
            draw_countdown(display, seconds)
        if now < self._flash_until:
            display = cv2.addWeighted(display, 0.3, np.full_like(display, 255), 0.7, 0)
        if now < self._message_until:
            draw_text(display, self._message, (20, display.shape[0] - 20), 0.7)
        voice_hint = " / say 'photo'" if self.voice else ""
        hint = f"Show palm{voice_hint} | Space: shoot | Esc/Q: quit"
        draw_text(display, hint, (20, 35), 0.6)
        return display

    def run(self) -> int:
        cap = cv2.VideoCapture(self.settings.camera_index)
        try:
            if not cap.isOpened():
                log.error(
                    "Could not open camera %d. Try another index with --camera 1",
                    self.settings.camera_index,
                )
                return 1
            self._loop(cap)
        finally:
            cap.release()
            cv2.destroyAllWindows()
            if self.voice is not None:
                self.voice.stop()
            self.detector.close()
        print("Thank you!")
        return 0

    def _loop(self, cap: cv2.VideoCapture) -> None:
        print(
            f"\nCamera started ({self.detector.name} palm detector). "
            f"Photos are saved to {self.settings.output_dir.resolve()}"
        )
        print(
            "Show your open palm"
            + (", say 'photo', 'picture' or 'smile'," if self.voice else "")
            + " or press Space to take a picture. Press Esc or Q to quit.\n"
        )

        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
        manual = False
        window_seen = False
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                log.error("Lost the camera feed")
                return
            cv2.imshow(WINDOW, self.process(frame, time.monotonic(), manual))

            key = cv2.waitKey(1) & 0xFF
            if key in (KEY_ESC, ord("q"), ord("Q")):
                return
            manual = key == KEY_SPACE
            # Window closed with the title-bar X button. Some OpenCV backends
            # don't report visibility at all, so only trust it once it has
            # reported the window as visible.
            visible = cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) >= 1
            if window_seen and not visible:
                return
            window_seen = window_seen or visible
