# Why Better Throughput Made Me Recheck Latency on the RK3588

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![Direct access skips padding and improves throughput but raises p95 latency under sparse arrivals](cover.png)

*An I/O change helped a busy detector finish more frames. The less demanding schedule gave me a reason to keep the original path available.*

## The row I almost read past

I was looking at how many frames an RK3588 could process when there was always another input ready. A change at the boundary between the application and the RKNPU improved that rate. The compiled model was the same on both sides of the comparison. If I had been choosing an I/O path for a batch of waiting images, that row would have been encouraging.

Then I read the results for a lighter schedule. On one of the detectors, the slower end of the latency distribution had moved in the wrong direction. A frame near the 95th percentile took longer to reach a decision even though the continuously busy pipeline could complete more work per second.

That observation changed the question I wanted to ask before designing another output head. What does the application have to do to get from the device's representation of a tensor to the boxes it actually uses? And under which schedule does that work matter?

The direction of those changes comes from a board comparison with existing YOLO models. The numbers I use below come from a separate exercise with invented buffers and timing lists. You can reproduce the arithmetic without a board. The exercise leaves the physical cause of the observed latency increase open.

## What changed while the model stayed fixed?

A convenient output interface can hand an application a densely packed array. The reader takes the logical width, advances by that many elements and starts the next row. Somewhere in the path, the runtime may have had to make that representation convenient. I wanted to know whether the work involved in delivering the output was large enough to influence the full detection loop.

An alternative is to read the available output directly, respecting the layout the device provides. The application now has to know when that output is ready, how the rows are arranged and how long the storage remains valid. The input side also needs a reliable handoff so the device sees the intended values when execution begins.

In the board comparison, input synchronization and direct output access changed together. We held the compiled artifact fixed within each model comparison and kept the input sequence and execution arrangement comparable. The combined path improved unrestricted throughput. The experiment could not assign a share of that gain to the input change, the output change or an interaction between them.

We had already tried changing one boundary at a time on other detector variants. The new input handoff worked with the original output reader, and every integer output matched the reference. Binding native output buffers while leaving the standard input call in place did not work. The device run took about as long as usual, and the decoder returned as many boxes as the correct path. Neither figure exposed a problem. The raw integer codes did. They were all zero for every input and output we compared.

A zero code is different from a zero score. The class outputs used a negative zero point, so a zero code decoded to a positive score at every location. The decoder had enough candidates to fill its list to the limit, a limit the correct path also reached. A plausible box count was no longer enough to show that the buffers held valid outputs.

We dropped the output-only combination. Later trials qualified the input binding first and added direct output access on top of it. Because the output-only runs failed the payload check, we have no valid timing for that change by itself. The gain in the board comparison remains undivided. Why the codes stayed at zero in our setup is also unresolved.

## A row is wider than it looks

The simplest way I know to explain the risk of direct access is to draw a tiny buffer. In the synthetic exercise a row contains three useful bytes. Successive row starts are five bytes apart. The distance between those starts is the row stride. Two extra bytes after each row make the physical layout wider than the logical one.

The first row contains 3, 7 and 2. Two padding values, 90 and 91, follow. The next row contains 9, 4 and 1. A reader that advances by the logical width will happily return 90, 91 and 9 for the second row. Nothing about that particular mistake requires an access outside the buffer. Even a check that reads the entire first row will pass.

The direct reader in the exercise multiplies the row index by the stride and takes only the logical width from that position. It compares the result with the corresponding row of a packed reference. Change a padding byte and the logical comparison still passes. Change the last useful byte of the second frame and the comparison fails. I like having both tests because they define exactly which difference matters.

There is a more subtle mistake in the opposite direction. Comparing the full allocation byte for byte can report a difference even when all the values used by the decoder agree. Padding can contain values that have no meaning for the logical output. Equality needs a definition that follows the consumer of the data.

A real model adds more questions. Is the stride expressed in bytes or elements? Are channels contiguous, interleaved or grouped into blocks? Which scale and zero point belong to this output? Can the next request reuse the storage while the current decoder is still reading it? The small exercise handles one unsigned byte plane and assumes the bytes are ready. Its simplicity helps expose the indexing error.

## How much equality can we claim?

In the board work, the resulting detection files agreed between the paths on the evaluation collections that were checked. A more detailed comparison of integer outputs covered a limited set of inputs. I keep those results in separate sentences because final detections discard a great deal of information.

Consider two slightly different scores that both fall below a threshold. Neither reaches the list of detections. Agreement of the final lists tells us what happened under that decoder and those settings. The raw scores could still matter if we lower the threshold or change the way neighboring boxes compete. That is why I would save both logical tensor comparisons and final candidate decisions when qualifying a reader.

There is also a distinction between preserving a result and improving it. Identical detections on the same labelled images give the same inputs to the accuracy calculation. A shorter path to those detections gives us a timing result. Any claim about better detection quality would need its own comparison with reviewed labels, including a check for misses introduced elsewhere.

## Two clocks for the same detector

For unrestricted throughput, I keep work available and count completed detections in a defined interval. In the comparison that prompted this article, the work included handing over an image and getting through detection. A higher count means the pipeline sustained a higher completion rate under those conditions.

For scheduled latency, each frame has a release time. The clock starts there, even if the application has to wait before submitting the work. It stops when the detection is complete. For a given run, the 95th percentile describes a point near the slow end of those individual elapsed times. It says something that a count of completions in a window cannot tell me.

Imagine a queue with several requests in flight. A new result can arrive while the request behind it has already been waiting for a substantial part of its lifetime. The gap between completed results and the age of a result are different quantities. Taking the reciprocal of the completion rate gives a measure of spacing. It cannot recover the waiting history of any particular frame.

The lighter schedule raises a more interesting diagnostic question. With gaps between requests, the relative timing of a submission, a synchronization step and a display update can change. A wait that usually overlaps useful work might become visible to the caller. That is one explanation I would test by recording timestamps at each boundary. The aggregate measurements alone cannot establish that it happened.

## Reproduce the decision with two pairs

The host example has an open workload and two scheduled workloads called steady and sparse. Each comparison has a pair of runs in each execution order. The packed path goes first in the first pair and second in the next. This gives a simple check against always giving the same path the first turn. It leaves plenty of room for variation in a real system.

In the invented open workload, the packed reader completes 138 and 142 frames in separate four-second windows. Divide each count by four and average the rates. The result is 35 frames per second. The direct reader completes 150 and 154, giving 38 frames per second. That comparison stays the same whichever scheduled workload you ask the script to inspect.

Each scheduled run contains twenty synthetic frame times. Sort them and choose the nineteenth value, counting from one. That is the nearest rank convention for the 95th percentile of this short list. I calculate it separately for each run and then average the two percentiles for each path. Pooling the lists would answer a different question about the distribution across all frames.

On the steady schedule the packed percentiles are 51 and 53 milliseconds. The direct percentiles are 47 and 49. Their means are 52 and 48. On the sparse schedule the packed mean drops to 40 while the direct mean remains at 48. The same direct result that looked attractive against one reference is now eight milliseconds slower than the other.

The example requires equal logical output, a strict gain in open throughput and no increase in mean scheduled p95 for the selected load. Steady earns a review. Sparse keeps the packed reader. Try overriding the stride with three and the program refuses to compare timings at all. A parser reading padding as predictions has already failed the first condition. The test suite does the same with direct buffers full of zeros. Their timing records still look good, and the comparison never reaches them.

## What goes into the next model design?

I would bring an output layout sketch into the next architecture discussion. For each branch I want to see the logical shape, likely physical layout, data type, conversion steps and the work the decoder must finish before it can release the buffer. A design that saves computation inside the network can still leave the application with an expensive rearrangement at the boundary.

Then I would take the proposed layout back to the board. Compare it under matched schedules, repeat in both orders, account for dropped work and check that queues drain. Inspect the timing variation across runs before deciding what size of regression matters. A pair of short synthetic trials is enough to teach the calculation. It offers little assurance about a long-running camera application.

I would keep the packed reader as a reference and a fallback for schedules that have yet to be qualified. Direct access also leaves open how much data actually moves through memory and what happens to power consumption. Those questions need measurements of their own.

The result that stayed with me was the extra wait on the lighter schedule. It gave me a concrete requirement for the next output head. Show how a consumer reads it, verify what that consumer sees and time the decision at the rate the application will actually request it.

## Reproduce the example

[Path comparison](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/09-why-hardware-aware-design/src/compare_paths.py)

[Padded buffers](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/09-why-hardware-aware-design/fixtures/output.json)

[Paired runs](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/09-why-hardware-aware-design/fixtures/runs.json)

[Reader and timing tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/4f2c75ce8a77906ee18928dec66b19ccb139d130/09-why-hardware-aware-design/tests/test_compare_paths.py)

[Design decision](https://github.com/ahan-web/hardware-aware-ai-design/blob/4f2c75ce8a77906ee18928dec66b19ccb139d130/09-why-hardware-aware-design/ADR.md)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/09-why-hardware-aware-design/src/paths.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/09-why-hardware-aware-design/tests/test_paths.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/09-why-hardware-aware-design/src/compare_paths.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/09-why-hardware-aware-design/README.md#c11-host-exercise)
