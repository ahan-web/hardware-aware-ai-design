# Why Better Throughput Made Me Recheck Latency on the RK3588

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

## C11 host exercise

[Source](src/paths.c) · [Types](src/paths.h) · [Tests](tests/test_paths.c)

Compare logical row bytes before evaluating paired timings. With 20 samples per run, the second largest value gives the nearest-rank p95 even when the two largest tie.

Run from this directory with a C11 compiler. The tests exit 0 on success.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai09_paths
/tmp/hwai09_paths
rc=0
/tmp/hwai09_paths --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai09_paths_test
/tmp/hwai09_paths_test
```

Expect `REVIEW direct` for steady (52 to 48 ms, exit 0). With `--fault`, sparse regresses from 40 to 48 ms and keeps packed output (exit 1). Both show 35 to 38 open fps.

C uses typed copies of both synthetic frames and all twelve runs. The tests cover both Python schedules and the stride-3 mismatch at frame 0, row 1. The 3 × 3 byte planes, five-byte storage stride and four-second windows are fixed. Use Python for JSON edits. These calculations do not measure a device.

## Python exercise

Can a faster I/O path replace the current one at a particular load? First verify the logical output bytes. Then separate the unrestricted completion rate from the time a scheduled frame waits for a detection.

## Reproduce

Run in this directory with Python 3.10+ and the standard library. Both JSON files contain original synthetic values. No device, model or recorded benchmark is used.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B src/compare_paths.py steady
```

Expect exit 0, open fps 35 to 38, steady mean p95 52 to 48 ms and `REVIEW direct for steady`. Try these deliberate failures separately.

```sh
python3 -B src/compare_paths.py sparse
python3 -B src/compare_paths.py steady --stride 3
```

The sparse comparison exits 1. The same open rate gain accompanies a p95 increase from 40 to 48 ms, so keep the packed path. The stride override exits 3 with `output mismatch in frame 0, row 1` before timing is evaluated. Indices start at zero. Missing evidence such as a lost pair member exits 2 (pending).

## Follow the arithmetic

- `fixtures/output.json` holds two frame IDs from a repeating input loop. Each row has three unsigned bytes and two padding bytes in the direct buffer. The packed path stores only logical bytes. Read width bytes starting at row index times stride. `--stride` overrides the reader step only. Changing padding alone should leave equality intact. A test fills both direct buffers with zeros and leaves the timing records alone. The steady p95 still looks better, yet the comparison stops at frame 0, row 0.
- `fixtures/runs.json` contains paired records for a single model ID and input loop. Packed runs first in pair 1 and second in pair 2. Use `--runs FILE` to try an edited copy. Only open and the requested scheduled load are required for a decision. The open test counts completions from input handoff through detection over equal four-second windows. Average the two rates per path.
- Steady and sparse represent different offered schedules. Each scheduled run supplies 20 elapsed times in milliseconds from scheduled release through detection. Sort each run and take rank ceil(0.95 times 20), counting from one. Average the two run percentiles per path. Do not pool samples.
- Require logical equality, strictly higher mean open throughput and no increase in the selected load's mean p95. A failed load retains the packed path. The rule makes no global selection.

| Synthetic load | Packed repeats | Direct repeats |
| --- | --- | --- |
| Open (fps) | 34.5, 35.5 | 37.5, 38.5 |
| Steady (p95 ms) | 51, 53 | 47, 49 |
| Sparse (p95 ms) | 39, 41 | 47, 49 |

## Limits

These short lists illustrate arithmetic. They do not model scheduling, verify actual synchronization, authenticate IDs, establish statistical confidence or measure accuracy. The layout is a simple byte plane. Real integration must check type, quantization, layout, ownership, readiness and logical outputs on representative inputs. Repeat matched trials on the target, checking losses, queue drain, timing variability and downstream behavior before switching.
