# Which Memory Cost Did We Actually Reduce?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![The same 384 bytes of fast memory hold either block A or block C](cover.png)

*An extra view raises the tensor total without allocating a byte. A buffer waiting for its first use does the opposite. Both matter when choosing what belongs in fast memory.*

## Draw the lifetimes first

At step two of a small graph, three tensors are alive. One holds 320 bytes, another holds 160 and a third holds 256. Add them and you get 736 bytes. Ask the allocator how much capacity backs those tensors and the answer is 640. Advance one step and the allocator has 1024 bytes mapped, even though the list of live tensors has stayed exactly the same.

I built this example after looking at memory placement in YOLO execution on the RK3588. The practical question was whether putting frequently reused data in SRAM would help more than placing an early part of the workload there. It sounded reasonable to start with the data that had the most opportunities for reuse. The difficulty was deciding what evidence would show that the change had helped.

The numbers in this article belong to a synthetic graph and a separate table of invented mappings. You can trace every byte on paper. The device work that motivated it involved real placement checks and timing comparisons. I will keep those observations separate, because the little graph has no record of a single memory transaction.

Start with a horizontal line for each tensor. The input appears at step zero and remains available through step three. A view of the input appears at step one and ends with it. A bridge tensor lives from step two through step five. The last tensor, called the tail, starts at step four and has its final use at step six.

I include the final use in each interval. If an operation needs the input at step three, releasing its storage at the start of that step would leave the operation without its data. A lifetime chart that gets this boundary wrong can suggest a perfectly tidy reuse plan that would overwrite a value while a consumer still needs it.

## Put allocation IDs underneath the graph

Write the letter A under both the input and its view. The view describes the first 160 bytes of the input. It has a shape and lifetime of its own, and it shares storage with the larger tensor. The bridge uses block B. The tail will use block C. Each letter identifies one allocation for its entire lifetime in this exercise.

Now look up the capacities. A has room for 384 bytes and B has room for 256. At step two, the live tensors refer to those two blocks. Counting each block once gives 640 bytes of capacity. The view contributes to the logical total because another tensor is available to the graph. It adds nothing to the allocator's bill at that moment.

There is another subtlety in the 640. The input describes only 320 bytes of A. Counting the whole block includes the spare capacity. If I wanted the size of the union of the actual byte ranges described by the tensors, I would need to account for offsets and overlaps. With these simple views the union at step two covers 576 bytes. That answers yet another question.

A useful experiment is to remove the view from the graph table and leave the allocation table alone. At step two the logical sum falls to 576. Across the entire run the new logical peak occurs later, when the bridge and the 352-byte tail overlap. Their sum is 608. The peak capacity of blocks backing live tensors remains 640. The test checks both results.

This is why I like to keep the time of a peak close to the number itself. Two maximum values can come from different steps. Subtracting one maximum from another can suggest a saving that never existed at any particular instant. For a decision about fitting the next operation into memory, I would inspect the simultaneous demands at that operation.

## A buffer can arrive early

The allocation table has its own clock in graph steps. Block A begins at zero and is released at four. B begins at one and is released at seven. C begins at three and is released at eight. Release marks the first step when the block is gone. That convention lets one block leave at the instant another arrives without counting both.

At step three, A still supports its final consumers. B is holding the bridge. C already occupies 384 bytes even though the tail will only appear at step four. All three capacities count toward the allocation peak. Adding 384, 256 and 384 gives 1024 bytes. A chart drawn entirely from tensor lifetimes would have missed that overlap.

One test moves the beginning of C to step four. A has just been released, so the peak allocation falls to 640. The tensor lifetimes stay fixed. In the synthetic schedule that is enough to demonstrate a possible saving. Whether a runtime can safely postpone an allocation is a separate engineering question. It might need that space early for a producer, a copy or work already submitted asynchronously.

I would check the producer and consumer dependencies before proposing a change. On a concurrent system, the last reference in a host program can occur well before the device finishes reading a buffer. A graph step is useful for reasoning about order. Turning it into a safe release point requires completion evidence from the execution path that actually owns the storage.

## Keep a reservation separate from a mapping

Suppose a configuration reserves a region of fast memory. The available pool looks smaller, the switch is enabled and the application starts normally. Which tensor actually landed in that region? I would want an allocation identity and a mapping that connects the region to a live buffer. I would also want to see what happens when the application lets go of it.

The synthetic allocation table includes a case where A has only a reservation record. The checker stops with an incomplete result. It cannot confirm that the input occupied fast memory. Assigning a measured occupancy of zero would also go too far. The reservation tells us that capacity was set aside, and the evidence ends there.

A missing link deserves similar treatment. Remove the record for C and the graph still describes a tail tensor with a plausible size and lifetime. Guessing that it used ordinary memory would produce a complete-looking table built on an assumption. The checker names the missing allocation so the person collecting the trace knows which observation to recover.

A duplicate record presents a different problem. If A appears twice as an independent allocation with the same identity, a simple sum will charge the graph for two blocks. The example rejects that contradiction. A legitimate pair of tensor views belongs in the graph table and points to a single allocation record. The distinction is visible even before we calculate the peak.

On a device I would repeat the transition between disabled and enabled configurations, check actual occupancy during execution and verify release afterwards. I would also compare the outputs on the same input. An apparent speedup deserves little confidence if the execution path silently skipped work or if the previous run left storage occupied.

An early device trial failed the output comparison. Duplicating an execution context reduced the reported buffers, and the outputs were wrong. We left it out of the results and shared the weights explicitly instead. The outputs were then compared again with several contexts running at once.

## Ask two placement questions

The first comparison I want is between fast memory disabled and an ordinary early placement. That measures the effect of enabling the feature with a specific policy. The second comparison holds the amount of fast storage fixed and changes what occupies it. That isolates the placement question much better than comparing a carefully chosen layout directly with the disabled case.

In the exercise the early case assigns A to fast storage. The late case assigns C. Each block occupies 384 bytes and the overall allocation peak stays at 1024. Their residence intervals differ. The fixture makes no claim that the later block gets more reuse. You would need access information to choose a reuse policy, and the table contains only lifetimes and capacities.

In the earlier hardware investigation, the comparison went further. A reuse-oriented placement was checked against an early placement at equal capacity, with mappings and outputs examined. The timing comparison did not establish an additional throughput benefit from giving priority to reuse. A static count of later consumers showed only a modest difference between the two placements, because the early region already held heavily reused data. The count cannot explain the timing. It does show that the two policies were closer on this measure than their names suggest. The simpler placement stayed useful as a control for the next experiment.

There are several ways the original intuition could fail. A frequently referenced tensor might already be served by a cache. Its accesses might overlap computation that determines the finish time. Moving it could displace something less frequently read whose access sits directly on the critical path. These are hypotheses I would use to choose the next measurements. The placement result alone cannot tell them apart.

## Leave the traffic column open

A lifetime tells me when a value must remain available. It says very little about how often the value crosses a memory interface. Imagine two consumers reading the same region. One implementation might retain the data locally between reads. Another might fetch it again. The graph and allocation tables could look identical in both cases.

For that reason the host program prints an unavailable value for transferred bytes in every successful case. To estimate bandwidth from a measurement I would need a counter with a known unit, an observation interval and a clear account of which clients contribute. A whole-system utilization reading can change when the display or CPU workload changes. It cannot identify the detector's share by itself.

For the next board comparison I would preserve the model, input sequence, concurrency and timing boundaries, then repeat the disabled, early and alternative placements. I would keep the allocation records alongside the timing samples and record any changes to the working set. A different model or a different number of simultaneous requests could make the same policy behave differently.

When I review a proposed memory saving now, I ask for the step where it occurs and the allocation ID that disappears or moves. Sometimes the answer is a new view of existing data. Sometimes a block really is released sooner. Sometimes the same capacity has moved to a different pool. Each is a useful finding when it leads to the right next experiment.

## Reproduce the example

[Python source](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/06-memory-evidence/src/tensor_lifetime.py)

[Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/06-memory-evidence/tests/test_lifetime.py)

[Decision record](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/06-memory-evidence/ADR.md)

[Synthetic input](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/06-memory-evidence/fixtures/profile.csv)

[Allocation records](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/06-memory-evidence/fixtures/allocations.csv)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/06-memory-evidence/src/lifetime.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/06-memory-evidence/tests/test_lifetime.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/06-memory-evidence/src/tensor_lifetime.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/06-memory-evidence/README.md#c11-host-exercise)
