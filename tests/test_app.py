import numpy as np

from selfie_cam.app import SelfieApp, Settings
from selfie_cam.detectors import Box, HaarPalmDetector


class FakeDetector:
    name = "fake"

    def __init__(self):
        self.palms = []

    def detect(self, frame):
        return list(self.palms)

    def close(self):
        pass


def make_app(tmp_path, **kw):
    detector = FakeDetector()
    settings = Settings(output_dir=tmp_path, countdown=3, cooldown=2, palm_frames=3, **kw)
    return SelfieApp(settings, detector), detector


def frame():
    f = np.zeros((240, 320, 3), dtype=np.uint8)
    f[:, :160] = 50  # left half grey so mirroring is observable
    return f


def test_palm_must_be_seen_in_consecutive_frames(tmp_path):
    app, det = make_app(tmp_path)
    det.palms = [Box(10, 10, 50, 50)]
    app.process(frame(), 0.0)
    app.process(frame(), 0.1)
    assert not app.countdown.active
    app.process(frame(), 0.2)
    assert app.countdown.active


def test_holding_palm_up_takes_only_one_photo(tmp_path):
    app, det = make_app(tmp_path)
    det.palms = [Box(10, 10, 50, 50)]
    t = 0.0
    while t < 20:  # palm held up for 20 seconds
        app.process(frame(), t)
        t += 0.1
    assert [p.name for p in tmp_path.iterdir()] == ["img1.png"]

    det.palms = []  # lower the palm, then raise it again
    app.process(frame(), t)
    det.palms = [Box(10, 10, 50, 50)]
    for _ in range(3):
        t += 0.1
        app.process(frame(), t)
    assert app.countdown.active


def test_photo_saved_without_overlays(tmp_path):
    import cv2

    app, det = make_app(tmp_path)
    det.palms = [Box(10, 10, 50, 50)]
    for t in (0.0, 0.1, 0.2):
        app.process(frame(), t)
    det.palms = []
    app.process(frame(), 1.0)
    assert not list(tmp_path.iterdir())
    app.process(frame(), 3.2)

    saved = cv2.imread(str(tmp_path / "img1.png"))
    expected = cv2.flip(frame(), 1)  # mirrored, but no boxes or text drawn on it
    assert np.array_equal(saved, expected)


def test_manual_trigger_and_no_mirror(tmp_path):
    import cv2

    app, _ = make_app(tmp_path, mirror=False)
    app.process(frame(), 0.0, manual=True)
    app.process(frame(), 3.0)
    assert np.array_equal(cv2.imread(str(tmp_path / "img1.png")), frame())


def test_haar_detector_finds_nothing_in_blank_frame():
    assert HaarPalmDetector().detect(np.zeros((240, 320, 3), dtype=np.uint8)) == []
