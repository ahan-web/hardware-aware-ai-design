import json
import unittest
from pathlib import Path

from src.review import review


class Review(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("fixtures/review.json").read_text())
        self.pairs = self.data["pairs"]

    def test_both_limits_inclusive(self):
        self.assertEqual(review(self.data), ("review", {
            "even AB": 3, "even BA": 2, "burst AB": 3, "burst BA": 2}, []))

    def test_tie_in_profile(self):
        self.data["profile"]["prepare"] = 8
        self.assertEqual(review(self.data)[0], "review")

    def test_unjustified_target(self):
        self.data["target"] = "select"
        with self.assertRaises(ValueError):
            review(self.data)

    def test_output(self):
        self.pairs[0]["B"][0][1] += 1
        self.assertEqual(review(self.data)[2], ["even AB p output"])

    def test_deadline_despite_saving(self):
        self.pairs[3]["B"][0][2] = 10
        self.pairs[3]["B"][1][2] = 15
        self.assertEqual(review(self.data)[2], ["burst BA s deadline"])

    def test_one_tick_short(self):
        self.pairs[3]["B"][0][2] = 13
        self.assertEqual(review(self.data)[2], ["burst BA saving"])

    def test_missing(self):
        self.pairs.pop()
        self.assertEqual(review(self.data)[::2], ("pending", ["missing burst BA"]))

    def test_known_failure_survives_missing_pair(self):
        self.pairs.pop()
        self.pairs[0]["B"][0][1] = 0
        self.assertEqual(review(self.data)[0], "reject")

    def test_duplicate(self):
        self.pairs.append(self.pairs[0])
        with self.assertRaises(ValueError):
            review(self.data)

    def test_wrong_order(self):
        self.pairs[0]["A"].reverse()
        with self.assertRaises(ValueError):
            review(self.data)

    def test_frame_missing(self):
        self.pairs[0]["B"].pop()
        with self.assertRaises(ValueError):
            review(self.data)

    def test_invalid_time(self):
        for bad in (0, -1, True, 1.5, None):
            self.pairs[0]["B"][0][2] = bad
            with self.subTest(ticks=bad), self.assertRaises(ValueError):
                review(self.data)

    def test_inconsistent_control(self):
        for arm in ("A", "B"):
            self.pairs[0][arm][0][1] += 1
        with self.assertRaisesRegex(ValueError, "inconsistent control"):
            review(self.data)
