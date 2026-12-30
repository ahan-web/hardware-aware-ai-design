import json
import unittest
from pathlib import Path

from src.trace_candidates import iou, replay


class Replay(unittest.TestCase):
    def setUp(self):
        self.frame = json.loads(Path("fixtures/candidates.json").read_text())

    def test_distinct_stages(self):
        table, missing = replay(self.frame)
        self.assertEqual(missing, ["g3"])
        self.assertEqual(table, {
            "p/A": "kept, matched g1", "p/B": "kept, matched g2",
            "q/A": "suppressed by p/A", "r/B": "below threshold",
            "s/C": "kept, unreviewed", "t/A": "kept, unmatched"})

    def test_lower_threshold_cannot_undo_site_selection(self):
        for threshold in (0, 0.5):
            table, missing = replay(self.frame, threshold, top_only=True)
            self.assertEqual(table["p/B"], "site winner p/A")
            self.assertIn("g2", missing)

    def test_agnostic_removes_second_label(self):
        table, missing = replay(self.frame, agnostic=True)
        self.assertEqual(table["p/B"], "suppressed by p/A")
        self.assertEqual(missing, ["g2", "g3"])

    def test_cross_class_suppression_between_sites_after_top_only(self):
        self.frame["sites"][1]["scores"] = {"B": 0.81}
        aware, missed = replay(self.frame, top_only=True)
        self.assertEqual(aware["q/B"], "kept, matched g2")
        self.assertEqual(missed, ["g3"])
        across, missed = replay(self.frame, top_only=True, agnostic=True)
        self.assertEqual(across["q/B"], "suppressed by p/A")
        self.assertEqual(across["p/B"], "site winner p/A")
        self.assertEqual(missed, ["g2", "g3"])

    def test_inclusive_score(self):
        self.assertEqual(replay(self.frame, 0.42)[1], [])
        self.assertEqual(replay(self.frame, 0.42001)[1], ["g3"])

    def test_iou(self):
        self.assertAlmostEqual(iou([2, 2, 10, 10], [3, 2, 11, 10]), 7 / 9)
        self.assertEqual(iou([0, 0, 1, 1], [1, 0, 2, 1]), 0)

    def test_exact_half_survives_nms_and_matches(self):
        self.frame["sites"][1]["box"] = [2, 2, 6, 10]
        self.frame["targets"][0]["box"] = [2, 2, 6, 10]
        table, _ = replay(self.frame)
        self.assertEqual(table["p/A"], "kept, matched g1")
        self.assertEqual(table["q/A"], "kept, unmatched")

    def test_deterministic_ties(self):
        self.frame["sites"][0]["scores"] = {"B": 0.81, "A": 0.81}
        self.frame["sites"].reverse()
        table, _ = replay(self.frame, top_only=True)
        self.assertEqual(table["p/B"], "site winner p/A")
        self.assertEqual(table["q/A"], "suppressed by p/A")

    def test_unreviewed_targets_excluded(self):
        self.frame["reviewed"] = []
        table, missing = replay(self.frame)
        self.assertEqual(missing, [])
        self.assertEqual(table["t/A"], "kept, unreviewed")

    def test_invalid_score(self):
        for value in (1.1, -0.01, float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                replay(self.frame, value)

    def test_duplicate_id(self):
        self.frame["sites"][1]["id"] = "p"
        with self.assertRaisesRegex(ValueError, "duplicate"):
            replay(self.frame)

    def test_invalid_geometry(self):
        self.frame["sites"][0]["box"][2] = 2
        with self.assertRaisesRegex(ValueError, "box"):
            replay(self.frame)

    def test_score_mapping(self):
        for scores in ([0.7], {"A": True}, {"B": "0.3"}):
            self.frame["sites"][0]["scores"] = scores
            with self.subTest(scores=scores), self.assertRaisesRegex(ValueError, "scores"):
                replay(self.frame)
