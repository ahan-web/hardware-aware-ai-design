# Five Checks Before I Blame a YOLO Model for Missed Detections

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![Candidate p/B can be removed at site selection or during suppression across classes](cover.png)

*Lowering the threshold found another object. The one I was looking for was still missing. Here’s how I trace a detection from the training records to the last box an application keeps.*

## Start with the missing ID

A developer shows you two detection reports for the same frame. After a change in class selection, the detector lost a match. Lowering the confidence threshold brought the match count back to its original value. Would you ship that change?

I’d ask the developer to point to the object that prompted the change. In the synthetic replay below, one switch recovers a distant target while leaving the original miss exactly where it was. Two other switches can make the same label disappear for different reasons. Trace the runner-up through selection and suppression to tell them apart.

I came to this question while reviewing an existing YOLO integration. I reconstructed model comparisons and followed the application’s input and output paths. Some findings came from reading code, others from controlled runs with test checkpoints. I keep those records separate. Finding a rule in a decoder tells me where to put a probe. It takes a trace from a particular frame to say the rule cost us a detection.

## 1. Which examples picked the checkpoint?

The training curve looked encouraging. Following the saved model back to its epoch changed the question. The selected checkpoint corresponded to the peak validation mean average precision across several overlap thresholds. The last epoch had a slightly better score at a single overlap threshold and a slightly worse average across thresholds. Even before deployment, “best” depended on which column I read.

Then I checked what had earned that score. A new validation subset appeared in both the training and validation lists. The older lists shared exact paths, and filenames also pointed to neighboring frames from the same recordings on opposite sides of the split. Renaming every file or dropping byte-for-byte duplicates would leave that last problem intact.

Folding more examples into a final training run can make sense. Here the overlapping validation set also helped select the checkpoint. The run summary marked a separate test set as unused. I couldn’t treat the selection score as evidence of performance on unfamiliar scenes, or estimate how much overlap had helped it.

For a repeat, group by source sequence and event before generating crops or mirrored copies. Reserve independent scenes before choosing the model, thresholds or quantization calibration images. On a clean validation split, compare the selected and final checkpoints with identical preprocessing and decoding. Keep a breakdown by object size and viewing conditions. Lock the choice before opening the test set.

Then check which labels someone actually reviewed. The training report listed metrics for classes that lacked verified annotations in a separate diagnostic collection. That collection supported paired comparisons on a narrower set of positive images. It couldn’t establish a false alarm rate on empty scenes. I record confirmed absence separately from missing review and ask a second reviewer to resolve ambiguous examples. Otherwise an apparent improvement can come from quietly changing which predictions count.

## 2. Did the exported graph preserve the calculation?

A checkpoint loaded successfully. The learned arrays agreed. Yet in one reconstruction, a place where the saved model passed its input through unchanged had acquired a nonlinear activation. There were no weights in that operation for the usual comparison to catch.

The reference I needed was the model saved during training, including the exponential moving average of its weights and the operations around them. Checking a rebuilt model against its own export would simply let both sides repeat the mistake. I kept the first graph for diagnosis and compared a corrected floating-point export with the saved reference on identical input tensors.

I check raw box coordinates and class scores first, with tolerances set in advance. Then I run the same decoder and compare candidate indices, classes and order. In the corrected comparison the numbers differed slightly while the checked decisions agreed. That distinction matters near a tie. A small change can swap the winning label or decide which box gets to suppress another. Repeat the comparison for every checkpoint you intend to use.

## 3. Which image reached the detector?

The application resized a frame to the display dimensions and fed that intermediate image into a second resize with padding. The last step preserved the proportions it received. The first could already have changed them. A setting that worked for one camera shape became a model input setting when the source got wider.

Try a synthetic 24 × 12 frame with a square six units on each side. Resize to 12 × 9 for display, then to 16 × 12 and add two rows above and below. The square now spans 4 × 6. Undo both transforms and its box comes back perfectly. Letterbox the source directly into the same 16 × 16 canvas and it spans 4 × 4. Which shape did the training pipeline present?

First bypass the intermediate resize while keeping the 16 × 12 content and padding fixed. Compare interpolated pixels around the target and its scores. Then change the fit policy alone. Preserving the proportions also shrinks the target here. This comparison measures the combined effect of changes in shape and size.

Direction deserves its own check. With sensor correction off, a comparison of brightness patterns indicated a half-turn at the model input in a test with the built-in camera. A separate demo had shown an upright preview with correction enabled. The usual stream supplied no frames during the check. Its orientation and the effect on accuracy remained open.

The training settings I inspected allowed left-right flips and disabled top-bottom flips and angle augmentation. A mirror image and a half-turn move the upper left corner to different places. Follow a different mark in each corner through capture, the shared buffer, the display and the tensor submitted for inference. Rotate only the preview and the model still sees the same pixels. Apply a half-turn twice along one path and the two corrections cancel.

## 4. Where did the score first change?

I start with the frame ID, the inference request ID and the buffer that held the pixels. With asynchronous work, verify that the buffer remains valid until its last reader finishes. Then compare row stride, channel order, range, layout and data type. Inspect the raw outputs before the decoder can hide a mismatch.

In two experiments I traced similarly low scores to different points in the pipeline. In one output format a single quantization scale covered both large coordinates and small probabilities. The scores collapsed to zero. I check how many integer codes can represent the score range, then compare separate outputs using their own scales and zero points. I also check whether the selected decoder receives logits or probabilities before applying any activation.

In a separate RKNPU experiment, the first intermediate difference from a host calculation appeared early. Feeding intermediate device values into the reference tail still produced a strong score. Farther along the classification branch, many activation outputs had settled on the same value. Replacing those values in a replay brought the score back. Restoring them made it collapse again.

That intervention concerned one input. A separate run moved part of the calculation to the CPU and recovered some average precision on the diagnostic collection, at a processing cost. I’d classify this as an inference investigation. The reason for the repeated value inside the device remained unresolved. A successful conversion alone could never have answered that question. The public exercise below reproduces candidate filtering. It doesn’t include the inputs or model for the device experiment.

## 5. Which rule discarded the candidate?

Both decoder branches I inspected kept the highest class score at each output location only if it strictly exceeded a floor. Both then used greedy non-maximum suppression (NMS) across classes. The validation configuration used class-aware suppression and a different overlap limit. Changing both settings together would make it hard to tell which one mattered.

After suppression the paths split again. In one mode the display and the downstream statistics used separate score cutoffs. A box could contribute to a count while remaining invisible. For a missing label, I want the scores before selection, the candidate that suppressed it if any, and the decisions of both consumers. The surviving boxes alone couldn’t tell me how often the application lost a real target.

Here’s a replay with invented scores, labels and coordinates. It lets you switch off top-1 selection. Its score test **includes equality**, unlike the strict floor in the reviewed decoder. It also gives ties a deterministic order. These conventions make boundary cases easy to inspect.

Site p offers A at 0.91 and B at 0.73 for one box. Site q offers A at 0.81. Both boxes are eight units square, offset horizontally by one unit. Their intersection covers 56 square units and their union covers 72. Intersection over union (IoU) is 7/9.

Start at a score cutoff of 0.5 with all labels eligible. Class-aware NMS visits higher scores first. It suppresses a later box of the same class when IoU exceeds 0.5. So p/A removes q/A while p/B survives even with a perfect overlap with p/A. The annotations g1 and g2 have the geometry of p and q respectively, with labels A and B. Matching then assigns p/A to g1 and p/B to g2. Each reviewed target can be claimed once at IoU of at least 0.5.

Turn on `--top-only`. Now p/A wins at p and g2 disappears. Lower the score cutoff to 0.42. The candidate r/B, exactly on that boundary, recovers g3. We’re back to two matches, yet g2 is still missing. No downstream threshold can reach the runner-up discarded at p.

Return to the starting settings and change only `--agnostic` from off to on. Again g2 disappears. This time p/B passed the score test and p/A suppressed it. With both switches on, the first exclusion is still the choice at p.

There’s a useful trap here. If each site supplies just one label, how can cross-class suppression still hurt? In a fresh copy of the fixture change only q’s label to B. Keep top-1 on. Now q/B wins its own site and matches g2 with class-aware NMS. Across classes it loses to p/A at 7/9 overlap. This is the comparison I’d run before changing an application that keeps only one class per location.

Finally look at s/C and t/A. The former survives, but class C, which includes g4, is outside the fixture’s review scope. The latter survives in a reviewed class and matches nothing. Those outcomes call for different follow-up even though neither adds a match.

## Before changing the application

Suppressing across classes can remove duplicate labels and spurious predictions. It can also erase a distinct object. Replay both policies at fixed IoU, then vary IoU separately. Track recovered and newly missed IDs, duplicates, unmatched predictions and processing time. On independent reviewed sequences include verified negatives and check the downstream decisions too. Restore the original policy and verify that its trace returns.

At the same 0.5 score cutoff, both single-switch runs lose g2. With top-1 alone, p/B loses to p/A before suppression. With class-agnostic NMS alone, it loses to p/A during suppression. I’d show the developer those two lines before touching a threshold.

## Reproduce the example

[Replay instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/08-yolo-integration-mistakes/README.md)

[Candidate trace](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/08-yolo-integration-mistakes/src/trace_candidates.py)

[Synthetic frame](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/08-yolo-integration-mistakes/fixtures/candidates.json)

[Boundary tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/08-yolo-integration-mistakes/tests/test_trace_candidates.py)

[Design decision](https://github.com/ahan-web/hardware-aware-ai-design/blob/4cf7b72df5377883df5e31dcc296ca4350706525/08-yolo-integration-mistakes/ADR.md)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/08-yolo-integration-mistakes/src/replay.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/08-yolo-integration-mistakes/tests/test_replay.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/08-yolo-integration-mistakes/src/trace_candidates.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/08-yolo-integration-mistakes/README.md#c11-host-exercise)
