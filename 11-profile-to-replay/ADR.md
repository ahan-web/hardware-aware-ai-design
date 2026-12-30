# Which candidate should advance to independent replay?

Proposed policy for an output-preserving change with a limited verification budget.

## Context

A development profile identifies a costly serial stage. The team can investigate one replacement before commissioning a larger trial. The consumer must receive the same integer results under two arrival patterns. One pattern may expose waits hidden by the other.

## Requirements and SPEC

Register the load list, ordered frames, paired run orders, minimum saving per pair and maximum candidate latency per frame before replay. Require a target tied for or holding the largest development cost. Require exact outputs against a repeatable control. Distinguish an invalid record, missing evidence and a failed requirement.

## Decision Drivers

Exposure to order effects, protection against a single late result, repeatability of the review and cost of acquiring matched data.

## Considered Options

| Selection rule | Order effects | Deadline protection | Evidence cost |
| --- | --- | --- | --- |
| Rank by isolated stage time after checking outputs | Sensitive to setup | Does not include final delivery | Small stage probe |
| Compare pooled end-to-end averages after checking outputs | Can balance orders but hide reversals | A late frame can disappear in the mean | Replay all loads with aggregate summaries |
| Require every planned pair and every candidate deadline to pass | Exposes reversals in the recorded orders | Checks each listed frame | Retain matched records and repeat both orders |

## Decision and rationale

Use the third rule for the small screening trial. A candidate must save the registered sum of ticks in each pair and preserve every result. Missing pairs leave the candidate pending unless an observed failure already rules it out. Malformed records require repair before interpreting any comparison. A pass earns independent verification with a fresh workload sample.

## Consequences

A reviewer can identify the exact order and frame behind a rejection. A noisy pair can also exclude a useful change. Two orders cannot bound variability. Revisit the protocol before a new trial if timing noise dominates the margin, stages overlap or a proposed change alters the function. The last case requires a [quality comparison](../07-attention-ablation/ADR.md) with its own acceptance criteria.
