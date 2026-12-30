# Preserve the output contract before changing precision

## Context and constraints

A YOLO head can return coordinates and probabilities on very different scales. A decoder needs the actual returned type and order. A small numeric difference can also change a class decision. We need an offline check with an identical reference and explicit error limits. A host calculation cannot identify an internal device operation.

## Decision drivers

- Locate the earliest disagreement and keep class decisions visible.
- Limit integration complexity, extra copies and CPU work.
- Preserve a comparable input and calibration sequence across conversions.

## Considered options

Option | Benefit | Cost or risk
--- | --- | ---
Packed integer output | One buffer and a simple row decoder | Coordinates may consume the available resolution
Separate integer branches | Each range can use its own step | More metadata, layout checks and assembly work
Move selected late operations to the CPU | Exposes an earlier boundary for diagnosis | Adds transfers and execution time and may change arithmetic

## Decision and rationale

Use separate branches as the teaching control and keep the packed case as a counterexample. Check metadata before decoding and decisions after decoding. A floating return takes the identity path. In conversion work, a collapsed final scale and a discrepancy that recovered after moving selected operations called for different investigations. Neither observation settles the deployment choice.

## Consequences

This catches swapped outputs and double decoding early. Maintaining trusted contracts and paired references costs time. Recheck after changes to conversion, calibration, output nodes or runtime return types. Before selecting a deployment path, compare branch errors, CPU time, classwise average precision and decisions at the operating threshold on independently reviewed frames.
