# Can We Reduce Attention Without Losing Small Objects?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

## C11 host exercise

[Source](src/ablation.c) · [Types](src/ablation.h) · [Tests](tests/test_ablation.c)

Use the starting checkpoint for AP loss and the trained control for speed. One repeat can exceed a memory cap or fall below the required frame rate even when mean latency improves.

Run from this directory with a C11 compiler. The tests exit 0 on success.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai07_ablation
/tmp/hwai07_ablation
rc=0
/tmp/hwai07_ablation --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai07_ablation_test
/tmp/hwai07_ablation_test
```

Expect `ELIGIBLE` for narrow (exit 0). With `--fault`, omission improves both timings but loses 6 AP points overall and 11 on small objects (`REJECT`, exit 1).

The C records store measurements in tenths for two repeats per load. The tests cover all five Python candidates, including the stopped, missing and early runs. The plan and IDs are compiled in. Use Python for CSV edits, decimal precision beyond tenths and field-level diagnostics. Neither version trains a model.

## Python exercise

Which candidates merit review when quality, latency and two memory budgets all matter? This host exercise consumes **invented summaries**. It does no training, conversion, inference or timing. All values, names and limits are original teaching examples.

## Reproduce

From this directory use Python 3.10+ with the standard library. The default files are `variants.yaml` (JSON syntax) and `fixtures/runs.csv`. Use `--runs FILE` for another CSV with the same header.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B src/compare_variants.py narrow
```

Expect exit 0, both loads and `ELIGIBLE for synthetic review`. Run each of the following separately. Each deliberately exits nonzero.

```sh
python3 -B src/compare_variants.py omit
python3 -B src/compare_variants.py early
python3 -B src/compare_variants.py local
python3 -B src/compare_variants.py partial
```

| Candidate | Exit | Expected evidence |
| --- | ---: | --- |
| omit | 1 | REJECT, ap loss 6, small loss 11 |
| early | 3 | INVALID, epoch expected 7, got 3 |
| local | 2 | PENDING, busy repeat 2 stopped |
| partial | 2 | PENDING, busy repeat 2 missing |

## What was fixed before scoring?

The plan lists inherited, changed-neighborhood (`adjacent`) and new parameter groups. These describe a toy architecture. The initial state ID identifies the combination of inherited values and any new initialization. Narrowing changes the spatial sampling of keys and values. Omission removes the mixing operation. Local filtering introduces new weights. `early` and `partial` illustrate recording faults for the first and third designs respectively.

The anchor is the starting checkpoint before any additional updates. The unchanged control and candidates must reach epoch 7 with 84 updates under the same policy and order. The CSV repeats the fixed input set ID, software stack ID, head, calibration list and decoder for every pair of load and repeat. A complete comparison needs two distinct repeats per load for all three arms. An interruption, missing pair or empty measurement leaves it pending. Conflicting IDs, duplicate pairs and deviations from the registered epoch or update count invalidate the comparison. Any output difference against **that arm's own reference** also invalidates it. The CLI reports the first evidence problem it encounters.

## Read the table

AP (average precision) and AP on small instances are supplied in points on a 0 to 100 scale, once per checkpoint and repeated identically. Here are the summary values computed or read from the fixture. Memory columns give separate peaks in MiB. Latencies are arithmetic means of the two supplied run p95 values in milliseconds from scheduled release to detection completion.

| Arm | AP | Small AP | Slow | Busy | Unique allocations | Context |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| anchor | 63 | 46 | 73 | 82 | 44 | 9 |
| control | 64 | 47 | 71 | 80 | 45 | 9 |
| narrow | 62 | 44 | 62 | 71 | 42 | 10 |
| omit | 57 | 35 | 51 | 60 | 39 | 11 |

Relative to the anchor, at most 2 AP points and 3 small AP points may be lost. In each load the mean p95 must beat the trained control and stay at or below the registered cap. Every repeat must meet the load's minimum frames per second and both memory caps. A gain in one column cannot cancel a failure in another.

## Limits

The plan is trusted. IDs and difference counts are declarations. No final checkpoint identifier is recorded. Two checkpoints with matching metadata and quality summaries can pass as one. The script cannot verify artifacts, infer AP from predictions, prove paired confidence bounds or validate sustained operation. Context and allocation figures can overlap. Neither measures transfers. Real adoption requires independent training, checked outputs, reviewed labels and paired accuracy and operating error estimates, followed by repeated on-device checks of timing, drops, queues, display, reception and recovery.
