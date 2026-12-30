import json
import unittest
from pathlib import Path

from src.check_frame import canvas_pixels, corners, draw, fit, half_turn_box, orient, project, resize


class Geometry(unittest.TestCase):
    def setUp(self):
        self.frame = json.loads(Path("fixtures/frame.json").read_text())
        self.source = self.frame["size"]
        self.canvas = self.frame["canvas"]
        self.display = self.frame["display"]
        self.box = self.frame["box"]
        self.pixels = draw(self.frame)

    def test_mirrors_and_half_turn(self):
        for h, v, expected in [(False, False, [40, 80, 120, 160]),
                               (True, False, [80, 40, 160, 120]),
                               (False, True, [120, 160, 40, 80]),
                               (True, True, [160, 120, 80, 40])]:
            self.assertEqual(corners(orient(self.pixels, h, v)), expected)

    def test_preview_only_and_double_correction(self):
        captured = orient(self.pixels, True, True)
        preview = orient(captured, True, True)
        self.assertEqual(preview, self.pixels)
        self.assertEqual(orient(preview, True, True), captured)
        geometry = fit(self.source, self.canvas)
        model = canvas_pixels(captured, self.canvas, *geometry)
        self.assertNotEqual(model, canvas_pixels(preview, self.canvas, *geometry))
        self.assertEqual(model[7][12], 240)
        self.assertEqual(model[7][3], 0)

    def test_edges_and_pixel_indices(self):
        turned = half_turn_box(self.box, self.source)
        self.assertEqual(turned, [15, 3, 21, 9])
        self.assertEqual(half_turn_box(turned, self.source), self.box)
        rotated = orient(self.pixels, True, True)
        self.assertEqual(rotated[3][14:22], [0] + [240] * 6 + [0])

    def test_different_content_same_inverse(self):
        for shape, expected in [(self.display, [2, 5, 6, 11]), (self.source, [2, 6, 6, 10])]:
            geometry = fit(shape, self.canvas)
            box = project(self.box, self.source, *geometry)
            self.assertEqual(box, expected)
            self.assertEqual(project(box, self.source, *geometry, inverse=True), self.box)

    def test_wrong_inverse(self):
        via = fit(self.display, self.canvas)
        direct = fit(self.source, self.canvas)
        box = project(self.box, self.source, *via)
        self.assertEqual(project(box, self.source, *direct, inverse=True), [3, 1.5, 9, 10.5])

    def test_same_geometry_different_pixels(self):
        geometry = fit(self.display, self.canvas)
        once = canvas_pixels(self.pixels, self.canvas, *geometry)
        twice = canvas_pixels(resize(self.pixels, self.display), self.canvas, *geometry)
        self.assertEqual(once[5][2], 240)
        self.assertAlmostEqual(twice[5][2], 140.9375)
        self.assertEqual(once[7][3], twice[7][3])
        self.assertEqual(twice[0], [0] * 16)

    def test_odd_padding(self):
        self.assertEqual(fit([8, 4], [10, 10]), ((10, 5), (0, 2)))
        image = canvas_pixels([[1] * 8 for _ in range(4)], [10, 10], (10, 5), (0, 2))
        self.assertEqual([row[0] for row in image], [0] * 2 + [1] * 5 + [0] * 3)
