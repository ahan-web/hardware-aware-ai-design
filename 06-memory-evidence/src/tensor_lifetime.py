"""Compare synthetic graph lifetimes with separate allocation records."""

import argparse
import csv
from pathlib import Path


def read_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def summarize(tensors, records):
    if not tensors or not records:
        raise KeyError("empty profile or missing case")
    blocks = {}
    for r in records:
        key = r["allocation"]
        if not key or not r["release"]:
            raise KeyError("missing allocation ID or release")
        if key in blocks:
            raise ValueError(f"duplicate allocation {key} would double count storage")
        if r["source"] == "synthetic_reservation":
            raise KeyError(f"{key} reserved only, occupancy unverified")
        if r["source"] != "synthetic_mapping" or r["pool"] not in ("fast", "main"):
            raise KeyError(f"{key} missing mapping evidence")
        begin, end, size = int(r["begin"]), int(r["release"]), int(r["bytes"])
        if begin >= end or size <= 0:
            raise ValueError(f"{key} invalid allocation interval or size")
        blocks[key] = (begin, end, size, r["pool"])

    spans = {}
    for t in tensors:
        name, key = t["tensor"], t["allocation"]
        if t["source"] != "synthetic_graph" or key not in blocks:
            raise KeyError(f"{name} missing graph or mapping for {key}")
        if name in spans:
            raise ValueError(f"duplicate tensor {name}")
        first, last, size = int(t["created"]), int(t["last_use"]), int(t["bytes"])
        begin, end, capacity, _ = blocks[key]
        if not begin <= first <= last < end:
            raise ValueError(f"{name} lifetime invalid or outside allocation {key}")
        if not 0 < size <= capacity:
            raise ValueError(f"{name} invalid size for {key}")
        spans[name] = (first, last, size, key)

    # Totals can only increase when a tensor or allocation starts.
    starts = {span[0] for span in spans.values()} | {b[0] for b in blocks.values()}
    peaks = dict(logical=0, live_capacity=0, allocated=0, fast=0)
    for step in starts:
        live = [s for s in spans.values() if s[0] <= step <= s[1]]
        mapped = [b for b in blocks.values() if b[0] <= step < b[1]]
        unique = {s[3] for s in live}
        totals = dict(logical=sum(s[2] for s in live),
                      live_capacity=sum(blocks[key][2] for key in unique),
                      allocated=sum(b[2] for b in mapped),
                      fast=sum(b[2] for b in mapped if b[3] == "fast"))
        for metric, total in totals.items():
            peaks[metric] = max(peaks[metric], total)
    return peaks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("allocations", type=Path)
    parser.add_argument("case")
    args = parser.parse_args()
    try:
        records = [r for r in read_rows(args.allocations) if r["case"] == args.case]
        peaks = summarize(read_rows(args.profile), records)
    except KeyError as exc:
        print("INCOMPLETE:", exc)
        return 2
    except (ValueError, TypeError, OSError, csv.Error) as exc:
        print("FAIL:", exc)
        return 1
    fast_ids = sorted(r["allocation"] for r in records if r["pool"] == "fast")
    print("PASS synthetic peaks (bytes)", *(f"{k}={v}" for k, v in peaks.items()))
    print(f"fast_ids={fast_ids} transfer_bytes=NA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
