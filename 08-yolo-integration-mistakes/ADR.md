# Preserve runner-up scores for diagnosis

## Context

A missing label can disappear during selection at a single output site, score filtering or duplicate suppression. The final list loses the evidence needed to tell these cases apart. Diagnosis requires stable candidate IDs, fixed boxes and a clear boundary around reviewed labels.

## Decision Drivers

Recover the first exclusion, compare policies on identical hypotheses, bound extra processing and avoid promoting a policy on the strength of one recovery.

## Considered Options

| Option | Benefit | Cost or risk |
| --- | --- | --- |
| Keep the strongest label only | Small candidate list and simple replay of an existing policy | Losing labels cannot be inspected downstream |
| Keep multiple labels with class-agnostic suppression | Captures scores while limiting overlapping outputs | A stronger class can still erase another class at the same site |
| Retain alternatives and replay both NMS modes | Identifies whether selection or suppression caused a miss | More comparisons, storage and possible duplicate detections |

## Decision and rationale

Use the third option offline. Assign each site and label a stable ID before filtering. Record the first exclusion and any blocking candidate. Match only reviewed targets once. Keep the original policy available as a control so that changes in recall and duplicate counts can be attributed to individual switches.

## Consequences

The table explains why lowering a threshold sometimes fails. Carrying more hypotheses increases memory use and can increase pairwise comparisons quadratically. Leave deployment unchanged until independent reviewed sequences show repeatable net gains within latency and memory budgets. Revert a trial if duplicates, false alarms, misses or processing costs exceed agreed limits. Reassess after a change to the label taxonomy or output head.
