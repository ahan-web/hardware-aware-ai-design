# Select the I/O path per load

## Context

A fixed detector can expose compact rows through a conversion step or let the reader navigate the native output layout. Direct access brings synchronization and layout obligations. A continuously busy pipeline and a scheduled pipeline have different timing boundaries.

## Decision Drivers

Preserve logical values, detect stride errors early, keep comparable timing pairs, protect the latency tail at each supported load and retain a tested fallback.

## Considered Options

| Option | Benefit | Cost or risk |
| --- | --- | --- |
| Always read packed output | Straightforward indexing and a stable reference | May pay for repacking on every frame |
| Always read directly after synchronization | May reduce processing at the interface | Depends on actual layout and can increase latency at some loads |
| Qualify direct access per schedule | Keeps gains where supported and preserves a fallback | Requires paired trials, two maintained readers and a policy for uncovered loads |

## Decision and rationale

Choose per schedule. Treat input synchronization and direct output access as one change. Check the logical payload before timing. Compare matched runs in both execution orders. A higher unrestricted completion rate earns review only where the mean scheduled p95 also holds or improves. The synthetic sparse case shows why one global switch would be risky.

## Consequences

The extra reader and repeated checks increase maintenance work. A layout mismatch blocks the change even when throughput rises. Keep the packed path for unknown schedules, incomplete evidence or regressions. Requalify on changes to model output type, stride, synchronization, queue depth or schedule. Separate the two interventions experimentally before assigning either one credit.
