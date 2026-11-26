import pytest

from selfie_cam.voice import contains_keyword


@pytest.mark.parametrize(
    "text",
    [
        "take a photo",
        "Take Photos please",
        "PICTURE",
        "say cheese",
        "smile",
        "selfie time",
    ],
)
def test_keywords_are_detected(text):
    assert contains_keyword(text)


@pytest.mark.parametrize("text", ["", "hello there", "photography class", "smiled"])
def test_other_words_are_ignored(text):
    assert not contains_keyword(text)


def test_custom_keywords():
    assert contains_keyword("okay go", keywords={"go"})
    assert not contains_keyword("take a photo", keywords={"go"})
