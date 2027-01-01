# Can a latency forecast pick the narrower graph?

**Keep the decision open.** In the first trial on a shared Linux host, the
stride-aware estimate had the lowest mean absolute error but predicted eight
false passes under a 0.25 ms budget. The constant predicted failure every
time. In a [repeat](repeat/summary.csv) the constant had lower error.
Neither trial supports selecting a graph. These are **measured host times on generated
inputs**. The [replay exercise](../../11-profile-to-replay/README.md) uses
invented timing instead.

[Runner](bench.py) · [C11 kernel](kernel.c) · [Freeze rules](protocol.py) ·
[Scorer](score.py) · [Tests](tests/test_score.py) · [Errors](errors.csv) ·
[Breakdown](summary.csv)

## First trial

| Method | MAE, ms | Worst absolute error, ms | Predictions | Scored latencies | False passes / planned | False rejects / planned |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant | 0.8629 | 1.4339 | 12/12 | 11/12 | 0/12 | 0/12 |
| T0, graph MACs | 0.8646 | 1.4740 | 12/12 | 11/12 | 8/12 | 0/12 |
| T1, padded MACs | 0.8575 | 1.4680 | 12/12 | 11/12 | 8/12 | 0/12 |

None of the 11 scored cells met the budget. T0 and T1 each predicted eight
passes and all eight were false. The constant was 0.250779 ms, just above
the cutoff. There are no positive cases here to establish sensitivity.
T1's MAE was only 5.36 µs below the constant's. This one run cannot
establish a reliable advantage.
One regular `max37` block crossed the overload limit on frame 11 (zero-based).
Its cell stays in the denominator with no measured P95. All three forecasts
for that cell were above budget. A [separate synthetic test](tests/test_score.py)
checks that a predicted pass followed by overload counts as a false pass.

![Measured versus forecast mean run P95 by load, excluding censored cells](scatter.svg)

## Repeat with a fresh freeze

The [second lock](repeat/lock.csv) follows a new calibration with the same
graphs, order and budget. This was a repeat on the same host after seeing
the first results. These two separately calibrated trials demonstrate
variation. They cannot isolate host variability or add independent lineages.

| Method | MAE, ms | Worst absolute error, ms | Predictions | Scored latencies | False passes / planned | False rejects / planned |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant | 0.1292 | 0.8071 | 12/12 | 12/12 | 4/12 | 0/12 |
| T0, graph MACs | 0.1400 | 0.8353 | 12/12 | 12/12 | 3/12 | 3/12 |
| T1, padded MACs | 0.1327 | 0.8346 | 12/12 | 12/12 | 3/12 | 3/12 |

Eight cells met the budget this time. The recalibrated constant had the
lowest MAE but falsely passed all four over-budget cells. The mean difference
for 19 minus 20 channels was −0.0023 ms. A paired percentile bootstrap of
six block differences gave a 95% interval of −0.0420 to +0.0487 ms. Width
ordering remained unresolved. See [events](repeat/events.csv),
[runs](repeat/runs.csv), [errors](repeat/errors.csv) and the
[second plot](repeat/scatter.svg). The plot scales differ between trials.
The cause of the variation was not measured.

## Replay or measure

From this directory, use Python 3.10+ and the standard library. Replay checks
the frozen files and regenerates the reports in memory. A fresh measurement
also needs Linux, a GCC-compatible C11 compiler named `cc` and an executable
temporary directory. Keep LF line endings for the byte hashes.

```sh
python3 -B score.py
python3 -B score.py repeat
python3 -B -m unittest discover -s tests -v

work=$(mktemp -d)
python3 -B bench.py "$work/host"
python3 -B score.py "$work/host" --write
python3 -B score.py "$work/host"
```

The runner requires a new output directory. If calibration fails, preserve
that attempt and inspect the failure before a new run. Results vary with
scheduling and other work. A replay mismatch exits nonzero. A successful
audit can still report bad forecasts.

## What was known when

The [manifest](manifest.csv) fixes eight tiny integer graphs. Each reduces
128 positions to eight scores. At each position eight filters use 19, 20,
21 or 37 channels. The reduction is a sum, a sum after ReLU or a maximum.
The graph digest covers the shape and reduction string. Weights are
deterministic signed bytes. Logical bytes count input, weights and output
together. All graphs share a kernel template, so holding out one reduction
is a limited structural test. There is no training, conversion or detector.

1. [Split](split.csv) before timing. Only regular `sum` and `relu` at 21
   and 37 channels contribute [calibration](calibration.csv), six blocks
   each. The entire `max` branch stays out. The two narrower `sum` graphs
   deliberately share a parent with `sum21`. The input producer truncates
   channels and the corresponding filter columns. The output shape stays
   fixed. All sparse results stay hidden. Count each target once.
2. [T0](T0.csv) before building the held-out kernels. The constant is the
   median of the 24 calibration P95s. Multiply the median of P95/MAC by
   each target's MAC count. This is equivalent to scaling in GMAC.
3. [T1](T1.csv) after [building](build.csv) and before loading held-out
   kernels. Repeat the ratio with the compiled stride rounded up to eight
   channels and zero-padded inputs and weights. This is a build rule.
   Dynamic partition and fallback information is unavailable. Both stages
   carry the regular formulas unchanged to sparse arrivals.
4. [Lock](lock.csv) records UTC and SHA-256 of both prediction files before
   any target run. The scorer regenerates the fixed graph, split and
   predictions, checks input digests, compares calibration against the
   measured rows and rejects extra feature columns. Local hashes detect
   changes relative to the lock. They cannot independently prove chronology
   or prevent someone from rewriting the experiment.

First trial by held-out question

| Held-out question | Cells | T1 MAE, ms | T1 false passes |
| --- | ---: | ---: | ---: |
| New reduction, regular | 2 (1 scored) | 1.0094 | 1 |
| Same parent, narrower input, regular | 2 | 1.2689 | 2 |
| Known graph, sparse | 4 | 0.8283 | 2 |
| New reduction or width plus sparse | 4 | 0.6431 | 3 |

## Timing and uncertainty

The supplied [runs](runs.csv) used x86-64 Linux on WSL2, a Core i7-13620H,
GCC 13.3 with `-O2` and Python 3.12.3. Clocks, cores and background activity
were uncontrolled. One synchronous caller, no display, three warm-up calls
per run. Within calibration and then within the remaining cells, alternate
forward and reverse order over six blocks. These short windows test the
protocol and include Python, scheduling and wake-up overhead.

- [Scheduled events](events.csv) use offsets from one monotonic clock per
  run. Reserve 24 prepared inputs at 1 ms or 3 ms intervals. Record submission,
  native return and tuple conversion. End-to-end here means reservation to
  tuple completion including any drain. Stop on mismatch or a latency above
  five periods. This overload rule can trigger on a host scheduling stall.
- Nearest-rank P95 is the 23rd sorted latency of 24. Take the
  arithmetic mean of six run P95s, without pooling frames. A stopped
  or missing block prevents a cell mean. Signed error is forecast minus
  measured. Relative error is 100 × absolute error / positive mean, in percent.
  A valid forecast at or below budget passes. Missing, malformed, negative
  or nonfinite predictions cannot qualify. The summary counts valid pairs
  per method. Any edit to a sealed file fails verification before scoring.
- The CSV label `open` means **unrestricted serial calls** cycling
  through 24 inputs. Divide completions inside each 20 ms window by 0.020 s.
  Keep the last drained call in the output check. Only aggregate counts
  survive for these runs. Never infer P95 from fps.
- The runner compared every eight-score tuple against a Python integer
  reference outside the timed call. All 2,292 scheduled and 74,777
  unrestricted calls matched in the first trial, including calls outside
  the window. The repeat had 2,304 and 90,239 matches respectively. The
  archived evidence records match flags or counts, without the raw scores.

### First trial by input width

| Input channels | Compiled stride | Regular mean P95, ms | Range of six P95s, ms | Mean unrestricted calls/s |
| ---: | ---: | ---: | ---: | ---: |
| 19 | 24 | 1.5454 | 0.2073–3.9452 | 84,508 |
| 20 | 24 | 1.4259 | 0.1580–3.9355 | 76,492 |
| 21 (calibration) | 24 | 0.3114 | 0.1943–0.6908 | 97,833 |

T0 predicts increasing cost with width. T1 gives a tie. All three compiled
objects have the same digest. The measured means go the other way, but the
19 minus 20 difference was +0.1194 ms with a paired 95% percentile bootstrap
interval of −1.1746 to +1.5365 ms. The scorer enumerates all 6⁶ resamples of
the six block differences. The 21-channel anchor ran in an earlier phase
and has no paired interval with the other two. **Width ordering remains
unresolved.** The data cannot isolate a cause or a hardware speedup.

## Before a board trial

This runner accepts only its fixed host design. A board adapter, independent
detector lineages and accuracy measurements are still outstanding.

- Freeze parent and artifact hashes, training budget and checkpoint rule,
  converter version, precision, optimizations, ordered calibration IDs and
  disjoint training, calibration, timing and quality samples. Specify color,
  shape, normalization, resize and padding, head order, layout, byte stride,
  quantization, coordinate restoration, thresholds and suppression.
- Check source versus exported FP32 outputs with fixed tolerances, including
  borderline boxes and ranks. Require exact valid bytes and detections for
  equivalent integer paths. Preserve mismatches as diagnostics. Compare a
  quality reference and an equal-training speed control on the same IDs.
  [Synthetic guards](tests/test_score.py) reject a rise in missed detections
  even with higher AP. Real overall and small-object AP, fixed-threshold
  FN/FP and paired quality intervals by ground-truth group remain unknown.
- Predeclare device, clock and thermal policy, affinity, parallelism, queue
  limit, display, frame order, warm-up, observation windows, abort limits
  and recovery checks. Keep per-ID completion and drop records. Use matched
  blocks for timing differences and separate unlimited throughput. Refit
  only with a new holdout. Do not promote a model from this host result.
