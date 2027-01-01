"""Run the native pool in fresh processes, or audit a saved sweep."""
import argparse
import csv
import io
import subprocess
import tempfile
from pathlib import Path

UNIT = 64
FIELDS = "op owner offset bytes pending ns".split()
HEADER = ["trial", "capacity", *FIELDS]
METRICS = ("outcome logical_peak unique_peak allocated_peak spare_min "
           "pending_peak max_take_ns failed_owner checked_bytes returned").split()


def require(condition):
    if not condition:
        raise ValueError("invalid allocation, lifetime or sweep")


def union(ranges):
    total = right = 0
    for start, stop in sorted(ranges):
        total += max(0, stop - max(start, right))
        right = max(right, stop)
    return total


def replay(capacity, rows):
    require(0 < capacity <= 4096 and capacity % UNIT == 0)
    plan = [("weights", 173, 0)]
    for slot in (0, 0, 0, 1):  # warm-up, normal, then two requests in flight
        plan.extend((prefix + str(slot), size, slot + 1) for prefix, size in
                    (("in", 193), ("tmp", 257), ("work", 131), ("out", 91)))
    owners, views, completed = {}, {}, set()
    high = [0] * 5
    used = checked = 0
    failure = "NA"
    for op, name, offset, length, pending, ns in rows:
        offset, length, pending, ns = map(int, (offset, length, pending, ns))
        require(0 <= pending <= 2 and ns >= 0)
        if op in ("take", "fail"):
            require(name not in owners and failure == "NA" and offset == used and length > 0)
            require(plan and plan.pop(0) == (name, length, pending))
            if name == "in0":
                require(list(owners) == ["weights"])
            if name == "in1":
                require("out0" in owners)
            cost = (length + UNIT - 1) // UNIT * UNIT
            require((used + cost > capacity) == (op == "fail"))
            if op == "fail":
                failure = name
            else:
                owners[name] = (used, length)
                used += cost
                views[name] = [] if name.startswith("tmp") else [(0, length)]
        elif op in ("view", "end"):
            require(name in owners and name.startswith("tmp"))
            span = offset, offset + length
            require(0 <= offset < span[1] <= owners[name][1])
            if op == "view":
                views[name].append(span)
            else:
                require("out" + name[-1] in completed)
                views[name].remove(span)
        elif op == "checked":
            require(name.startswith("out") and name in owners and length == 91)
            require(views.get("tmp" + name[-1]) == [(0, 160), (64, 224)])
            require(name not in completed)
            completed.add(name)
            checked += length
        elif op == "free":
            require(name in owners and name == next(reversed(owners)))
            require(owners[name][0] == offset and length == 0)
            if name.startswith("tmp"):
                require(not views[name])
            if name.startswith("out"):
                completed.remove(name)
            used = offset
            del owners[name], views[name]
        else:
            raise ValueError(op)
        logical = sum(b - a for spans in views.values() for a, b in spans)
        unique = sum(map(union, views.values()))
        high = list(map(max, high, (logical, unique, used, pending, ns)))
    require(not owners and not used and not completed)
    if failure == "NA":
        require(not plan and checked == 4 * 91 and high[3] == 2)
    return ["pass" if failure == "NA" else "capacity", *high[:3], capacity - high[2],
            *high[3:], failure, checked, "yes"]


def sweep(trial):
    results = {}
    summaries = []
    number = 0

    def probe(units):
        nonlocal number
        cap = units * UNIT
        for _ in range(3):
            number += 1
            metrics = trial(number, cap)
            passed = metrics[0] == "pass"
            require(results.setdefault(units, passed) == passed)
            summaries.append([number, cap, *metrics])
        require(max((u for u in results if not results[u]), default=0)
                < min((u for u in results if results[u]), default=65))
        return results[units]

    hi = 64
    require(probe(hi))
    for lo in (48, 32, 16, 1):
        if not probe(lo):
            break
        hi = lo
    require(not results[lo])
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if probe(mid):
            hi = mid
        else:
            lo = mid
    require(not probe(lo) and probe(hi) and probe(hi + 1))
    print(f"largest failure {lo * UNIT} B, smallest repeated pass {hi * UNIT} B")
    return summaries


def table(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def run(directory, exe=None):
    events = [HEADER]
    if exe is None:
        saved = {}
        with (directory / "events.csv").open() as f:
            reader = csv.reader(f)
            require(next(reader) == HEADER)
            for number, cap, *row in reader:
                saved.setdefault((int(number), int(cap)), []).append(row)

    def trial(number, cap):
        if exe is None:
            return replay(cap, saved.pop((number, cap)))
        process = subprocess.run([exe, str(cap)], capture_output=True, text=True)
        rows = list(csv.reader(process.stdout.splitlines()))
        result = replay(cap, rows)
        require(process.returncode == int(result[0] == "capacity"))
        events.extend([number, cap, *row] for row in rows)
        return result

    summary = table([["trial", "capacity", *METRICS], *sweep(trial)])
    if exe is None:
        require(not saved and summary == (directory / "runs.csv").read_text())
    else:
        directory.mkdir()
        (directory / "events.csv").write_text(table(events))
        (directory / "runs.csv").write_text(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--measure", type=Path, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    if args.measure:
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "pool"
            subprocess.run(["cc", "-std=c11", "-pedantic", "-O2", "-Wall", "-Wextra",
                            "-Werror", root / "pool.c", "-o", binary], check=True)
            run(args.measure, binary)
    else:
        run(root)
