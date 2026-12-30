# Require structural and decision parity

## Context

Rebuilding a model from a configuration can silently substitute an activation with no learned state. Even the correct graph may execute a reduction in a different order. A downstream comparison needs an identifiable reference and a reason to accept or quarantine a candidate.

## Decision Drivers

Distinguish incorrect input or weights from operator changes, coordinate errors and score sensitivity. Fix tolerances before running. Make the consequence of a small numeric error visible by preserving original proposal indices.

## Considered Options

| Option | Benefit | Cost |
| --- | --- | --- |
| Compare learned arrays alone | Fast and independent of sample selection | Ignores parameter-free operators and evaluation order |
| Compare raw tensors under tolerances | Localizes drift and allows rounding noise | Can miss a selection change or an inverse-transform error |
| Inspect the graph, compare tensors and replay decisions | Connects a mismatch to the affected candidate | Requires a frozen input set, deterministic ordering and more trace storage |

## Decision and rationale

Use all three checks in the last option. Require matching weights and inputs before attribution. Keep structure failures visible even when every tested activation is zero. Compare raw and restored errors by index and require exact ordered selections. Close scores can exchange places within the declared numerical tolerance.

## Consequences

The reference remains useful for diagnosing conversion changes. Strict ordering can reject equivalent-looking detections, so inspect near ties and report their consequences separately. Preserve failed exports as diagnostic artifacts. Recheck after graph, input shape, exporter, arithmetic or postprocessing changes. Establish device tolerances and validation inputs in a separate study before drawing hardware conclusions.
