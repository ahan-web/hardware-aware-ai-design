import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from src.compare_paths import Incomplete, check_outputs, evaluate, p95, paired


class Paths(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("fixtures/output.json").read_text())
        self.runs = json.loads(Path("fixtures/runs.json").read_text())

    def check(self, load):
        with redirect_stdout(StringIO()):
            return evaluate(self.data, self.runs, load)

    def test_padding_ignored(self):
        self.data["frames"][1]["direct"][3:5] = [0, 0]
        check_outputs(self.data)

    def test_wrong_row_step(self):
        with self.assertRaisesRegex(ValueError, "frame 0, row 1"):
            check_outputs(self.data, 3)
        for stride in (2, 8):
            with self.subTest(stride=stride), self.assertRaises(ValueError):
                check_outputs(self.data, stride)

    def test_last_logical_byte(self):
        self.data["frames"][1]["direct"][12] += 1
        with self.assertRaisesRegex(ValueError, "frame 1, row 2"):
            self.check("steady")

    def test_one_wrong_byte_blocks_even_a_one_ms_candidate(self):
        for row in self.runs:
            if row["load"] == "steady" and row["path"] == "direct":
                row["latency_ms"] = [1] * 20
        self.assertEqual(paired(self.data, self.runs, "steady"), (52, 1))
        self.assertEqual(self.check("steady"), [])
        self.data["frames"][0]["direct"][5] ^= 1
        with self.assertRaisesRegex(ValueError, "frame 0, row 1"):
            self.check("steady")
        self.runs.clear()
        with self.assertRaisesRegex(ValueError, "frame 0, row 1"):
            self.check("steady")

    def test_zero_codes_with_plausible_timing(self):
        for frame in self.data["frames"]:
            frame["direct"] = [0] * len(frame["direct"])
        self.assertEqual(paired(self.data, self.runs, "steady"), (52, 48))
        with self.assertRaisesRegex(ValueError, "frame 0, row 0"):
            self.check("steady")

    def test_missing_frame(self):
        self.data["frames"].pop()
        with self.assertRaises(Incomplete):
            self.check("steady")

    def test_truncated_output(self):
        self.data["frames"][0]["direct"].pop()
        with self.assertRaises(Incomplete):
            self.check("steady")

    def test_nearest_rank(self):
        self.assertEqual(p95(list(range(20, 0, -1))), 19)
        with self.assertRaises(Incomplete):
            p95([1] * 19)
        with self.assertRaises(ValueError):
            p95([1] * 19 + [float("nan")])

    def test_pairing_independent_of_file_order(self):
        self.runs.reverse()
        self.assertEqual(paired(self.data, self.runs, "open"), (35, 38))
        self.assertEqual(paired(self.data, self.runs, "steady"), (52, 48))
        self.assertEqual(paired(self.data, self.runs, "sparse"), (40, 48))

    def test_decision_by_load(self):
        self.assertEqual(self.check("steady"), [])
        self.assertEqual(self.check("sparse"), ["sparse p95 regression"])

    def test_equal_latency_allowed(self):
        for row in self.runs:
            if row["load"] == "sparse":
                row["latency_ms"] = [44] * 20
        self.assertEqual(self.check("sparse"), [])

    def test_equal_throughput_insufficient(self):
        for row in self.runs:
            if row["load"] == "open":
                row["completions"] = 140
        self.assertEqual(self.check("steady"), ["no throughput gain"])

    def test_mixed_runs(self):
        for key in ("inputs", "model", "order", "window_ms"):
            value = self.runs[0][key]
            self.runs[0][key] = "other"
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check("steady")
            self.runs[0][key] = value

    def test_missing_or_duplicate(self):
        self.runs.pop()
        with self.assertRaises(Incomplete):
            self.check("sparse")
        self.runs.append(self.runs[-1])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.check("sparse")

    def test_boolean_latency(self):
        with self.assertRaisesRegex(ValueError, "latency"):
            p95([1] * 19 + [True])

    def test_boolean_pair_and_order(self):
        for key in ("pair", "order"):
            self.runs[0][key] = True
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                self.check("steady")
            self.runs[0][key] = 1
