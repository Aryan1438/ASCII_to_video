"""Play a video as colored or monochrome ASCII art."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Sequence


DEFAULT_CHARS = " .:-=+*#%@"
pygame = None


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


def calculate_output_dimensions(
    source_width: int, source_height: int, maximum_dimension: int
) -> tuple[int, int]:
    """Scale to a high-resolution canvas while preserving aspect ratio."""
    if min(source_width, source_height, maximum_dimension) <= 0:
        raise ValueError("video and output dimensions must be positive")
    scale = maximum_dimension / max(source_width, source_height)
    width = max(2, round(source_width * scale / 2) * 2)
    height = max(2, round(source_height * scale / 2) * 2)
    return width, height


def format_time(seconds: float) -> str:
    """Format a playback position as compact, monospace-friendly time."""
    seconds = max(0, int(seconds))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:02d}:{seconds:02d}"


def calculate_playback_progress(current_frame: int, total_frames: int) -> float:
    """Return a bounded playback progress ratio."""
    if total_frames <= 0:
        return 0.0
    return min(1.0, max(0.0, current_frame / total_frames))


def rotate_frame(frame, rotation: str):
    """Rotate a color frame without interpolating or degrading its pixels."""
    if rotation == "left":
        return frame[:, ::-1].transpose(1, 0, 2)
    if rotation == "right":
        return frame[::-1, :, :].transpose(1, 0, 2)
    if rotation == "half":
        return frame[::-1, ::-1, :]
    if rotation == "none":
        return frame
    raise ValueError(f"unsupported rotation: {rotation}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Play a video as ASCII art in a window. Press Space to pause and Esc to exit."
    )
    parser.add_argument("video", help="path to a video file")
    parser.add_argument(
        "--columns", type=int, default=200, help="ASCII characters across the frame (default: 200)"
    )
    parser.add_argument(
        "--rotation",
        choices=("left", "right", "half", "none"),
        default="left",
        help="rotate the video counterclockwise, clockwise, 180 degrees, or not at all (default: left)",
    )
    parser.add_argument(
        "--saturation",
        type=float,
        default=1.5,
        help="color saturation multiplier (default: 1.5; 1.0 keeps original color)",
    )
    parser.add_argument(
        "--font-size",
        type=int,
        default=16,
        help="rendered character size in pixels (default: 16)",
    )
    parser.add_argument(
        "--output",
        help="optional MP4 path for saving the rendered ASCII video",
    )
    parser.add_argument(
        "--output-quality",
        choices=("720p", "1080p", "1440p", "4k"),
        default="1080p",
        help="maximum output video dimension when saving (default: 1080p)",
    )
    parser.add_argument(
        "--windowed",
        action="store_true",
        help="show a regular window instead of starting in fullscreen",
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


def draw_rounded_panel(
    surface,
    rect: tuple[int, int, int, int],
    fill: tuple[int, int, int, int],
    border: tuple[int, int, int, int],
) -> None:
    panel = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
    pygame.draw.rect(panel, fill, panel.get_rect(), border_radius=12)
    pygame.draw.rect(panel, border, panel.get_rect(), width=1, border_radius=12)
    surface.blit(panel, (rect[0], rect[1]))


def draw_playback_hud(
    screen,
    title: str,
    paused: bool,
    progress: float,
    elapsed: str,
    duration: str,
    exporting: bool,
):
    screen_width, screen_height = screen.get_size()
    hud_scale = max(12, min(16, round(screen_height / 60)))
    title_font = pygame.font.SysFont("Consolas", hud_scale, bold=True)
    detail_font = pygame.font.SysFont("Consolas", max(11, hud_scale - 3), bold=False)

    side = max(18, round(screen_width * 0.025))
    top = max(14, round(screen_height * 0.022))
    title_text = title_font.render(title, True, (245, 248, 252))
    title_width = title_text.get_width() + 34
    draw_rounded_panel(
        screen,
        (side, top, title_width, 36),
        (8, 12, 18, 210),
        (255, 255, 255, 18),
    )
    pygame.draw.circle(screen, (79, 209, 166), (side + 16, top + 18), 4)
    screen.blit(title_text, (side + 27, top + (36 - title_text.get_height()) // 2))

    status = "EXPORTING" if exporting else ("PAUSED" if paused else "PLAYING")
    status_color = (
        (250, 190, 92) if exporting else ((155, 170, 196) if paused else (79, 209, 166))
    )
    status_text = detail_font.render(status, True, status_color)
    status_width = status_text.get_width() + 28
    draw_rounded_panel(
        screen,
        (screen_width - side - status_width, top, status_width, 36),
        (8, 12, 18, 210),
        (255, 255, 255, 18),
    )
    pygame.draw.circle(
        screen,
        status_color,
        (screen_width - side - status_width + 14, top + 18),
        4,
    )
    screen.blit(
        status_text,
        (
            screen_width - side - status_width + 24,
            top + (36 - status_text.get_height()) // 2,
        ),
    )

    bottom = max(16, round(screen_height * 0.025))
    bar_width = max(200, screen_width - 2 * side)
    bar_height = 58
    bar_y = screen_height - bottom - bar_height
    draw_rounded_panel(
        screen,
        (side, bar_y, bar_width, bar_height),
        (8, 12, 18, 205),
        (255, 255, 255, 18),
    )

    time_text = detail_font.render(f"{elapsed}  /  {duration}", True, (190, 198, 214))
    screen.blit(time_text, (side + 18, bar_y + 10))

    controls_text = detail_font.render("SPACE  Pause     ESC  Exit", True, (115, 126, 145))
    screen.blit(
        controls_text,
        (side + bar_width - controls_text.get_width() - 18, bar_y + 10),
    )

    track_x = side + 18
    track_y = bar_y + 42
    track_width = bar_width - 36
    pygame.draw.rect(screen, (44, 51, 64), (track_x, track_y, track_width, 3), border_radius=2)
    filled_width = max(3, round(track_width * progress))
    pygame.draw.rect(
        screen,
        (79, 209, 166),
        (track_x, track_y, filled_width, 3),
        border_radius=2,
    )
    pygame.draw.circle(screen, (230, 248, 240), (track_x + filled_width, track_y + 1), 5)

    if paused:
        overlay = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)
        overlay.fill((3, 6, 12, 58))
        screen.blit(overlay, (0, 0))
        pause_font = pygame.font.SysFont("Consolas", max(22, min(38, round(screen_height / 22))), bold=True)
        label = pause_font.render("PAUSED", True, (235, 240, 247))
        label_rect = label.get_rect(center=(screen_width // 2, screen_height // 2))
        draw_rounded_panel(
            screen,
            (label_rect.x - 22, label_rect.y - 14, label_rect.width + 44, label_rect.height + 28),
            (8, 12, 18, 220),
            (255, 255, 255, 24),
        )
        screen.blit(label, label_rect)


def main(argv: Sequence[str] | None = None) -> int:
    global pygame
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.columns < 1:
        parser.error("--columns must be a positive integer")
    if len(args.chars) < 2:
        parser.error("--chars must contain at least two characters")
    if not 0 <= args.saturation <= 3:
        parser.error("--saturation must be between 0 and 3")
    if args.font_size < 1:
        parser.error("--font-size must be a positive integer")

    writer = None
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

        frame = rotate_frame(frame, args.rotation)
        pygame.init()
        font = pygame.font.SysFont("Consolas", args.font_size, bold=True)
        cell_width = max(1, font.size("M")[0])
        cell_height = max(1, font.get_linesize())
        height, width = frame.shape[:2]
        rows = calculate_rows(width, height, args.columns, cell_width, cell_height)
        render_size = (args.columns * cell_width, rows * cell_height)
        render_surface = pygame.Surface(render_size)
        if args.windowed:
            screen = pygame.display.set_mode(render_size)
        else:
            screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        video_title = os.path.splitext(os.path.basename(args.video))[0].replace("_", " ").strip()
        pygame.display.set_caption(f"ASCII Video - {video_title or 'Playback'}")
        clock = pygame.time.Clock()

        fps = capture.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30
        fps = min(fps, 60)
        total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            total_frames = 1
        duration = total_frames / fps
        frame_number = 1
        if args.output:
            quality_dimensions = {
                "720p": 1280,
                "1080p": 1920,
                "1440p": 2560,
                "4k": 3840,
            }
            output_size = calculate_output_dimensions(
                width, height, quality_dimensions[args.output_quality]
            )
            writer = cv2.VideoWriter(
                args.output,
                cv2.VideoWriter_fourcc(*"mp4v"),
                fps,
                output_size,
            )
            if not writer.isOpened():
                print(f"Cannot create output video: {args.output}", file=sys.stderr)
                return 1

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
                if args.saturation != 1.0:
                    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
                    hsv[:, :, 1] = cv2.convertScaleAbs(
                        hsv[:, :, 1], alpha=args.saturation
                    )
                    small = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
                render_surface.fill((0, 0, 0))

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
                        render_surface.blit(
                            font.render(character, True, color),
                            (x * cell_width, y * cell_height),
                        )
                if writer is not None:
                    rgb_frame = pygame.surfarray.array3d(render_surface).transpose(
                        1, 0, 2
                    )
                    bgr_frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
                    high_quality_frame = cv2.resize(
                        bgr_frame, output_size, interpolation=cv2.INTER_CUBIC
                    )
                    writer.write(high_quality_frame)
                ok, frame = capture.read()
                if ok:
                    frame = rotate_frame(frame, args.rotation)
                    frame_number = min(total_frames, frame_number + 1)
                if not ok:
                    if not args.loop:
                        break
                    capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    ok, frame = capture.read()
                    if not ok:
                        print(f"Cannot restart video: {args.video}", file=sys.stderr)
                        return 1
                    frame = rotate_frame(frame, args.rotation)
                    frame_number = 1

            if args.windowed:
                screen.blit(render_surface, (0, 0))
            else:
                screen.fill((3, 6, 12))
                screen_width, screen_height = screen.get_size()
                scale = min(
                    screen_width / render_size[0],
                    screen_height / render_size[1],
                )
                display_size = (
                    max(1, round(render_size[0] * scale)),
                    max(1, round(render_size[1] * scale)),
                )
                display_surface = pygame.transform.smoothscale(
                    render_surface, display_size
                )
                screen.blit(
                    display_surface,
                    (
                        (screen_width - display_size[0]) // 2,
                        (screen_height - display_size[1]) // 2,
                    ),
                )

            progress = calculate_playback_progress(frame_number, total_frames)
            draw_playback_hud(
                screen,
                video_title or "ASCII Video",
                paused,
                progress,
                format_time(frame_number / fps),
                format_time(duration),
                writer is not None,
            )
            pygame.display.flip()

            clock.tick(fps if not paused else 30)

        return 0
    finally:
        if writer is not None:
            writer.release()
        capture.release()
        pygame.quit()


if __name__ == "__main__":
    raise SystemExit(main())
