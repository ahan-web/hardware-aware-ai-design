# Can 15 FPS Still Miss a Deadline?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![Frames crossing opposite ends of the timing window](cover.png)

*One frame crosses the left edge of a timing window. Another leaves through the right. Both can change what a successful run looks like.*

## Two frames in flight

At time zero a new frame is due. An older one is already somewhere between submission and collection. At 24 milliseconds the older frame finishes postprocessing. The new one still has work to do. By the time its result is ready at 91 milliseconds, the next frame has already entered the pipeline.

I drew that sequence to explain a problem I ran into while reviewing camera pipelines on the RK3588. A completion counter was easy to read. It was much harder to say which frames those completions belonged to, how long each had waited, and whether a person watching the remote display had received the same sequence.

The times here come from a synthetic trace I made for this article. Every event has an ID. That gives us the luxury of following a single frame through an overlapping schedule, changing one timestamp and checking which conclusions survive. The exercise runs entirely on a host. The earlier device work supplied the questions to ask.

Take the headline rate of 15 frames per second. Dividing a second by fifteen gives an average spacing of roughly 67 milliseconds at a uniform cadence. A frame in the example takes 91 milliseconds to finish. Both statements can hold because a later frame can start before the earlier one leaves. If we used the spacing as the latency estimate, we would lose the very overlap that makes this schedule possible.

## Choose a start that answers the question

I use reservation time for the moment the scheduler expects work to begin. A capture timestamp describes the camera event associated with the image. Fetch records when the application gets the frame. Each is a defensible place to start a timer. Choosing one changes which delays the measurement includes.

In the example I scheduled capture after reservation. The camera event occurs six milliseconds later, and the application fetches the frame at fifteen milliseconds from reservation. Imagine a queue growing between capture and fetch. A timer started at fetch would keep reporting a healthy processing path while the images arriving at that path grew older. A camera timestamp makes that wait visible.

A live source may behave differently. A scheduler might take the most recent image from a stream that has been running for some time. Its capture could precede the reservation. I would change the event ordering rule for that pipeline and keep both timestamps. Quietly forcing one to equal the other would erase information about the age of the input.

The end of the interval deserves the same care. In this trace the application submits work at 27 milliseconds, collects it at 81 and finishes postprocessing at 91. The submission to collection interval includes whatever waiting the caller experiences between those events. Establishing how much of that time was spent computing on the RKNPU would take another observation.

For the same frame, the interval from camera to completion is 85 milliseconds. Starting at fetch gives 76. A report that compares those two numbers without the starting events could suggest an improvement from a code change that never happened. In a review I like to write the two event names above every column of durations before looking at the values.

## Draw the window across the frame IDs

The example watches the first two seconds. It includes events exactly at the left edge and excludes events exactly at the right. Splitting the window into consecutive seconds follows the same rule. An event at 1000 milliseconds belongs to the second interval. There is no need to decide which counter was read first.

For the base schedule I take each integer frame ID, multiply it by 1000, divide by 15 and round down to a whole millisecond. That gives a reservation at zero for ID 0 and at 1933 for ID 29. I include an earlier ID of -1, reserved at -67. Its finish at 24 explains the first completion we saw.

Now follow ID 29. Adding 91 to 1933 puts its finish at 2024 milliseconds, during the drain after the window. We can look it up by ID and verify that it completed. A logger that stopped collecting events at the right edge would leave us guessing whether that frame was late, lost or still running.

Count reservations inside the window and you get 30. Count completions there and you also get 30. Intersect the two sets of IDs and only 29 remain. The earlier frame accounts for an incoming completion and the last reservation accounts for work carried out. Matching totals have concealed a difference in membership.

For throughput I count every completion in the window. For the latency distribution I follow every reservation in the window through the drain. That includes ID 29 and excludes ID -1. When a finish is missing even after the trace closes, I report the missing ID and the smaller sample count. I cannot assign a duration to a finish I never saw.

There is a practical check before calculating any percentile. Inspect the IDs that failed to finish and the last event recorded for each one. If the slowest frames are the ones missing from the trace, reporting only the completed sample can make a worsening queue look surprisingly healthy.

## Make the average fail an audit

The base trace completes fifteen frames in each second. Change the finish of ID 13 from 957 milliseconds to exactly 1000 and move its display and receipt along with it. The reservation stays at 866. That frame now takes 134 milliseconds, which still meets the example deadline of 145 milliseconds.

The first second has fourteen completions. The second has sixteen. The average is still fifteen. A service requirement of fifteen completions in every aligned second fails in this case. A requirement covering the full window alone would pass. I want that choice written down before a run because the same event list can support either result.

The choice mattered in a longer device run. Two preprocessing paths completed every selected frame, and their average rates were nearly the same. One fell short in many individual seconds while the other never did. The live scenes were not matched, so we cannot attribute the difference to preprocessing alone. An earlier test showed how sensitive an exact count can be. One run processed every planned frame and still failed a rule requiring the same count in every second because a few completions crossed a boundary.

There is another way to fail while keeping both second counters green. In the waiting case I delay the fetch of ID 7 and keep the subsequent processing intervals intact. Its reservation is at 466 milliseconds and its fetch is at 576. Postprocessing finishes at 652. That is 186 milliseconds from reservation, with the same 76 milliseconds of work and waiting after fetch as before.

Both completions around that delay can arrive out of reservation order. This is why I join by ID. A program that pairs the first reservation with the first completion, the second with the second, and so on can spread one frame's delay across unrelated frames. It might even produce a distribution that looks more reassuring than the original.

The nearest-rank 95th percentile also stays at 91 milliseconds. For thirty samples, multiply thirty by 0.95 and round up to rank twenty-nine. In sorted order the one slow frame occupies rank thirty. A percentile is useful for understanding the distribution. A promise about every frame needs a separate check against each duration. The example prints the exact offending ID.

## Follow the result beyond the board

The synthetic display event happens fifteen milliseconds after postprocessing. A matching receiver event follows fifteen milliseconds later. Those events are recorded on different clocks. In the fixture the receiver leads the board by exactly 5000 milliseconds. That value is deliberately known so the arithmetic can be verified without a synchronization service.

For ID 0 the board records a display at 106. The receiver reports 5121. Subtract the clock offset and the receipt falls at 121 on the board axis. Direct subtraction of the original timestamps would turn a short delivery interval into an apparent delay of several seconds. It would also put the receipt outside the measurement window.

Real clock alignment needs more than a convenient constant. I would check which clock produced the camera stamp, whether the clocks drift over the run and how uncertain the mapping is near a window boundary. When that uncertainty is large enough to move an event across a deadline, the classification needs to remain open. The host checker assumes exact alignment and rejects a missing offset.

In earlier integration work, separating local display from reception changed what I asked for at the end of a run. A board can record a display update without telling me what reached the remote viewer. The synthetic missing-receipt case keeps all thirty display events in the window and removes the receipt for ID 8. The completion rate tells us nothing about that gap.

The exercise assumes every frame should reach the viewer. An application that deliberately samples a slower display stream needs a list of the IDs selected for display. I would compare the receiver against that list and retain evidence that its trace was complete. A missing record can otherwise mean a missed delivery, an intentional skip or a gap in instrumentation.

## What a faster preprocessing path buys

In a separate device comparison, a direct RGA path shortened preprocessing relative to a route with CPU preparation in two stages. The interval around device submission and collection changed much less. The broader interval from fetch through result handling also shortened. That comparison ended before display transmission, so it left the remote viewing experience unresolved.

The paths also produced pixel differences. That observation changed the next check I would run. I want the same source frames processed both ways, with color conversion, resizing and padding recorded. I would compare the input tensors and then follow changed candidates through box decoding and suppression. A faster preparation interval alone says little about whether a small object survived the resize.

For live timing I would return to the intended arrival schedule and keep the queue policy fixed. A saturated loop replaying a prepared image can help isolate a processing limit. It leaves out the irregular arrivals and backlog that made the waiting example interesting. Camera runs with different scenes also leave room for differences in postprocessing work and cannot settle a paired accuracy comparison.

My first request when someone brings a promising frame rate is a short stretch of IDs on either side of a measurement boundary. Show when each was due, when the application got it, when the result became available and which viewer events followed. Once those lines agree, the average has a clear meaning. The frame that waited too long has a name as well.

## Reproduce the example

[Python source](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/05-frame-timeline/src/frame_timeline.py)

[Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/05-frame-timeline/tests/test_timeline.py)

[Decision record](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/05-frame-timeline/ADR.md)

[Synthetic input](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/05-frame-timeline/fixtures/timeline.json)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/05-frame-timeline/src/timeline.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/05-frame-timeline/tests/test_timeline.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/05-frame-timeline/src/frame_timeline.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/05-frame-timeline/README.md#c11-host-exercise)
