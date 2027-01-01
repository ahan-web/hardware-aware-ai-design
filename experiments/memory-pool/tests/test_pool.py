import csv
import unittest
from pathlib import Path

import sweep as s


def trace(number):
    with (Path(s.__file__).parent / "events.csv").open() as f:
        return [row[2:] for row in csv.reader(f) if row[0] == str(number)]


class Pool(unittest.TestCase):
    def test_overlap_nested_and_disjoint(self):
        self.assertEqual(s.union([(64, 224), (0, 160), (2, 7), (300, 307)]), 231)

    def test_peaks_and_reservation(self):
        result = s.replay(1984, trace(22))
        self.assertEqual(result[:6], ["pass", 1643, 1451, 1984, 0, 2])
        self.assertEqual(result[7:], ["NA", 364, "yes"])
        self.assertEqual(s.replay(4096, trace(1))[3:5], [1984, 2112])

    def test_failure_with_spare_bytes(self):
        result = s.replay(1920, trace(19))
        self.assertEqual(result[:6], ["capacity", 1232, 1136, 1856, 64, 2])
        self.assertEqual(result[7:], ["out1", 273, "yes"])

    def test_missing_return_or_check(self):
        rows = trace(22)
        for bad in (rows[:-1], rows[1:], [r for r in rows if r[0] != "end"],
                    [r for r in rows if r[0] != "checked"]):
            with self.assertRaises(ValueError):
                s.replay(1984, bad)

    def test_offset_bounds_alignment_bypass(self):
        for op, offset in [("view", 100), ("take", 1)]:
            rows = trace(22)
            next(r for r in rows if r[0] == op)[2] = offset
            with self.assertRaises(ValueError):
                s.replay(1984, rows)
        for cap in (1983, 1920):
            with self.assertRaises(ValueError):
                s.replay(cap, trace(22))

    def test_nonrepeatable_limits(self):
        with self.assertRaises(ValueError):
            s.sweep(lambda n, cap: ["pass" if n == 1 else "capacity"])
