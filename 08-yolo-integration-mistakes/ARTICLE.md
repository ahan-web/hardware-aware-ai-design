# Five Checks Before I Blame a YOLO Model for Missed Detections

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![Candidate p/B can be removed at site selection or during suppression across classes](cover.png)

*One missing label can send a developer back to training. I follow the evidence from the validation split to the last box the application kept.*

## Start with the missing ID

Imagine a frame with two overlapping annotations. The application draws a confident box in the right place, yet the second label is missing. Someone suggests lowering the confidence threshold. Someone else wants to add more examples to the next training run. Both suggestions are reasonable enough to cost a team a considerable amount of time.

I start by giving each annotation an ID. Then I ask for the earliest point at which the application had enough information to find that particular target. If the second class had a strong score and a rule discarded it, we have an experiment we can run before anyone starts training. If the score was already absent, the same experiment will send us further upstream.

I came to this problem while reviewing an existing YOLO integration. The application, trained checkpoints and framework were already there. My role was to reconstruct the comparisons, inspect how the application handled its inputs and outputs, and work out which conclusions the evidence supported. The examples later in this article use a new synthetic frame. It lets us examine a real kind of decision without treating the invented objects as observations from the application.

## 1. Who decided what counts as a miss?

My first stop is the list of examples behind the score. In the review, some validation material also appeared in training. An attractive number in a training record then became difficult to interpret. It could still help diagnose the training run. It could say very little about performance on a genuinely independent collection.

I would compare source identities as well as filenames. A crop, a resized copy and a neighboring frame from a short sequence can carry much of the same evidence. If related material crosses the split, I group the source material before drawing a new split. For an existing checkpoint, I document what I can establish about the original training set and which examples remain uncertain.

A second question is easy to forget. Did anyone review the class in this image? A blank annotation file can describe an empty scene, an incomplete review or an export failure. Those cases have different meanings for a detector that produces a box. I want an explicit record of which image and class combinations were checked, including confirmed absence.

In the application investigation, a fixed collection supported a narrower diagnostic comparison. Coverage of negative examples and independence from all training material remained limited. I would carry unmatched predictions forward for review under those conditions. Calling them confirmed false alarms would turn an annotation gap into an accusation about the model.

For a paired comparison, make two lists of target IDs. Which previously found targets disappeared, and which previously missed ones appeared? Equal totals can hide a complete exchange between the lists. I also keep the ranking metric separate from the count at the application's operating threshold. A change in score order and a change in the number of scores above a cutoff can point in different directions.

## 2. Did the exported graph preserve the calculation?

A checkpoint can load cleanly into a graph that computes a different function. I learned to look particularly closely at operations that have no learned parameters. A weight comparison has very little to say about an activation that came from a default in the code used to rebuild the graph.

In one reconstruction, a location that should have passed its input through unchanged applied a nonlinear activation instead. The stored arrays could still look reassuring. Checking the saved structure exposed the difference. The corrected export needed its own comparison, and the earlier graph remained useful as evidence of the failure.

My practical sequence is to save the exact input tensor and run it through the training reference and the floating point export. Compare the operation at the suspect location, then compare raw coordinates and scores before decoding. Finally run the same decoder on both outputs and record the selected indices, classes and order.

That last step matters whenever two candidates are close. A tiny numerical difference can swap the winner at one location or change which box reaches suppression first. I would set tolerances before examining the results and keep a separate list of changes in final decisions. If a second checkpoint behaves differently, it gets a separate verdict. A successful reconstruction of its neighbor cannot certify it.

## 3. Did the display path change the model input?

A frame that looks right in a window can reach the detector through a surprisingly long sequence of operations. The application may resize it for display, take that intermediate image as a convenient input and resize it again for the model. At a small object boundary, the first interpolation may already have combined the few pixels that distinguish the object from its surroundings.

In the review that was a plausible source of lost information. Establishing its effect on accuracy requires a controlled replay. I would capture the source pixels once and branch from that point. One branch reproduces the existing sequence. The other goes directly from the same source to the model input. I keep channel order, color range, padding convention and the decoder fixed wherever the comparison permits.

For each branch I record the scale and padding actually applied after rounding. Take a corner of an annotation through the forward transform, then undo the padding and scale in reverse order. Check the recovered position against the source coordinates. A consistent offset across many boxes is a reason to revisit geometry before looking for a training problem.

Even a perfect coordinate round trip can hide different pixel values. Look at the tensor around the small target and compare the candidate scores for its ID on both branches. If the pixels change and the decisions agree, keep both observations. If detections change, repeat the test across reviewed scenes before assigning a direction or size to the accuracy effect.

## 4. Where did the score first change?

At this point I want to know which bytes entered inference. Two calls that name the same image can disagree about row padding, channel order or the numerical range. I compare logical input values first and check the declared tensor type and layout. Then I inspect the raw output buffers before allowing a decoder to interpret them.

Coordinates and class probabilities can occupy very different numerical ranges. A single quantization scale for a combined output can leave too few representable values for the scores. Splitting the outputs gives a way to test that explanation. I would compare the scale and zero point on each branch, restore the values once and check their distribution against the floating point reference.

The review also encountered a different failure. Moving part of the calculation out of the device path in a diagnostic comparison brought scores back on a tested input. That observation put an execution boundary under suspicion. It did not establish a recovery in accuracy across the evaluation set. A change in precision or an extra conversion at that boundary could also matter. I would repeat the test on the RKNPU with the same model input before recommending a change to the application.

The useful next step is to compare corresponding intermediate tensors on both sides of the suspected operation. Check the last point that agrees and the first one that diverges. Keep the original input and restore each change separately. This gives the person investigating the runtime a much smaller problem than a screenshot with an empty rectangle.

## 5. Which rule discarded the candidate?

The existing application retained the strongest class at a location. Once that choice was made, a later score threshold could only act on the survivors. I wanted to know how often that rule mattered. The review established the rule itself. The number of real misses attributable to it remained open.

Here is a small replay you can inspect by hand. Every ID, score and coordinate in it is synthetic. Site p proposes a single box with class A at 0.91 and class B at 0.73. Site q proposes another A at 0.81. The two boxes are eight units wide and eight high, offset horizontally by one unit. They share 56 square units out of a union of 72. Their intersection over union is seven ninths.

Start with a score threshold of 0.5 and retain both labels at p. Greedy non-maximum suppression visits higher scores first. With suppression restricted to the same class, p/A removes q/A because their overlap exceeds the limit. The B candidate can survive even though it shares its entire box with p/A. The matching step assigns p/A to target g1 and p/B to g2.

Now keep just the strongest label per site. The trace for p/B names p/A as the site winner. With that rule active and the cutoff still at 0.5, only g1 is matched. Change the score threshold to 0.42 and g2 is still missing. A different candidate, r/B, has exactly that score and now matches g3. The total number of matches has gone up. The particular miss we set out to diagnose is still there.

Restore the alternative labels and allow suppression across classes. The trace for p/B now says it was suppressed by p/A. The final absence looks identical, yet this time the candidate made it through the score check. An engineer looking only at the final boxes would have no way to tell which rule to change.

One more row in the exercise is deliberately awkward. A candidate in class C survives, but the corresponding target g4 has no verified class review. The program reports that uncertainty separately. Another surviving prediction in a reviewed class has no matching target. Keeping those outcomes separate makes it possible to ask for annotation work without quietly changing the denominator of the comparison.

## Before changing the application

I would replay the combinations on the same saved hypotheses, undo each change and confirm that the original decisions return. Then I would take a separate set of reviewed sequences and count recovered targets, new misses, duplicates and false alarms. Preserving extra labels can increase work in suppression, so I would also time the larger candidate list under the intended load.

For the developer who brought me the missing label, the most useful answer is often a short sentence with a candidate ID and a reason. In this example, p/B had enough score to pass. The next experiment depends on whether it ever reached the threshold check.

## Reproduce the example

[Candidate trace](https://github.com/ahan-web/rk3588-hardware-aware-detection/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/08-yolo-integration-mistakes/src/trace_candidates.py)

[Synthetic frame](https://github.com/ahan-web/rk3588-hardware-aware-detection/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/08-yolo-integration-mistakes/fixtures/candidates.json)

[Boundary tests](https://github.com/ahan-web/rk3588-hardware-aware-detection/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/08-yolo-integration-mistakes/tests/test_trace_candidates.py)

[Design decision](https://github.com/ahan-web/rk3588-hardware-aware-detection/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/08-yolo-integration-mistakes/ADR.md)
