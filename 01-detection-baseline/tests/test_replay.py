import json
import unittest
from pathlib import Path

from src.replay_boxes import errors, geometry, iou, preprocess, replay, transform


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.f = json.loads(Path("fixtures/frame.json").read_text())

    def test_stride_and_asymmetric_padding(self):
        p = preprocess(self.f)
        self.assertEqual(p[5][9], [10, 60, 180])
        self.assertEqual(p[7][2], [200, 70, 40])
        self.assertEqual(p[8][2], [0, 0, 0])
        self.f["stride"] -= 1
        with self.assertRaisesRegex(ValueError, "stride"):
            preprocess(self.f)

    def test_round_trip_with_rounded_resize(self):
        self.f["target"] = [9, 11]
        g = geometry(self.f)
        self.assertEqual(g, (1.5, 4/3, 0, 3))
        box = [1, 1, 3, 3]
        restored = transform(transform(box, g), g, True)
        for a, b in zip(box, restored):
            self.assertAlmostEqual(a, b, delta=1e-9)

    def test_bad_preprocessing(self):
        for fault, msg in [("padding", "round trip"), ("channels", "RGB")]:
            with self.assertRaisesRegex(ValueError, msg):
                replay(self.f, fault=fault)

    def test_competition_before_nms(self):
        kept, trace = replay(self.f)
        self.assertIn("p/B competition lost to A", trace)
        self.assertIn("q/A suppressed by p/A", trace)
        self.assertEqual(errors(self.f, kept, "A"), (1, 1, 0))
        self.assertEqual(errors(self.f, kept, "B"), (0, 0, 1))
        self.f["threshold"] = 0
        self.assertEqual(errors(self.f, replay(self.f)[0], "B"), (0, 0, 1))

    def test_multi_keeps_overlapping_classes(self):
        kept, _ = replay(self.f, True)
        self.assertEqual(errors(self.f, kept, "B"), (1, 0, 0))
        self.assertEqual(errors(self.f, kept, "A"), (1, 1, 0))

    def test_inclusive_score_exclusive_suppression(self):
        self.f["threshold"] = 0.75
        self.f["nms_iou"] = 7/9
        kept, _ = replay(self.f)
        self.assertEqual([k[1] for k in kept], ["p", "q", "r"])
        self.assertEqual(iou(kept[0][3], kept[2][3]), 0)

    def test_unknown_and_reviewed_empty(self):
        kept, _ = replay(self.f)
        self.f["truth"]["A"] = []
        self.assertEqual(errors(self.f, kept, "A"), (0, 2, 0))
        self.f["reviewed"] = []
        self.assertIsNone(errors(self.f, kept, "A"))
        self.f["reviewed"] = ["A"]
        self.f["truth"]["A"] = None
        self.assertIsNone(errors(self.f, replay(self.f)[0], "A"))
        self.f["truth"].clear()
        self.assertIsNone(errors(self.f, kept, "A"))
