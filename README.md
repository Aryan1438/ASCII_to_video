# ASCII Video

Play a video as ASCII art in a resizable-by-resolution Pygame window. Characters
are selected by pixel brightness; by default, each character keeps its source
pixel color.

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

- `--columns 120` changes the ASCII frame width.
- `--monochrome` renders white characters on a black background.
- `--loop` restarts playback at the end of the video.
- `--chars " .:-=+*#%@"` changes the brightness-to-character ramp, darkest first.

Press **Space** to pause or resume and **Esc** to exit. Supported video formats
depend on the OpenCV build and installed codecs.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
