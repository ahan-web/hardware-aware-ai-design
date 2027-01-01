"""Collect calibration, freeze on disk, then open the held-out host runs."""
import argparse
import ctypes as ct
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import protocol as p


def build(tmp, model):
    head = p.HEADS.index(model[:-2])
    stride = (int(model[-2:]) + 7) // 8 * 8
    lib = tmp / (model + ".so")
    subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                    "-O2", "-shared", "-fPIC", f"-DHEAD={head}", f"-DSTRIDE={stride}",
                    p.ROOT / "kernel.c", "-o", lib], check=True)
    return [model, stride, p.digest(lib.read_bytes())]


def prepare(tmp, spec):
    model, stride, sha = spec
    lib = tmp / (model + ".so")
    p.require(p.digest(lib.read_bytes()) == sha, "changed binary")
    kernel = ct.CDLL(str(lib)).reduce_tile
    kernel.argtypes = [ct.POINTER(ct.c_int8), ct.POINTER(ct.c_int8), ct.POINTER(ct.c_int32)]
    kernel.restype = None
    width = int(model[-2:])

    def padded(rows):
        data = [value for row in rows for value in row + [0] * (stride - width)]
        return (ct.c_int8 * len(data))(*data)

    weights = p.weights(model)
    w = padded(weights)
    out = (ct.c_int32 * 8)()
    frames, expected = [], []
    for frame in range(p.N):
        rows = [[(17 * frame + j * 7 + c * 11) % 41 - 20 for c in range(width)]
                for j in range(128)]
        frames.append(padded(rows))
        result = []
        for filt in weights:
            dots = [sum(a * b for a, b in zip(row, filt)) for row in rows]
            if model.startswith("max"):
                result.append(max(dots))
            elif model.startswith("relu"):
                result.append(sum(max(0, x) for x in dots))
            else:
                result.append(sum(dots))
        expected.append(tuple(result))

    def infer(frame):
        kernel(frames[frame], w, out)
        collected = time.monotonic_ns()
        scores = tuple(out)
        done = time.monotonic_ns()
        return collected, done, scores == expected[frame]

    return infer


def measure(key, infer, events):
    _, load, _ = key
    clock = time.monotonic_ns
    period = p.PERIOD[load]
    window = p.N * period if period else p.WINDOW
    for i in range(3):
        p.require(infer(i)[2], "warm-up mismatch")
    state, tail = "ok", "NA"
    count = inside = checked = 0
    latencies = []
    t0 = clock()
    while True:
        due = count * period
        if period:
            if count == p.N:
                break
            delay = t0 + due - clock()
            if delay > 0:
                time.sleep(delay / 1e9)
        elif clock() >= t0 + window:
            break
        submitted = clock() - t0
        collected, done, match = infer(count % p.N)
        done -= t0
        if period:
            events.append([*key, count, due, submitted, collected - t0, done, int(match)])
            latencies.append(done - due)
        inside += done < window
        count += 1
        checked += match
        if not match:
            state = "mismatch"
            break
        if period and done - due > 5 * period:
            state = "overload"
            break
    if state == "ok" and period:
        tail = sorted(latencies)[(95 * count + 99) // 100 - 1] / 1e6
    return [*key, state, count, inside, window, tail, checked]


def collect(folder, tmp):
    folder.mkdir()
    p.save(folder, "manifest.csv", p.GRAPH, p.graphs())
    p.save(folder, "split.csv", p.SPLIT, p.split())
    specs = [build(tmp, model) for model in p.CAL]
    functions = {s[0]: prepare(tmp, s) for s in specs}
    events, runs = [], []

    def blocks(cells):
        for block in range(1, p.BLOCKS + 1):
            for m, load in (cells if block % 2 else cells[::-1]):
                runs.append(measure((m, load, block), functions[m], events))

    blocks([(m, "regular") for m in p.CAL])
    p.save(folder, "calibration.csv", p.RUN, runs)
    p.freeze(folder, "T0")
    held = [build(tmp, model) for model in p.MODELS if model not in p.CAL]
    p.save(folder, "build.csv", p.BUILD, specs + held)
    p.freeze(folder, "T1")
    # The first held-out binary is loaded only after both predictions exist.
    stamp = datetime.now(timezone.utc).isoformat()
    hashes = [p.digest((folder / name).read_bytes()) for name in ("T0.csv", "T1.csv")]
    p.save(folder, "lock.csv", "before_load_utc T0_sha256 T1_sha256", [[stamp, *hashes]])
    functions.update({s[0]: prepare(tmp, s) for s in held})
    blocks([(m, load) for m, load, group, _, _ in p.split() if group != "fit"])
    p.save(folder, "runs.csv", p.RUN, runs)
    p.save(folder, "events.csv", p.EVENT, events)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        collect(args.new_directory, Path(tmp))
