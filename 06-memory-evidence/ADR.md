# Separate enabling fast storage from choosing its contents

## Context and constraints

Shared views and allocator lifetimes complicate the memory cost of a graph. The runtime can reserve storage before mapping anything into it. The experiment needs evidence for occupancy and release and a comparison at equal capacity. The synthetic trace has no observations of transfers or execution speed.

## Decision drivers

Keep a reproducible control, avoid counting aliases twice, and bound claims by available evidence. Changing placement should preserve outputs and workload.

## Considered options

Option | Benefit | Cost or risk
--- | --- | ---
Disable fast storage | Establishes a baseline for enabling it | Does not test alternative placements
Map an early block | Simple policy and a repeatable placement control | May exclude more frequently used data
Prefer a block with more reuse | Could reduce slower accesses if reuse occurs on the critical path | Needs reliable access information, mapping verification and an equal-capacity trial

## Decision and rationale

Keep the early placement as the control. In earlier device work, checking mappings and changing placement at equal capacity did not establish an additional throughput benefit from reuse priority. The host exercise compares early and late locations to illustrate capacity accounting. It has no basis for ranking reuse.

## Consequences

Separate tables expose storage that outlives a tensor and make uncertain evidence visible. Maintaining mapping identities and collecting repeated measurements add work. Revisit when the model, concurrency or working set changes. Verify repeated occupancy and release, identical outputs and comparable timing before selecting a policy. Keep bandwidth unknown until a suitable traffic measurement exists.
