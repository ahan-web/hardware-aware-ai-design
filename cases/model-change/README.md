# Keep the previous model when ranking improves but misses rise

**Synthetic host case.** Model B ranks every match ahead of its false positive. At the fixed 0.70 threshold, it loses g3. The simulated reader keeps all three versions from A together. [C11 decision](quality.c) · [C tests](tests/test_quality.c) · [Python integration](check.py) · [Integration tests](tests/test_change.py)

| Model | Non-interpolated AP | FN | FP | Simulated state |
| --- | ---: | ---: | ---: | --- |
| A | 23/36 ≈ 0.638889 | 0 | 1 | Active |
| B | 1 | 1 | 0 | Rejected |

The [board comparison](../board-results/README.md#model-change-and-missed-detections) reports only net changes in false positives and false negatives from a separate evaluation. The IDs and scores here are invented.

## Run the rejection

Run here with Python 3.10+, a POSIX shell, `mktemp`, `grep` and a C11 compiler. The two demos deliberately exit 1. Both test commands should exit 0.

```sh
(
  set -eu
  build=$(mktemp -d)
  trap 'rm -rf "$build"' EXIT
  cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 quality.c -o "$build/change"
  rc=0
  "$build/change" > "$build/report" || rc=$?
  test "$rc" -eq 1
  grep -Fx 'lost mask=4 gained mask=0' "$build/report"
  grep -Fx 'REJECT simulated active v1' "$build/report"
  cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -I. -DLAB_NO_MAIN quality.c tests/test_quality.c -lm -o "$build/test"
  "$build/test"
  rc=0
  python3 -B check.py > "$build/report" || rc=$?
  test "$rc" -eq 1
  grep '^REJECT simulated active A ' "$build/report"
  python3 -B -m unittest discover -s tests -v
)
```

The C demo uses [typed records](quality.h) in rank order and reports the lost ID mask 4 (bit 2 for g3). Python reads the [manifest](manifest.json) and the [07 candidate table](../../07-attention-ablation/fixtures/ranked_candidates.csv). Run the [07 reference calculation](../../07-attention-ablation/README.md#rank-and-threshold) to check each fraction. Scores in C are integer hundredths. The Python reference uses exact fractions for AP.

## What can block a change?

1. Match the proposed model, preprocessing and output contract to the complete set of approved versions for B. The manifest's compatibility table and starting state are trusted. A combination of old and new versions is invalid (exit 3), even if scores would pass.
2. Require four ranked rows per arm, including explicit unmatched predictions. Missing rows are pending (exit 2). A confirmed error in the available complete rows takes priority over a missing rank. Reject duplicate ranks, repeated matched IDs or a different evaluation policy as invalid. The three truths remain in the denominator even if one has no match.
3. At the fixed threshold, reject any increase in FN or more than one FP in B (exit 1). Compare lost and gained IDs separately because equal FN counts can conceal a replacement. A passing result earns review (exit 0). The simulation then selects the complete B combination in memory. This grants no deployment approval. The positive control raises g3 to exactly 0.70.
4. For diagnosis only, take the longest ranked prefix within a common FP budget. Include or exclude each score group as a whole. At a budget of one both arms recover all three IDs. With a zero budget and a match tied with an FP, discard the entire group. Neither diagnostic changes the original decision.

In a real comparison, first check [FP32 parity](../../03-fp32-parity/) and the [integer contract](../../04-rknn-output-contract/) for each model. The manifest cannot authenticate artifacts or establish these checks. The examples use pre-matched labels and perform no training, deployment, persistence or device verification. For the separate question of which pair ran after startup, see the [firmware bundle decision](https://github.com/ahan-web/stm32n6-embedded-ai-architecture/blob/main/07-model-bundle/ADR.md).
