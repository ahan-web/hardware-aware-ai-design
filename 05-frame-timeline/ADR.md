# Keep frame identity through drain and reception

## Context and constraints

A pipeline can overlap preprocessing, device work, postprocessing and presentation. A completion counted now may belong to an earlier reservation. Local display and remote reception have separate evidence. Comparing CPU preprocessing with a direct RGA path also requires checking the resulting pixels.

## Decision drivers

Preserve timing boundaries, detect short intervals and per-frame misses, and avoid penalizing normal overlap. Keep a reference path for checking color and resize behavior. Limit the amount of trace data required.

## Considered options

Option | Benefit | Cost or risk
--- | --- | ---
CPU reference with aggregate completion counters | Simple reference and low instrumentation overhead | Hides queue delay, individual misses and receiver gaps
Two processing stages with per-ID timestamps | Intermediate images and stage boundaries aid diagnosis | Intermediate storage and synchronization may add latency
Direct RGA preprocessing with paired endpoint traces | Can shorten preparation and keeps downstream effects visible | Pixel differences, clock alignment and tracing overhead require checks

## Decision and rationale

Use the same ID-based audit for each path, including the CPU control. Count completed work by finish time and evaluate latency by reservation. Preserve camera time separately. In earlier comparisons a shorter preparation interval coexisted with pixel changes. Retain the CPU reference until matched-input accuracy and deadline checks support a change. The offline fixture exercises the timing policy alone.

## Consequences

Pre-roll and drain need recording. Both endpoints must retain IDs, and trace loss can leave a decision open. Revisit when queue depth, scheduling, frame format, interpolation, display sampling or clock synchronization changes. Repeat with identical input for accuracy and with the intended live workload for timing.
