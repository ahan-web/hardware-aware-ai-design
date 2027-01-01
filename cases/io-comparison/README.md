# When does copying a padded output pay off?

**Measured on one x86-64 host with synthetic bytes.** For 4,096 rows of
17 bytes at a 64-byte stride, direct access reduced mean time per input
from **18.839 to 11.205 µs** for one scan. For eight scans of the same
input, packing once took **88.177 µs** and reading directly took
**100.497 µs**. Direct access was slower in 11 of those 12 pairs.
A [follow-up](control.csv) using the same storage for both scan counts
found the same direction in all 12 pairs at each scan count.

I would test direct access first for a single scan and keep packing available
for repeated reads. This comparison times a byte sum. Device inference,
scheduled latency and detection quality remain **NA**.

[Decision](ADR.md) · [C++20 reader](../../bench/reader/reader.cpp) · [Tests](../../bench/reader/test.cpp) · [Timing loop](../../bench/reader/benchmark.cpp) · [Paired durations](pairs.csv) · [Plot and statistics](plot.py)

## Mean host time per input

All four inputs passed byte comparison. Each row includes **12/12** planned
pairs. Lower is faster. Δ is direct minus pack, so a positive value means direct access
took longer. The first row uses nanoseconds for the two tiles together.

| Input · unit | Pack | Direct | Δ | Δ % | SD of Δ | Paired 95% CI | Direct slower |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| tiles · ns | 22.573 | 9.251 | -13.322 | -59.0% | 1.854 | [-14.500, -12.144] | 0/12 |
| wide · µs | 182.709 | 139.850 | -42.859 | -23.5% | 18.233 | [-54.444, -31.274] | 0/12 |
| narrow · µs | 18.839 | 11.205 | -7.634 | -40.5% | 2.258 | [-9.068, -6.200] | 0/12 |
| reuse · µs | 88.177 | 100.497 | +12.320 | +14.0% | 11.288 | [+5.148, +19.492] | 11/12 |

![Each line joins the two times from one pair. Direct was faster for every single scan pair. For eight scans, only pair 5 favored direct.](pairs.svg)

The horizontal scales differ by panel. Each numbered line is one pair in
run order. Both paths get the same immutable input and scan count.

## Does the reversal survive a change of protocol?

The first run used separately constructed inputs and per-workload scratch
buffers. Workload order was fixed and the two narrow cases used different
batch sizes. I repeated just those cases in a
separate process with the same source and scratch allocations across both
scan counts. Each path now warms up for 128 inputs and times 1,024. In each
group of four pairs, the order is 1 then 8 scans for the first two pairs,
then 8 followed by 1 for the next two. This crosses scan order with AB and BA.

| Input · unit | Pack | Direct | Δ | Δ % | SD of Δ | Paired 95% CI | Direct slower |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| narrow · µs | 21.856 | 12.223 | -9.634 | -44.1% | 4.588 | [-12.549, -6.718] | 0/12 |
| reuse · µs | 87.458 | 102.815 | +15.357 | +17.6% | 10.074 | [+8.956, +21.757] | 12/12 |

![Interleaved follow-up with 12 pairs per scan count. Direct took less time in every single scan pair and more in all eight-scan pairs.](control.svg)

The [follow-up durations](control.csv) include a slow first packing batch
for one scan and two close calls for eight scans. Direct took an extra
0.843 µs in pair 9 and 0.434 µs in pair 11. I keep both runs separate and would remeasure with the
actual consumer before choosing a path.

### How stable was the difference?

A clean build and a repeat of both commands gave a smaller eight-scan
difference in the [original protocol](repeat.csv). Direct took 96.911 µs
versus 89.947 µs for packing. The paired difference was **+6.964 µs**
(+7.7%, 8/12 slower), with a 95% interval of **[−0.954, +14.882] µs**.
That interval includes zero. The [interleaved repeat](repeat-control.csv)
gave **+12.776 µs** (91.671 → 104.447 µs, +13.9%, 11/12 slower,
95% interval [+6.112, +19.441] µs). This is one host with variable timing.
The two repeats are checks of reproducibility and are kept out of the
first two tables.

## What each path does

- **A · Pack.** Copy only the logical bytes, row by row, into a preallocated
  contiguous vector once per input. Sum the dense vector on every scan.
- **B · Direct.** Sum the logical bytes at each row offset on every scan.
  This path needs no packed vector. For the narrow rows that avoids a
  69,632-byte scratch requirement by construction. Both paths share a harness
  that keeps scratch allocated. Actual peak allocation and memory traffic are NA.

| Input | Width × rows | Stride (B) | Stored / logical B | Scans per input | Inputs per batch (first run) |
| --- | ---: | ---: | ---: | ---: | ---: |
| tiles | 3 × 6 | 5 | 30 / 18 | 1 | 2,000,000 |
| wide | 1,001 × 1,024 | 1,024 | 1,048,576 / 1,025,024 | 1 | 128 |
| narrow | 17 × 4,096 | 64 | 262,144 / 69,632 | 1 | 1,024 |
| reuse | 17 × 4,096 | 64 | 262,144 / 69,632 | 8 | 128 |

The first input stacks [tile-a and tile-b](../../09-why-hardware-aware-design/fixtures/output.json)
in order and checks both paths against the published packed bytes. The other
inputs use logical byte `(37*i + i/251) mod 256` with zero-based flat index
and integer division. Padding is `0xee`. Before timing, the harness checks
each path against every reference byte and compares the sums. It then
checks the accumulated 64-bit sum after each warm-up and timed batch.
A mismatch aborts the run. A sum alone cannot detect a permutation.

## Reproduce

From the repository root, run the [build and tests](../../bench/reader/README.md)
first. Use the same shell. Regenerate both tables and verify the figures
from the recorded pairs, then measure fresh batches separately.
Use an available logical CPU if CPU 6 is unavailable and record that change.

```sh
case_dir=cases/io-comparison
python3 -B "$case_dir/plot.py" "$case_dir/pairs.csv" "$build/recorded.svg"
cmp "$case_dir/pairs.svg" "$build/recorded.svg"
python3 -B "$case_dir/plot.py" --control "$case_dir/control.csv" "$build/control.svg"
cmp "$case_dir/control.svg" "$build/control.svg"
python3 -B "$case_dir/plot.py" "$case_dir/repeat.csv" "$build/repeat.svg"
python3 -B "$case_dir/plot.py" --control "$case_dir/repeat-control.csv" "$build/repeat-control.svg"

taskset -c 6 "$build/release/reader_bench" > "$build/new.csv"
python3 -B "$case_dir/plot.py" "$build/new.csv" "$build/new.svg"
taskset -c 6 "$build/release/reader_bench" --control > "$build/check.csv"
python3 -B "$case_dir/plot.py" --control "$build/check.csv" "$build/check.svg"
```

**Host for all runs.** Intel Core i7-13620H, Ubuntu 24.04.3 under WSL2 (Linux
6.18.58.1, x86-64), one thread pinned to guest CPU 6 of 8. GCC 13.3.0,
CMake 3.28.3, Python 3.12.3. Release used `-O3 -DNDEBUG -std=c++20`
with `-Wall -Wextra -Wpedantic`, separate translation units, no LTO and
no CPU-specific flags. The sanitizer build was for validation only.

The original measurement preceded the addition of `--control`. I moved
the pair loop to the caller, added a batch overflow check before timing
and kept the same reader, batch body and original workload settings.
I checked both optimized objects for calls to the pack and sum functions
inside the timed loops. The workload order is deterministic.

<details>
<summary>Source revisions for the recorded measurements</summary>

SHA-256 of `benchmark.cpp` at measurement time

- Original run — `b315c383588e506b46a4085d04949d392142f0aad3fd1b7cdd03ca89a7de778a`
- Interleaved follow-up and both repeats — `2b3f5a9f337d6f919427c83a185ab8a6148b2d71da4d76fb0ef3d52a238872f7`

The current harness adds a preflight check for scan counts and warm-up
length to the second revision. The source hashes identify the measured
versions. The commands reproduce the protocols with the current harness.

</details>

**Timing boundary.** The original run used table order in one process.
For each workload the path order alternates AB and BA, six of each,
starting with AB. Immediately before each timed batch the same path
warms up for one eighth of its batch size. Two `steady_clock` reads bracket the loop, including calls, packing
where applicable, sums and result accumulation. Setup, allocation,
reference checks and CSV output are outside. Repeating the same buffers
favors warm data. Host scheduling, clock frequency and cooling were
uncontrolled. No samples were removed.

**Statistics.** Each CSV gives elapsed nanoseconds for whole batches and the
verified batch sum. Divide by repetitions to get each pair member's time
per input. Differences use unrounded times. Relative change is
100 × Δ / mean pack time. SD is the sample
standard deviation of paired differences. The approximate two-sided 95%
interval for their mean is Δ ± 2.200985 × SD / √12 (Student t, 11 degrees
of freedom). It assumes independent, approximately normal differences.
Adjacent batches may be correlated. Treat the intervals as exploratory
within this session. The repetitions inside each batch are not independent
trials.

**Scope.** Unrestricted detector FPS, regular and sparse arrival P95,
input synchronization, detection agreement and AP are NA. There is no
device, model, queue or arrival schedule here. [Exercise 09](../../09-why-hardware-aware-design/README.md)
separately describes a board observation and a synthetic timing replay.
Only its byte fixture enters this measurement.
