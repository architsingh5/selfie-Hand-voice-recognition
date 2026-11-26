"""Saving captured photos with sequential file names (img1.png, img2.png, ...)."""

from __future__ import annotations

import re
from pathlib import Path

import cv2
import numpy as np


def next_image_path(directory: Path, prefix: str = "img", ext: str = ".png") -> Path:
    """Return the next free path, numbering after the highest existing image.

    Unlike probing img1, img2, ... one by one, this never reuses a number when
    an earlier photo was deleted, and has no upper limit.
    """
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+){re.escape(ext)}$", re.IGNORECASE)
    highest = 0
    if directory.is_dir():
        for entry in directory.iterdir():
            match = pattern.match(entry.name)
            if match:
                highest = max(highest, int(match.group(1)))
    return directory / f"{prefix}{highest + 1}{ext}"


def save_image(frame: np.ndarray, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = next_image_path(directory)
    if not cv2.imwrite(str(path), frame):
        raise OSError(f"Could not write image to {path}")
    return path
