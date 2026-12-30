import json
import unittest
from pathlib import Path

from src.frame_timeline import audit


class TimelineTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(Path("fixtures/timeline.json").read_text())

    def test_overlap_and_drain(self):
        report, issues = audit(self.doc, "base")
        self.assertFalse(issues)
        self.assertIn("both=29 carry_in=[-1] carry_out=[29]", report[0])
        self.assertIn("bins=[15, 15] fps=15 display=30 receive=30", report[1])
        self.assertIn("latency_samples=30 reserve_p95_ms=91 camera_p95_ms=85", report[2])

    def test_exact_second(self):
        report, issues = audit(self.doc, "boundary")
        self.assertIn("bins=[14, 16] fps=15", report[1])
        self.assertEqual(issues, ["second 0 short by 1"])

    def test_end_is_excluded(self):
        self.doc["cases"]["base"]["29"] = {"collect": 1990, "done": 2000}
        report, issues = audit(self.doc, "base")
        self.assertFalse(issues)
        self.assertIn("carry_out=[29]", report[0])

    def test_tail_outside_p95(self):
        report, issues = audit(self.doc, "waiting")
        self.assertIn("reserve_p95_ms=91", report[2])
        self.assertEqual(issues, ["ID 7 deadline exceeded: 186 ms"])

    def test_deadline_inclusive(self):
        self.doc["deadline_ms"] = 91
        self.assertFalse(audit(self.doc, "base")[1])

    def test_duplicate_and_reversal(self):
        for case, reason in [("duplicate", "duplicate ID"), ("reverse", "reversal at collect")]:
            with self.subTest(case=case), self.assertRaisesRegex(ValueError, reason):
                audit(self.doc, case)

    def test_receiver_clock(self):
        self.doc["receiver_minus_board_ms"] = None
        with self.assertRaisesRegex(KeyError, "alignment"):
            audit(self.doc, "base")
        self.doc["receiver_minus_board_ms"] = 5016
        with self.assertRaisesRegex(ValueError, "reversal at receive"):
            audit(self.doc, "base")

    def test_missing_receipt(self):
        report, issues = audit(self.doc, "no-receipt")
        self.assertIn("display=30 receive=29", report[1])
        self.assertEqual(issues, ["ID 8 missing receive"])

    def test_missing_display(self):
        self.assertEqual(audit(self.doc, "no-display")[1], ["ID 8 missing display"])

    def test_missing_finish_is_not_carry(self):
        report, issues = audit(self.doc, "unfinished")
        self.assertIn("carry_out=[29]", report[0])
        self.assertIn("latency_samples=29", report[2])
        self.assertIn("ID 9 missing done", issues)

    def test_reservation_gap(self):
        self.doc["frames"].pop(6)
        self.assertIn("reservation IDs missing=[5] extra=[]", audit(self.doc, "base")[1])

    def test_incomplete_camera_event(self):
        with self.assertRaisesRegex(KeyError, "missing camera"):
            audit(self.doc, "partial")
