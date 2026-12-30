# Preserve candidates before class selection

## Context

A reviewed box can be missing even when the model assigned a high score to its class. A final overlay cannot distinguish input corruption, class competition and overlap suppression. A diagnosis must reproduce the original order and preserve review scope. Copying every frame indefinitely would make the trace expensive.

## Decision Drivers

Require reversible geometry, a stable frame and candidate identity, a record of each rejection and a fair comparison on identical outputs. Keep the default behavior reproducible. A second label at one location may add a duplicate or an incorrect alert.

## Considered Options

| Option | Benefit | Cost |
| --- | --- | --- |
| Retain final boxes alone | Small trace and simple playback | Lost classes cannot be recovered |
| Lower the cutoff in the existing path | Cheap test for marginal scores | Leaves earlier class selection unchanged and admits weaker proposals |
| Capture scores before selection and replay both policies | Identifies the first rejection on the same frame | Extra storage, sorting and duplicate review |

## Decision and rationale

Keep top class per location as the baseline. Capture both scores for the diagnostic sample and replay class-wise NMS with the same cutoff under each policy. This varies one rule at a time. In the grid the extra B matches, yet the incorrect A remains. Automatically enabling multiple labels would leave that issue unresolved.

## Consequences

A trace can attribute a missing box without another inference. Reviewers must budget for additional candidates and exclude unknown class coverage. Reconsider the default only if independently reviewed frames show repeated losses at selection and acceptable duplicate counts and replay cost. Recheck geometry whenever padding, stride or resizing changes.
