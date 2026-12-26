import unittest

import numpy as np

from ascii_to_video import (
    brightness_to_character,
    calculate_output_dimensions,
    calculate_playback_progress,
    calculate_rows,
    format_time,
    rotate_frame,
)


class BrightnessMappingTests(unittest.TestCase):
    def test_maps_dark_and_bright_endpoints(self):
        self.assertEqual(brightness_to_character(0), " ")
        self.assertEqual(brightness_to_character(255), "@")

    def test_uses_custom_character_ramp(self):
        self.assertEqual(brightness_to_character(255, "ab"), "b")

    def test_rejects_invalid_brightness_and_ramp(self):
        with self.assertRaises(ValueError):
            brightness_to_character(256)
        with self.assertRaises(ValueError):
            brightness_to_character(100, "x")


class FrameDimensionsTests(unittest.TestCase):
    def test_preserves_aspect_ratio_with_font_cell_correction(self):
        self.assertEqual(calculate_rows(640, 480, 80, 8, 16), 30)

    def test_rejects_non_positive_dimensions(self):
        with self.assertRaises(ValueError):
            calculate_rows(640, 0, 80, 8, 16)

    def test_scales_output_to_full_hd_and_preserves_aspect_ratio(self):
        self.assertEqual(calculate_output_dimensions(854, 480, 1920), (1920, 1080))
        self.assertEqual(calculate_output_dimensions(480, 854, 1920), (1080, 1920))

    def test_rejects_invalid_output_dimensions(self):
        with self.assertRaises(ValueError):
            calculate_output_dimensions(0, 854, 1920)


class FrameRotationTests(unittest.TestCase):
    def test_rotates_frame_90_degrees_left(self):
        frame = np.array([[1, 2, 3], [4, 5, 6]])[:, :, None]
        rotated = rotate_frame(frame, "left")
        self.assertEqual(rotated[:, :, 0].tolist(), [[3, 6], [2, 5], [1, 4]])

    def test_can_keep_original_orientation(self):
        frame = np.zeros((2, 3, 3), dtype=np.uint8)
        self.assertIs(rotate_frame(frame, "none"), frame)


class PlaybackHudTests(unittest.TestCase):
    def test_formats_elapsed_time(self):
        self.assertEqual(format_time(65), "01:05")
        self.assertEqual(format_time(3661), "1:01:01")

    def test_bounds_playback_progress(self):
        self.assertEqual(calculate_playback_progress(25, 100), 0.25)
        self.assertEqual(calculate_playback_progress(150, 100), 1.0)
        self.assertEqual(calculate_playback_progress(-2, 100), 0.0)


if __name__ == "__main__":
    unittest.main()
