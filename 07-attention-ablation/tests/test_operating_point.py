import csv
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction

from src.operating_point import FIXTURE, Pending, compare, read_rows


def ranked():
    return sorted(read_rows(), key=lambda row: (row["arm"], row["rank"]))


class OperatingPoint(unittest.TestCase):
    def setUp(self):
        self.rows = ranked()

    def test_better_ap_loses_one_detection(self):
        a, b, decision = compare(self.rows[::-1])
        self.assertEqual((a.ap, b.ap), (Fraction(23, 36), 1))
        self.assertEqual((a.fn, a.fp, b.fn, b.fp), (0, 1, 1, 0))
        self.assertEqual(a.hits - b.hits, {"g3"})
        self.assertEqual(a.budget_hits, b.budget_hits)
        self.assertEqual(decision, "REJECT")

    def test_inclusive_threshold_and_tied_fp_over_budget(self):
        self.rows[6]["score"] = self.rows[7]["score"] = "0.70"
        a, b, decision = compare(self.rows, diagnostic_budget=0)
        self.assertEqual((a.budget_hits, b.budget_hits), (set(), {"g1", "g2"}))
        self.assertEqual((b.fn, b.fp, b.ap, decision), (0, 1, Fraction(11, 12), "REVIEW"))
        self.rows[6]["truth"], self.rows[7]["truth"] = "-", "g3"
        self.rows[6]["matched"], self.rows[7]["matched"] = "0", "1"
        self.assertEqual(compare(self.rows, 0)[1], b)

    def test_count_can_hide_replacement(self):
        self.rows[2]["score"] = "0.69"
        self.rows[3]["score"] = "0.68"
        self.rows[5]["score"] = "0.65"
        self.rows[1]["truth"], self.rows[3]["truth"] = "g3", "g1"
        a, b, decision = compare(self.rows)
        self.assertEqual(decision, "REVIEW")
        self.assertEqual(a.fn, b.fn)
        self.assertEqual((a.hits - b.hits, b.hits - a.hits), ({"g3"}, {"g1"}))

    def test_fp_limit_alone_rejects(self):
        self.rows[3]["score"] = "0.69"
        self.rows[6].update(score="0.80", matched="0", truth="-")
        self.rows[7]["score"] = "0.75"
        a, b, decision = compare(self.rows)
        self.assertEqual((a.fn, b.fn, b.fp, decision), (1, 1, 2, "REJECT"))

    def test_missing_evidence_is_pending(self):
        for rows in (self.rows[:4], self.rows[:-1], []):
            with self.assertRaises(Pending):
                compare(rows)
        self.rows[1]["score"] = ""
        with self.assertRaises(Pending):
            compare(self.rows)

    def test_invalid_arm_takes_priority_over_missing_rank(self):
        for missing, repeated in ((0, 5), (7, 2)):
            rows = ranked()
            rows[repeated]["truth"] = "g1"
            rows.pop(missing)
            with self.assertRaisesRegex(ValueError, "repeated truth"):
                compare(rows)

    def test_unterminated_csv_field(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.csv"
            path.write_text(FIXTURE.read_text().rstrip()[:-1] + '"0')
            with self.assertRaises(csv.Error):
                read_rows(path)

    def test_invalid_contract_or_rank(self):
        for key, value in (("threshold", "0.69"), ("cohort", "other"), ("ties", "split"),
                           ("score", "1.01"), ("score", "NaN"), ("rank", "1"),
                           ("score", "0.99"), ("truth", "g1"), ("truth", "g9"),
                           ("matched", "0")):
            rows = ranked()
            rows[5][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(rows)
        with self.assertRaises(ValueError):
            compare(self.rows, -1)
