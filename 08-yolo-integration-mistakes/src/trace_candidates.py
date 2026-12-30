"""Replay decoded hypotheses from one synthetic frame."""
import argparse
import json
import math


def iou(a, b):
    def area(box):
        return (box[2] - box[0]) * (box[3] - box[1])

    width, height = (max(0, min(a[i+2], b[i+2]) - max(a[i], b[i])) for i in (0, 1))
    overlap = width * height
    return overlap / (area(a) + area(b) - overlap)


def validate(frame):
    for group in ("sites", "targets"):
        seen = set()
        for item in frame[group]:
            if not item["id"] or item["id"] in seen or "/" in item["id"]:
                raise ValueError(f"invalid or duplicate {group} ID")
            seen.add(item["id"])
            x, y, right, bottom = item["box"]
            if not all(map(math.isfinite, item["box"])) or x >= right or y >= bottom:
                raise ValueError(f"invalid box at {item['id']}")
    for site in frame["sites"]:
        scores = site["scores"]
        if not isinstance(scores, dict) or not scores:
            raise ValueError(f"invalid scores at {site['id']}")
        if any(not label or "/" in label or type(v) not in (int, float) or not 0 <= v <= 1
               for label, v in scores.items()):
            raise ValueError(f"invalid scores at {site['id']}")


def replay(frame, threshold=0.5, top_only=False, agnostic=False):
    validate(frame)
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1")
    reasons, pool = {}, []
    for site in frame["sites"]:
        scores = site["scores"]
        top = min(scores, key=lambda label: (-scores[label], label))
        for label, score in scores.items():
            key = f"{site['id']}/{label}"
            if top_only and label != top:
                reasons[key] = f"site winner {site['id']}/{top}"
            elif score < threshold:
                reasons[key] = "below threshold"
            else:
                pool.append((-score, key, label, site["box"]))

    kept = []
    for _, key, label, box in sorted(pool):
        for prior, other_label, other_box in kept:
            if (agnostic or label == other_label) and iou(box, other_box) > 0.5:
                reasons[key] = f"suppressed by {prior}"
                break
        else:
            kept.append((key, label, box))

    reviewed = set(frame["reviewed"])
    remaining = {t["id"]: t for t in frame["targets"] if t["label"] in reviewed}
    for key, label, box in kept:
        if label not in reviewed:
            reasons[key] = "kept, unreviewed"
            continue
        matches = [(-iou(box, t["box"]), name) for name, t in remaining.items()
                   if t["label"] == label]
        best, name = min(matches, default=(0, None))
        if -best >= 0.5:
            reasons[key] = f"kept, matched {name}"
            del remaining[name]
        else:
            reasons[key] = "kept, unmatched"
    return reasons, sorted(remaining)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frame", default="fixtures/candidates.json")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--top-only", action="store_true")
    parser.add_argument("--agnostic", action="store_true")
    parser.add_argument("--require", nargs="+", required=True)
    args = parser.parse_args()
    try:
        with open(args.frame, encoding="utf-8") as source:
            frame = json.load(source)
        reasons, missed = replay(frame, args.threshold, args.top_only, args.agnostic)
        targets = {t["id"]: t["label"] for t in frame["targets"]}
        unknown = set(args.require) - targets.keys()
        if unknown:
            raise ValueError(f"unknown targets {sorted(unknown)}")
    except (KeyError, ValueError, TypeError, OSError) as error:
        print("INVALID", error)
        return 3
    print("ID   score  outcome")
    for site in frame["sites"]:
        for label, score in site["scores"].items():
            key = f"{site['id']}/{label}"
            print(f"{key:4} {score!s:6} {reasons[key]}")
    print("Reviewed misses:", missed)
    pending = sorted(k for k in args.require if targets[k] not in frame["reviewed"])
    failed = sorted(set(missed).intersection(args.require))
    if failed:
        print("Required misses:", failed)
    if pending:
        print("Unreviewed targets:", pending)
    return 2 if pending else int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
