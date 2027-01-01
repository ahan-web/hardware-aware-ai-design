"""Audit frozen predictions, recompute run P95s and score held-out cells."""
import argparse
import math
from collections import defaultdict
from datetime import datetime
from itertools import product
from pathlib import Path
from statistics import mean

import protocol as p

ERROR = ("model load group method status predicted_ms actual_ms signed_ms abs_ms "
         "relative_abs_pct verdict")
SUMMARY = ("group method planned predicted measured common within_budget "
           "false_pass false_reject mae_ms worst_ms")
NA = "NA"


def verify(folder):
    lock, = p.read(folder, "lock.csv", "before_load_utc T0_sha256 T1_sha256")
    forecasts = {}
    stamps = []
    for stage, checksum in zip(("T0", "T1"), lock[1:]):
        name = stage + ".csv"
        rows = p.read(folder, name, p.PRED)
        p.require(rows and p.digest((folder / name).read_bytes()) == checksum, name)
        stamp = rows[0][-2]
        stamps.append(datetime.fromisoformat(stamp))
        expected = p.csv_text(p.PRED, p.fit(folder, stage, stamp))
        p.require((folder / name).read_text() == expected, "prediction or feature drift")
        for m, load, _, constant, pred, _, _ in rows:
            forecasts[m, load, "constant"] = constant
            forecasts[m, load, stage] = pred
    p.require(stamps[0] <= stamps[1] <= datetime.fromisoformat(lock[0]), "late freeze")
    return forecasts


def observations(folder):
    events = defaultdict(list)
    for m, load, block, *row in p.read(folder, "events.csv", p.EVENT):
        events[m, load, int(block)].append(tuple(map(int, row)))
    results = {}
    calibration = []
    for row in p.read(folder, "runs.csv", p.RUN):
        m, load, block, status, count, inside, window, tail, checked = row
        key = m, load, int(block)
        p.require(m in p.MODELS and load in p.PERIOD and 1 <= key[2] <= p.BLOCKS
                  and key not in results, "unexpected or repeated run")
        if m in p.CAL and load == "regular":
            calibration.append(row)
        count, inside, window, checked = map(int, (count, inside, window, checked))
        p.require(count > 0 and 0 <= inside <= count and
                  checked == count - int(status == "mismatch"), "output count")
        period = p.PERIOD[load]
        if not period:
            p.require(status in ("ok", "mismatch") and tail == NA and
                      window == p.WINDOW and count - inside <= 1, "throughput")
            results[key] = status, inside * 1e9 / window
            continue
        frames = events.pop(key, [])
        p.require(len(frames) == count <= p.N and window == period * p.N, "missing IDs")
        prev = 0
        state = "ok"
        for i, (fid, due, submit, collect, done, match) in enumerate(frames):
            p.require(state == "ok" and fid == i and due == i * period and
                      max(prev, due) <= submit <= collect <= done and match in (0, 1),
                      "invalid frame sequence")
            prev = done
            if not match:
                state = "mismatch"
            elif done - due > 5 * period:
                state = "overload"
        p.require(status == state and sum(r[4] < window for r in frames) == inside,
                  "stop or completion count")
        actual = None
        if status == "ok":
            p.require(count == p.N, "incomplete run")
            actual = sorted(r[4] - r[1] for r in frames)[math.ceil(.95 * count) - 1] / 1e6
            p.require(float(tail) == actual and actual > 0, "run percentile")
        else:
            p.require(tail == NA, "censored latency")
        results[key] = status, actual
    p.require(not events and calibration == p.read(folder, "calibration.csv", p.RUN),
              "orphan events or changed fit rows")
    return results


def cell(results, m, load):
    rows = [results.get((m, load, b), ("missing", None)) for b in range(1, p.BLOCKS + 1)]
    for reason in ("mismatch", "overload", "missing"):
        if any(status == reason for status, _ in rows):
            return reason, None
    return "ok", mean(v for _, v in rows)


def error(raw, status, actual):
    if raw in (None, "", NA):
        return [NA, NA if actual is None else actual, NA, NA, NA, "missing_prediction"]
    try:
        pred = float(raw)
    except ValueError:
        return [raw, NA if actual is None else actual, NA, NA, NA, "invalid_prediction"]
    if not math.isfinite(pred) or pred < 0:
        return [raw, NA if actual is None else actual, NA, NA, NA, "invalid_prediction"]
    predicted_pass = pred <= p.DEADLINE
    if status != "ok":
        verdict = "false_pass" if status == "overload" and predicted_pass else status
        return [pred, NA, NA, NA, NA, verdict]
    gap = pred - actual
    if (actual <= p.DEADLINE) == predicted_pass:
        verdict = "pass" if predicted_pass else "reject"
    else:
        verdict = "false_pass" if predicted_pass else "false_reject"
    return [pred, actual, gap, abs(gap), 100 * abs(gap) / actual if actual > 0 else NA, verdict]


def quality(equivalent, ap, small_ap, fn, fp):
    """Deltas from a fixed reference. Zero tolerance in this synthetic exercise."""
    if equivalent is False:
        return "diagnostic"
    if any(x is not None and not math.isfinite(x) for x in (ap, small_ap, fn, fp)):
        return "invalid"
    if any(x is not None and x < 0 for x in (ap, small_ap)) or any(
            x is not None and x > 0 for x in (fn, fp)):
        return "reject"
    if equivalent is not True or None in (ap, small_ap, fn, fp):
        return "pending"
    return "review"


def score(results, forecasts):
    errors = []
    summary = []
    for method in ("constant", "T0", "T1"):
        for m, load, group in p.targets():
            status, actual = cell(results, m, load)
            raw = forecasts.get((m, load, method))
            errors.append([m, load, group, method, status, *error(raw, status, actual)])
        for group in ("structure", "width", "load", "combined", "all"):
            rows = [r for r in errors if r[3] == method and group in (r[2], "all")]
            valid = [r[8] for r in rows if r[8] != NA]
            summary.append([group, method, len(rows),
                            sum(not r[-1].endswith("_prediction") for r in rows),
                            sum(r[4] == "ok" for r in rows), len(valid),
                            sum(r[6] != NA and r[6] <= p.DEADLINE for r in rows),
                            sum(r[-1] == "false_pass" for r in rows),
                            sum(r[-1] == "false_reject" for r in rows),
                            mean(valid) if valid else NA, max(valid, default=NA)])
    return errors, summary


def width_interval(results):
    # Only the two held-out widths ran together. The anchor ran earlier.
    deltas = []
    for block in range(1, p.BLOCKS + 1):
        pair = [results.get((m, "regular", block)) for m in p.WIDTH]
        if any(row is None or row[0] != "ok" for row in pair):
            return "incomplete"
        deltas.append(pair[0][1] - pair[1][1])
    samples = sorted(sum(draw) / p.BLOCKS for draw in product(deltas, repeat=p.BLOCKS))
    low, high = [samples[math.ceil(q * len(samples)) - 1] for q in (.025, .975)]
    return mean(deltas), low, high, "unresolved" if low <= 0 <= high else "check anchor"


def plot(errors):
    points = [r for r in errors if r[8] != NA]
    xmax, ymax = [1.1 * max([p.DEADLINE] + [r[i] for r in points]) for i in (5, 6)]
    sx, sy = 230 / xmax, 230 / ymax
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 335">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<g font-family="sans-serif" font-size="13" fill="#202b3e">',
             '<text x="35" y="20">Mean run P95 (ms) · dashed budget · different x and y scales</text>']
    for load, x in (("regular", 50), ("sparse", 380)):
        lines.append(f'<text x="{x}" y="45">{load} · y measured, x predicted</text>')
        lines.append(f'<path d="M{x} 60v230h230" stroke="#8694a2" fill="none"/>')
        dx, dy = sx * p.DEADLINE, sy * p.DEADLINE
        lines.append(f'<path d="M{x+dx:.2f} 60v230M{x} {290-dy:.2f}h230" '
                     'stroke="#555" stroke-dasharray="3 4"/>')
        lines.append(f'<text x="{x-42}" y="65">{ymax:.3f}</text>'
                     f'<text x="{x-12}" y="305">0</text>'
                     f'<text x="{x+210}" y="305">{xmax:.3f}</text>')
        if dx < 180 and dy > 20:
            lines.append(f'<text x="{x+dx-13:.2f}" y="305">{p.DEADLINE}</text>'
                         f'<text x="{x-37}" y="{294-dy:.2f}">{p.DEADLINE}</text>')
        for m, workload, _, method, _, pred, actual, *_ in points:
            if load == workload:
                color = {"constant": "#5b6777", "T0": "#b53412", "T1": "#006960"}[method]
                lines.append(f'<circle cx="{x+sx*pred:.2f}" cy="{290-sy*actual:.2f}" '
                             f'r="4" fill="{color}" opacity=".75"><title>{m} {method}'
                             f' ({pred:.4f}, {actual:.4f})</title></circle>')
    lines.append('<text x="95" y="328">Grey constant · orange T0 · teal T1 · overlapping points possible</text></g></svg>')
    return "\n".join(lines) + "\n"


def replay(folder, write=False):
    predictions = verify(folder)
    results = observations(folder)
    errors, summary = score(results, predictions)
    outputs = {"errors.csv": p.csv_text(ERROR, errors),
               "summary.csv": p.csv_text(SUMMARY, summary),
               "scatter.svg": plot(errors)}
    for name, text in outputs.items():
        if write:
            with (folder / name).open("x") as out:
                out.write(text)
        else:
            p.require((folder / name).read_text() == text, name)
    print(outputs["summary.csv"], end="")
    for m in ("sum19", "sum20", "sum21"):
        print(m, "regular ms", cell(results, m, "regular"), "open fps", cell(results, m, "open"))
    print("19 minus 20 ms, paired 95% interval", width_interval(results))
    print("No automatic selection. Detector quality remains unmeasured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, nargs="?", default=p.ROOT)
    parser.add_argument("--write", action="store_true", help="create new reports")
    args = parser.parse_args()
    replay(args.folder, args.write)
