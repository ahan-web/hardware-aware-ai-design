# Can Identical Weights Produce Different Detections?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![Identical dot products leave two detections with the identity function and none with SiLU](cover.png)

*An activation missing from a reconstruction and a close race between two boxes explain why I check both the graph and the decisions after export.*

I once had two versions of a detector that looked reassuringly similar when I inspected their learned arrays. The part that made the comparison unreliable had no learned values at all. It occupied a position in the network where the saved model passed its input straight through. The reconstructed model applied an activation there.

The difference was easy to describe once we knew where to look. Getting there required a change in what counted as evidence for a successful export. I wanted to know which computation had produced the reference detections, how closely the exported tensors followed it and whether the same proposals actually survived.

Those questions come up before I start evaluating lower precision on an RK3588. If the floating-point export already changes a decision, a later comparison against the original model can assign the change to the wrong stage. I need a reference that I can trace all the way back to the saved training state.

## The silent part of a checkpoint comparison

During a YOLO export review, the reference came from the exponential moving average of the training weights, often called EMA. That choice belongs in the experiment record. The latest optimizer update and the running average can describe different models even when both came from the same training run.

Restoring those values required a structure to hold them. A convenient approach was to construct the network from a configuration and load the saved arrays into the matching locations. Most of the visible work in that process involves names, shapes and values. If a convolution expects a different number of channels, an array check has a good chance of catching the problem.

An activation can slip through that process quietly. In the case I reviewed, a position inside a spatial pyramid pooling block used Identity in the saved structure. The early reconstruction put SiLU there. Identity returns its input. SiLU multiplies the input by its sigmoid. Neither operation needs a learned weight or bias, so a list of matching parameter arrays can leave this difference entirely invisible.

For a positive input around one, the sigmoid multiplier is still appreciably below one. For a negative input, the multiplication reduces its magnitude. Later layers see a different distribution of features. Knowing the formula tells me why a difference can propagate. It cannot tell me in advance which detection will be affected.

## Give the correction its own history

The first reconstruction had passed its own check. Every saved array loaded, the parameter count was right and the exported scores agreed with the network they came from to within rounding. Both sides of that check came from the rebuilt network. They shared the extra SiLU, so the comparison had no way to report it.

The mismatch appeared against an export made directly from the saved model. The weights still matched, while the scores and coordinates did not. Printing the stored modules pointed to the Identity. We then bypassed that one activation in the reconstructed graph and left everything else alone. On the inputs we tried, the raw outputs became identical.

That result changed the work already under way. We stopped a conversion based on the old graph, set its results aside for diagnosis and repeated the evaluation from the export of the saved model. The learned arrays alone cannot tell the two exports apart, so each keeps its own history. The old one still lets us reproduce the discrepancy.

In the subsequent comparison, the corrected floating-point export and the unfused EMA reference showed some numerical differences on the inputs examined. The ordered suppression results, classes and operating selections agreed for that comparison. A separate comparison from another run showed small differences in the raw values and changes in selection. I could only credit agreement to the particular pair and inputs that had passed.

That experience suggested two useful experiments for a public example. First, change the activation while keeping the arrays fixed. Then leave the activation alone and ask how little numerical movement it takes to change a decision. I built a tiny graph with invented inputs for both experiments. All the values below come from this CPU exercise.

## A graph small enough to inspect

The fixture contains three proposals numbered zero through two. Each carries a rectangle in model coordinates and two short lists of features, one for class A and one for class B. The graph multiplies each list by the same three weights, adds the products and applies an activation. The rectangle passes through unchanged. Keeping the box path simple makes a later coordinate error easy to isolate.

Both copies start with three unit weights and Identity. The evaluator compares the rounded input tensors and the weights first. If either differs it stops, because comparing operators on different data would answer a different question. It checks the activation names separately and still runs the forward comparison when the activation changes. That gives me both the structural failure and its numerical consequence.

For each proposal I keep both class scores. The higher score determines the class, with A winning an exact tie. I rank the proposals by descending winning score and use the original index to resolve equal scores. This is also the point where I want to preserve the original identifiers. Once a list has been sorted, the first row can refer to a different region in each run.

To recover frame coordinates I subtract the leading padding and divide by the resize scale. In this example the top pad is two and the scale is two. Proposal one has horizontal edges at three and eleven on the canvas. They come back at one and a half and five and a half. Its vertical edges go from four and twelve to one and five.

The final selection applies non-maximum suppression within each class. A later rectangle loses if its intersection over union with a retained rectangle exceeds one half. I then keep scores at or above 0.70. The reference retains proposal two for B followed by proposal one for A. Proposal zero overlaps proposal one too closely to survive.

## Replace just the activation

The first fault changes the candidate graph to SiLU. Proposal two has a winning input score close to 0.90. Multiplying it by its sigmoid brings it down to about 0.64. The other winning scores also fall below the operating threshold. The maximum absolute score difference across both classes and all proposals is about 0.260145485.

The order stays intact. The same two indices still survive suppression, yet the final operating list is empty. A comparison that stopped at the suppression indices would miss the symptom a person watching the application would notice immediately.

There is a complementary test in the suite. Set every input feature to zero and repeat the activation substitution. Identity returns zero and SiLU returns zero. Every numerical check on that batch can pass. The structural comparison still reports the substitution. This is why even a carefully chosen sample of outputs gives me only part of the evidence I need.

Another test repeats the check that had misled us. It puts the rebuilt SiLU graph on both sides, and the comparison reports no failures. Put the saved Identity graph back as the reference and the activation mismatch appears. The first check had done its arithmetic correctly against the wrong reference.

## Make the arithmetic visible

The second fault takes a little more care. Python normally evaluates floating-point expressions using double precision. I could write an expression with the right mathematical grouping and never see the behavior that motivated the test. The exercise explicitly converts values to IEEE binary32 using the standard library and rounds each product and addition before proceeding.

The reference adds the first two products and then the third. The alternative adds the last two products first. In exact arithmetic both expressions represent the same sum. In binary32 the intermediate rounding depends on the magnitude of the intermediate result. The fixture puts one proposal close enough to its neighbor for that detail to matter.

For proposal one the three A products are four, negative four and 0.7500001192092896. Add the first pair and they cancel exactly. The last value survives. For proposal zero the A score is 0.7500000596046448. Proposal one wins by a single representable step at this magnitude.

Now start with negative four and the last product. Their exact sum lies between two representable binary32 values near negative 3.25. Rounding to nearest with ties to even gives negative 3.25. Adding four leaves 0.75. Proposal zero now has the higher score. Its own arithmetic stayed unchanged throughout the experiment.

The largest absolute score error is about 0.0000001192. I set the exercise's absolute score tolerance to 0.000001 and the coordinate tolerance to 0.00001 pixel before running the comparison. Both raw tensors qualify under those rules. The ordered candidate list still changes, and the suppression step turns that change into a different surviving rectangle.

## A different box with the same label

Both competing proposals predict A, and both are comfortably above the operating cutoff. Counting how many A detections passed would show one in either run. Even the order of class names in the final list stays the same. The original index tells us that the surviving A box moved.

The two rectangles have the same width and height, with one displaced horizontally by half a frame pixel. Their overlap ratio is seven ninths. Whichever comes first eliminates the other. That gives a very small score difference a visible geometric consequence without changing any coordinate in the raw output.

I also tried an independent failure in the inverse transform. Ignore the top pad on one side and every restored rectangle shifts by a pixel. All three proposals move together, preserving their mutual overlaps. The raw outputs agree and the selected indices agree. Only the restored coordinate check catches the mistake. This is a useful reminder to compare boxes in the coordinate system consumed by the application.

## Where I would draw the line

For a real export I would record the exact training reference, its evaluation mode, saved buffers and module attributes alongside the learned arrays. I would freeze the input tensors and retain the mapping from output positions to candidate identifiers. If two versions use different layouts, I need to establish that mapping before calculating any maximum error.

I would also choose test inputs that exercise close scores, crowded regions, weak responses and boxes near the image boundary. When a discrepancy appears, the first differing intermediate tensor can guide the investigation. I would record the numerical size of the difference alongside any change in rank, suppression or operating selection. An acceptance rule that requires exact order can be strict, especially for nearly interchangeable boxes. I want the reason for relaxing it written down before using a looser rule.

The CPU script illustrates particular rounding points. It uses a host exponential rounded to binary32 for SiLU and host arithmetic for overlap calculations. It does not reproduce a specific execution provider, kernel fusion strategy or RKNPU implementation. The regrouped sum demonstrates a possible mechanism for a close race. It leaves the cause of any particular exporter discrepancy to an investigation of that exporter.

Once the saved structure and the floating-point decisions have a defensible reference, I can take the next step and measure what conversion changes. If a detection goes missing then, I have a place to start looking and a record of which box was there before.

## Reproduce the exercise

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/03-fp32-parity/src/check_parity.py

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/03-fp32-parity/fixtures/pair.json

https://github.com/ahan-web/hardware-aware-ai-design/blob/4f2c75ce8a77906ee18928dec66b19ccb139d130/03-fp32-parity/tests/test_parity.py

https://github.com/ahan-web/hardware-aware-ai-design/blob/4f2c75ce8a77906ee18928dec66b19ccb139d130/03-fp32-parity/ADR.md

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/03-fp32-parity/src/parity.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/03-fp32-parity/tests/test_parity.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/03-fp32-parity/src/check_parity.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/03-fp32-parity/README.md#c11-host-exercise)
