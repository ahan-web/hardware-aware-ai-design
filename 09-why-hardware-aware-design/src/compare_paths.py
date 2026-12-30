"""Check logical byte equality and compare paired synthetic I/O runs."""
import argparse
import json
import math
from fractions import Fraction
from statistics import mean


class Incomplete(ValueError):
    pass


def check_outputs(data, stride=None):
    width, height = data["width"], data["height"]
    pitch = data["stride"] if stride is None else stride
    if not 0 < width <= pitch or height <= 0:
        raise ValueError("invalid width, height or stride")
    if [f["id"] for f in data["frames"]] != ["tile-a", "tile-b"]:
        raise Incomplete("expected tile-a and tile-b in order")
    for n, frame in enumerate(data["frames"]):
        packed, direct = bytes(frame["packed"]), bytes(frame["direct"])
        if len(packed) != width * height or len(direct) != data["stride"] * height:
            raise Incomplete(f"unexpected buffer length in frame {n}")
        if (height - 1) * pitch + width > len(direct):
            raise ValueError("stride exceeds available buffer")
        for y in range(height):
            expected = packed[y*width:(y+1)*width]
            actual = direct[y*pitch:y*pitch+width]
            if expected != actual:
                raise ValueError(f"output mismatch in frame {n}, row {y}")


def p95(samples):
    if len(samples) != 20:
        raise Incomplete("expected 20 scheduled frames per run")
    if any(type(x) not in (int, float) or not math.isfinite(x) or x <= 0 for x in samples):
        raise ValueError("invalid latency")
    return sorted(samples)[math.ceil(0.95 * len(samples)) - 1]


def paired(data, runs, load):
    values = {"packed": [], "direct": []}
    for pair in (1, 2):
        rows = [r for r in runs if r["load"] == load and r["pair"] == pair]
        if len(rows) < 2:
            raise Incomplete(f"missing {load} pair {pair} member")
        if len(rows) != 2 or {r["path"] for r in rows} != values.keys():
            raise ValueError(f"duplicate or invalid {load} pair {pair}")
        for row in rows:
            if any(row[k] != data[k] for k in ("model", "inputs")):
                raise ValueError(f"{load} model or inputs changed")
            path = row["path"]
            expected_order = pair if path == "packed" else 3 - pair
            if type(row["order"]) is not int or row["order"] != expected_order:
                raise ValueError(f"{load} order mismatch")
            if load == "open":
                count, window = row["completions"], row["window_ms"]
                if type(count) is not int or count < 0 or window != 4000:
                    raise ValueError("invalid completion count or window")
                value = Fraction(count * 1000, window)
            else:
                value = p95(row["latency_ms"])
            values[path].append(value)
    return mean(values["packed"]), mean(values["direct"])


def evaluate(data, runs, load, stride=None):
    check_outputs(data, stride)
    for row in runs:
        if (row["load"] not in ("open", "steady", "sparse") or
                type(row["pair"]) is not int or row["pair"] not in (1, 2)):
            raise ValueError("unregistered load or pair")
    before, after = paired(data, runs, "open")
    old, new = paired(data, runs, load)
    print(f"open fps: {float(before):g} -> {float(after):g}")
    print(f"{load} mean p95 ms: {old:g} -> {new:g}")
    failures = []
    if after <= before:
        failures.append("no throughput gain")
    if new > old:
        failures.append(f"{load} p95 regression")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("load", choices=["steady", "sparse"])
    parser.add_argument("--stride", type=int, help="override the reader's row step")
    parser.add_argument("--runs", default="fixtures/runs.json")
    args = parser.parse_args()
    try:
        with open("fixtures/output.json", encoding="utf-8") as source:
            data = json.load(source)
        with open(args.runs, encoding="utf-8") as source:
            failures = evaluate(data, json.load(source), args.load, args.stride)
    except Incomplete as error:
        print("PENDING", error)
        return 2
    except (KeyError, ValueError, TypeError, OSError) as error:
        print("INVALID", error)
        return 3
    if failures:
        print("KEEP packed:", ", ".join(failures))
        return 1
    print("REVIEW direct for", args.load)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
