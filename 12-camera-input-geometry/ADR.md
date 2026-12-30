# Give the detector a documented input independent of preview size

## Context

A display-sized intermediate can change object proportions and sample an edge twice. A later letterbox preserves the proportions of that intermediate. Correct overlay coordinates and an upright preview can therefore coexist with unexpected detector inputs.

## Decision drivers

Preserve frame identity, make orientation explicit, isolate resampling effects and keep downstream coordinates meaningful within the available memory and latency budgets.

## Considered options

| Option | Benefit | Risk |
| --- | --- | --- |
| Share the display resize | One intermediate can serve several consumers | Preview dimensions can alter inference pixels |
| Resize once directly to the same distorted geometry | Removes one sampling step for a controlled comparison | Retains the aspect ratio change |
| Branch at a frame with known orientation | Preview dimensions can change independently | May add a buffer or another read and reduce the area of small objects |

## Decision and rationale

Use the third option as the candidate design. Keep the first as a control and the second as an intermediate experiment. Assign orientation correction to one stage per input path. Attach frame ID, request ID, actual content size, padding and coordinate transforms to each inference request. Invert transforms in reverse order for the intended consumer. Specify whether clipped boxes with zero area can contribute to statistics.

## Consequences

Repeat the marker check after restart and source changes. With an identical captured frame, changing only the preview dimensions should preserve the model input. Test overlays separately on the preview and capture frame. Compare matched IDs by object size and review new misses, duplicates and false positives on verified negatives. Measure buffer lifetime and latency under load. Keep the original path available if the agreed accuracy or resource limits fail. The synthetic exercise cannot select a production resize policy.
