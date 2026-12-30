"""Review a synthetic, output-preserving change against a fixed replay plan."""

import argparse
import json
from pathlib import Path


def positive(value):
    return type(value) is int and value > 0


def name(value):
    return isinstance(value, str) and bool(value.strip())


def review(data):
    if not isinstance(data, dict):
        raise ValueError("expected an object")
    profile = data.get("profile")
    if (not isinstance(profile, dict) or not profile
            or not all(name(k) and positive(v) for k, v in profile.items())
            or not name(data.get("target")) or data["target"] not in profile
            or profile[data["target"]] != max(profile.values())):
        raise ValueError("target must be a largest stage in the development profile")
    limit, minimum = data.get("limit_ticks"), data.get("min_saving")
    plan, pairs = data.get("replay"), data.get("pairs")
    if not positive(limit) or not positive(minimum):
        raise ValueError("expected positive integer budgets")
    if not isinstance(plan, dict) or not plan or not isinstance(pairs, list):
        raise ValueError("expected a replay plan and a list of pairs")
    for load, ids in plan.items():
        if (not name(load) or not isinstance(ids, list) or not ids
                or not all(map(name, ids)) or len(set(ids)) != len(ids)):
            raise ValueError("expected distinct frame names within each load")

    expected = {(load, order) for load in plan for order in ("AB", "BA")}
    failures, savings, controls = [], {}, {}
    for pair in pairs:
        if not isinstance(pair, dict):
            raise ValueError("expected a pair object")
        load, order = pair.get("load"), pair.get("order")
        if not name(load) or not name(order) or (load, order) not in expected:
            raise ValueError("unexpected or duplicate pair")
        expected.remove((load, order))
        for arm in ("A", "B"):
            rows = pair.get(arm)
            if (not isinstance(rows, list)
                    or any(not isinstance(r, list) or len(r) != 3
                           or type(r[1]) is not int or not positive(r[2]) for r in rows)
                    or [r[0] for r in rows] != plan[load]):
                raise ValueError(f"{load} {order} {arm} needs ordered id, output, ticks")
        key = f"{load} {order}"
        saving = 0
        for (frame, ref, before), (_, value, after) in zip(pair["A"], pair["B"]):
            if controls.setdefault((load, frame), ref) != ref:
                raise ValueError(f"{load} {frame} inconsistent control output")
            if ref != value:
                failures.append(f"{key} {frame} output")
            if after > limit:
                failures.append(f"{key} {frame} deadline")
            saving += before - after
        savings[key] = saving
        if saving < minimum:
            failures.append(f"{key} saving")
    if failures:
        return "reject", savings, failures
    if expected:
        return "pending", savings, [f"missing {x} {y}" for x, y in sorted(expected)]
    return "review", savings, []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        result, savings, reasons = review(json.loads(args.fixture.read_text()))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("ticks saved", savings)
    print(result, *reasons)
    return {"review": 0, "reject": 1, "pending": 3}[result]


if __name__ == "__main__":
    raise SystemExit(main())
