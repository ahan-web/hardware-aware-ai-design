"""Audit an overlapping synthetic pipeline on a common time axis."""

import argparse
import json
from math import ceil
from pathlib import Path


def audit(doc, case):
    start, end = doc["window_ms"]
    target, deadline = doc["fps"], doc["deadline_ms"]
    offset = doc["receiver_minus_board_ms"]
    if offset is None:
        raise KeyError("receiver clock alignment")
    if end <= start or (end - start) % 1000 or target <= 0:
        raise ValueError("expected positive target and whole seconds")

    columns = doc["columns"]
    changes = doc["cases"][case]
    frames = {}
    issues = []
    for row in doc["frames"]:
        if len(row) != len(columns):
            raise KeyError("short event row")
        frame = dict(zip(columns, row))
        frame.update(changes.get(str(frame["id"]), {}))
        ident = frame["id"]
        if ident in frames:
            raise ValueError(f"duplicate ID {ident}")
        frames[ident] = frame
        if frame["receive"] is not None:
            frame["receive"] -= offset
        previous = None
        for event in columns[1:]:
            time = frame[event]
            if time is None:
                if event not in ("done", "display", "receive"):
                    raise KeyError(f"ID {ident} missing {event}")
                issues.append(f"ID {ident} missing {event}")
                break
            if previous is not None and time < previous:
                raise ValueError(f"ID {ident} time reversal at {event}")
            previous = time

    def inside(event):
        return {i for i, f in frames.items()
                if f[event] is not None and start <= f[event] < end}

    seconds = (end - start) // 1000
    arrivals, completed = inside("reserve"), inside("done")
    expected = set(range(seconds * target))
    if arrivals != expected:
        issues.append(f"reservation IDs missing={sorted(expected - arrivals)} "
                      f"extra={sorted(arrivals - expected)}")
    carry_out = {i for i in arrivals
                 if frames[i]["done"] is not None and frames[i]["done"] >= end}
    bins = [0] * seconds
    for i in completed:
        bins[(frames[i]["done"] - start) // 1000] += 1
    for index, count in enumerate(bins):
        if count < target:
            issues.append(f"second {index} short by {target - count}")

    # Follow reservations through the drain, including late completions.
    ages = []
    camera_ages = []
    for i in sorted(arrivals):
        f = frames[i]
        if f["done"] is None:
            continue
        age = f["done"] - f["reserve"]
        ages.append(age)
        camera_ages.append(f["done"] - f["camera"])
        if age > deadline:
            issues.append(f"ID {i} deadline exceeded: {age} ms")

    def p95(samples):
        return sorted(samples)[ceil(0.95 * len(samples)) - 1] if samples else "NA"

    report = [
        f"reservations={len(arrivals)} completions={len(completed)} "
        f"both={len(arrivals & completed)} carry_in={sorted(completed - arrivals)} "
        f"carry_out={sorted(carry_out)}",
        f"bins={bins} fps={len(completed)/seconds:g} "
        f"display={len(inside('display'))} receive={len(inside('receive'))}",
        f"latency_samples={len(ages)} reserve_p95_ms={p95(ages)} "
        f"camera_p95_ms={p95(camera_ages)}",
    ]
    return report, issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("case")
    args = parser.parse_args()
    try:
        report, issues = audit(json.loads(args.file.read_text()), args.case)
    except KeyError as exc:
        print("INCOMPLETE:", exc)
        return 2
    except (ValueError, TypeError, OSError) as exc:
        print("FAIL:", exc)
        return 1
    print(*report, sep="\n")
    if issues:
        print("FAIL", *issues, sep="\n")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
