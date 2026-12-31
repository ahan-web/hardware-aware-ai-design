# Where Did the Detection Disappear?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![The source box before and after scaling and padding](cover.png)

*Follow one box from a padded input to the final error count and find the decision that threw away a perfectly usable score.*

A box appears exactly where I expect it. Its label is wrong. I lower the confidence threshold, run the frame again and get a few more boxes elsewhere. The label I wanted still never appears. At that point I want to see a piece of information the application has already thrown away. What was the second-highest score at that location?

During a review of an existing YOLO application, I traced how a frame was resized, how its colors were interpreted and how proposals became a final list. The application kept the highest-scoring class at a location before later filtering. That gave me a specific place to look for missing candidates. It left an important question open. How often did this rule actually cost us a small object?

Answering that would take reviewed frames and a comparison with the original scores intact. For this article I built a much smaller exercise that anyone can inspect on a CPU. All its pixels, scores and labels are invented. A single frame lets us follow a disappearance all the way through the application, including the tempting fix that fails.

## Start with the rectangle you can see

The frame has six columns and three rows. A patch on the left occupies columns one and two in the bottom two rows, counting from zero. I drew its truth box with corners at (1, 1) and (3, 3). The right and bottom edges are exclusive. Subtracting the coordinates gives a width and height of two. That convention matters when a single extra pixel would increase either dimension by half.

The frame carries an identifier, a relative time of 37 milliseconds, its dimensions, a color format and a row stride. Those fields are easy to lose when a test begins with a neatly packed array. In this grid each row contains eighteen color bytes and two spare bytes. Advancing eighteen bytes to find the second row puts the reader inside the spare area. Every later row starts in the wrong place.

I put a deliberately uneven color at the top left. Its stored blue, green and red values are 8, 17 and 29. A reader expecting red first should see 29, 17 and 8 after conversion. A gray test patch would let both interpretations pass. Another probe inside the left patch checks the next row, where stride starts to matter. Both probes refer to positions on the resized canvas.

This simple check has a narrow purpose. The script reads proposals from the fixture independently of the pixel transform. Reversing channels therefore triggers an input failure before replay. It cannot tell us how much a trained network would change its scores in response. That would require running the same network on both tensors.

## Put the box on the canvas and bring it back

The model space in the exercise is twelve columns wide and eleven rows tall. To preserve the image proportions I choose the smaller of the two available scale factors. The width limits the resize to a factor of two, giving twelve columns and six rows of image content. That leaves five spare rows. Two go above the image and three below.

Now I can follow the left patch without looking at a picture. Multiply each horizontal edge by two. Multiply each vertical edge by two and add the two rows of top padding. The resulting candidate, called p in the fixture, has corners at (2, 4) and (6, 8). Subtract the leading padding before dividing by scale and the original rectangle comes back.

Suppose I divide directly. The recovered vertical edges are two and four. The box still has the expected height, which makes this mistake surprisingly easy to miss in a list of widths and heights. Its bottom extends beyond the three available rows. Clipping to the frame could conceal that clue. I check the inverse before clipping anything.

A second test changes the canvas width to nine. The ideal height of the resized content is now four and a half. The exercise rounds that to four, so the effective vertical scale becomes four thirds. Using the horizontal factor of one and a half on both axes would introduce a systematic error. I keep the two effective scales alongside the leading offsets.

While testing this case I initially asked for exact equality after the round trip. A recovered coordinate came back as 0.9999999999999998. The test had found ordinary floating point rounding. I kept the explicit check against the expected geometry and allowed a billionth of a pixel for the inverse. Dropping the padding still fails by a wide margin.

## The score that never reaches the threshold

Back on the original canvas, p has an A score of 0.88 and a B score of 0.84. The patch is labeled B. The operating cutoff is 0.60, so either score qualifies on its own. If I inspect only the B score and the threshold, the missing result looks impossible.

The first selection step takes the maximum across classes at each location. At p that leaves A. By the time the threshold runs, there is no B entry at p for it to accept. In the trace I record the location, the discarded class and the class that won. A unit test takes the cutoff all the way down to zero. The missed B stays missed.

There is a useful design tradeoff here. Choosing a single class keeps the candidate list small. It also gives a convenient answer when the application expects a single interpretation of each region. Carrying multiple classes forward increases work and leaves the application with decisions about conflicting labels. I would keep the original path available while testing whether the second score is worth that cost.

For this frame I can replay the alternative without changing the weights, pixels or threshold. I let each class qualify on its own and keep a shared identifier for both entries. The trace now includes p/A and p/B with identical geometry. Whether both reach the final list depends on how we treat overlap.

## Two nearby boxes compete for a different reason

A second proposal, q, has an A score of 0.79. Its left and right edges are half a canvas pixel to the right of p. After restoring the coordinates that difference is a quarter of a frame pixel. Both boxes cover four square pixels. Their intersection covers three and a half and their union covers four and a half.

Intersection divided by union gives seven ninths. The replay visits proposals in descending score order. Once p/A survives, the overlap exceeds the suppression threshold of one half, so q/A goes out. This is non-maximum suppression, usually abbreviated NMS. Its trace identifies the earlier box that blocked the later one. A third A proposal, r, lies clear of p and survives with a score of 0.75.

The two losses call for different experiments. To test the disappearance of q/A I can vary the overlap rule. To recover p/B I need access to the scores before class selection. Changing the suppression threshold alone would leave the original B problem untouched.

There is another detail worth checking when porting this logic. The exercise compares overlaps within each class. In the alternative replay p/B can therefore survive alongside p/A even though they occupy exactly the same rectangle. A suppression pass shared across classes would give the higher A score another opportunity to eliminate B. I keep that choice fixed in both runs so the comparison answers one question.

## Read the errors against the same truths

The reviewed frame contains the left B patch and a separate A patch on the right. For each class I visit detections in score order and match each to the best available truth of that class, requiring an overlap of at least one half. A matched truth leaves the pool. That last step prevents two nearby predictions from taking credit for the same object.

Under the original policy, r/A finds the right patch. The higher-scoring p/A has no matching A truth. Class A finishes with one true positive, one false positive and no misses. Class B has one miss and no predictions. The alternative recovers the left B, yet p/A still counts as a false positive. A display that draws just the last rectangle at each location could make that remaining error hard to see.

Now remove the review flag for B. The stored example still contains a B rectangle, but the evaluator declines to score that class. A missing review and a completed review that found nothing carry different meanings. In the second case an unmatched B prediction would count against the detector. In the first I have work left for a reviewer.

These counts describe one operating point. Average precision asks how precision evolves as more of the ranked list is admitted. To study that question later I need proposals below the operating cutoff as well. Saving only what was painted on screen makes both the ranking and the earlier class competition difficult to reconstruct.

## What I would keep for the next run

For a diagnostic sample on an RK3588 system I would start with frame identity, capture time, row layout, the actual resize dimensions and the offsets used by the inverse. I would join those records to proposal indices, scores and the first reason each candidate disappeared. A reviewer could then pick a missed truth and work backward to the last stage where a plausible match existed.

I would also replay the existing policy first and check that its output matches the application. Otherwise a difference in tie handling or padding could make the alternative look responsible for a change that happened in the replay itself. In a separate evaluation, tied candidates came out in a different order in some images depending on whether the operating threshold was applied before or after sorting. We fixed the filter ahead of the sort and collected the results again. Only then would I count recovered truths, new conflicts and extra work on separately reviewed scenes.

The synthetic frame gives me a reason to collect that evidence. It leaves the real frequency of lost small objects open. Before spending another training run on this particular symptom, I would want to know how often the model had already supplied the score we needed.

## Reproduce the exercise

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/01-detection-baseline/src/replay_boxes.py

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/01-detection-baseline/fixtures/frame.json

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/01-detection-baseline/tests/test_replay.py

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/01-detection-baseline/ADR.md

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/01-detection-baseline/src/replay.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/01-detection-baseline/tests/test_replay.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/01-detection-baseline/src/replay_boxes.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/01-detection-baseline/README.md#c11-host-exercise)
