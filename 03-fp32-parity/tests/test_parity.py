import json
import unittest
from pathlib import Path

from src.check_parity import compare, f32, forward, restore, select, tensor


class ParityTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(Path("fixtures/pair.json").read_text())

    def test_binary32_rounding_and_invalid_numbers(self):
        self.assertEqual(f32(1 + 2**-24), 1)
        self.assertNotEqual(f32(1 + 2**-23), 1)
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            f32(float("nan"))

    def test_identical_pair_and_known_output(self):
        self.assertEqual(compare(self.cfg)[0], [])
        raw = forward(tensor(self.cfg["inputs"]), self.cfg["reference"])
        self.assertEqual(restore(raw[1][0], self.cfg), (1.5, 1, 5.5, 5))
        self.assertEqual(select(raw, self.cfg)[2], [(2, "B"), (1, "A")])

    def test_activation_has_no_weights(self):
        errors, _ = compare(self.cfg, "activation")
        self.assertIn("activation mismatch", errors)
        self.assertIn("score out of tolerance", errors)
        self.assertIn("operating mismatch", errors)
        self.assertNotIn("weight mismatch", errors)

    def test_self_check_hides_a_shared_mistake(self):
        rebuilt = {**self.cfg["candidate"], "activation": "SiLU"}
        shared = {**self.cfg, "reference": rebuilt, "candidate": rebuilt}
        self.assertEqual(compare(shared)[0], [])
        against_saved = {**self.cfg, "candidate": rebuilt}
        self.assertIn("activation mismatch", compare(against_saved)[0])

    def test_structure_checked_even_when_values_match(self):
        for row in self.cfg["inputs"]:
            row["features"] = [[0, 0, 0], [0, 0, 0]]
        self.assertEqual(compare(self.cfg, "activation")[0], ["activation mismatch"])

    def test_rank_change_inside_tolerance(self):
        self.assertEqual(compare(self.cfg, "rank")[0],
                         ["rank mismatch", "NMS mismatch", "operating mismatch"])
        self.cfg["score_atol"] = 2**-23
        self.assertNotIn("score out of tolerance", compare(self.cfg, "rank")[0])
        self.cfg["score_atol"] /= 2
        self.assertIn("score out of tolerance", compare(self.cfg, "rank")[0])

    def test_threshold_ties_and_cross_class_overlap(self):
        box = (0, 2, 2, 4)
        raw = [(box, (f32(0.7), f32(0.7))), (box, (0, f32(0.7)))]
        self.assertEqual(select(raw, self.cfg)[2], [(0, "A"), (1, "B")])

    def test_restore_offset_despite_identical_raw_values(self):
        self.assertEqual(compare(self.cfg, "padding")[0],
                         ["restored box out of tolerance"])

    def test_preconditions(self):
        for fault in ("input", "weight"):
            self.assertEqual(compare(self.cfg, fault), ([fault + " mismatch"], []))
