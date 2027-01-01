import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from check import HERE, attempt, main, read_rows


class Change(unittest.TestCase):
    def setUp(self):
        self.state = json.loads((HERE / "manifest.json").read_text())
        self.previous = self.state["compatible"]["A"].copy()
        self.rows = sorted(read_rows(), key=lambda row: (row["arm"], row["rank"]))

    def check_previous(self, expected):
        self.assertEqual(attempt(self.state, self.rows), expected)
        self.assertEqual(self.state["active"], "A")
        self.assertEqual(self.state["compatible"]["A"], self.previous)

    def test_unreadable_and_malformed_manifest(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(StringIO()) as log:
            path = Path(folder) / "manifest.json"
            self.assertEqual(main(path), 2)
            path.write_text("{")
            self.assertEqual(main(path), 3)
            self.assertNotIn(folder, log.getvalue())

    def test_reject_twice(self):
        self.check_previous("REJECT")
        self.check_previous("REJECT")

    def test_bad_version_even_with_passing_scores(self):
        self.rows[6]["score"] = "0.70"
        for field in ("model", "preprocess", "output"):
            self.state["proposal"] = self.state["compatible"]["B"].copy()
            self.state["proposal"][field] = self.previous[field]
            self.check_previous("INVALID")

    def test_incomplete_or_invalid_preserves_previous(self):
        self.rows.pop()
        self.check_previous("PENDING")
        self.rows[2]["ties"] = "split"
        self.check_previous("INVALID")

    def test_compatible_positive_control(self):
        self.rows[6]["score"] = "0.70"
        self.assertEqual(attempt(self.state, self.rows), "REVIEW")
        self.assertEqual(self.state["active"], "B")
        self.assertEqual(self.state["compatible"]["B"], self.state["proposal"])
