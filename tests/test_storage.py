import numpy as np

from selfie_cam.storage import next_image_path, save_image


def test_first_image_in_missing_folder(tmp_path):
    assert next_image_path(tmp_path / "nope") == tmp_path / "nope" / "img1.png"


def test_numbers_after_highest_existing(tmp_path):
    for name in ("img1.png", "img7.png", "img3.png", "other.png", "img2.jpg"):
        (tmp_path / name).touch()
    assert next_image_path(tmp_path).name == "img8.png"


def test_save_image_creates_folder(tmp_path):
    frame = np.zeros((20, 30, 3), dtype=np.uint8)
    out = tmp_path / "captures"
    assert save_image(frame, out) == out / "img1.png"
    assert save_image(frame, out) == out / "img2.png"
    assert (out / "img2.png").stat().st_size > 0
