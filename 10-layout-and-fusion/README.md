# 10 · Layout and fusion

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Decision](ADR.md) · [Series](../README.md)

## C11 host exercise

[Source](src/layout.c) · [Types](src/layout.h) · [Tests](tests/test_layout.c)

Check integer output before interpreting the temporary write count. A staged reader can hide a packing step behind the same label as a direct reader.

Run from this directory with a C11 compiler. The tests exit 0 on success.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai10_layout
/tmp/hwai10_layout
rc=0
/tmp/hwai10_layout --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai10_layout_test
/tmp/hwai10_layout_test
```

Expect `13 15 14` and zero temporary elements for direct access (exit 0). With `--fault`, reading concatenated planes as adjacent pairs produces `11 17 8` and a mismatch (exit 1).

The tests cover all five Python modes and inputs that mask the fault. C accepts up to 32 positions per plane and widens signed 32-bit samples to 64 bits before mixing. Python reads JSON and supports longer lists. Counts describe logical temporary elements only.

## Python exercise

From this directory, use Python 3.10+ with the standard library.

```sh
python3 -B src/trace_layout.py fixtures/planes.json split
python3 -B src/trace_layout.py fixtures/planes.json staged
python3 -B src/trace_layout.py fixtures/planes.json direct
python3 -B -m unittest discover -s tests -v
```

The [fixture](fixtures/planes.json) contains two equal, nonempty integer planes. At each position the reference computes `2 * a + b`. The [program](src/trace_layout.py) models the row labels and counts elements explicitly placed in temporary storage. Each appended element counts once. The final output and reference lists are outside the count.

| Mode | Label | Output | Temporary elements written | Exit |
| --- | --- | --- | --- | --- |
| split | pack + mix | [13, 15, 14] | 6 | 0 |
| staged | mix | [13, 15, 14] | 6 | 0 |
| direct | mix | [13, 15, 14] | 0 | 0 |
| opaque | mix | [13, 15, 14] | unknown | 3 |
| wrong | mix | [11, 17, 8] | withheld on mismatch | 1 |

Run these separately to see a missing observation and a faulty reader.

```sh
python3 -B src/trace_layout.py fixtures/planes.json opaque
python3 -B src/trace_layout.py fixtures/planes.json wrong
```

Invalid shapes, types or arguments return 2. The opaque case deliberately hides the staged count. The wrong case concatenates the planes and pairs adjacent entries. A single position can mask that fault, as the [tests](tests/test_trace_layout.py) show.

These are synthetic logical operations. The example cannot measure physical stores, traffic, elapsed time or actual compiler fusion.
