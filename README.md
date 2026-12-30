# Hardware-Aware Object Detection on RK3588

A small object disappears from the final list. Should you change the training data, the exported graph, the decoder or the model itself? These twelve independent Python exercises show how to isolate the cause before deciding whether to retrain.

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
| [10 Layout and fusion](10-layout-and-fusion/) | Does a shorter profile prove a write disappeared? | The same label covers six temporary elements written, zero or an unknown count. |
| [11 Profile to replay](11-profile-to-replay/) | Should a change advance to independent replay? | All four synthetic pairs qualify. A single late frame can reverse the decision. |
| [12 Camera input](12-camera-input-geometry/) | What can a correct overlay hide? | Both transforms recover the original box. One turns a square into a rectangle. |

## Run and test

Open a folder's README for the exact command, inputs, expected output and deliberate faults. Run its commands **inside that folder** so relative fixture paths resolve. The two YAML files use JSON syntax and are read by Python's built-in JSON parser. Each ADR explains the alternatives, costs and conditions for reconsidering the decision.

Run this command inside any exercise directory.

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

The programs test arithmetic, data handling and decision rules. Exercise 02 trains a small classifier on generated tiles. It cannot estimate YOLO accuracy. Exercise 07 evaluates invented summaries and makes no deployment selection. The timing and memory examples replay supplied records without measuring hardware.

For a deployment decision, preserve reviewed input IDs and training history, verify the exported and converted outputs, then run matched trials on the target. Check per-class errors, end-to-end latency, dropped frames, display and reception, and actual allocations. Measuring memory traffic requires a separate observation. Carry the first unresolved discrepancy into the next comparison.
