"""A small graph with explicit binary32 rounding points."""
import argparse
import copy
import json
import math
import struct
from pathlib import Path


def f32(value):
    rounded, = struct.unpack("<f", struct.pack("<f", value))
    if not math.isfinite(rounded):
        raise ValueError("nonfinite value")
    return rounded


def tensor(rows):
    return [(tuple(map(f32, r["box"])), [tuple(map(f32, f)) for f in r["features"]])
            for r in rows]


def score(features, weights, activation, regroup):
    a, b, c = [f32(x * w) for x, w in zip(features, weights, strict=True)]
    z = f32(a + f32(b + c)) if regroup else f32(f32(a + b) + c)
    if activation == "Identity":
        return z
    if activation == "SiLU":
        return f32(z / f32(1 + f32(math.exp(-z))))
    raise ValueError("unknown activation")


def forward(inputs, graph, regroup=False):
    weights = list(map(f32, graph["weights"]))
    return [(box, [score(f, weights, graph["activation"], regroup) for f in features])
            for box, features in inputs]


def restore(box, cfg):
    return tuple(f32(f32(v - f32(p)) / f32(cfg["scale"]))
                 for v, p in zip(box, cfg["pad"] * 2, strict=True))


def iou(a, b):
    def area(box):
        return (box[2] - box[0]) * (box[3] - box[1])
    overlap = 1.0
    for j in (0, 1):
        overlap *= max(0, min(a[j+2], b[j+2]) - max(a[j], b[j]))
    return overlap / (area(a) + area(b) - overlap)


def select(raw, cfg):
    ranked = []
    for i, (box, (a, b)) in enumerate(raw):
        ranked.append((max(a, b), i, "A" if a >= b else "B", restore(box, cfg)))
    ranked.sort(key=lambda r: (-r[0], r[1]))
    kept = []
    for row in ranked:
        if not any(c == row[2] and iou(box, row[3]) > cfg["nms_iou"]
                   for _, _, c, box in kept):
            kept.append(row)
    return ([(i, c) for _, i, c, _ in ranked],
            [(i, c) for _, i, c, _ in kept],
            [(i, c) for s, i, c, _ in kept if s >= f32(cfg["threshold"])])


def delta(left, right):
    return max(abs(x - y) for a, b in zip(left, right, strict=True)
               for x, y in zip(a, b, strict=True))


def compare(cfg, fault=None):
    reference = cfg["reference"]
    candidate = copy.deepcopy(cfg["candidate"])
    rows = copy.deepcopy(cfg["inputs"])
    if fault == "activation":
        candidate["activation"] = "SiLU"
    elif fault == "input":
        rows[0]["box"][0] += 1
    elif fault == "weight":
        candidate["weights"][0] += 0.01
    left, right = tensor(cfg["inputs"]), tensor(rows)
    if left != right:
        return ["input mismatch"], []
    if list(map(f32, reference["weights"])) != list(map(f32, candidate["weights"])):
        return ["weight mismatch"], []

    failures, report = [], ["same input and weights"]
    if reference["activation"] != candidate["activation"]:
        failures.append("activation mismatch")
    other_cfg = dict(cfg)
    if fault == "padding":
        other_cfg["pad"] = [0, 0]
    a = forward(left, reference)
    b = forward(right, candidate, fault == "rank")
    for name, extract, limit in [
        ("raw box", lambda x, spec: x[0], cfg["box_atol"]),
        ("restored box", lambda x, spec: restore(x[0], spec), cfg["box_atol"]),
        ("score", lambda x, spec: x[1], cfg["score_atol"]),
    ]:
        error = delta((extract(x, cfg) for x in a), (extract(x, other_cfg) for x in b))
        report.append(f"{name} max abs {error:.9g}")
        if error > limit:
            failures.append(name + " out of tolerance")
    for name, x, y in zip(("rank", "NMS", "operating"), select(a, cfg), select(b, other_cfg)):
        report.append(f"{name} {x} vs {y}")
        if x != y:
            failures.append(name + " mismatch")
    return failures, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fault", choices=["activation", "rank", "input", "weight", "padding"])
    args = parser.parse_args()
    config = json.loads(Path("fixtures/pair.json").read_text())
    errors, lines = compare(config, args.fault)
    for line in lines + errors:
        print(line)
    raise SystemExit(int(bool(errors)))
