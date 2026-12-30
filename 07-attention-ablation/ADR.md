# Keep separate references for quality and speed

## Context

Reducing attention can change both the function and the cost of a detector. Training alone can move quality. In an earlier device study, extra training without any architectural change raised overall average precision and lowered average precision on small objects. We need a reproducible review of small-instance quality and device costs under multiple loads, even when a candidate stops early. Only synthetic summaries are available in this exercise.

## Decision Drivers

Protect the starting capability, isolate the effect of equal training budgets, expose memory tradeoffs and keep incomplete evidence out of selection.

## Considered Options

| Option | Benefit | Cost or risk |
| --- | --- | --- |
| Keep full attention and use only the starting checkpoint | Preserves a clear quality reference with no extra training | Cannot isolate training gains or address latency |
| Omit attention and rank by latency | Simple intervention with a clear timing question | Can discard useful context and hide class or size regressions |
| Retain a control and test reduced sampling or local filters under a fixed budget | Exposes the quality cost and separates new weights from reused ones | Requires more training, matched loads and checks on layout changes |

## Decision and rationale

Use the third design for comparison. Preserve the initial quality reference and measure speed against the unchanged, equally trained control. Freeze the endpoint and require output parity within each arm. Compare each load independently and reserve eligibility for complete evidence within all budgets. The synthetic omission case fails both quality tests even though its latency falls.

## Consequences

A reader can see why an apparently fast design was rejected and which repeat is still owed. A potentially useful candidate can remain pending, and the paired controls add work. A pass only earns review. Revisit the plan before changing the target load, output contract, training policy or memory accounting. Register a fresh comparison if a new filter needs a different optimization schedule.
