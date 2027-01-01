# Why Did INT8 Erase the Scores?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

After [03 FP32 parity](../03-fp32-parity/), check whether the output type, scale and layout preserve the score decisions. For a fixed model, [09 checks the logical bytes](../09-why-hardware-aware-design/) before comparing readers. For a different model, [07 checks quality](../07-attention-ablation/README.md#rank-and-threshold) and the [bundle test](../cases/model-change/) rejects a stale output contract.

## C11 host exercise

[Implementation](src/outputs.c) · [Typed records](src/outputs.h) · [Tests](tests/test_outputs.c)

Run here with binary32 float and the math library. C checks each buffer against a separate metadata contract immediately before decoding that buffer. The default split case gives a maximum score error of 0.00140625 with no changed decisions. The default and tests exit 0. `--fault` uses the packed codes and step of 4. All four scores become zero and each class loses one passing score.

Tests cover the Python cases below, including a missing request for the unknown case and a threshold flip inside tolerance. C stores codes in wider signed fields to catch out-of-range inputs. It uses fixed typed buffers and omits JSON parsing and runtime integration.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai04
/tmp/hwai04
rc=0
/tmp/hwai04 --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai04-test
/tmp/hwai04-test
```

## Python exercise

Can a detector lose every positive score while keeping every box coordinate? Compare raw codes, metadata and threshold decisions against the same independent floating reference.

## Reproduce

Use Python 3.9 or later with the standard library from this directory. All inputs in [outputs.json](fixtures/outputs.json) are invented for this exercise. No converter, model, images or device are required. Run each command separately.

```sh
python3 -B src/inspect_outputs.py fixtures/outputs.json split
python3 -B src/inspect_outputs.py fixtures/outputs.json float
python3 -B src/inspect_outputs.py fixtures/outputs.json packed
python3 -B src/inspect_outputs.py fixtures/outputs.json swapped
python3 -B src/inspect_outputs.py fixtures/outputs.json twice
python3 -B src/inspect_outputs.py fixtures/outputs.json unknown
python3 -B -m unittest discover -s tests -v
```

Case | Exit | Expected evidence
--- | --- | ---
split | 0 | No zeros, max score error 0.00140625, no threshold changes
float | 0 | Float32 rounding below 0.00000002, no threshold changes
packed | 1 | Four zeros, max box error 0, max score error 0.87, one threshold change per class
swapped | 1 | Expected boxes first, received scores
twice | 1 | Integer decoding requested on an already floating output
unknown | 2 | Missing case, insufficient input for a comparison

The test suite should pass including the intentional failures. An absent required field is incomplete evidence. A malformed tensor or a failed limit is a failed check.

## Read the fixture

Each case chooses a trusted layout contract, ordered buffer IDs and a decoder. Each metadata tuple gives the name, row-major shape, returned dtype, scale and zero point. Split tensors contain two rows of four coordinates and two rows of A and B probabilities. Packed rows concatenate those fields in that order. The floating case models a runtime that has already returned real values. Scale and zero point are absent there.

The synthetic signed codes were constructed by rounding the real value divided by the scale to nearest (ties to even), adding the zero point and clipping to [-128, 127]. Reconstruct with `(code - zero_point) * scale`. The packed step of 4 rounds every example probability to a code of -128. Split steps of 2 and 1/256 retain the coordinates and separate the probabilities. For example, (95 + 128) / 256 gives 0.87109375. The fixed score range here tops out at 255/256. A reference of exactly 1 would clip and exceed the example error limit.

Compare maximum absolute errors against 1 coordinate unit and 0.003 probability units, inclusive. Also count changes at score >= 0.70 per class even inside tolerance. These invented limits apply only to this fixture. The program assumes trusted contracts and limits and checks the returned buffers against them.

## Limits

This isolates per-tensor affine decoding. It skips logits, activation functions, padded storage, box suppression and accuracy evaluation. For an RKNN investigation, preserve calibration order and preprocessing, pair raw buffers with the runtime's reference decoder on identical frames, and inspect intermediate tensors before assigning a cause. See the [decision record](ADR.md).
