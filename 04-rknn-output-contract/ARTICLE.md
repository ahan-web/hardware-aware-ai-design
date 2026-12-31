# Why Did INT8 Erase the Scores?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![With a shared step of four, 364 stays intact and 0.87 becomes zero](cover.png)

*The boxes looked plausible. Every class score had vanished. Following one probability through the output buffer changed where I looked for the fault.*

## Start with the distribution

Imagine opening the output of a detector and finding a rectangle with corners at (16, 24) and (364, 196). The values fit comfortably inside the image you had in mind. Now read the two class scores beside them. Both are zero. The next row has different corners and the same pair of zeros. How far back through the model would you go before checking what a single integer step means?

Those rows come from a small example I built for this article. The question came from earlier work tracing YOLO detections through conversion and execution on the RK3588. In one conversion path the probabilities collapsed across the output we inspected. In a separate investigation, moving selected operations to the CPU brought scores back on a diagnostic input. Those experiences left me with two different tests for a seemingly identical symptom.

The first thing I want to see is the distribution before any application rule has touched it. I count exact zeros, list the smallest positive values, and look at the largest score for each class. I keep the location of each value so I can look it up again. A histogram might show me a pile at zero. A row number lets me ask what the floating model predicted there.

This matters for small objects. Suppose a weak candidate has only a narrow lead over the threshold. Losing that candidate after rounding is quite plausible. Seeing a strong candidate and every neighboring score disappear together calls for a wider check. Before spending another training run on difficult examples, I want to know whether the representation can carry even a confident answer.

## Put a number on the smallest step

Take the first synthetic row. Its class probabilities are 0.87 and 0.12. The second row has 0.19 and 0.73. For the exercise I chose a signed integer output with a step of 4 and a zero point of -128. Each row carries four coordinates followed by two probabilities. The same pair of quantization parameters applies to every field.

To encode a positive real value, divide by the step size, round to the nearest integer, add the zero point and clip to the signed eight-bit range. For 364 the division gives 91. Adding the zero point gives -37. The decoder subtracts the zero point and multiplies by 4, taking us straight back to 364. Every coordinate in this particular fixture is a multiple of four.

Now try 0.87. Dividing by 4 gives 0.2175. Rounding gives zero, so the signed code stored in the buffer is -128. Subtracting the zero point leaves zero. The multiplication at the end has nothing left to recover. All four probabilities take that same route. A search for the integer value zero in the raw bytes would miss the entire collapse.

There is a stronger conclusion available in this example. Even the largest possible probability, 1, reaches only a quarter of a step. Every probability in the allowed interval lands on the code for real zero. The size of the training set and the calibration images have no bearing on that arithmetic once the step and representation are fixed. Changing either might produce a different artifact with different parameters. That would be a new comparison.

A low threshold can be useful when you have retained a ranking and want to inspect weaker candidates. Here the ranking is gone. Accepting all the ties would give the application more boxes to process and no information about which class originally had the stronger response. I would keep those rows as evidence of a conversion problem and go back to the output definition.

## Read the artifact as the application sees it

In the earlier conversion work, the reference graph itself had needed correction. That history made the starting point important. A comparison against an export that implements a different activation can charge an existing error to integer arithmetic. I start with the graph whose floating outputs have been checked on the same input, and preserve that input all the way through the investigation.

For each conversion I want a record of the output nodes, the order of calibration samples, the transformations applied to them and the precision requested. When comparing converter builds, I also hold the head and calibration method constant. A build that fails to produce a runnable artifact belongs in the record as a build failure. It has no score distribution to compare.

Then I read what actually comes back to the caller. In the exercise the split layout has a pair of rows with four coordinates each, followed by a separate pair of rows with two scores each. An application that assumes the first buffer always holds coordinates can start reading probabilities as positions as soon as that order changes. The inspector checks branch names and positions before touching the values.

Shape deserves its own check. A single row of four scores and two rows of two scores occupy the same number of elements. A loop over the flat array could finish cleanly with the wrong association between locations and classes. The tests change only the dimensions and require the inspector to reject the buffer. Another test changes the zero point while leaving every code intact.

There is a similar trap with a floating return. An application may request values that the runtime has already converted to floating point. A helper written for a raw integer buffer might still subtract a zero point and multiply by a scale. In the example I reject that request at the type check. I can reproduce the integration mistake without manufacturing a second set of meaningless scores.

Even the control taught me something about printing results. With six decimal places the largest score error in the floating case looked like zero. Printing significant digits exposes the small difference between the decimal reference and its single precision representation. That distinction matters when someone tries to reproduce a claim of exact equality.

## Give the scores their own scale

For the split example I chose a coordinate step of 2 and a probability step of 1/256. Both branches keep the same signed zero point. The first probability now occupies code 95. Subtracting -128 gives 223, and dividing by 256 gives 0.87109375. The small difference from 0.87 is visible. So is the distinction between that score and its neighbor.

Across the four synthetic probabilities the largest absolute error is 0.00140625. I set the exercise limit at 0.003 and the operating threshold at 0.70. Both classes retain their original decisions. The packed example loses one passing score in each class. There is no ground truth in these rows. The counts tell me how many decisions changed relative to a reference, which is a narrower question than how many objects were missed.

A useful test came from looking closely at the last score. An initial test assumed rounding would push 0.73 down. Running the decoder showed that it actually comes back as 0.73046875. Put the threshold exactly at that reconstructed value and use an inclusive comparison. The reference falls short and the reconstructed value qualifies. The maximum error still passes. I keep that test because it catches a change from greater than or equal to strictly greater than.

The split scale also has a limit worth calculating. The span from code -128 to 127 contains 255 intervals. At the chosen step, the largest representable probability is 255/256. An input of exactly 1 would clip and exceed my example tolerance. A design review should include endpoints and saturation counts even when a handful of ordinary scores look excellent.

## Find the first disagreement inside execution

Suppose the metadata agrees, the returned type is correct and the score branch has plenty of resolution. A weak output could have arrived at that branch already damaged. I would pick one input with a clear difference, preserve the actual input bytes, and identify corresponding tensors on the two sides of the conversion. That last step takes care when the compiler has combined operations.

I would start at a point where the same mathematical quantity is still available on both paths. A probability after a sigmoid and a logit before it can have completely different distributions even in a correct implementation. Layout, channel order and any quantization parameters have to agree with the comparison being made. I want to be able to point to one location and explain exactly what both numbers mean.

In the separate device investigation, the earliest difference did not explain the missing scores. On the input we examined, one channel near the start of the network was consistently offset from the host calculation. We substituted that channel alone into the reference path. The scores survived, so we ruled it out as a sufficient cause and moved the comparison toward the classification branch.

In one comparison, matching results told us little about whether the decoder was correct. For that output format, our decoder matched the reference decoder on every frame we checked, but both had returned no detections. A later diagnostic build moved selected work to the CPU and scores recovered for the input under inspection. That gave us a reason to investigate execution around the changed boundary. It left several explanations open. Moving work can also change the partition, intermediate precision and where buffers are materialized.

The next comparison I would ask for is a replay with the smallest practical change around that boundary. Check the values entering it, then the values leaving it, and compare the resulting scores with the reference decoder on identical frames. If an earlier tensor already differs, move the comparison upstream. The first visible discrepancy bounds the search only as tightly as the available observation points allow.

## Decide what earns a deployment change

A packed output is convenient for application code. Separate branches can give each quantity its own scale at the cost of extra checks and assembly. A CPU tail can make intermediate results easier to inspect while adding work to a busy part of the application. In our device investigation, a CPU split brought back some accuracy but fell well short of the required frame rate. We kept it as a diagnostic build. For a new design I would still compare all three options with the same measurements.

For a deployment decision I want paired detections on reviewed inputs, average precision by class, changes at the operating threshold and CPU time through the end of decoding. I also want the frames where those summaries disagree. A recovered score can still lose a competition at the same location or disappear during overlap suppression. Following it into the final list is the last part of the diagnosis.

The host exercise stops at the score boundary. Its value is that the next person looking at a page of zeros can do a small calculation before changing the model. Find the code for real zero, find the first positive step, and ask where the strongest probability could possibly land.

## Reproduce the example

[Python source](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/04-rknn-output-contract/src/inspect_outputs.py)

[Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/04-rknn-output-contract/tests/test_outputs.py)

[Decision record](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/04-rknn-output-contract/ADR.md)

[Synthetic input](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/04-rknn-output-contract/fixtures/outputs.json)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/04-rknn-output-contract/src/outputs.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/04-rknn-output-contract/tests/test_outputs.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/04-rknn-output-contract/src/inspect_outputs.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/04-rknn-output-contract/README.md#c11-host-exercise)
