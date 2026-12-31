# Five Checks Before I Blame a YOLO Model for Missed Detections

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

## C11 host exercise

[Source](src/replay.c) · [Types](src/replay.h) · [Tests](tests/test_replay.c)

Trace every score through selection, cutoff, suppression and one-to-one matching. A box at exactly 0.5 IoU survives suppression and can still claim a target.

Run from this directory with a C11 compiler. The tests exit 0 on success.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai08_replay
/tmp/hwai08_replay
rc=0
/tmp/hwai08_replay --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai08_replay_test
/tmp/hwai08_replay_test
```

Expect g1 and g2 to match (exit 0). With `--fault`, cross-class suppression removes p/B behind p/A and g2 is missed (exit 1). Both runs also miss g3, which is outside this requirement.

The C tests exercise all eight Python replay commands below, including the two-site edit. The trace follows score order. It uses five sites with up to two scores each, four targets, single-character IDs or suffixes and labels, and coordinates within ±1,000,000. Python reads editable JSON. Both versions start from synthetic decoded scores.

## Python exercise

Which rule first discarded a particular candidate? After checking label coverage, the exported graph, pixel transforms and inference outputs, hold those outputs fixed. This exercise isolates the fifth check, postprocessing. Every coordinate, label, ID and score in `fixtures/candidates.json` was invented for this one frame.

## Reproduce

Use Python 3.10+ and its standard library from this directory. No model or device is involved.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B src/trace_candidates.py --require g1 g2
python3 -B src/trace_candidates.py --threshold 0.42 --require g1 g2 g3
```

Both replays exit 0. The first still reports a reviewed miss for g3, outside the explicit requirement. The second recovers it. Run the following individually to diagnose a failed requirement or uncertain evidence.

```sh
python3 -B src/trace_candidates.py --top-only --threshold 0.42 --require g2
python3 -B src/trace_candidates.py --agnostic --require g2
python3 -B src/trace_candidates.py --require g3
python3 -B src/trace_candidates.py --require g4
```

| Command option | Candidate | Expected reason | Exit |
| --- | --- | --- | ---: |
| top-only, threshold 0.42 | p/B | site winner p/A | 1 |
| agnostic | p/B | suppressed by p/A | 1 |
| default, require g3 | r/B | below threshold | 1 |
| require g4 | s/C | kept, unreviewed | 2 |

Unreviewed requirements take precedence over known misses in the exit code. Both lists are printed if applicable. Invalid IDs such as an unknown required target give exit 3.

## Read the trace

Use `--frame FILE` to supply the same JSON schema. A site gives one box in continuous corner coordinates [left, top, right, bottom] and decoded class scores in [0, 1]. Only listed hypotheses exist. Candidate IDs combine the site ID and label. Targets in reviewed classes have verified coverage for this toy frame. Others are tentative.

1. Keep all listed labels by default. With `--top-only`, keep just the highest score per site, breaking ties by label.
2. Retain scores at or above the threshold (default 0.5).
3. Greedy non-maximum suppression (NMS) visits candidates by descending score, then ascending candidate ID. A kept box suppresses later boxes with intersection over union (IoU) strictly above 0.5 in the same class. `--agnostic` allows suppression across classes.
4. In the same order, assign each survivor its best available reviewed target of the same class if IoU is at least 0.5. Break ties by target ID. Show unmatched survivors and unreviewed predictions separately.

Change one switch at a time. Compare g2 with both NMS modes and both label policies, then repeat with the lower threshold. The duplicate q/A overlaps p/A by 7/9. The unmatched t/A survives at both thresholds. The printed cause is the first exclusion under that policy. Another rule could remove the same candidate if the first were relaxed.

## Separate two sites from two labels at one site

In a copy of the fixture named `two-sites.json`, change q's scores from `{"A": 0.81}` to `{"B": 0.81}`. Leave the annotations unchanged. Run each command separately.

```sh
python3 -B src/trace_candidates.py --frame two-sites.json --top-only --require g2
python3 -B src/trace_candidates.py --frame two-sites.json --top-only --agnostic --require g2
```

Both runs reject p/B at selection. The first matches q/B to g2 (exit 0). The second lets p/A suppress q/B at IoU 7/9 (exit 1). The tests make this edit in memory. The exercise uses an inclusive score cutoff. The application code discussed in the article required the highest score to exceed its floor.

## Limits

The frame tests policy mechanics only. The matching rule is a diagnostic convention. It cannot establish AP, an operational false alarm rate, the behavior of a particular decoder or how frequently these conflicts occur. Use independently reviewed scenes, including verified negatives, before proposing a change.
