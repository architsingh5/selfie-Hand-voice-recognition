"""Open-palm detectors.

Two backends are available:

* ``mediapipe`` (default): Google's MediaPipe gesture recognizer. It finds the
  hand landmarks and classifies the gesture, so it only fires on an *open*
  palm and is far more accurate than the Haar cascade.
* ``haar``: the original Haar cascade from the college project. Needs nothing
  but OpenCV, but gives more false positives and misses.
"""

from __future__ import annotations

import logging
import os
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import cv2
import numpy as np

log = logging.getLogger(__name__)

ASSETS = Path(__file__).parent / "assets"
HAAR_CASCADE = ASSETS / "haarcascade_palm.xml"

GESTURE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/"
    "gesture_recognizer/float16/latest/gesture_recognizer.task"
)


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    w: int
    h: int


class PalmDetector(Protocol):
    name: str

    def detect(self, frame_bgr: np.ndarray) -> list[Box]:
        """Return boxes around open palms found in a BGR frame."""
        ...

    def close(self) -> None: ...


class HaarPalmDetector:
    name = "haar"

    def __init__(
        self, cascade_path: Path = HAAR_CASCADE, scale_factor: float = 1.3, min_neighbors: int = 5
    ) -> None:
        if not hasattr(cv2, "CascadeClassifier"):
            # OpenCV 5 moved Haar cascades out of the main opencv-python package.
            raise RuntimeError(
                "This OpenCV build has no Haar cascade support. "
                "Install it with: pip install opencv-contrib-python"
            )
        self._cascade = cv2.CascadeClassifier(str(cascade_path))
        if self._cascade.empty():
            raise RuntimeError(f"Could not load Haar cascade from {cascade_path}")
        self._scale_factor = scale_factor
        self._min_neighbors = min_neighbors

    def detect(self, frame_bgr: np.ndarray) -> list[Box]:
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        found = self._cascade.detectMultiScale(gray, self._scale_factor, self._min_neighbors)
        return [Box(int(x), int(y), int(w), int(h)) for x, y, w, h in found]

    def close(self) -> None:
        pass


def default_model_path() -> Path:
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return cache / "selfie-cam" / "gesture_recognizer.task"


def ensure_model(path: Path, url: str = GESTURE_MODEL_URL) -> Path:
    """Download the gesture model on first use and cache it."""
    if path.is_file():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    log.info("Downloading hand gesture model (~8 MB) to %s", path)
    tmp = path.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=60) as response, open(tmp, "wb") as out:
        while chunk := response.read(1 << 16):
            out.write(chunk)
    tmp.replace(path)
    return path


class MediaPipePalmDetector:
    name = "mediapipe"

    def __init__(
        self, model_path: Path | None = None, min_score: float = 0.6, num_hands: int = 2
    ) -> None:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self._mp = mp
        model = ensure_model(model_path or default_model_path())
        options = vision.GestureRecognizerOptions(
            base_options=BaseOptions(model_asset_path=str(model)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=num_hands,
        )
        self._recognizer = vision.GestureRecognizer.create_from_options(options)
        self._min_score = min_score
        self._last_ts = -1

    def _timestamp_ms(self) -> int:
        # VIDEO mode requires strictly increasing timestamps.
        ts = max(int(time.monotonic() * 1000), self._last_ts + 1)
        self._last_ts = ts
        return ts

    def detect(self, frame_bgr: np.ndarray) -> list[Box]:
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb)
        result = self._recognizer.recognize_for_video(image, self._timestamp_ms())

        height, width = frame_bgr.shape[:2]
        boxes = []
        for gestures, landmarks in zip(result.gestures, result.hand_landmarks, strict=False):
            if not gestures:
                continue
            top = gestures[0]
            if top.category_name != "Open_Palm" or top.score < self._min_score:
                continue
            xs = [lm.x * width for lm in landmarks]
            ys = [lm.y * height for lm in landmarks]
            x0, y0 = max(0, int(min(xs))), max(0, int(min(ys)))
            x1, y1 = min(width, int(max(xs))), min(height, int(max(ys)))
            boxes.append(Box(x0, y0, x1 - x0, y1 - y0))
        return boxes

    def close(self) -> None:
        self._recognizer.close()


def create_detector(kind: str, model_path: Path | None = None) -> PalmDetector:
    """Build the requested detector, falling back to Haar if MediaPipe is unusable."""
    if kind == "haar":
        return HaarPalmDetector()
    if kind != "mediapipe":
        raise ValueError(f"Unknown detector: {kind!r}")
    try:
        return MediaPipePalmDetector(model_path=model_path)
    except ImportError:
        log.warning(
            "MediaPipe is not installed (pip install mediapipe); "
            "falling back to the Haar cascade detector"
        )
    except Exception as exc:
        log.warning(
            "Could not start MediaPipe (%s); falling back to the Haar cascade detector", exc
        )
    return HaarPalmDetector()
