# Should a missing pack row justify switching layouts?

Proposed decision for a hypothetical two-channel consumer.

## Context

A producer supplies separate planes. A consumer normally takes adjacent pairs. A revised plan lists a single operation. The question is whether to adopt the revised path on the strength of a claimed reduction in temporary writes.

## Requirements and SPEC

Keep the producer, input order, integer mixing rule and final output fixed. For this comparison, require exact results on distinguishing inputs and fewer writes of elements to a temporary array than the explicit packing control. A missing count leaves the claim unresolved. A device change would also need separate timing and correctness validation.

## Decision Drivers

Visibility of temporary storage, compatibility with an existing dense reader and ability to attribute a change to one boundary.

## Considered Options

| Path | Compatibility | Evidence for writes | Implementation cost |
| --- | --- | --- | --- |
| Pack explicitly before mixing | Existing reader | Count the packed array | One temporary array |
| Pack inside the consumer | Existing pair order | Requires an internal observation | Preserve scratch space and instrument it |
| Read each plane by position | Requires a new reader | Inspect indexing and count any staging in scope | Verify independent strides and every consumer |

## Decision and rationale

Keep explicit packing as the reference. Advance direct indexing to further comparison when the checks pass. In the host example direct indexing removes the temporary array, while internal packing retains every element despite the shorter label. Neither an opaque result nor a faster run alone substantiates the write claim. Fail a mismatching output before comparing costs.

## Consequences

The reference remains easy to inspect and the new reader has a testable contract. Two readers require maintenance. Direct access could increase address work or shift packing to another branch. Reopen the choice if a second consumer needs dense pairs, alignment changes, or a target trace shows new staging. Require independent traffic evidence for a bandwidth claim.
