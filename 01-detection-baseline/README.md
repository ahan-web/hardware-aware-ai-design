# Where Did the Detection Disappear?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

## C11 host exercise

[Implementation](src/replay.c) · [Typed records](src/replay.h) · [Tests](tests/test_replay.c)

Run here with a C11 compiler and the math library. The C replay embeds the same 6 by 3 BGR grid and three proposals as the Python example. Follow p/B through both policies. Its miss disappears in multi mode while the A false positive remains. The C results match both rows of the table below. The default and tests exit 0. `--fault` drops padding during inversion and fails the coordinate check.

The tests also cover channel order, stride, rounded geometry, threshold equality and unknown review. C uses a fixed canvas for pixel probes, two classes and up to three truths per class. A single flag marks unavailable labels or review. Scores come from the fixture independently of the pixels.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai01
/tmp/hwai01
rc=0
/tmp/hwai01 --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai01-test
/tmp/hwai01-test
```

## Python exercise

Can a high score vanish before suppression? Follow one synthetic frame from BGR bytes to a class-specific error table. Run in this directory on a CPU with Python 3.10+ and its standard library. Nothing is downloaded or written.

## Replay

```sh
python3 -B -m unittest discover -s tests -v
python3 -B src/replay_boxes.py
python3 -B src/replay_boxes.py --multi --require-recall
```

All three commands should exit 0. The default traces the current policy, even if a box is missed. The third checks full recall on this frame. It does not demand perfect precision.

| Policy | A (TP FP FN) | B (TP FP FN) |
| --- | --- | --- |
| Highest class per location | 1 1 0 | 0 0 1 |
| All classes above or at the cutoff | 1 1 0 | 1 0 0 |

## Frame and policy

All bytes, boxes, scores and relative times in [frame.json](fixtures/frame.json) were invented for this exercise. Frame grid-7 arrives at 37 ms. Rows hold six full-range BGR8 pixels plus two unused bytes. Read the stride of 20 bytes. Reverse each color triple, resize the 6 by 3 image to fit a 12 by 11 canvas by nearest pixel center, and check RGB probes. Round the resized dimensions to nearest integer with ties to even. Put spare odd padding on the bottom or right. The printed geometry gives horizontal and vertical scales followed by left and top padding.

Use continuous half-open box edges (left, top, right, bottom). Forward mapping multiplies each axis by its effective resized scale and adds its leading pad. Undo in reverse order. Allow 1e-9 pixel for a truth round trip. Candidate p goes from (2,4,6,8) on the canvas to (1,1,3,3) in the frame. The replay reads fixed synthetic proposals separately from the pixel check.

At p, A scores 0.88 and B scores 0.84. Top class wins ties alphabetically. The default drops B before applying the inclusive 0.60 score cutoff. Multi keeps both eligible classes. Sort by descending score, then proposal ID and class. Within each class, non-maximum suppression (NMS) removes any later proposal with intersection over union (IoU) strictly above 0.50 against a survivor. Thus q/A is suppressed by p/A. Disjoint r/A survives.

For each reviewed class, match in score order to the best unused truth at IoU at least 0.50. Matches, unmatched predictions and unused truths give true positives, false positives and false negatives. An explicitly reviewed empty list permits false positives. Missing labels or review make that class unknown. These counts describe one operating point. Average precision (AP) summarizes precision as recall increases in a ranked list. Computing it requires retaining scores below the operating cutoff. The next exercise evaluates that list.

## Intentional checks

Run each independently. Faults change only the in-memory replay.

```sh
python3 -B src/replay_boxes.py --require-recall
python3 -B src/replay_boxes.py --fault padding
python3 -B src/replay_boxes.py --fault channels
python3 -B src/replay_boxes.py --fault unreviewed
```

Expect exits 1 (p/B lost to A, missed B), 2 (coordinate round trip), 2 (RGB probe), and 3 (unknown B review). Lowering the score threshold cannot restore a class already discarded. This grid tests bookkeeping and policy. It measures neither image quality nor detector or RKNPU performance.
