# Select the I/O path per load

## Context

A fixed detector can expose compact rows through a conversion step or let the reader navigate the native output layout. Direct access brings synchronization and layout obligations. A continuously busy pipeline and a scheduled pipeline have different timing boundaries.

## Decision Drivers

Preserve logical values, detect stride errors early, keep comparable timing pairs, protect the latency tail at each supported load and retain a tested fallback.

## Considered Options

| Option | Benefit | Cost or risk |
| --- | --- | --- |
| Always read packed output | Straightforward indexing and a stable reference | May pay for repacking on every frame |
| Bind native output alone | Would isolate the effect of the output change | In a device trial the raw codes were all zero while run time and box count looked normal |
| Always read directly after synchronization | May reduce processing at the interface | Depends on actual layout and can increase latency at some loads |
| Qualify direct access per schedule | Keeps gains where supported and preserves a fallback | Requires paired trials, two maintained readers and a policy for uncovered loads |

## Decision and rationale

Choose per schedule. Qualify the input handoff first, then add direct output access and time the two as one change. The output-only combination failed its payload check in an earlier device trial, so it stays out of the timing comparison. Check the logical payload before timing. Compare matched runs in both execution orders. A higher unrestricted completion rate earns review only where the mean scheduled p95 also holds or improves. The synthetic sparse case shows why one global switch would be risky.

## Consequences

The extra reader and repeated checks increase maintenance work. A layout mismatch blocks the change even when throughput rises. Keep the packed path for unknown schedules, incomplete evidence or regressions. Requalify on changes to model output type, stride, synchronization, queue depth or schedule. The output-only trial failed its payload check and left no valid timing for that change alone. Assign neither intervention a separate share of the gain. Reconsider the output-only combination if its payload check passes on a later runtime.
