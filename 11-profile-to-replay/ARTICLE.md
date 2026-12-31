# From a Hot Stage to a Repeatable Design Decision

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md) · [ADR](ADR.md)

![Four replay pairs meet both limits, but one edit breaks a frame deadline despite a net saving](cover.png)

*Should you change the reader, narrow the layer or train a replacement? A hardware-aware design starts by working out what each choice must preserve.*

## Three proposals for the same delay

Imagine a detector that sometimes delivers a result too late. A profile points to the block that mixes information across channels. One engineer wants to read the channels directly. Another proposes a narrower block. A third would replace the block with a different filter. All three expect to save time. Only the first expects the arithmetic to stay exactly the same.

Before choosing, sketch the current block, its inputs and every consumer. Mark the weights and connections each proposal would keep, remove or introduce. A change in how values reach an operation calls for a different control from a change in what the model learns. That distinction determines which comparison to run first and when training is worth the expense.

Here is how I would take those proposals from a profile to a decision. The small replay at the end uses invented observations to test one part of the process. It cannot tell us which design would win on a device.

## Reconstruct the baseline on the target

Write down what the application needs from each workload. A detector might have to preserve small objects at one arrival rate and leave time for another task at a higher rate. Define the quality limits, timing endpoints, memory budget and acceptable uncertainty before looking at results. Identify who consumes the output. A result ready for decoding may still be several queues away from the person who needs it.

Keep the starting checkpoint, model definition, input transformations and output interpretation together. Save the build recipe and identify the compiler, driver and runtime actually loaded. Record the initial device state, core assignment, concurrent requests and queue policy. Splitting one request across cores and running independent requests can produce very different waits. If the reference cannot be reproduced, resolve that discrepancy before ranking replacements.

Separate development inputs from calibration and final evaluation data. Keep related images together when splitting the data. Record which classes were actually reviewed in each image. An unreviewed class provides no reliable evidence of absence. Reserve a separate sequence with known release times for testing delivery.

## Find out what occupies the interval

Time the ordinary path first, from scheduled arrival to usable result. Collect detailed traces separately. Match the frame across waiting, preparation, submission, retrieval and decoding. Check which intervals overlap and which dependency delayed completion. If the mixer finishes sooner but selection still waits for a shared buffer, investigate its owner before cutting channels.

For a suspicious operation, record the input shape, axes, precision and adjacent conversions. Try it alone with changing inputs and all outputs in use. Next include its producer and consumers, then change just that location in the complete model. A transpose outside the isolated test could move work to the host. Requesting an extra intermediate output can itself change the compiled plan.

Ask four questions at each boundary. Did the graph build? Did it run and return the expected values? Where did the work execute and in which data type? Did ordinary execution improve? Check placement against the execution report. A missing row might indicate fusion, decomposition or limited visibility. Leave placement open if the report cannot distinguish them.

Separate arithmetic work, storage capacity and data movement. For a memory hypothesis, specify the interface and interval over which reads and writes are counted. If the limits are known for the same precision and memory boundary, multiply the bandwidth by the work per transferred byte and compare that rate with peak compute throughput. The lower ceiling suggests what to investigate first. Without reliable traffic counters, keep the bandwidth explanation provisional. A busy percentage alone cannot supply a byte count.

## Turn the hypothesis into competing designs

Start with the reader. Verify the actual strides, padding, valid extent and lifetime of the bound buffer. Compare packing with direct access using the same compiled model where possible. Check synchronization and any remaining copies on both sides. If the other branch still needs packed values, the change may simply move the work.

Now consider narrowing the mixer. Keep the spatial grid and surrounding operations fixed except for the connections that must follow the width. Try the original width and feasible neighbors on both sides, respecting group divisibility and residual connections. Record the processed width, task count and measured delay separately. Crossing an alignment boundary might change only the next consumer's task count. Recheck the whole region if the timing reverses.

For a replacement, compare a dense spatial filter with a filter per channel followed by pointwise mixing. Estimate multiply-accumulates at the actual resolution and list the intermediate arrays. The second design may save arithmetic while introducing an extra write. For example, take a synthetic three-by-three convolution with four input and six output channels. At one output site the dense version takes 216 multiply-accumulates. With one spatial filter per input channel the two stages take 36 plus 24. The total is 60. Four intermediate values per site may need storage. Whether they reach external memory remains a measurement question. Trace each array to its last reader. Compare the largest array, the peak sum of live arrays and actual allocations after accounting for shared storage. If the peak exceeds the budget, revisit branch lifetimes or width.

For a rewrite intended to preserve the function, check the algebra too. If two branches supply parts of a linear sum, adding the original bias to both doubles its contribution. Combine the partial sums before applying the bias and activation once. Recheck rounding after conversion even if the floating-point expressions agree.

Record the prediction before building, then record any new evidence from the compiled plan, including extra operations, before timing it. Keep failed builds and unknown costs visible. When testing a cost model, keep variants of the same parent together so close relatives cannot supply their own validation. Test changes individually. Combine compatible improvements only after each qualifies, then remove each in turn to see what it still contributes.

## Decide what needs to be learned

For a change confined to deployment, hold the weights fixed and skip training initially. Change one factor at a time, such as the reader, precision or calibration sample. If only the integer path deteriorates, inspect scales, zero points, rounding, saturation and calibration coverage. Before crediting quantization-aware training, compare it with ordinary extra training followed by conversion under the same budget.

For an unchanged architecture, keep the starting checkpoint before any further training and try a short continuation. Check what it preserves. An equally trained original measures how much the existing design could improve with the same opportunity. Both references matter if extra training alone hurts small-object detection.

For a narrower block, map each surviving channel through normalization, residual paths, joins and the next filters. Check the weights corresponding to those input channels immediately after transfer. Even a layer with unchanged dimensions may now receive different features. For a replacement, identify genuinely new or reset weights separately from inherited weights and affected neighbors. Check that every trainable parameter appears once in the optimizer and that the new branch receives gradients.

Run the original and its derivative under a common schedule first. This comparison cannot establish either design’s best achievable performance. To test a recovery strategy, restore the same transferred state and change only the proposed training condition. Compare that run with the derivative on the common schedule. Finally convert the same trained weights to isolate deployment loss. If distillation is proposed, compare with equal-budget supervised training and measure the student alone.

Track successful updates and actual parameter changes. After interruption, restore the optimizer, random state, input position and any accumulated gradients along with the model. Check the next batch and update against an uninterrupted run. A failed restore invalidates the comparison. Fix the primary metric and evaluation point in advance, report peaks separately and protect inconclusive early results from premature elimination.

## Verify each model against itself

The narrower model can legitimately disagree with its parent. First compare it with its own reference implementation on identical input values. Follow the exported graph, any split outputs, the decoder and finally the device path. Check shapes and order before numerical tolerances. Compare coordinates and scores, threshold crossings, ties and selected boxes. Similar average precision can hide an element that violates the agreed tolerance.

If a discrepancy appears, isolate the first differing boundary. Keep downstream measurements for diagnosis until the reference check passes. Then compare competing designs against the same reviewed labels. Report overall and small-object average precision alongside misses and false alarms at a fixed operating threshold. Verify the mapping to original image coordinates with known boxes before scoring.

## Replay one proposed reader change

Suppose the trace points to repacking and the existing features still matter. I would try the reader first because it can be tested without changing those features. The accompanying exercise takes this output-preserving route. Preparation, mixing and selection take three, eight and two synthetic ticks in a serial profile. Assume the mixing interval includes repacking its inputs. Choosing a longest stage, with ties allowed, is a rule of this exercise. It assumes a candidate for mixing and supplies elapsed times. It neither generates arrivals nor measures the reader.

The example requires exact integer results, at most fourteen ticks from scheduled arrival per candidate frame and at least two ticks saved across each pair of runs. These limits belong to this fictional consumer. Run the control A before B and then reverse the implementation order for each load. Keep frame order fixed. Decide how to reset state and warm up so the second run does not always favor the same implementation.

On the even load the control totals twenty-five ticks against twenty-two, then twenty-four against twenty-two. On the burst load the totals are twenty-seven against twenty-four and twenty-eight against twenty-six. In that order the candidate frame maxima are eleven, eleven, twelve and fourteen ticks. Every integer output matches its control, and the control repeats its answers across orders. All four pairs qualify for another review. Summed frame latencies can include overlapping waits, so the savings tell us nothing definitive about completions per second.

In the final pair, change the candidate times from twelve and fourteen to twelve and fifteen. The saving falls to one and the last frame misses its deadline. Change the first time to ten and the saving rises to three. The late frame still rules out the reader under this contract.

If both implementations change their answer together in the second comparison after reversing the order, agreement within each pair hides an unstable reference. Check the input, preprocessing and retained state. Inconsistent control outputs, duplicate pairs or reordered frames invalidate the record and take precedence over any candidate failure. With valid records, a candidate output that differs from the control earns a rejection even if a later pair is missing. A missing pair alone leaves the review pending. Repeating the script reproduces the decision on supplied data. It cannot establish that the recorded runs took place as described.

## Decide whether the design can advance

For an actual trial, generate each schedule from the original sequence. Match frame identities across the source, scheduled arrivals, display and reception. Separate planned exclusions from losses. Count completions inside the time window separately from the fate of frames scheduled there. Follow those frames through drain, drops and unresolved cases. Avoid subtracting timestamps on unsynchronized clocks.

Record queue growth, tail latency, temperature and memory. Define stopping conditions in advance. If a safety limit is reached, stop issuing work and account for unfinished requests. Separate faulty input delivery from overload on a valid run. Preserve the evidence and verify restoration of the original system before continuing.

On development data, check every mandatory screening condition before ranking candidates by workload priority. Freeze the candidate, checkpoint, build, decoder and decision rules before final evaluation. Keep the original quality reference and the equal-budget control in the final comparison after any further training. For example, favor small-object accuracy among candidates meeting the timing budget for one load. For a tighter schedule, rank by delay among those meeting the quality floor. A single short run warrants follow-up. Set the repetition count and uncertainty method in advance. Repeat matched blocks in both orders, check sustained operation and inspect each load independently. Use paired differences on the same images or related groups for quality and paired runs for timing. Thousands of frames from one run still share its conditions.

For a quality difference with a minimum acceptable value, require the lower confidence bound to meet it. An upper bound below it indicates failure. An interval crossing the limit leaves the question open. Reverse the direction for a maximum allowed cost. Specify how to handle ties and missing evidence in advance.

Hand the next reviewer the plan, inputs, builds, commands, results and one reproducible failure. Ask them to recreate the control first on reserved inputs. If the build differs, check the loaded files. If quality fell after pruning, return to the transfer map and the training comparison. If only delivery failed, follow the delayed frame through the queues. Advance only when the required equivalence, quality, operation and recovery checks hold. If no design qualifies, record the shortfall. Choosing a runner-up after inspecting the final set would spend the same evidence twice.

## Reproduce the exercise

[Source](src/review.py)

[Synthetic input](fixtures/review.json)

[Unit tests](tests/test_review.py)

[Design decision](ADR.md)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/11-profile-to-replay/src/review.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/11-profile-to-replay/tests/test_review.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/11-profile-to-replay/src/review.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/11-profile-to-replay/README.md#c11-host-exercise)
