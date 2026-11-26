# Selfie with Hand or Voice Recognition

A hands-free selfie camera. Show an **open palm** to the webcam or **say "photo"** and it counts down 3 seconds and takes a picture, with a shutter sound.

Originally built as a college minor project; version 2 is a refactor with a more accurate hand detector.

## Features

- **Open-palm trigger** using Google's [MediaPipe gesture recognizer](https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer). It only fires on an open palm, not on a fist or a face. The original Haar cascade is still available with `--detector haar`.
- **Voice trigger**: say *photo*, *picture*, *selfie*, *smile*, *cheese*, *capture*, *click* or *shoot*.
- **Space bar** to take a photo manually.
- On-screen countdown, a flash, and a shutter sound that doesn't freeze the preview.
- Photos are saved clean, without the detection box or countdown drawn on them, to `captures/img1.png`, `captures/img2.png`, …
- Runs without voice or sound if those packages or a microphone are missing.

## Installation

Python 3.9 or newer.

```bash
pip install -r requirements.txt
```

Or install it as a command:

```bash
pip install -e ".[voice]"
```

PyAudio (for the microphone) now has prebuilt wheels on PyPI for Windows and macOS. On Linux, install PortAudio first, e.g. `sudo apt install portaudio19-dev`. On macOS with Homebrew, you may need `brew install portaudio`.

The hand model (~8 MB) is downloaded automatically the first time you run the app and cached in `~/.cache/selfie-cam/`.

## Usage

```bash
python -m selfie_cam
```

The original scripts still work:

```bash
python handvoice.py   # palm + voice
python handonly.py    # palm only
```

Press **Esc** or **Q** to quit.

### Options

| Option | Description |
| --- | --- |
| `--camera N` | Camera index (try `1`, `2` or `-1` if `0` doesn't work) |
| `--output DIR` | Folder to save photos in (default `captures`) |
| `--detector {mediapipe,haar}` | Palm detector (default `mediapipe`) |
| `--countdown SECONDS` | Countdown length (default `3`) |
| `--no-voice` | Disable voice commands |
| `--language CODE` | Speech recognition language (default `en-IN`) |
| `--no-sound` | Disable the shutter sound |
| `--no-mirror` | Don't mirror the preview and photos |

Voice recognition uses Google's free web speech API, so it needs an internet connection.

## Project structure

```
selfie_cam/
  cli.py         command-line options
  app.py         camera loop, on-screen overlay, capture
  countdown.py   countdown and cooldown timer
  detectors.py   MediaPipe and Haar cascade palm detectors
  voice.py       background voice-command listener
  sound.py       non-blocking shutter sound
  storage.py     numbered photo saving
  assets/        Haar cascade and shutter sound
tests/           unit tests (no camera needed)
```

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
```

## Contributors

Archit Singh and Abhishek Jajoo
