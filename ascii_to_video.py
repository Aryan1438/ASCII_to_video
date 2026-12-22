"""Play a video as colored or monochrome ASCII art."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence


DEFAULT_CHARS = " .:-=+*#%@"


def brightness_to_character(brightness: int, characters: str = DEFAULT_CHARS) -> str:
    """Map an 8-bit brightness value to a character from dark to light."""
    if not 0 <= brightness <= 255:
        raise ValueError("brightness must be between 0 and 255")
    if len(characters) < 2:
        raise ValueError("characters must contain at least two characters")
    index = brightness * (len(characters) - 1) // 255
    return characters[index]


def calculate_rows(
    source_width: int, source_height: int, columns: int, cell_width: int, cell_height: int
) -> int:
    """Preserve the video's aspect ratio while compensating for font cell shape."""
    if min(source_width, source_height, columns, cell_width, cell_height) <= 0:
        raise ValueError("video and character-cell dimensions must be positive")
    return max(1, round(columns * source_height / source_width * cell_width / cell_height))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Play a video as ASCII art in a window. Press Space to pause and Esc to exit."
    )
    parser.add_argument("video", help="path to a video file")
    parser.add_argument(
        "--columns", type=int, default=100, help="ASCII characters across the frame (default: 100)"
    )
    parser.add_argument(
        "--chars",
        default=DEFAULT_CHARS,
        help="character ramp ordered from darkest to brightest",
    )
    parser.add_argument(
        "--monochrome", action="store_true", help="render all characters in white"
    )
    parser.add_argument("--loop", action="store_true", help="repeat the video when it ends")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.columns < 1:
        parser.error("--columns must be a positive integer")
    if len(args.chars) < 2:
        parser.error("--chars must contain at least two characters")

    try:
        import cv2
        import pygame
    except ImportError as exc:
        print(
            "Missing application dependency. Install them with: "
            "python -m pip install -r requirements.txt",
            file=sys.stderr,
        )
        print(f"Import error: {exc}", file=sys.stderr)
        return 2

    capture = cv2.VideoCapture(args.video)
    if not capture.isOpened():
        print(f"Cannot open video: {args.video}", file=sys.stderr)
        capture.release()
        return 1

    try:
        ok, frame = capture.read()
        if not ok:
            print(f"No readable video frames: {args.video}", file=sys.stderr)
            return 1

        pygame.init()
        font = pygame.font.SysFont("Consolas", 12, bold=True)
        cell_width = max(1, font.size("M")[0])
        cell_height = max(1, font.get_linesize())
        height, width = frame.shape[:2]
        rows = calculate_rows(width, height, args.columns, cell_width, cell_height)

        screen = pygame.display.set_mode(
            (args.columns * cell_width, rows * cell_height)
        )
        pygame.display.set_caption("ASCII Video")
        clock = pygame.time.Clock()

        fps = capture.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30
        fps = min(fps, 60)

        running = True
        paused = False
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused

            if not running:
                break

            if not paused:
                small = cv2.resize(
                    frame, (args.columns, rows), interpolation=cv2.INTER_AREA
                )
                gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                screen.fill((0, 0, 0))

                for y in range(rows):
                    for x in range(args.columns):
                        character = brightness_to_character(
                            int(gray[y, x]), args.chars
                        )
                        if character == " ":
                            continue
                        color = (
                            (255, 255, 255)
                            if args.monochrome
                            else tuple(int(channel) for channel in rgb[y, x])
                        )
                        screen.blit(
                            font.render(character, True, color),
                            (x * cell_width, y * cell_height),
                        )

                pygame.display.flip()
                ok, frame = capture.read()
                if not ok:
                    if not args.loop:
                        break
                    capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, frame = capture.read()
                    if not ok:
                        print(f"Cannot restart video: {args.video}", file=sys.stderr)
                        return 1

            clock.tick(fps if not paused else 30)

        return 0
    finally:
        capture.release()
        pygame.quit()


if __name__ == "__main__":
    raise SystemExit(main())
