import json
import unittest
from pathlib import Path

from src.trace_layout import trace


class Layout(unittest.TestCase):
    def setUp(self):
        self.planes = json.loads(Path("fixtures/planes.json").read_text())

    def test_packed_order_and_reference(self):
        self.assertEqual(trace(self.planes, "split"),
                         ("pack + mix", [13, 15, 14], [13, 15, 14], 6))

    def test_same_label_different_writes(self):
        staged = trace(self.planes, "staged")
        direct = trace(self.planes, "direct")
        self.assertEqual(staged[:3], direct[:3])
        self.assertEqual((staged[3], direct[3]), (6, 0))

    def test_hidden(self):
        self.assertIsNone(trace(self.planes, "opaque")[3])

    def test_fault(self):
        _, actual, expected, _ = trace(self.planes, "wrong")
        self.assertEqual(actual, [11, 17, 8])
        self.assertNotEqual(actual, expected)

    def test_single_position_masks_fault(self):
        for mode in ("wrong", "direct", "staged"):
            self.assertEqual(trace([[-2], [5]], mode)[1:3], ([1], [1]))

    def test_repeated_values_mask_fault(self):
        self.assertEqual(trace([[3, 3], [3, 3]], "wrong")[1:3], ([9, 9], [9, 9]))

    def test_longer_buffer(self):
        self.assertEqual(trace([[1] * 7, [0] * 7], "split")[3], 14)

    def test_invalid_inputs(self):
        for planes in (None, [], [[1]], [[], []], [[1], [1, 2]], [[True], [1]], [0, 1]):
            with self.subTest(planes=planes), self.assertRaises(ValueError):
                trace(planes, "direct")
