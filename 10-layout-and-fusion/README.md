# 10 · Layout and fusion

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Decision](ADR.md) · [Series](../README.md)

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
