import json
import unittest
from pathlib import Path

from src.inspect_outputs import decode, inspect


class OutputTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(Path("fixtures/outputs.json").read_text())

    def test_split(self):
        report = inspect(self.doc, "split")
        self.assertIn("0.87109375", report)
        self.assertIn("threshold_changes(A,B)=(0, 0)", report)

    def test_packed_rounding(self):
        ref = self.doc["reference"]
        rows = []
        for i in range(2):
            rows.extend(ref["boxes"][4*i:4*i+4] + ref["scores"][2*i:2*i+2])
        self.assertEqual([round(x / 4) - 128 for x in rows],
                         self.doc["buffers"]["joined"]["data"])
        with self.assertRaisesRegex(ValueError, r"zeros=4/4.*0\.87.*\(1, 1\)"):
            inspect(self.doc, "packed")

    def test_float_once(self):
        self.assertIn("zeros=0/4", inspect(self.doc, "float"))
        with self.assertRaisesRegex(ValueError, "already floating"):
            inspect(self.doc, "twice")

    def test_swapped(self):
        with self.assertRaisesRegex(ValueError, "name/order"):
            inspect(self.doc, "swapped")

    def test_metadata(self):
        for index, field, change in [(1, "shape", [1, 4]), (2, "dtype", "uint8"),
                                     (3, "scale", 0.5), (4, "zero point", 0)]:
            with self.subTest(field=field):
                doc = json.loads(Path("fixtures/outputs.json").read_text())
                doc["buffers"]["ab"]["meta"][index] = change
                with self.assertRaisesRegex(ValueError, field):
                    inspect(doc, "split")

    def test_signed_range(self):
        spec = ["x", [2], "int8", 0.5, -1]
        buf = {"meta": spec, "data": [-128, 127]}
        self.assertEqual(decode(spec, buf, "dequantize"), [-63.5, 64.0])
        buf["data"][1] = 128
        with self.assertRaisesRegex(ValueError, "INT8"):
            decode(spec, buf, "dequantize")

    def test_short_buffer(self):
        self.doc["buffers"]["xy"]["data"].pop()
        with self.assertRaisesRegex(ValueError, "element count"):
            inspect(self.doc, "split")

    def test_threshold_equality_even_inside_tolerance(self):
        self.doc["limits"]["threshold"] = 0.73046875
        with self.assertRaisesRegex(ValueError, r"\(0, 1\)"):
            inspect(self.doc, "split")

    def test_missing_reference(self):
        del self.doc["reference"]
        with self.assertRaises(KeyError):
            inspect(self.doc, "split")
