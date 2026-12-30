import csv
import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from src.compare_variants import Incomplete, compare


class Comparison(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(Path("variants.yaml").read_text())
        with open("fixtures/runs.csv", newline="") as source:
            self.rows = list(csv.DictReader(source))
        self.first = next(r for r in self.rows if r["variant"] == "narrow")

    def check(self, name="narrow"):
        with redirect_stdout(StringIO()):
            return compare(self.plan, self.rows, name)

    def test_shuffled_pairs(self):
        self.rows.reverse()
        self.assertEqual(self.check(), [])

    def test_speed_cannot_buy_quality(self):
        self.assertEqual(self.check("omit"), ["ap loss 6", "small loss 11"])

    def test_limits_are_inclusive(self):
        for row in self.rows:
            if row["variant"] == "narrow":
                row.update(ap="61", small="43", unique_mib="48", context_mib="12",
                           p95_ms="68" if row["load"] == "slow" else "77")
        self.assertEqual(self.check(), [])

    def test_bad_load_does_not_average_away(self):
        self.first.update(fps="7.9", p95_ms="80", context_mib="12.1")
        self.assertEqual(self.check(), ["slow latency", "slow throughput", "slow context_mib"])

    def test_interrupted_or_absent(self):
        for name in ("local", "partial"):
            with self.subTest(name=name), self.assertRaises(Incomplete):
                self.check(name)

    def test_mixed_checkpoint(self):
        with self.assertRaisesRegex(ValueError, "epoch"):
            self.check("early")

    def test_drift_and_parity(self):
        for key in ("input", "initial", "updates", "stack", "output_diff"):
            previous = self.first[key]
            self.first[key] = "1"
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key.split("_")[0]):
                self.check()
            self.first[key] = previous

    def test_duplicate_reference(self):
        self.rows.append(self.rows[0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.check()

    def test_missing_measurement(self):
        self.first["small"] = ""
        with self.assertRaises(Incomplete):
            self.check()

    def test_bogus_measurements(self):
        for value in ("NaN", "-1", "Infinity", "101", "bad"):
            self.first["ap"] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "invalid"):
                self.check()

    def test_inconsistent_quality(self):
        self.first["small"] = "42"
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            self.check()

    def test_missing_pair_field(self):
        for key in ("load", "repeat"):
            previous = self.first[key]
            self.first[key] = ""
            with self.subTest(key=key), self.assertRaisesRegex(Incomplete, key):
                self.check()
            self.first[key] = previous
