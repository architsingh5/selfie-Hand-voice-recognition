"""Original entry point, kept for convenience: palm-only selfie camera.

Same as ``python -m selfie_cam --no-voice``.
"""

import sys

from selfie_cam.cli import main

if __name__ == "__main__":
    sys.exit(main(["--no-voice", *sys.argv[1:]]))
