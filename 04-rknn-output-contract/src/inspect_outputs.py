"""Inspect a synthetic two-class detector interface."""

import argparse
import json
import math
import struct
from pathlib import Path


def decode(expected, buffer, operation):
    name, shape, dtype, scale, zero = expected
    meta = buffer["meta"]
    fields = ("name/order", "shape", "dtype", "scale", "zero point")
    if len(meta) != len(fields):
        raise ValueError(f"{name}: incomplete metadata")
    for field, actual, wanted in zip(fields, meta, expected):
        if actual != wanted or type(actual) != type(wanted):
            raise ValueError(f"{name}: {field} expected {wanted}, received {actual}")

    data = buffer["data"]
    if len(data) != math.prod(shape):
        raise ValueError(f"{name}: element count disagrees with shape")
    if dtype == "float32":
        if operation != "identity":
            raise ValueError(f"{name}: cannot dequantize an already floating output")
        if scale is not None or zero is not None:
            raise ValueError(f"{name}: unexpected quantization parameters")
        return [struct.unpack("f", struct.pack("f", x))[0] for x in data]

    if dtype != "int8" or operation != "dequantize":
        raise ValueError(f"{name}: unsupported dtype or decoder")
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError(f"{name}: invalid scale")
    if any(type(x) != int or not -128 <= x <= 127 for x in [zero, *data]):
        raise ValueError(f"{name}: value outside signed INT8")
    return [(x - zero) * scale for x in data]


def inspect(doc, case):
    layout, order, operation = doc["cases"][case]
    specs = doc["contracts"][layout]
    if len(specs) != len(order):
        raise ValueError("wrong number of branches")
    values = {}
    for spec, key in zip(specs, order):
        values[spec[0]] = decode(spec, doc["buffers"][key], operation)
    if "rows" in values:
        rows = values["rows"]
        values = {"boxes": [], "scores": []}
        for i in range(0, len(rows), 6):
            values["boxes"].extend(rows[i:i + 4])
            values["scores"].extend(rows[i + 4:i + 6])

    reference = doc["reference"]
    limits = doc["limits"]
    errors = {}
    for name in ("boxes", "scores"):
        ref, out = reference[name], values[name]
        if not ref or len(ref) != len(out) or not all(map(math.isfinite, ref + out)):
            raise ValueError(f"{name}: incomplete or nonfinite comparison")
        errors[name] = max(abs(x - y) for x, y in zip(ref, out))

    scores = values["scores"]
    flips = [sum((x >= limits["threshold"]) != (y >= limits["threshold"])
                 for x, y in zip(reference["scores"][c::2], scores[c::2]))
             for c in range(2)]
    report = (f"scores={scores} zeros={scores.count(0)}/{len(scores)} "
              f"max_box_error={errors['boxes']:.8g} max_score_error={errors['scores']:.8g} "
              f"threshold_changes(A,B)={tuple(flips)}")
    if errors["boxes"] > limits["box_error"] or errors["scores"] > limits["score_error"] or any(flips):
        raise ValueError("numeric or threshold mismatch: " + report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("case")
    args = parser.parse_args()
    try:
        print("PASS", inspect(json.loads(args.file.read_text()), args.case))
    except KeyError as exc:
        print("INCOMPLETE: missing case or field", exc)
        return 2
    except (ValueError, TypeError, OverflowError, OSError, struct.error) as exc:
        print("FAIL:", exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
