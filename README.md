# ASCII Video

Play a video as ASCII art in a fullscreen Pygame display. Characters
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

- `--columns 220` increases ASCII detail; default is 200, and larger values need more processing.
- `--rotation left|right|half|none` changes or disables the default left rotation.
- `--saturation 1.0` keeps original colors; the default `1.5` boosts saturation.
- `--font-size 18` increases the rendered character size; default is 16.
- `--output .\ascii_output.mp4` saves a shareable 1080p MP4 instead of only previewing it.
- `--output-quality 720p|1080p|1440p|4k` selects the export resolution.
- `--windowed` opens a regular window instead of fullscreen.
- `--monochrome` renders white characters on a black background.
- `--loop` restarts playback at the end of the video.
- `--chars " .:-=+*#%@"` changes the brightness-to-character ramp, darkest first.

Press **Space** to pause or resume and **Esc** to exit. The fullscreen preview
fits the display while preserving the video's aspect ratio. A refined glass-style
HUD displays the title, playback status, elapsed time, export state, and progress.
Supported video formats
depend on the OpenCV build and installed codecs.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
