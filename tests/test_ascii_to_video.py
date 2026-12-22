import unittest

from ascii_to_video import brightness_to_character, calculate_rows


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


if __name__ == "__main__":
    unittest.main()
