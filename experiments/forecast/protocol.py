"""Fixed design for eight tiny graphs. No target measurements enter the fit."""
import csv
import hashlib
import io
import math
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
HEADS = ("sum", "relu", "max")
CAL = ("sum21", "sum37", "relu21", "relu37")
WIDTH = ("sum19", "sum20")
STRUCTURE = ("max21", "max37")
MODELS = CAL + WIDTH + STRUCTURE
PERIOD = {"regular": 1_000_000, "sparse": 3_000_000, "open": 0}
N, BLOCKS, WINDOW = 24, 6, 20_000_000
DEADLINE = 0.25
RUN = "model load block status completed inside window_ns p95_ms checked"
EVENT = "model load block frame reserved_ns submitted_ns collected_ns done_ns match"
BUILD = "model stride object_sha256"
PRED = "model load group constant_ms estimate_ms frozen_utc input_sha256"
GRAPH = ("model parent channels graph_sha256 weights_sha256 mac logical_B "
         "source_sha256 deadline_ms")
SPLIT = "model load group period_ns blocks"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def csv_text(header, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header.split())
    writer.writerows(rows)
    return out.getvalue()


def save(folder, name, header, rows):
    with (folder / name).open("x", newline="") as stream:
        stream.write(csv_text(header, rows))


def read(folder, name, header):
    with (folder / name).open(newline="") as stream:
        rows = csv.reader(stream)
        require(next(rows, []) == header.split(), f"{name} schema")
        data = list(rows)
        require(all(len(r) == len(header.split()) for r in data), f"{name} columns")
        return data


def weights(model):
    return [[(k * 5 + c * 3 + HEADS.index(model[:-2])) % 13 - 6
             for c in range(int(model[-2:]))] for k in range(8)]


def graphs():
    source = digest((ROOT / "kernel.c").read_bytes())
    for model in MODELS:
        parent, width = model[:-2], int(model[-2:])
        graph = f"int8[128,{width}]xint8[8,{width}]->{parent}->int32[8]"
        raw = bytes(x & 255 for row in weights(model) for x in row)
        yield [model, parent, width, digest(graph.encode()), digest(raw),
               128 * width * 8, 136 * width + 32, source, DEADLINE]


def split():
    for model in MODELS:
        for load, period in PERIOD.items():
            if load == "open":
                group = "throughput"
            elif load == "sparse":
                group = "load" if model in CAL else "combined"
            elif model in CAL:
                group = "fit"
            else:
                group = "width" if model in WIDTH else "structure"
            yield [model, load, group, period, BLOCKS]


def targets():
    return [(m, load, group) for m, load, group, _, _ in split()
            if group not in ("fit", "throughput")]


def fit(folder, stage, stamp):
    # Regenerate the declared graph and split to reject relabelled siblings,
    # extra features, changed budgets and swapped inputs.
    for name, header, rows in [("manifest.csv", GRAPH, graphs()), ("split.csv", SPLIT, split())]:
        require((folder / name).read_text() == csv_text(header, rows), name)
    calibration = read(folder, "calibration.csv", RUN)
    seen = {}
    for model, load, block, state, count, inside, window, p95, checked in calibration:
        key = model, int(block)
        require(model in CAL and load == "regular" and key not in seen and
                1 <= int(block) <= BLOCKS and state == "ok" and
                int(count) == int(checked) == N and 0 <= int(inside) <= N and int(window) == N * PERIOD[load]
                and math.isfinite(float(p95)) and float(p95) > 0, "invalid calibration")
        seen[key] = float(p95)
    require(len(seen) == len(CAL) * BLOCKS, "missing calibration")
    names = ["manifest.csv", "split.csv", "calibration.csv"]
    work = {g[0]: g[5] for g in graphs()}
    if stage == "T1":
        names.append("build.csv")
        builds = read(folder, "build.csv", BUILD)
        require([r[0] for r in builds] == list(MODELS), "build coverage")
        for model, stride, sha in builds:
            require(int(stride) == (int(model[-2:]) + 7) // 8 * 8 and
                    len(sha) == 64 and all(c in "0123456789abcdef" for c in sha), "build")
            work[model] = int(stride) * 128 * 8
    key = digest(b"".join((folder / n).read_bytes() for n in names))
    # Equal block counts give every configuration equal weight.
    constant = median(seen.values())
    scale = median(v / work[m] for (m, _), v in seen.items())
    return [[m, load, group, constant, scale * work[m], stamp, key]
            for m, load, group in targets()]


def freeze(folder, stage):
    stamp = datetime.now(timezone.utc).isoformat()
    save(folder, stage + ".csv", PRED, fit(folder, stage, stamp))
