import unittest

from src.width import POINTS, deltas


class Width(unittest.TestCase):
    def test_nonmonotone(self):
        self.assertEqual(deltas(POINTS[::-1]), [(19, 20, 3), (20, 21, -2)])

    def test_changed_width_cost_and_tie(self):
        other = [("out", 16, 37, 9), ("out", 16, 40, 8), ("out", 16, 49, 8)]
        self.assertEqual(deltas(other), [(37, 40, -1), (40, 49, 0)])

    def test_do_not_merge_axes_or_change_control(self):
        for extra in (("out", 16, 20, 8), ("in", 22, 17, 6), ("in", 20, 16, 7),
                      ("in", 22, 16, None), ("in", 22, 16, 0)):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                deltas(POINTS + [extra])
        with self.assertRaises(ValueError):
            deltas([])
