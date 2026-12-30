# When should a missed detection trigger retraining?

Proposed policy for a hypothetical detector with a reproducible miss and a limited training budget.

## Context

A reviewed small object disappears from the delivered results. A training job and an application fix would draw on the same validation capacity. The team has access to a frozen inference pipeline and can replay the affected frame offline. Which investigation should get that capacity first?

## Requirements and SPEC

Preserve the original checkpoint and a reviewed set of misses and successes. Decide whether to open a training experiment using the same input identity, object annotations, coordinate convention, operating threshold and delivery deadline. A missing observation must leave a reason to defer. A field report alone cannot authorize a change to the baseline.

## Decision Drivers

Time to a falsifiable explanation, ability to distinguish a lost prediction from a late one, and cost of validating a change against known successes.

## Considered Options

| First use of the validation budget | Time to evidence | Can isolate a delivery fault? | Cost of protecting successes |
| --- | --- | --- | --- |
| Train on extra hard examples | Wait for a new checkpoint | Requires a separate replay | Recheck training, conversion and delivery |
| Sweep the application threshold on stored scores | Short when scores exist | Only if timing is joined separately | Recheck false alarms and suppression |
| Follow a fixed set of frames through the frozen pipeline | Pay once to align observations | Yes, where there is coverage through delivery | Replay the same set after a local correction |

## Decision and rationale

Start with the frozen replay. For each miss, join delivery status to the decoded result and the reference model's candidates on the same transformed input. If a useful prediction survives reference inference, investigate its first loss or delay before budgeting training. If the reference also misses a recurring, reviewed pattern under a verified input and scoring contract, open a training experiment with that pattern as its explicit target. If a link is missing, request that observation first. Separate concurrent causes by frame.

The [candidate check](../01-detection-baseline/ADR.md) and [delivery timeline](../05-frame-timeline/ADR.md) supply observations. The [training comparison](../07-attention-ablation/ADR.md) applies once redesign is justified. The [replay policy](../11-profile-to-replay/ADR.md) covers changes expected to preserve outputs.

## Consequences

A reader or queue correction can resolve a miss without consuming a training run. Capturing intermediate values costs time and may perturb timing, so repeat timing without diagnostic capture. The replay set can reveal a failure mechanism but cannot estimate population accuracy. Revisit the order if inputs cannot be retained, annotations change or the reference no longer covers the intended task.
