# Can We Reduce Attention Without Losing Small Objects?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

A faster detector can miss more objects at the operating threshold. Compare speed against a model trained on the same budget and check quality against the reference chosen before testing. [Decision](ADR.md) · [Synthetic rejection with invented IDs](../cases/model-change/) · [Synthetic replay](../11-profile-to-replay/)

**Board diagnostic.** [A separate model comparison](../cases/board-results/README.md#model-change-and-missed-detections) showed a gain of 1.39 AP points. At the fixed threshold, the net changes from the comparison baseline were +778 false negatives and −2,724 false positives. The candidate failed the missed-detection limit against a separate quality reference. The published aggregates alone cannot reproduce that decision. The exported models failed the strict coordinate check against their originals. These aggregates cannot isolate an attention change or tell us which object sizes were affected.

## Rank and threshold

These **synthetic scores** belong to a separate single-class example. Each match in the [ranked table](fixtures/ranked_candidates.csv) already has a distinct truth ID within its arm. A dash marks an unmatched prediction. Both arms use the same three truths.

```text
       Ranked predictions               Kept at score >= 0.70
rank   A          B                     A             B
  1    0.97  -    0.95 g1               - g1 g2 g3    g1 g2
  2    0.91 g1    0.85 g2        0.70   ──────────    ──────────
  3    0.88 g2    0.42 g3               (none)        g3 -
  4    0.76 g3    0.38  -               Below threshold
```

Sum precision at each true positive rank and divide by three. This gives non-interpolated average precision (AP) of (1/2 + 2/3 + 3/4) / 3 = 23/36 for A and 1 for B. At 0.70, misses and false positives (FN/FP) change from 0/1 to 1/0. **Reject B under this example's rule against more misses.** Its third match scores only 0.42. The board criterion and the architecture exercise's AP limits are separate rules. This teaching calculation uses a 0–1 scale and no IoU sweep. The architecture summaries below use AP points and supply no candidate scores.

Run `python3 -B src/operating_point.py` here. Expect exit 1 and `REJECT lost ['g3']`. The [scorer](src/operating_point.py) and [tests](tests/test_operating_point.py) use precision at the end of each tied group for all its matches. Missing ranks leave the decision pending. Changing the cohort, threshold or tie rule invalidates the comparison.

The [model change case](../cases/model-change/) follows the rejection through the simulated active version. For a new miss, trace the same ID through candidate generation, localization, ranking, thresholding and [suppression](../08-yolo-integration-mistakes/). A separate FP budget check can diagnose a threshold effect. Fix any revised threshold on development data before opening a new evaluation set.

## Query positions and reference positions

In a synthetic 3 × 6 grid, keep all 18 queries (Q). Average keys (K) and values (V) separately in horizontal groups of three, giving two references per row. Each dot below is one query–key score.

```text
       Original K          Pooled K
       18 columns          6 columns
Q01    ..................  ......
Q02    ..................  ......
Q03    ..................  ......
Q04    ..................  ......
Q05    ..................  ......
Q06    ..................  ......
Q07    ..................  ......
Q08    ..................  ......
Q09    ..................  ......
Q10    ..................  ......
Q11    ..................  ......
Q12    ..................  ......
Q13    ..................  ......
Q14    ..................  ......
Q15    ..................  ......
Q16    ..................  ......
Q17    ..................  ......
Q18    ..................  ......
       18 × 18 = 324       18 × 6 = 108
```

Run `python3 -B src/pooling.py` here to [recalculate the shapes](src/pooling.py). The [tests](tests/test_pooling.py) check the group means, reject incomplete groups at a row boundary and require matching K and V grids. There are still 18 output positions. Removing attention is a separate change. Measure quality, latency and [allocated bytes](../06-memory-evidence/) independently.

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

| Quality reference | Timing control |
| --- | --- |
| Starting checkpoint before updates. Allow losses of at most 2 overall and 3 small-object AP points. | Unchanged architecture trained for the same 7 epochs and 84 updates. Beat its mean p95 in each load. |

Use [03 FP32 parity](../03-fp32-parity/) and [04 output checks](../04-rknn-output-contract/) for each arm before interpreting the summary.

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
