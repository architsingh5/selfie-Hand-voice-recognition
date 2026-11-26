"""Command-line entry point: ``python -m selfie_cam`` or ``selfie-cam``."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from selfie_cam import __version__
from selfie_cam.app import SelfieApp, Settings
from selfie_cam.detectors import create_detector
from selfie_cam.sound import Shutter
from selfie_cam.voice import start_voice_trigger


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="selfie-cam",
        description="Take selfies hands-free: show an open palm or say 'photo'.",
    )
    p.add_argument(
        "--camera", type=int, default=0, help="camera index (try 1, 2 or -1 if 0 does not work)"
    )
    p.add_argument(
        "--output",
        type=Path,
        default=Path("captures"),
        help="folder to save photos in (default: ./captures)",
    )
    p.add_argument(
        "--detector",
        choices=("mediapipe", "haar"),
        default="mediapipe",
        help="palm detector: accurate MediaPipe model (default) or the original Haar cascade",
    )
    p.add_argument(
        "--model",
        type=Path,
        help="path to a MediaPipe gesture_recognizer.task file "
        "(downloaded automatically if omitted)",
    )
    p.add_argument(
        "--countdown", type=float, default=3.0, help="seconds to count down before taking the photo"
    )
    p.add_argument("--no-voice", action="store_true", help="disable voice commands")
    p.add_argument(
        "--language", default="en-IN", help="speech recognition language code (default: en-IN)"
    )
    p.add_argument("--no-sound", action="store_true", help="disable the shutter sound")
    p.add_argument("--no-mirror", action="store_true", help="do not mirror the preview and photos")
    p.add_argument("-v", "--verbose", action="store_true", help="show debug output")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s: %(message)s"
    )

    settings = Settings(
        camera_index=args.camera,
        output_dir=args.output,
        countdown=args.countdown,
        mirror=not args.no_mirror,
    )
    detector = create_detector(args.detector, model_path=args.model)
    voice = None if args.no_voice else start_voice_trigger(args.language)
    shutter = Shutter(enabled=not args.no_sound)
    return SelfieApp(settings, detector, voice, shutter).run()
