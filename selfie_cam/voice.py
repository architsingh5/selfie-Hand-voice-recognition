"""Background listener that triggers a photo on spoken keywords."""

from __future__ import annotations

import logging
import re
import threading
from collections.abc import Iterable

log = logging.getLogger(__name__)

DEFAULT_KEYWORDS = frozenset(
    {
        "photo",
        "picture",
        "selfie",
        "smile",
        "cheese",
        "capture",
        "click",
        "shoot",
        # Google often hears "smile" as "mile" with an Indian English accent.
        "mile",
    }
)


def contains_keyword(text: str, keywords: Iterable[str] = DEFAULT_KEYWORDS) -> bool:
    """True if any word in ``text`` is a keyword (plural forms count too)."""
    wanted = {k.lower() for k in keywords}
    for word in re.findall(r"[a-z]+", text.lower()):
        if word in wanted or (word.endswith("s") and word[:-1] in wanted):
            return True
    return False


class VoiceTrigger:
    """Listens on the microphone in a daemon thread.

    ``triggered`` is set whenever a keyword is heard; the camera loop clears it
    after acting on it. Call :meth:`stop` to end the thread.
    """

    def __init__(
        self,
        language: str = "en-IN",
        keywords: Iterable[str] = DEFAULT_KEYWORDS,
        phrase_time_limit: float = 3.0,
    ) -> None:
        import speech_recognition as sr  # imported here so voice stays optional

        self._sr = sr
        self._microphone = sr.Microphone()  # raises if PyAudio is missing
        self._recognizer = sr.Recognizer()
        self._language = language
        self._keywords = frozenset(k.lower() for k in keywords)
        self._phrase_time_limit = phrase_time_limit
        self.triggered = threading.Event()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="voice", daemon=True)

    def start(self) -> VoiceTrigger:
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=2)

    def _run(self) -> None:
        try:
            self._listen_loop()
        except Exception as exc:  # e.g. the microphone was unplugged
            log.warning("Voice listener stopped: %s", exc)

    def _listen_loop(self) -> None:
        sr = self._sr
        with self._microphone as source:
            self._recognizer.adjust_for_ambient_noise(source, duration=0.5)
            while not self._stop.is_set():
                try:
                    # Short timeout so the thread notices stop() quickly.
                    audio = self._recognizer.listen(
                        source, timeout=1, phrase_time_limit=self._phrase_time_limit
                    )
                except sr.WaitTimeoutError:
                    continue
                if self._stop.is_set():
                    break
                try:
                    text = self._recognizer.recognize_google(audio, language=self._language)
                except sr.UnknownValueError:
                    continue
                except sr.RequestError as exc:
                    log.warning("Speech service unavailable (%s); retrying", exc)
                    self._stop.wait(5)
                    continue
                log.info("Heard: %s", text)
                if contains_keyword(text, self._keywords):
                    self.triggered.set()


def start_voice_trigger(language: str) -> VoiceTrigger | None:
    """Start listening, or return None (with a warning) if voice is unavailable."""
    try:
        return VoiceTrigger(language=language).start()
    except ImportError:
        log.warning(
            "Voice commands need SpeechRecognition and PyAudio "
            "(pip install SpeechRecognition pyaudio); continuing with palm only"
        )
    except (OSError, AttributeError) as exc:
        log.warning("No microphone available (%s); continuing with palm only", exc)
    return None
