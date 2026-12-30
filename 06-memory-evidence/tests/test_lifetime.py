import unittest
from pathlib import Path

from src.tensor_lifetime import read_rows, summarize


class LifetimeTest(unittest.TestCase):
    def setUp(self):
        self.tensors = read_rows(Path("fixtures/profile.csv"))
        self.records = read_rows(Path("fixtures/allocations.csv"))

    def case(self, name):
        return [r for r in self.records if r["case"] == name]

    def test_alias_and_early_allocation(self):
        result = summarize(self.tensors, self.case("early"))
        self.assertEqual(result, dict(logical=736, live_capacity=640,
                                      allocated=1024, fast=384))

    def test_remove_view(self):
        self.tensors.pop(1)
        result = summarize(self.tensors, self.case("early"))
        self.assertEqual(result["logical"], 352 + 256)
        self.assertEqual(result["live_capacity"], 640)
        self.assertEqual(result["allocated"], 1024)

    def test_fixed_capacity(self):
        self.assertEqual(summarize(self.tensors, self.case("early")),
                         summarize(self.tensors, self.case("late")))
        self.assertEqual(summarize(self.tensors, self.case("off"))["fast"], 0)

    def test_exact_release_and_reuse(self):
        records = self.case("early")
        records[2]["begin"] = "4"
        self.assertEqual(summarize(self.tensors, records)["allocated"], 640)

    def test_last_use_inclusive(self):
        self.tensors[0]["last_use"] = "4"
        with self.assertRaisesRegex(ValueError, "outside allocation"):
            summarize(self.tensors, self.case("early"))

    def test_oversized_view(self):
        self.tensors[1]["bytes"] = "385"
        with self.assertRaisesRegex(ValueError, "invalid size"):
            summarize(self.tensors, self.case("early"))

    def test_reserved_only(self):
        with self.assertRaisesRegex(KeyError, "reserved only"):
            summarize(self.tensors, self.case("reserved"))

    def test_missing_mapping(self):
        with self.assertRaisesRegex(KeyError, "mapping for C"):
            summarize(self.tensors, self.case("missing"))

    def test_missing_release(self):
        records = self.case("early")
        records[0]["release"] = ""
        with self.assertRaisesRegex(KeyError, "release"):
            summarize(self.tensors, records)

    def test_duplicate_allocation(self):
        with self.assertRaisesRegex(ValueError, "duplicate allocation A"):
            summarize(self.tensors, self.case("duplicate"))
