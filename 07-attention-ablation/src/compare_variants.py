"""Evaluate a synthetic, preregistered comparison from summary rows."""
import argparse
import csv
import json
from decimal import Decimal, InvalidOperation
from statistics import mean


class Incomplete(ValueError):
    pass


def number(row, key, upper=None):
    raw = row.get(key)
    if not raw:
        raise Incomplete(f"missing {key}")
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"invalid {key}") from None
    if not value.is_finite() or value < 0 or (upper is not None and value > upper):
        raise ValueError(f"invalid {key}")
    return value


def summarize(plan, rows, name):
    expected = dict(plan["common"], **plan["training"])
    if name == "anchor":
        expected.update(policy="none", epoch=0, updates=0)
    expected["initial"] = plan["variants"][name]["initial"]
    pairs = {(load, str(i)) for load in plan["loads"]
             for i in range(1, plan["repeats"] + 1)}
    observations = {}
    quality = set()
    for row in rows:
        if row["variant"] != name:
            continue
        for key in ("load", "repeat"):
            if not row.get(key):
                raise Incomplete(f"{name} missing {key}")
        pair = row["load"], row["repeat"]
        if pair not in pairs or pair in observations:
            raise ValueError(f"{name} duplicate or unregistered pair {pair}")
        if row["phase"] != "complete":
            raise Incomplete(f"{name} {pair} phase={row['phase']}")
        for key, value in expected.items():
            if not row.get(key):
                raise Incomplete(f"{name} missing {key}")
            if row[key] != str(value):
                raise ValueError(f"{name} {key} expected {value}, got {row[key]}")
        if number(row, "output_diff") != 0:
            raise ValueError(f"{name} {pair} output mismatch")
        quality.add((number(row, "ap", 100), number(row, "small", 100)))
        metrics = {k: number(row, k) for k in
                   ("fps", "p95_ms", "unique_mib", "context_mib")}
        if not all(metrics.values()):
            raise ValueError(f"{name} {pair} nonpositive measurement")
        observations[pair] = metrics
    missing = pairs - observations.keys()
    if missing:
        raise Incomplete(f"{name} missing {sorted(missing)}")
    if len(quality) != 1:
        raise ValueError(f"{name} inconsistent quality for one checkpoint")
    return quality.pop(), observations


def compare(plan, rows, name):
    if name in ("anchor", "control") or name not in plan["variants"]:
        raise ValueError("select a registered candidate")
    if any(row["variant"] not in plan["variants"] for row in rows):
        raise ValueError("unregistered variant")
    anchor, _ = summarize(plan, rows, "anchor")
    control, reference = summarize(plan, rows, "control")
    quality, run = summarize(plan, rows, name)
    limits = plan["limits"]
    failures = []
    for label, base, trained, score in zip(("ap", "small"), anchor, control, quality):
        print(f"{label}: anchor={base} control={trained} {name}={score}")
        if base - score > limits[label + "_loss"]:
            failures.append(f"{label} loss {base - score}")
    for load, budget in plan["loads"].items():
        keys = sorted(k for k in run if k[0] == load)
        baseline = mean(reference[k]["p95_ms"] for k in keys)
        latency = mean(run[k]["p95_ms"] for k in keys)
        fps = min(run[k]["fps"] for k in keys)
        print(f"{load}: mean p95 ms {baseline} -> {latency}, min fps {fps}")
        if latency >= baseline or latency > budget["max_p95_ms"]:
            failures.append(f"{load} latency")
        if fps < budget["fps"]:
            failures.append(f"{load} throughput")
        for key in ("unique_mib", "context_mib"):
            before = max(reference[k][key] for k in keys)
            after = max(run[k][key] for k in keys)
            print(f"  peak {key} {before} -> {after}")
            if after > limits[key]:
                failures.append(f"{load} {key}")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate")
    parser.add_argument("--runs", default="fixtures/runs.csv")
    args = parser.parse_args()
    try:
        with open("variants.yaml", encoding="utf-8") as source:
            plan = json.load(source)
        with open(args.runs, newline="", encoding="utf-8") as source:
            failures = compare(plan, list(csv.DictReader(source)), args.candidate)
    except Incomplete as error:
        print("PENDING", error)
        return 2
    except (ValueError, KeyError, OSError) as error:
        print("INVALID", error)
        return 3
    if failures:
        print("REJECT", ", ".join(failures))
        return 1
    print("ELIGIBLE for synthetic review")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
