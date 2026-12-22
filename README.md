# ASCII Video

Play a video as ASCII art in a resizable-by-resolution Pygame window. Characters
are selected by pixel brightness; by default, each character keeps its source
pixel color. Playback defaults to a 90-degree counterclockwise rotation and
boosted color saturation.

## Setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python.exe ascii_to_video.py path\to\video.mp4
```

Options:

- `--columns 160` increases ASCII detail; larger values need more processing.
- `--rotation left|right|half|none` changes or disables the default left rotation.
- `--saturation 1.0` keeps original colors; the default `1.5` boosts saturation.
- `--font-size 16` increases the rendered character size.
- `--output .\ascii_output.mp4` saves a shareable MP4 instead of only previewing it.
- `--monochrome` renders white characters on a black background.
- `--loop` restarts playback at the end of the video.
- `--chars " .:-=+*#%@"` changes the brightness-to-character ramp, darkest first.

Press **Space** to pause or resume and **Esc** to exit. Supported video formats
depend on the OpenCV build and installed codecs.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
