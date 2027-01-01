# Hardware-Aware Object Detection on RK3588

**Memory-Efficient Computing for Embedded and Edge AI Systems**

Sharing weights across three inference contexts reduced unique buffer allocation after the first inference by **28.1%**. In a separate board comparison, changing input synchronization and output access together raised throughput but increased p95 latency under lighter load. That regression argued against replacing the original path outright.

| Board measurement | Baseline → candidate | Scope and decision |
| --- | ---: | --- |
| [Unique allocation](cases/board-results/README.md#weights-and-allocation) | 176.9 → 127.2 MiB | Sampled tensor and detection checks passed. The snapshot leaves peak RAM and traffic unknown. |
| [Unrestricted completions](cases/board-results/README.md#throughput-and-scheduled-latency) | 61.1 → 63.4 fps | Same compiled detector. The two changes were tested together. |
| Regular schedule, mean run p95 | 47.3 → 45.9 ms | Detection files agreed on the collections checked. Integer checks covered a smaller sample. |
| Lighter schedule, mean run p95 | 50.0 → 62.4 ms | Slower in five of six pairs. [Why keep two readers?](09-why-hardware-aware-design/ADR.md) |

Each reported timing estimate uses six run pairs on one board. Scheduled latency is the mean of the six run-level p95s. Changes use unrounded measurements. [Board results and paired intervals](cases/board-results/) · [Board account](09-why-hardware-aware-design/ARTICLE.md) · [Diagnostic model comparison and rejection](cases/board-results/README.md#model-change-and-missed-detections)

## Two experiments on a Linux host

Both experiments use generated workloads. They measure host behavior. Neither predicts detector latency on a board or establishes a system RAM requirement.

| Question | Measured result | Verification |
| --- | --- | --- |
| [How small can a dedicated pool be?](experiments/memory-pool/) | With overlapping buffer lifetimes, 1,920 B failed in six processes and 1,984 B passed in six. | [C11 allocator](experiments/memory-pool/pool.c) · [Tests](experiments/memory-pool/tests/test_pool.py) |
| [Can predicted latency select a graph?](experiments/forecast/) | At 0.25 ms, T1 (padded operations) gave 8 false passes in 12 cases. A separately calibrated repeat gave 3 false passes and 3 false rejects in 12. Measured outcomes also changed. Keep selection open. | [Scorer](experiments/forecast/score.py) · [Tests](experiments/forecast/tests/test_score.py) |

## What did the C++20 reader cost on a host?

On one x86-64 host, a single scan of synthetic 17-byte rows took less time with direct access. Across eight scans, packing once took less time on average. A repeat of the original eight-scan protocol gave a paired 95% interval that included zero. This test times a byte sum and cannot explain the board latency change.

[C++20 implementation and tests](bench/reader/) · [Host measurements, controls and repeats](cases/io-comparison/)

## Follow four synthetic host exercises

The examples below illustrate the decisions. They cannot reproduce the board measurements. Run the [model change tests](cases/model-change/README.md#run-the-rejection) separately.

| Start here | What changes the decision? | Source and tests |
| --- | --- | --- |
| [09 Check the output](09-why-hardware-aware-design/) | A stride error passes the first row. The second row stops the timing comparison. | [Reader](09-why-hardware-aware-design/src/paths.c) · [Tests](09-why-hardware-aware-design/tests/test_paths.c) |
| [06 Count buffers](06-memory-evidence/) | Two views can share one allocation. A reservation leaves occupancy unconfirmed. | [Lifetimes](06-memory-evidence/src/tensor_lifetime.py) · [Tests](06-memory-evidence/tests/test_lifetime.py) |
| [07 Check missed detections](07-attention-ablation/) | A better ranking loses one object at the fixed threshold. [Synthetic rejection with invented IDs](cases/model-change/). | [Scoring](07-attention-ablation/src/operating_point.py) · [Tests](07-attention-ablation/tests/test_operating_point.py) |
| [11 Replay the change](11-profile-to-replay/) | One late frame rules out a candidate. The replay cannot predict an unseen model's latency. | [Replay](11-profile-to-replay/src/review.c) · [Tests](11-profile-to-replay/tests/test_review.c) |

## Trace a missing detection

A small object disappears from the final list. Should you change the training data, the exported graph, the decoder or the model itself? These twelve independent exercises in C11 and Python show how to isolate the cause before deciding whether to retrain.

The design questions come from work with YOLO and the RKNPU. **All twelve exercises use synthetic inputs on a host CPU.** You can reproduce the checks without a board, weights, a camera or a conversion tool.

Use Python to edit the input files and inspect intermediate results. Use C11 to follow the same decisions through typed records, array indexing and explicit buffer limits. Both implementations and the fixtures were written for these exercises. The converter and runtime used in the motivating hardware work are external tools. No SDK code, model artifacts or device traces are included.

```text
01 Frame and boxes -> 02 Training and evaluation -> 03 FP32 parity
                                                         |
                                                         v
07 Model redesign <- 06 Memory <- 05 Timing <- 04 RKNN output
       |
       +-- Repeat 02 through 06 with a matched control

Applied cases  | 08 Trace a missing candidate | 09 Compare I/O paths
Design checks  | 10 Trace temporary writes   | 11 Review a replay
Camera input   | 12 Check orientation, sampling and box geometry
```

The arrows show the order of investigation. Each folder has its own inputs and assumptions. You can start anywhere.

## Read the series · 시리즈 읽기

| No. | English article | 한국어 아티클 | Cover |
| --- | --- | --- | --- |
| 00 | [How Board Measurements Change the Next Training Run](00-overview/ARTICLE.md) | [보드 실측 결과가 다음 학습을 어떻게 바꾸는가](00-overview/ARTICLE.ko.md) | [PNG](00-overview/cover.png) |
| 01 | [Where Did the Detection Disappear?](01-detection-baseline/ARTICLE.md) | [검출 결과는 어디서 사라졌을까?](01-detection-baseline/ARTICLE.ko.md) | [PNG](01-detection-baseline/cover.png) |
| 02 | [Did Retraining Improve Both Classes?](02-yolo-training-audit/ARTICLE.md) | [재학습으로 두 클래스 모두 개선됐을까?](02-yolo-training-audit/ARTICLE.ko.md) | [PNG](02-yolo-training-audit/cover.png) |
| 03 | [Can Identical Weights Produce Different Detections?](03-fp32-parity/ARTICLE.md) | [가중치가 같은데 검출 결과가 달라질 수 있을까?](03-fp32-parity/ARTICLE.ko.md) | [PNG](03-fp32-parity/cover.png) |
| 04 | [Why Did INT8 Erase the Scores?](04-rknn-output-contract/ARTICLE.md) | [INT8에서 점수는 왜 사라졌을까?](04-rknn-output-contract/ARTICLE.ko.md) | [PNG](04-rknn-output-contract/cover.png) |
| 05 | [Can 15 FPS Still Miss a Deadline?](05-frame-timeline/ARTICLE.md) | [15 FPS를 유지해도 처리 기한을 넘길 수 있을까?](05-frame-timeline/ARTICLE.ko.md) | [PNG](05-frame-timeline/cover.png) |
| 06 | [Which Memory Cost Did We Actually Reduce?](06-memory-evidence/ARTICLE.md) | [실제로 줄어든 메모리 비용은 무엇일까?](06-memory-evidence/ARTICLE.ko.md) | [PNG](06-memory-evidence/cover.png) |
| 07 | [Can We Reduce Attention Without Losing Small Objects?](07-attention-ablation/ARTICLE.md) | [작은 객체를 놓치지 않고 어텐션을 줄일 수 있을까?](07-attention-ablation/ARTICLE.ko.md) | [PNG](07-attention-ablation/cover.png) |
| 08 | [Five Checks Before I Blame a YOLO Model for Missed Detections](08-yolo-integration-mistakes/ARTICLE.md) | [미검출이 YOLO 모델 탓이라고 판단하기 전에 확인하는 다섯 가지](08-yolo-integration-mistakes/ARTICLE.ko.md) | [PNG](08-yolo-integration-mistakes/cover.png) |
| 09 | [Why Better Throughput Made Me Recheck Latency on the RK3588](09-why-hardware-aware-design/ARTICLE.md) | [RK3588에서 처리량이 늘자 지연 시간을 다시 확인한 이유](09-why-hardware-aware-design/ARTICLE.ko.md) | [PNG](09-why-hardware-aware-design/cover.png) |
| 10 | [Did Fusion Remove the Write?](10-layout-and-fusion/ARTICLE.md) | [연산을 융합하면 중간 쓰기도 사라질까?](10-layout-and-fusion/ARTICLE.ko.md) | [PNG](10-layout-and-fusion/cover.png) |
| 11 | [From a Hot Stage to a Repeatable Design Decision](11-profile-to-replay/ARTICLE.md) | [프로파일로 변경 대상을 고르고 설계 판단을 재현하는 법](11-profile-to-replay/ARTICLE.ko.md) | [PNG](11-profile-to-replay/cover.png) |
| 12 | [Can a Perfect Box Hide a Distorted Camera Input?](12-camera-input-geometry/ARTICLE.md) | [박스 좌표가 정확해도 모델이 보는 영상은 왜 달라질까?](12-camera-input-geometry/ARTICLE.ko.md) | [PNG](12-camera-input-geometry/cover.png) |

[When should a miss trigger retraining?](00-overview/ADR.md) · [Layout decision](10-layout-and-fusion/ADR.md) · [Replay decision](11-profile-to-replay/ADR.md) · [Camera input decision](12-camera-input-geometry/ADR.md)

## Run all twelve in C11

From the repository root, run the [C11 checks](check-c.sh) with a POSIX shell, `mktemp -d` and a GCC- or Clang-compatible C11 compiler available as `cc` with the standard math library. The temporary directory (`TMPDIR`, default `/tmp`) must allow execution. No Python or SDK is required. The floating-point exercises assume binary32 `float` and rounding to nearest with ties to even. Leave fast math disabled.

```sh
sh check-c.sh
```

Expect a normal run, a deliberate fault and a test run for each folder. The script checks for exit codes 0, 1 and 0 respectively. The C tests check the underlying decisions. The script removes its temporary binaries and prints `All 12 C11 exercises passed.` on success. The [investigation table](#choose-an-investigation) links to each implementation and its tests.

To inspect one failure, start with [the output decoder](04-rknn-output-contract/src/outputs.c) and [its tests](04-rknn-output-contract/tests/test_outputs.c). In the packed layout a quantization step of four rounds every supplied probability to a reconstructed value of zero. The C program selects this case with `--fault`. The Python commands below select it by name.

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

| Exercise | Question | Expected result on the supplied inputs | C11 |
| --- | --- | --- | --- |
| [01 Detection baseline](01-detection-baseline/) | Where did the second class go? | Keeping both eligible labels at one location recovers B. An unmatched A remains. | [Source](01-detection-baseline/src/replay.c) · [Tests](01-detection-baseline/tests/test_replay.c) |
| [02 Training audit](02-yolo-training-audit/) | Did a change in training examples help both classes? | In a synthetic logistic regression proxy, A gains two hits at the cutoff while B loses one. | [Source](02-yolo-training-audit/src/tiles.c) · [Tests](02-yolo-training-audit/tests/test_tiles.c) |
| [03 FP32 parity](03-fp32-parity/) | Do equal weights guarantee equal selections? | Changing the activation breaks parity. A separate rounding case changes the suppression winner within score tolerance. | [Source](03-fp32-parity/src/parity.c) · [Tests](03-fp32-parity/tests/test_parity.c) |
| [04 RKNN output](04-rknn-output-contract/) | Can one integer scale carry boxes and scores? | The packed case loses every score. Separate scales preserve the decisions. | [Source](04-rknn-output-contract/src/outputs.c) · [Tests](04-rknn-output-contract/tests/test_outputs.c) |
| [05 Frame timeline](05-frame-timeline/) | Does the average completion rate protect every deadline? | The waiting case sustains 15 FPS in the trace while one frame takes 186 ms against a 145 ms limit. | [Source](05-frame-timeline/src/timeline.c) · [Tests](05-frame-timeline/tests/test_timeline.c) |
| [06 Memory evidence](06-memory-evidence/) | Which buffers share storage? | Logical, live capacity and allocation peaks differ. Transferred bytes remain unknown. | [Source](06-memory-evidence/src/lifetime.c) · [Tests](06-memory-evidence/tests/test_lifetime.c) |
| [07 Attention ablation](07-attention-ablation/) | Which changes deserve another test? | Omission fails quality checks. Narrowing earns synthetic review only. Interrupted runs stay pending. | [Source](07-attention-ablation/src/ablation.c) · [Tests](07-attention-ablation/tests/test_ablation.c) |
| [08 Integration review](08-yolo-integration-mistakes/) | Which rule first removed the candidate? | A lower threshold recovers g3. It cannot restore g2 after top-only selection. | [Source](08-yolo-integration-mistakes/src/replay.c) · [Tests](08-yolo-integration-mistakes/tests/test_replay.c) |
| [09 I/O comparison](09-why-hardware-aware-design/) | Does the faster path help at both loads? | Direct access earns review under the steady schedule. The sparse schedule keeps the packed path. | [Source](09-why-hardware-aware-design/src/paths.c) · [Tests](09-why-hardware-aware-design/tests/test_paths.c) |
| [10 Layout and fusion](10-layout-and-fusion/) | Does a shorter profile prove a write disappeared? | The same label covers six temporary elements written, zero or an unknown count. | [Source](10-layout-and-fusion/src/layout.c) · [Tests](10-layout-and-fusion/tests/test_layout.c) |
| [11 Profile to replay](11-profile-to-replay/) | Should a change advance to independent replay? | All four synthetic pairs qualify. A single late frame can reverse the decision. | [Source](11-profile-to-replay/src/review.c) · [Tests](11-profile-to-replay/tests/test_review.c) |
| [12 Camera input](12-camera-input-geometry/) | What can a correct overlay hide? | Both transforms recover the original box. One turns a square into a rectangle. | [Source](12-camera-input-geometry/src/geometry.c) · [Tests](12-camera-input-geometry/tests/test_geometry.c) |

## Run and test

Each C exercise builds its synthetic inputs from typed records in the source. The shell script runs the C tests independently. During development we also compared the C and Python results on the supplied examples. We checked class selections, replay decisions and integer counts exactly. For example, in exercise 02 we compared 156 coefficients, 120 prediction scores and six AP values within an absolute tolerance of 1e-12. In exercise 12 we compared 1,600 pixel values across six arrays within 1e-9.

The comparisons cover the examples described in the folders. The C programs do not parse arbitrary Python fixtures or reproduce every diagnostic message. The C demo uses exit 1 for its deliberate fault even when the corresponding Python command distinguishes different types of failure.

Open a folder's README for the exact command, inputs, expected output and deliberate faults. Run its commands **inside that folder** so relative fixture paths resolve. The two YAML files use JSON syntax and are read by Python's built-in JSON parser. Each ADR explains the alternatives, costs and conditions for reconsidering the decision.

Run this Python test command inside any exercise directory.

```sh
python3 -B -m unittest discover -s tests -v
```

To run all suites from the repository root, use a separate working directory for each suite.

```sh
(
  for exercise in 0[1-9]-*/ 1[012]-*/; do
    (cd "$exercise" && python3 -B -m unittest discover -s tests -v) || exit 1
  done
)
```

All suites should pass. Individual fault examples deliberately return nonzero. Read the local exit codes to distinguish a failed requirement, malformed input and missing evidence.

## What these checks establish

The programs test arithmetic, data handling and decision rules. Exercise 02 trains a small classifier on generated tiles. It cannot estimate YOLO accuracy. These exercises do not train, export, convert or benchmark a YOLO detector on a device. Exercise 07 evaluates invented summaries and makes no deployment selection. The numbered timing and memory examples replay supplied records. The separate C++20 comparison measures host execution time on synthetic inputs.

For a deployment decision, preserve reviewed input IDs and training history, verify the exported and converted outputs, then run matched trials on the target. Check per-class errors, end-to-end latency, dropped frames, display and reception, and actual allocations. Measuring memory traffic requires a separate observation. Carry the first unresolved discrepancy into the next comparison.
