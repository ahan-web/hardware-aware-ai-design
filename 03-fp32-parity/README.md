# Can Identical Weights Produce Different Detections?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

Check each graph against its own reference before comparing models. Here a rounding change can replace the suppression winner. Next, verify the [04 integer output contract](../04-rknn-output-contract/) before judging [07 operating errors](../07-attention-ablation/README.md#rank-and-threshold). The [model change case](../cases/model-change/) assumes those earlier checks have already been made.

## C11 host exercise

[Implementation](src/parity.c) · [Typed records](src/parity.h) · [Tests](tests/test_parity.c)

Run here on a host with binary32 float, round-to-nearest-even and the math library. The default and tests exit 0. The three proposals and weights mirror the Python pair below. `--fault` regroups the dot product. The maximum score error is about 1.19e-7, within the 1e-6 limit, yet 0/A replaces 1/A. The program checks rank, NMS and operating selections separately.

Tests cover all five Python faults, including an activation change invisible on zero features. The raw box branch passes its input through, so valid pairs have zero raw box error. The C graph rounds intermediate values explicitly and uses host arithmetic for exp and IoU. These checks cover the fixed synthetic graph only. Avoid fast-math optimizations.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai03
/tmp/hwai03
rc=0
/tmp/hwai03 --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai03-test
/tmp/hwai03-test
```

## Python exercise

Does restoring the same learned arrays preserve the decisions? Run this synthetic graph from this directory on a CPU with Python 3.10+ and the standard library. No model files, conversion tools or device are required.

## Reproduce

```sh
python3 -B -m unittest discover -s tests -v
python3 -B src/check_parity.py
```

Both exit 0. Expect zero maximum errors. Both runs rank 2/B, 1/A, 0/A and retain 2/B, 1/A through NMS and the operating cutoff.

## Contract

[The pair](fixtures/pair.json) contains three invented proposals, each with a canvas box and two feature triples for classes A and B. The graph passes the box through and scores each triple with a shared three-term dot product then Identity. The scores in this example are decision values. The graph learns no parameters during the check.

1. Compare rounded inputs and weights by value. Stop on a mismatch. Check the activation separately. A structural mismatch fails even when outputs happen to agree.
2. Run both graphs. Compare absolute errors for both class scores, raw coordinates and restored coordinates by proposal index. Subtract left and top padding and divide by scale to recover frame edges. Limits declared before execution are 1e-6 for scores and 1e-5 pixel in each coordinate space, inclusive.
3. Use the higher score per row (A wins ties), then descending score and ascending index. Suppress later boxes of the same class at IoU strictly above 0.50 in restored coordinates. Filter survivors at score at least 0.70. Require identical ordered index and class pairs at ranking, suppression and the operating point.

Python float normally uses binary64. The example explicitly rounds to binary32 through struct at tensor load, each product, each addition, activation steps, coordinate steps and the score cutoff. SiLU evaluates z divided by (1 + exp(-z)), rounding the host exponential result, denominator and quotient. IoU and absolute error reporting use host arithmetic. This emulates selected rounding points. It cannot certify native kernels, fused operations, exponential implementations or a device runtime.

## Intentional failures

Each command exits 1. Run independently.

```sh
python3 -B src/check_parity.py --fault input
python3 -B src/check_parity.py --fault weight
python3 -B src/check_parity.py --fault activation
python3 -B src/check_parity.py --fault rank
python3 -B src/check_parity.py --fault padding
```

- Input and weight changes fail their respective preconditions.
- Replacing Identity by SiLU produces an activation mismatch, about 0.260145485 maximum score error and an empty operating list.
- Right grouping the three products changes one score by 1.1920929e-07, within tolerance. For proposal 1, (4 + -4) + c preserves c, while 4 + (-4 + c) rounds to 0.75 for c = 0.7500001192092896. Proposal 0 scores 0.7500000596046448. It now wins suppression. Rank, NMS and operating lists all change.
- Ignoring top padding changes restored coordinates by one pixel. Raw outputs and selected indices still match.

The test suite also puts the SiLU graph on both sides. That comparison reports no failures because the reference repeats the mistake. Restoring the Identity graph as the reference exposes the activation mismatch.

All numbers come from this fixture. Passing covers these inputs only. Real export work also needs the exact saved architecture, buffers and parameter values, fixed preprocessing, a broader corpus and a separate device precision check.
