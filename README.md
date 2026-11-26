# Selfie with Hand or Voice Recognition

[![CI](https://github.com/architsingh5/selfie-Hand-voice-recognition/actions/workflows/ci.yml/badge.svg)](https://github.com/architsingh5/selfie-Hand-voice-recognition/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow)](LICENSE)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8%2B-green)
![MediaPipe](https://img.shields.io/badge/MediaPipe-gesture%20recognizer-orange)

**A hands-free selfie camera for your webcam.** Show an open palm or say *"photo"*, and it counts down from 3 and takes the picture, with a shutter sound. You never have to touch the keyboard or a capture button.

## Why

Phones let you take a selfie by showing your palm or saying "cheese", which helps when you can't reach the shutter button. This project brings the same idea to a laptop or desktop webcam with Python, OpenCV and speech recognition.

It started as a college minor project. Version 2 is a full refactor with a much more accurate hand detector, bug fixes and tests.

## Features

| | |
| --- | --- |
| ✋ **Open-palm trigger** | Uses Google's [MediaPipe gesture recognizer](https://ai.google.dev/edge/mediapipe/solutions/vision/gesture_recognizer). It reacts only to an open palm, not to a fist, a face or the background. |
| 🎙️ **Voice trigger** | Say *photo*, *picture*, *selfie*, *smile*, *cheese*, *capture*, *click* or *shoot*. |
| ⌨️ **Manual trigger** | Press **Space** to take a photo. |
| ⏱️ **Countdown** | A large 3-2-1 countdown on screen, then a flash and a shutter sound. |
| 🖼️ **Clean photos** | Photos are saved without the detection box or countdown drawn on them. |
| 🛡️ **No accidental bursts** | A palm must be seen in 3 frames in a row, and holding it up takes only one photo. |
| 🔌 **Works with what you have** | No microphone or voice packages? It runs palm-only. MediaPipe unavailable? It falls back to the original Haar cascade. |

## How it works

```mermaid
flowchart LR
    Cam[Webcam frame] --> Mirror[Mirror]
    Mirror --> Det[Palm detector<br/>MediaPipe or Haar]
    Mic[Microphone] --> STT[Google speech<br/>recognition]
    STT --> KW{Keyword?}
    Det --> Palm{Open palm<br/>3 frames in a row?}
    Key[Space key] --> CD
    Palm -- yes --> CD[3 s countdown]
    KW -- yes --> CD
    CD --> Save[Save photo + shutter sound]
```

- The **camera loop** (`app.py`) reads frames, runs the palm detector, and draws the on-screen overlay.
- The **voice listener** (`voice.py`) runs in a background thread. It sends short audio clips to Google's free speech API and raises a flag when it hears a keyword.
- The **countdown** (`countdown.py`) is a small state machine (idle, counting, cooldown) so triggers that arrive mid-countdown are ignored.
- Photos are numbered `img1.png`, `img2.png`, … in the `captures/` folder.

## Installation

You need Python 3.11 or newer and a webcam. A microphone and an internet connection are only needed for voice commands.

```bash
git clone https://github.com/architsingh5/selfie-Hand-voice-recognition.git
cd selfie-Hand-voice-recognition
pip install -r requirements.txt
```

The hand model (about 8 MB) downloads automatically on first run and is cached in `~/.cache/selfie-cam/`.

**PyAudio** (microphone access) has prebuilt wheels for Windows and macOS. On other systems, install PortAudio first:

```bash
sudo apt install portaudio19-dev   # Debian / Ubuntu
brew install portaudio             # macOS with Homebrew, if pip fails
```

To install it as a `selfie-cam` command instead:

```bash
pip install -e ".[voice]"
```

## Usage

```bash
python -m selfie_cam
```

Show your open palm, say *"photo"*, or press **Space**. Press **Esc** or **Q** to quit.

The original scripts still work:

```bash
python handvoice.py   # palm + voice
python handonly.py    # palm only
```

### Options

| Option | Description |
| --- | --- |
| `--camera N` | Camera index. Try `1`, `2` or `-1` if `0` doesn't work |
| `--output DIR` | Folder to save photos in (default `captures`) |
| `--detector {mediapipe,haar}` | Palm detector (default `mediapipe`) |
| `--model PATH` | Use a local `gesture_recognizer.task` file instead of downloading |
| `--countdown SECONDS` | Countdown length (default `3`) |
| `--no-voice` | Disable voice commands |
| `--language CODE` | Speech language, e.g. `en-US`, `hi-IN` (default `en-IN`) |
| `--no-sound` | Disable the shutter sound |
| `--no-mirror` | Don't mirror the preview and photos |
| `-v`, `--verbose` | Show debug output |

Example: a 5-second countdown, saving to a `photos` folder, with no voice:

```bash
python -m selfie_cam --countdown 5 --output photos --no-voice
```

## Troubleshooting

| Problem | Fix |
| --- | --- |
| `Could not open camera 0` | Another app may be using the webcam, or try `--camera 1`. On macOS, allow camera access for your terminal in System Settings → Privacy & Security. |
| Voice commands don't work | Check that PyAudio is installed and your microphone is allowed for the terminal. Voice needs an internet connection. The terminal prints `Heard: ...` for everything it understood. |
| Palm not detected | Face your palm to the camera with fingers spread, in good light. |
| Model download fails | Download [gesture_recognizer.task](https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/latest/gesture_recognizer.task) yourself and pass `--model path/to/file`, or use `--detector haar`. |
| `This OpenCV build has no Haar cascade support` | OpenCV 5 moved this into the contrib build: `pip uninstall opencv-python` then `pip install opencv-contrib-python`. |
| No shutter sound | Install `playsound3`. On Linux it also needs an audio player such as `gstreamer` or `ffmpeg`. |

## Project structure

```
selfie_cam/
├── cli.py         command-line options
├── app.py         camera loop, on-screen overlay, capture
├── countdown.py   countdown and cooldown timer
├── detectors.py   MediaPipe and Haar cascade palm detectors
├── voice.py       background voice-command listener
├── sound.py       non-blocking shutter sound
├── storage.py     numbered photo saving
└── assets/        Haar cascade and shutter sound
tests/             unit tests (no camera or microphone needed)
handvoice.py       original entry point: palm + voice
handonly.py        original entry point: palm only
```

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check .
ruff format .
```

The tests use a fake detector and synthetic frames, so they run anywhere, including CI.

## Changelog

**2.0.0**
- Refactored the two scripts into the `selfie_cam` package, with tests and CI.
- MediaPipe open-palm detection; the Haar cascade remains as an option and a fallback.
- Fixed: photos containing the detection box, the preview freezing during the shutter sound, endless photos while a palm is held up, and a crash when the camera returns no frame.
- Added Space to shoot, Q and window-close to quit, command-line options, and an on-screen countdown.

**1.0.0**
- College minor project: Haar cascade palm detection plus Google speech recognition (`handvoice.py`, `handonly.py`).

## Contributors

- Archit Singh
- Abhishek Jajoo

## License

Released under the [MIT License](LICENSE).

The Haar cascade in `selfie_cam/assets/` and the MediaPipe gesture model come from third parties and keep their own terms.
