# Hardware-Aware Object Detection on RK3588

A small object disappears from the final list. Should you change the training data, the exported graph, the decoder or the model itself? These nine independent Python exercises show how to isolate the cause before deciding whether to retrain.

The design questions come from work with YOLO and the RKNPU. **Every example uses synthetic inputs on a host CPU.** You can reproduce the checks without a board, weights, a camera or a conversion tool.

The Python implementations and fixtures were written for these exercises. The converter and runtime used in the motivating hardware work are external tools. No SDK code, model artifacts or device traces are included.

```text
01 Frame and boxes -> 02 Training and evaluation -> 03 FP32 parity
                                                         |
                                                         v
07 Model redesign <- 06 Memory <- 05 Timing <- 04 RKNN output
       |
       +-- Repeat 02 through 06 with a matched control

Applied cases  | 08 Trace a missing candidate | 09 Compare I/O paths
```

The arrows show the order of investigation. Each folder has its own inputs and assumptions. You can start anywhere.

## Try one decision

Use Python 3.10 or later and the standard library. From the repository root, run this example in a POSIX shell.

```sh
cd 04-rknn-output-contract
python3 -B src/inspect_outputs.py fixtures/outputs.json split
python3 -B -m unittest discover -s tests -v
```

The split output preserves all four scores within tolerance. Neither class changes its threshold decisions. The tests should pass.

Stay in that folder and run this deliberate failure separately.

```sh
python3 -B src/inspect_outputs.py fixtures/outputs.json packed
```

Expect exit 1. The coordinates still match, but all four probabilities reconstruct as zero. Each class loses one passing score. The [decision record](04-rknn-output-contract/ADR.md) explains what to compare before choosing an output layout.

## Choose an investigation

| Exercise | Question | Expected result on the supplied inputs |
| --- | --- | --- |
| [01 Detection baseline](01-detection-baseline/) | Where did the second class go? | Keeping both eligible labels at one location recovers B. An unmatched A remains. |
| [02 Training audit](02-yolo-training-audit/) | Did a change in training examples help both classes? | In a synthetic logistic regression proxy, A gains two hits at the cutoff while B loses one. |
| [03 FP32 parity](03-fp32-parity/) | Do equal weights guarantee equal selections? | Changing the activation breaks parity. A separate rounding case changes the suppression winner within score tolerance. |
| [04 RKNN output](04-rknn-output-contract/) | Can one integer scale carry boxes and scores? | The packed case loses every score. Separate scales preserve the decisions. |
| [05 Frame timeline](05-frame-timeline/) | Does the average completion rate protect every deadline? | The waiting case sustains 15 FPS in the trace while one frame takes 186 ms against a 145 ms limit. |
| [06 Memory evidence](06-memory-evidence/) | Which buffers share storage? | Logical, live capacity and allocation peaks differ. Transferred bytes remain unknown. |
| [07 Attention ablation](07-attention-ablation/) | Which changes deserve another test? | Omission fails quality checks. Narrowing earns synthetic review only. Interrupted runs stay pending. |
| [08 Integration review](08-yolo-integration-mistakes/) | Which rule first removed the candidate? | A lower threshold recovers g3. It cannot restore g2 after top-only selection. |
| [09 I/O comparison](09-why-hardware-aware-design/) | Does the faster path help at both loads? | Direct access earns review under the steady schedule. The sparse schedule keeps the packed path. |

## Run and test

Open a folder's README for the exact command, inputs, expected output and deliberate faults. Run its commands **inside that folder** so relative fixture paths resolve. The two YAML files use JSON syntax and are read by Python's built-in JSON parser. Each ADR explains the alternatives, costs and conditions for reconsidering the decision.

Run this command inside any exercise directory.

```sh
python3 -B -m unittest discover -s tests -v
```

To run all suites from the repository root, use a separate working directory for each suite.

```sh
(
  for exercise in 0[1-9]-*/; do
    (cd "$exercise" && python3 -B -m unittest discover -s tests -v) || exit 1
  done
)
```

All suites should pass. Individual fault examples deliberately return nonzero. Read the local exit codes to distinguish a failed requirement, malformed input and missing evidence.

## What these checks establish

The programs test arithmetic, data handling and decision rules. Exercise 02 trains a small classifier on generated tiles. It cannot estimate YOLO accuracy. Exercise 07 evaluates invented summaries and makes no deployment selection. The timing and memory examples replay supplied records without measuring hardware.

For a deployment decision, preserve reviewed input IDs and training history, verify the exported and converted outputs, then run matched trials on the target. Check per-class errors, end-to-end latency, dropped frames, display and reception, and actual allocations. Measuring memory traffic requires a separate observation. Carry the first unresolved discrepancy into the next comparison.
