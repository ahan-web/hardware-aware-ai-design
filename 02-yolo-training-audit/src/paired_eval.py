"""Train two small fixed-window classifiers and compare aligned detections."""
import argparse
import math
import random

if __package__:
    from .check_split import audit, load
else:
    from check_split import audit, load


def render(row, seed, replace=False):
    recipe = row["replace"] if replace and "replace" in row else row["tiles"]
    rng = random.Random(f"{seed}/{row['source']}")
    windows = []
    truth = {c: [] for c in "AB" if c in (row.get("reviewed") or "")}
    for index, shape in enumerate(recipe):
        pixels = []
        for y in range(5):
            for x in range(5):
                lit = (shape == "A" and (x == 2 or y == 2) or
                       shape == "B" and (x == y or x + y == 4))
                pixels.append(int(lit))
        for i in rng.sample(range(25), row["noise"]):
            pixels[i] ^= 1
        box = (5 * index, 0, 5 * index + 5, 5)
        windows.append((box, pixels + [1]))
        if shape in truth:
            truth[shape].append(box)
    return row["id"], windows, truth


def initial(seed):
    rng = random.Random(seed)
    return {c: [rng.uniform(-0.05, 0.05) for _ in range(26)] for c in "AB"}


def probability(w, pixels):
    z = sum(v * x for v, x in zip(w, pixels))
    return 1 / (1 + math.exp(-z))


def train(rows, cfg, replace):
    weights = initial(cfg["seed"])
    examples = [render(r, cfg["seed"], replace) for r in rows if r["split"] == "train"]
    rng = random.Random(cfg["seed"])
    for _ in range(cfg["epochs"]):
        rng.shuffle(examples)
        for _, windows, truth in examples:
            for box, pixels in windows:
                for c, w in weights.items():
                    error = (box in truth[c]) - probability(w, pixels)
                    for j, x in enumerate(pixels):
                        w[j] += cfg["learning_rate"] * error * x
    return weights


def predict(frames, weights):
    return [(fid, [(c, probability(w, pixels), box)
                   for box, pixels in windows for c, w in weights.items()])
            for fid, windows, _ in frames]


def iou(a, b):
    def area(box):
        return (box[2] - box[0]) * (box[3] - box[1])
    overlap = 1
    for k in (0, 1):
        overlap *= max(0, min(a[k+2], b[k+2]) - max(a[k], b[k]))
    return overlap / (area(a) + area(b) - overlap)


def evaluate(frames, predictions, cls, cfg):
    ids = [f[0] for f in frames]
    if len(set(ids)) != len(ids) or ids != [p[0] for p in predictions]:
        raise ValueError("frame ID or order mismatch")
    remaining = {fid: labels[cls].copy() for fid, _, labels in frames
                 if labels.get(cls) is not None}
    count = sum(map(len, remaining.values()))
    ranked = [(score, fid, box) for fid, proposals in predictions if fid in remaining
              for c, score, box in proposals if c == cls]
    ranked.sort(key=lambda x: (-x[0], x[1], x[2]))
    hits, tp, fp, precisions = 0, 0, 0, []
    for rank, (score, fid, box) in enumerate(ranked, 1):
        pool = remaining[fid]
        target = max(pool, key=lambda b: iou(b, box), default=None)
        hit = target is not None and iou(target, box) >= cfg["iou"]
        if hit:
            pool.remove(target)
            hits += 1
            precisions.append(hits / rank)
        if score >= cfg["threshold"]:
            tp += int(hit)
            fp += int(not hit)
    ap = sum(precisions) / count if count else None
    return len(remaining), count, ap, tp, fp, count - tp


def run(cfg, rows, fault=None, details=False):
    audit(rows)
    frames = [render(r, cfg["seed"]) for r in rows if r["split"] == "eval"]
    models = {"initial": initial(cfg["seed"]), "base": train(rows, cfg, False),
              "remix": train(rows, cfg, True)}
    print(cfg["split_id"], "seed", cfg["seed"], "epochs", cfg["epochs"],
          "updates per fit", 2 * cfg["epochs"] * sum(r["split"] == "train" for r in rows))
    results = {}
    paired = {}
    for name, weights in models.items():
        outputs = predict(frames, weights)
        if fault == "order" and name == "remix":
            outputs.reverse()
        results[name] = {c: evaluate(frames, outputs, c, cfg) for c in "AB"}
        paired[name] = outputs
    if details:
        print("frame class left truth base remix")
        for (_, _, labels), (fid, base), (_, remix) in zip(
                frames, paired["base"], paired["remix"]):
            for (c, score, box), (_, other, _) in zip(base, remix):
                if c in labels:
                    print(fid, c, box[0], int(box in labels[c]),
                          f"{score:.6f}", f"{other:.6f}")
    print("run class reviewed positives AP TP FP FN")
    unknown = False
    for name, metrics in results.items():
        for cls, (n, count, ap, tp, fp, fn) in metrics.items():
            print(name, cls, n, count, "NA" if ap is None else f"{ap:.6f}", tp, fp, fn)
            unknown |= ap is None
    if unknown:
        print("inconclusive: no reviewed positives for one or more classes")
        return 3
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--fault", choices=["order", "unreviewed"])
    args = parser.parse_args()
    config, scenes = load()
    if args.fault == "unreviewed":
        for scene in scenes:
            if scene["split"] == "eval":
                scene["reviewed"] = scene["reviewed"].replace("B", "")
    try:
        raise SystemExit(run(config, scenes, args.fault, args.details))
    except ValueError as exc:
        print(exc)
        raise SystemExit(2)
