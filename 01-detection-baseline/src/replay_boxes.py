"""Replay synthetic model-space candidates against a reviewed grid."""
import argparse
import json
from pathlib import Path


def geometry(frame):
    w, h = frame["size"]
    tw, th = frame["target"]
    ratio = min(tw / w, th / h)
    rw, rh = max(1, round(w * ratio)), max(1, round(h * ratio))
    return rw / w, rh / h, (tw - rw) // 2, (th - rh) // 2


def preprocess(frame, reverse=False):
    w, h = frame["size"]
    tw, th = frame["target"]
    sx, sy, left, top = geometry(frame)
    if frame["format"] != "BGR8" or frame["range"] != "full":
        raise ValueError("unsupported color contract")
    if (len(frame["rows"]) != h or frame["stride"] < 3 * w or
            any(len(row) != frame["stride"] for row in frame["rows"])):
        raise ValueError("stride or height mismatch")
    pixels = [[[0, 0, 0] for _ in range(tw)] for _ in range(th)]
    for y in range(round(h * sy)):
        row = frame["rows"][int((y + 0.5) / sy)]
        for x in range(round(w * sx)):
            start = 3 * int((x + 0.5) / sx)
            bgr = row[start:start + 3]
            pixels[top + y][left + x] = bgr if reverse else bgr[::-1]
    for x, y, rgb in frame["rgb_probes"]:
        if pixels[y][x] != rgb:
            raise ValueError(f"RGB probe mismatch at ({x},{y})")
    return pixels


def transform(box, geom, inverse=False):
    sx, sy, dx, dy = geom
    return tuple((v - d) / s if inverse else v * s + d
                 for v, s, d in zip(box, (sx, sy) * 2, (dx, dy) * 2))


def iou(a, b):
    def area(box):
        x, y, u, v = box
        return (u - x) * (v - y)
    overlap = 1
    for i in (0, 1):
        overlap *= max(0, min(a[i+2], b[i+2]) - max(a[i], b[i]))
    return overlap / (area(a) + area(b) - overlap)


def replay(frame, multi=False, fault=None):
    preprocess(frame, fault == "channels")
    geom = geometry(frame)
    inverse = (*geom[:2], 0, 0) if fault == "padding" else geom
    for cls in frame["reviewed"]:
        for box in frame["truth"].get(cls) or []:
            restored = transform(transform(box, geom), inverse, True)
            if any(abs(a - b) > 1e-9 for a, b in zip(box, restored)):
                raise ValueError("coordinate round trip failed: check padding")
    trace, pool, kept = [], [], []
    for row in frame["candidates"]:
        box = transform(row["box"], inverse, True)
        scores = row["scores"]
        best = min(scores, key=lambda c: (-scores[c], c))
        for cls, score in scores.items():
            name = row["id"]
            if not multi and cls != best:
                trace.append(f"{name}/{cls} competition lost to {best}")
            elif score < frame["threshold"]:
                trace.append(f"{name}/{cls} below threshold")
            else:
                pool.append((score, name, cls, box))
    for score, name, cls, box in sorted(pool, key=lambda p: (-p[0], p[1], p[2])):
        blocker = next((n for _, n, c, b in kept
                        if c == cls and iou(b, box) > frame["nms_iou"]), None)
        if blocker is None:
            kept.append((score, name, cls, box))
            trace.append(f"{name}/{cls} kept {box}")
        else:
            trace.append(f"{name}/{cls} suppressed by {blocker}/{cls}")
    return kept, trace


def errors(frame, kept, cls):
    if cls not in frame["reviewed"] or frame["truth"].get(cls) is None:
        return None
    remaining = frame["truth"][cls].copy()
    tp = fp = 0
    for _, _, label, box in kept:
        if cls != label:
            continue
        target = max(remaining, key=lambda b: iou(b, box), default=None)
        if target and iou(target, box) >= 0.5:
            remaining.remove(target)
            tp += 1
        else:
            fp += 1
    return tp, fp, len(remaining)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--multi", action="store_true")
    parser.add_argument("--require-recall", action="store_true")
    parser.add_argument("--fault", choices=["padding", "channels", "unreviewed"])
    args = parser.parse_args()
    frame = json.loads(Path("fixtures/frame.json").read_text())
    if args.fault == "unreviewed":
        frame["reviewed"].remove("B")
    try:
        kept, trace = replay(frame, args.multi, args.fault)
    except ValueError as exc:
        print(exc)
        return 2
    print(frame["id"], frame["time_ms"], "ms", geometry(frame))
    print(*trace, sep="\n")
    missed, unknown = [], []
    for cls in ("A", "B"):
        counts = errors(frame, kept, cls)
        if counts is None:
            unknown.append(cls)
            print(cls, "unknown review or missing labels")
        else:
            print(cls, "TP FP FN", *counts)
            if counts[2]:
                missed.append(cls)
    if unknown:
        return 3
    if args.require_recall and missed:
        print("missed truth:", *missed)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
