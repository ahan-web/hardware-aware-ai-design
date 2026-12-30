import unittest

from src.check_split import audit, load
from src.paired_eval import evaluate, initial, predict, render, train


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.cfg, self.rows = load()
        self.frames = [render(row, self.cfg["seed"]) for row in self.rows
                       if row["split"] == "eval"]

    def test_disjoint_lineages_and_distinct_frames(self):
        audit(self.rows)
        for remix in (False, True):
            images = {str(render(r, self.cfg["seed"], remix)[1]) for r in self.rows}
            self.assertEqual(len(images), len(self.rows))

    def test_derivative_leaks_despite_new_id(self):
        for key in ("scene", "source"):
            _, rows = load()
            rows[-1][key] = rows[0][key]
            with self.assertRaisesRegex(ValueError, key + " leakage"):
                audit(rows)

    def test_duplicate_id(self):
        self.rows[1]["id"] = self.rows[0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit(self.rows)

    def test_missing_training_review(self):
        self.rows[0].pop("reviewed")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            audit(self.rows)

    def test_eval_is_frozen(self):
        self.rows[-1]["replace"] = "AB"
        with self.assertRaisesRegex(ValueError, "frozen"):
            audit(self.rows)

    def test_misaligned_or_short_prediction_list(self):
        pred = predict(self.frames, initial(731))
        for bad in (pred[::-1], pred[:-1]):
            with self.assertRaisesRegex(ValueError, "order"):
                evaluate(self.frames, bad, "B", self.cfg)

    def test_missing_label_and_reviewed_negative(self):
        box = (0, 0, 5, 5)
        frames = [("a", [], {}), ("b", [], {"B": []})]
        p = [(k, [("B", 0.8, box)]) for k in "ab"]
        self.assertEqual(evaluate(frames, p, "B", self.cfg), (1, 0, None, 0, 1, 0))

    def test_ranked_matching_and_boundaries(self):
        box = (0, 0, 4, 4)
        frames = [("a", [], {"A": [box, (6, 6, 8, 8)]})]
        p = [("a", [("A", 0.8, (5, 0, 9, 4)), ("A", 0.65, (0, 0, 2, 4)),
                    ("A", 0.64, box), ("A", 0.3, (6, 6, 8, 8))])]
        self.assertEqual(evaluate(frames, p, "A", self.cfg), (1, 2, 0.5, 1, 1, 1))

    def test_fixed_seed_and_measured_endpoints(self):
        w = initial(self.cfg["seed"])
        base = train(self.rows, self.cfg, False)
        remix = train(self.rows, self.cfg, True)
        self.assertNotEqual(w, base)
        self.assertNotEqual(base, remix)
        self.assertEqual(remix, train(self.rows, self.cfg, True))
        for weights, expected in [
            (w, [(0.408297, 0, 0, 6), (0.591667, 0, 0, 6)]),
            (base, [(0.883333, 3, 1, 3), (0.944444, 4, 0, 2)]),
            (remix, [(0.883333, 5, 1, 1), (0.885714, 3, 0, 3)]),
        ]:
            for cls, target in zip("AB", expected):
                n, pos, ap, tp, fp, fn = evaluate(
                    self.frames, predict(self.frames, weights), cls, self.cfg)
                self.assertEqual((n, pos), (9, 6))
                self.assertEqual((round(ap, 6), tp, fp, fn), target)
