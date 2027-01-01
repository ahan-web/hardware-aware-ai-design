# Keep both output readers until the consumer is known

## Context

A direct reader skips a copy but revisits row boundaries on every pass.
A dense copy pays once and can supply several scans. Which cost matters
depends on how the consumer uses the result.

## Decision

Keep packing as the reference. For a single byte-sum scan, try direct
access first if the producer can keep its storage stable. For eight scans
of the narrow input, prefer packing in this host example. The
[paired measurements](README.md) show a reversal even though the
logical data and stride stay fixed. Pair 5 of the first eight-scan run went
against the majority. The follow-up with shared storage and interleaved
workloads preserved the direction of both means. A clean-build repeat of
the original protocol had an eight-scan interval that included zero.
The data do not locate a crossover or isolate cache, vectorization or
scheduling effects.

## Failure conditions and cost

A plausible sum can hide a wrong row. Require byte equality before timing
and reject a short buffer, an invalid stride or any mismatch. Direct access
also extends the source lifetime through the last scan. A copy needs
scratch space but allows the producer to reclaim the source as soon as
packing finishes. Both implementations need tests when the layout changes.

The [earlier device decision](../../09-why-hardware-aware-design/ADR.md)
excluded an output-only trial with zero raw codes and considered input
synchronization together with output access. This CPU exercise cannot
attribute that result to either change. A device decision still needs
a verified handoff, matched logical outputs and detections, unrestricted
completion rate and paired end-to-end P95 at both regular and sparse
arrivals. Keep the existing device path for untested schedules.
