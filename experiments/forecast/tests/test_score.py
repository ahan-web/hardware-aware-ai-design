import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

import protocol as p
import score as s


class Forecast(unittest.TestCase):
    def test_preserved_host_run(self):
        with contextlib.redirect_stdout(io.StringIO()):
            s.replay(p.ROOT)
        runs = s.observations(p.ROOT)
        self.assertEqual(len(runs), 144)
        self.assertEqual(s.cell(runs, "max37", "regular"), ("overload", None))
        self.assertEqual(s.width_interval(runs)[-1], "unresolved")

    def test_repeat_is_separate(self):
        repeat = p.ROOT / "repeat"
        with contextlib.redirect_stdout(io.StringIO()):
            s.replay(repeat)
        self.assertNotEqual((repeat / "lock.csv").read_bytes(), (p.ROOT / "lock.csv").read_bytes())
        results = s.observations(repeat)
        self.assertEqual(len(results), 144)
        self.assertEqual(s.width_interval(results)[-1], "unresolved")

    def test_separation(self):
        self.assertEqual(len(p.targets()), 12)
        self.assertTrue(set(m[:-2] for m in p.CAL).isdisjoint(m[:-2] for m in p.STRUCTURE))
        self.assertTrue(all(m.startswith("sum") for m in p.WIDTH))
        self.assertTrue(all(load != "open" for _, load, _ in p.targets()))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("calibration", "manifest", "split"):
                shutil.copy(p.ROOT / (name + ".csv"), folder)
            self.assertEqual(len(p.fit(folder, "T0", "stamp")), 12)
            with self.assertRaises(FileNotFoundError):
                p.fit(folder, "T1", "stamp")

    def test_leaks_and_tampering(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for src in p.ROOT.glob("*.csv"):
                shutil.copy(src, folder)
            for name, old, new in [
                    ("manifest", "max21,max", "max21,sum"),
                    ("split", "max21,regular,structure", "max21,regular,fit"),
                    ("calibration", "sum21,regular", "sum21,sparse"),
                    ("calibration", "sum21,regular", "max21,regular"),
                    ("build", "stride", "observed_ms"),
                    ("T0", "sparse", "regular"),
                    ("T1", "sum21", "sum20"),
                    ("lock", "2027-", "2001-")]:
                with self.subTest(name=name, old=old):
                    path = folder / (name + ".csv")
                    data = path.read_text()
                    self.assertIn(old, data)
                    path.write_text(data.replace(old, new, 1))
                    with self.assertRaises(ValueError):
                        s.verify(folder)
                    path.write_text(data)

    def test_event_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("calibration", "runs", "events"):
                shutil.copy(p.ROOT / (name + ".csv"), folder)
            path = folder / "events.csv"
            lines = path.read_text().splitlines(True)
            for changed in (lines[2:], [lines[1], *lines[1:]],
                            [lines[1].rstrip()[:-1] + "0\n", *lines[2:]]):
                path.write_text(lines[0] + "".join(changed))
                with self.assertRaises(ValueError):
                    s.observations(folder)

    def test_overload_is_a_false_pass_at_the_deadline(self):
        runs = {("max21", "regular", 1): ("overload", None)}
        forecasts = {("max21", "regular", "T0"): p.DEADLINE}
        errors, summary = s.score(runs, forecasts)
        row, = [r for r in errors if r[0:2] == ["max21", "regular"] and r[3] == "T0"]
        self.assertEqual(row[6:], ["NA"] * 4 + ["false_pass"])
        totals, = [r for r in summary if r[:2] == ["structure", "T0"]]
        self.assertEqual(totals[2:], [2, 1, 0, 0, 0, 1, 0, "NA", "NA"])

    def test_missing_mismatch_and_invalid_predictions(self):
        self.assertEqual(s.cell({}, "sum19", "sparse"), ("missing", None))
        self.assertEqual(s.error(.1, "missing", None)[-1], "missing")
        self.assertEqual(s.error(.1, "mismatch", None)[-1], "mismatch")
        for bad in (-.01, "nan", "inf", "-inf", "missing-ms"):
            self.assertEqual(s.error(bad, "ok", .1)[-1], "invalid_prediction")
        self.assertEqual(s.error(None, "ok", .1)[-1], "missing_prediction")
        self.assertEqual(s.error(.5, "ok", 0)[-2:], ["NA", "false_reject"])
        self.assertEqual(s.error(.125, "ok", .25)[2:], [-.125, .125, 50, "pass"])

    def test_synthetic_quality_guards(self):
        self.assertEqual(s.quality(False, .2, .1, -3, -1), "diagnostic")
        self.assertEqual(s.quality(True, .2, .1, 1, -2), "reject")
        self.assertEqual(s.quality(True, .2, .1, -1, 1), "reject")
        self.assertEqual(s.quality(True, .2, -.1, 0, 0), "reject")
        self.assertEqual(s.quality(True, .2, None, 0, 0), "pending")
        self.assertEqual(s.quality(True, .2, .1, 0, 0), "review")
        self.assertEqual(s.quality(True, .2, float("nan"), 0, 0), "invalid")
