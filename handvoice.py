"""Original entry point, kept for convenience: palm + voice selfie camera.

Same as ``python -m selfie_cam``.
"""

import sys

from selfie_cam.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
