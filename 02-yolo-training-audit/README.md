# Did Retraining Improve Both Classes?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

## C11 host exercise

[Implementation](src/tiles.c) · [Typed records](src/tiles.h) · [Tests](tests/test_tiles.c)

Run here with a C11 compiler and the math library. C freezes the seed-731 inputs as 52 initial coefficients, per-tile noise masks and seven epoch permutations. It renders the tiles and runs both 112-update fits from scratch. Compare the 36 reviewed window rows and six summary rows with Python `--details` below. AP uses the full ranking. At the 0.65 cutoff A gains two hits at unchanged AP while B loses one. The default and tests exit 0. `--fault` reuses a training scene in evaluation and stops before fitting.

C expects eight training rows followed by ten evaluation rows. Each class has one prediction per disjoint tile, so a matching tile has IoU 1 and all other tiles have IoU 0. Python also handles arbitrary proposal boxes and regenerates random inputs. Both exercises use a synthetic classifier with fixed windows.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai02
/tmp/hwai02
rc=0
/tmp/hwai02 --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai02-test
/tmp/hwai02-test
```

## Python exercise

What changes when two training tiles move from B to A? Run this independent CPU exercise from this directory with Python 3.10+ and the standard library. The recorded run used Python 3.12.3. There are no downloads or output files. This is a fixed-window logistic regression proxy for a training audit. No YOLO model, camera data or accelerator is involved.

## Reproduce

```sh
python3 -B -m unittest discover -s tests -v
python3 -B src/check_split.py
python3 -B src/paired_eval.py
python3 -B src/paired_eval.py --details
```

Expect exit 0 throughout. The split report gives eight training and ten evaluation frames. A excludes v8 and B excludes v7. Each class has nine reviewed frames and six positive boxes. Details print each reviewed window's left edge, binary target and two scores before the summary.

| Run | Class | AP at IoU 0.50 | TP | FP | FN |
| --- | --- | ---: | ---: | ---: | ---: |
| initial | A | 0.408297 | 0 | 0 | 6 |
| initial | B | 0.591667 | 0 | 0 | 6 |
| base | A | 0.883333 | 3 | 1 | 3 |
| base | B | 0.944444 | 4 | 0 | 2 |
| remix | A | 0.883333 | 5 | 1 | 1 |
| remix | B | 0.885714 | 3 | 0 | 3 |

These are rounded outputs from this toy run. A crosses the 0.65 cutoff on v5 and v7. B falls below it on v4. Repeating either fit with the same seed checks reproducibility, with no independent evidence of generalization.

## Input and controls

[train.yaml](train.yaml) is a JSON-compatible YAML recipe read with json.loads. [The manifest](fixtures/scenes.json) is original synthetic input for split tiles-v1. Each ID identifies a frame, source identifies its original, and scene groups related originals. Both group keys must be disjoint across splits. IDs must be unique. This checks declared lineage only. A new crop must inherit the correct keys.

Each frame has two adjacent 5 by 5 binary tiles. A lights the middle row and column, B lights the diagonals, and a dot starts blank. Flip the declared number of distinct bits per tile using a generator seeded by 731 and source ID. Labels refer to the underlying shape and cover its full tile. Only classes listed as reviewed get labels. Reviewed absence yields an empty list. Missing evaluation coverage excludes the entire frame for that class, including its predictions. Partial training review is rejected.

The base fit uses the original recipes. Remix replaces the left B in u7 and u8 with A and regenerates targets, keeping noise locations fixed. Both start from the same seeded uniform weights and biases in [-0.05, 0.05], with 25 binary inputs plus a bias per class. For each window, compute sigmoid(dot(weights, input)) and add 0.08 times (target minus probability) times input to each class vector. This is stochastic gradient descent on binary cross entropy. Shuffle the eight frames each epoch with a fresh random stream initialized once per fit at seed 731. Visit left then right. Report the final seventh epoch, 112 window updates per fit, without selecting a peak.

Both fits score the same frozen frames. Require exact ordered IDs before scoring. Per class, rank both windows of every reviewed frame by decreasing score, breaking ties by frame ID then box. Greedily match the highest IoU unused truth in the same frame if IoU is at least 0.50. Box coordinates are half-open. Sum precision at each hit and divide by all reviewed truths for non-interpolated AP. Count matches (TP), unmatched predictions (FP) and missed truths (FN) separately at score at least 0.65. A zero positive denominator gives NA. These fixed proposals cannot test learned localization or suppression.

## Faults

Run separately. Each changes an in-memory copy.

```sh
python3 -B src/check_split.py --leak scene
python3 -B src/check_split.py --leak source
python3 -B src/paired_eval.py --fault order
python3 -B src/paired_eval.py --fault unreviewed
```

The first three exit 2 with scene leakage, source leakage or frame ID/order mismatch. The last exits 3 with B AP unavailable and no reviewed B frames. Zero counts there are empty totals.

## Moving to a YOLO experiment

Use this recipe only with the supplied scripts. For a real training run, document redistribution rights and original scene groups. Audit separately acquired data, review both classes and negatives for training, and export the trainer's own dataset manifest and class map. Convert boxes to the required convention, for example normalized center and width and height. Inspect a decoded sample. Keep a separate evaluation review mask for partial annotations.

Record the framework revision, graph, initial checkpoint digest, split ID, seeds, image size, augmentations, sampler order, batch, optimizer schedule, update budget and final checkpoint digest per run. Verify actual updates and select the comparison epoch in advance. Check export parity on identical tensors. Save low-cutoff proposals and frame IDs for each model, align them to the same labels, then report per-class ranking and operating counts with the same postprocessing. Keep any official evaluator's interpolation and candidate limits explicit. This proxy gives no estimate of a YOLO accuracy change.
