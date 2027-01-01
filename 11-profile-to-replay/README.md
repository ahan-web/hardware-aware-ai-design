# 11 · From profile to replay

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Decision](ADR.md) · [Series](../README.md)

A profile tells us where to investigate. A separate replay checks whether the change preserves outputs and meets the deadline. Predicting latency for an unseen model requires another test.

**Board diagnostic.** In a [separate measured replay](../cases/board-results/README.md#model-change-and-missed-detections), mean run p95 fell from 129.4 to 119.1 ms. At a higher rate both variants overloaded during warm-up. There was no valid p95 there. The candidate also failed a separate quality check. The per-frame deadline rule below belongs to the synthetic exercise. The board averages cannot establish compliance with it.

| Evidence | What can we check? |
| --- | --- |
| Already measured or supplied for replay (invented ticks below) | Check output agreement and per-frame limits on a separate replay. [Decision](ADR.md) · [Frame boundaries](../05-frame-timeline/) |
| Predicted before execution | Freeze estimates before viewing held-out results. Score errors and deadline mistakes, retaining overload failures even when p95 is unavailable. This replay provides no such estimate. |

**Separate host forecast.** The [forecast experiment](../experiments/forecast/) freezes estimates before running held-out integer workloads. The estimate with the lowest mean absolute error in the first trial wrongly predicted eight passes under a 0.25 ms budget. A recalibrated repeat changed the error ranking. Forecasts for unseen detectors on a board remain untested.

## Channel width and latency

Three invented points vary input channels with output channels fixed at 16. Each tick count is a supplied cost for one configuration.

```text
ticks
  10 |       ●
   9 |
   8 |             ●
   7 | ●
     +----------------
       19    20    21    input channels
```

Run `python3 -B src/width.py` here. Going from 19 to 20 costs 3 more ticks. From 20 to 21 it costs 2 fewer, so narrowing from 21 to 20 makes this example slower. The [calculation](src/width.py) and [tests](tests/test_width.py) separate input and output sweeps and reject changes to the other axis.

For a device comparison, time the layer, the segment including its producer and consumer, and the full frame separately. Recheck [06 allocations](../06-memory-evidence/) and [07 quality](../07-attention-ablation/). These points establish no hardware cause.

## C11 host exercise

[Source](src/review.c) · [Types](src/review.h) · [Tests](tests/test_review.c)

Verify the control across both orders before relying on paired savings. One late frame can rule out an otherwise fast candidate.

Run from this directory with a C11 compiler. The tests exit 0 on success.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai11_review
/tmp/hwai11_review
rc=0
/tmp/hwai11_review --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai11_review_test
/tmp/hwai11_review_test
```

Expect 3, 2, 3 and 2 ticks saved and `review` (exit 0). With `--fault`, frame s takes 15 ticks in burst BA. It misses the deadline and leaves only one tick saved (exit 1).

The tests cover review, reject, invalid and pending outcomes from Python. C fixes three stages, two loads and two frames per arm, with one-character frame IDs, 32-bit results and ticks, and signed 64-bit savings. Python accepts editable plans. The replay uses synthetic elapsed times and cannot establish device performance.

## Python exercise

The article follows a design from the hardware baseline through architecture choices, training, conversion and final verification. The exercise and [decision record](ADR.md) cover one step in that process. They screen a proposed reader change that should preserve integer outputs. The convolution comparison in the article is a separate calculation.

Run from this directory with Python 3.10+ and the standard library.

```sh
python3 -B src/review.py fixtures/review.json
python3 -B -m unittest discover -s tests -v
```

Expected output for the [synthetic plan and observations](fixtures/review.json) follows.

```text
ticks saved {'even AB': 3, 'even BA': 2, 'burst AB': 3, 'burst BA': 2}
review
```

The development profile uses positive integer ticks for serial stages. Choose a largest stage, allowing ties. For each replay load, provide one pair with the control A first and one with candidate B first. Both arms use the listed frame order. Each row is `[frame ID, integer result, elapsed ticks]`. The control must reproduce its output across orders. Times and limits are positive integers.

The [reviewer](src/review.py) requires identical results within each pair, at most 14 ticks per candidate frame and at least 2 ticks saved per pair, summed over frames. These invented budgets belong only to this example. Savings are differences in summed latencies, independent of overlap between frames.

| Exit | Meaning | Example using a separate in-memory copy |
| --- | --- | --- |
| 0 | Review eligible | Complete supplied fixture |
| 1 | Reject | Change the last candidate time from 14 to 15 |
| 2 | Invalid | Reverse the frame order in one arm |
| 3 | Pending | Omit the last pair with no failures elsewhere |

The [tests](tests/test_review.py) make those kinds of changes without editing the fixture. A malformed pair invalidates the input. A known failure takes precedence over an absent pair. No result authorizes deployment.

The plan is trusted. This program cannot verify the provenance of a profile, whether the change touched only one stage, the actual run order or the independence of replay inputs. It does not time a device, compute detection quality or estimate uncertainty.
