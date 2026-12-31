# Did Fusion Remove the Write?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md) · [ADR](ADR.md)

![The same mixer label hides six temporary writes in one path and zero in the other](cover.png)

*Two execution plans can give the same answer under the same operation name. Follow one pair of values through the consumer to find out which plan still fills a temporary array.*

## A blank space in the profile

Suppose a detector has two feature planes at the same resolution. A small mixing block takes one value from each plane at every position. In the first build, a profile shows a packing step followed by the mixer. In the next build, only the mixer appears. The output passes a spot check. Someone preparing the next memory budget asks whether it is safe to cross out the temporary array.

That question is surprisingly hard to answer from the two profiles alone. The mixer could read both planes directly. It could also fill a private array in exactly the order the old packing step used. A third possibility is that the producer has started writing pairs and a different consumer now has to take them apart. Each explanation suggests a different change to the budget.

I would begin by asking for the smallest example in which those explanations make different predictions. The host exercise here gives the first two paths the same label on purpose. You can read every line of both implementations, then hide one observation and see how much of the conclusion survives. All the data and labels are invented. The exercise makes no prediction about a particular compiler.

## Which two numbers belong together?

Call the planes A and B. The first holds 2, 7 and 4. The second holds 9, 1 and 6. Think of the three positions as neighboring sites along one row. At the left edge the mixer needs 2 and 9. In the middle it needs 7 and 1. At the right edge it needs 4 and 6.

For each pair, double the value from A and add the value from B. The first output is thirteen. The middle one is fifteen and the last is fourteen. The unequal weights give the channels different jobs. If a reader reverses the first pair, the result jumps from thirteen to twenty. A simple sum would let that reversal through.

There are two equally valid ways to hand these values to the mixer. Give it the start of each plane and let it take the same index from both. Or give it a single sequence in which the index advances by two between sites. In the second representation the sequence must read 2, 9, 7, 1, 4, 6. The distinction becomes important when an interface promises adjacent pairs and the producer still supplies planes.

A useful review question is to ask where the second value at the first site comes from. Can the reader name the address calculation that leads to nine? If the answer is simply that both layouts contain six elements in total, there is still a missing piece of the contract.

## Make a bad reader look good

The deliberately faulty `wrong` path copies the first plane followed by the second into a flat list. It then reads neighboring elements as pairs. The first two values are now 2 and 7. The next pair crosses the channel boundary and combines 4 with 9. The final pair contains 1 and 6. The outputs are eleven, seventeen and eight.

Try the same mistake on a plane with just one site. With a single value from each channel, concatenation happens to produce the required order. Filling both planes with the same constant also hides the fault. A test built around a convenient input can therefore pass even when the reader has no way to find the matching channel at the next site.

For a larger experiment I would place distinct markers at the last valid column of one row and the first column of the next. Give the padding a recognizable value that never belongs in the calculation. Change one marker at a time and predict which outputs should move. If a marker changes two sites, investigate the stride before trying to explain the duration of the operation.

This is also a reason to retain intermediate output comparisons during diagnosis. A later threshold could send two different scores to the same final decision. Matching detections alone would then miss a layout error that happens to fall on the harmless side of that threshold for the current image.

## Count one kind of write

Run the `split` case first. The producer has already supplied the planes. For each site the packer appends one element from A and one from B to a fresh list. The mixer steps through that list in pairs and builds the output. Three sites with two appends each give six elements written into the temporary list.

The count has a particularly narrow definition. The list starts empty, receives only appends and stays intact until the count is taken. Its final length therefore tells us how many elements went into it. That trick would fail for a circular buffer that overwrites the same slot or a scratch array allocated once and filled many times. In those cases I would count the assignments as they occur.

Now run the `staged` case. The exercise reports only the mixer. Open the source and look at the condition that selects the packing loop. Both modes take the same branch. The six writes survive the change in reporting. The profile lists fewer operations, yet the full temporary array remains.

Switch to `direct` access. The mixer evaluates the expression by indexing the two planes for each site. It creates the same output without building the array of pairs. Under our definition the count drops to zero. The program still reads the planes, builds a reference for comparison and writes its result. Even in this small example a claim that all writes disappeared would be wrong.

## Take away the observation

The `opaque` case runs the staged implementation and deliberately withholds the count. You know how it works because you have the source. Imagine receiving only the operation label and the final values. Both match the direct case exactly. What answer could a reviewer justify from that report alone?

The program prints an unknown count and exits with a distinct status. A script collecting the runs can preserve that state instead of replacing a missing field with a numeric default. This matters when the next step is a ranking. If the default were zero, the least observable implementation would tie the best observed one on this measure.

A useful request at this point would be a record of writes to the region holding the packed pairs over a specified interval. A storage allocation record could help identify the region. By itself it would leave open whether the mixer filled it once, reused it for every tile or skipped it on this input. The lifetime accounting in the sixth exercise answers a related question about capacity.

There is another limit even with a complete count. A logical element written by this Python example has no defined transfer size on a target device. The size of a temporary array, the number of assignments into it and traffic across a particular memory interface each need their own unit and observation method.

## Put the producer back into the test

Suppose a small standalone mixer looks promising. I would next restore the producer and every immediate reader of its output. Draw the two planes once and mark the order each reader expects. One branch might consume pairs while a second samples only the first channel. Packing upstream could simplify the first reader and make the second walk a longer stride.

Work through the addresses on paper before assigning a cost. With tightly packed pairs, the first channel occupies offsets zero, two and four in units of elements. In a separate plane its offsets are zero, one and two from that plane's base. The second reader still asks for three values. The longer stride alone tells us very little about elapsed time. If the reader accepts only a dense plane, however, someone has to supply it. I would ask for a diagram showing the source of that plane and the last point at which the original representation remains valid.

There is a simple control for that extra branch. Keep the mixer unchanged and repeat the diagnostic comparison with the second reader attached and detached. Mark the detached build as a different graph. If the apparent saving vanishes when the branch returns, inspect where the two paths first share data. The result gives you a place to look without assigning the whole difference to a copy.

Compare the original region and the proposed region with the same input values, channel count, precision and consumers. Save the build settings and identify which part of the execution report covers the region. Check the result of each branch against its own reference. A comparison that ends at the first reader cannot tell you what the second reader paid.

For timing, separate a diagnostic run that exposes intermediate values from a run that keeps the ordinary output interface. Asking for an extra output can itself require the implementation to preserve a value. If adding that output changes the plan, record the difference and keep the diagnostic timing out of the ordinary comparison.

A separate device trial shows why a few entries in a profile are only a starting point. Distributing one projection across several branches brought the time listed for Add, Split and Concat under our target. The compiled plan also gained convolutions with additions folded into them, and its reported internal buffer grew. The total time in the profile did not improve. We dropped the rewrite.

Then measure the full path under the intended arrival pattern. The ninth exercise asks how an application should read an existing output. Here the question sits earlier in the graph. Has either side of the internal boundary changed its work, and does that change still matter by the time a decision reaches the application?

## What would change the memory budget?

For the supplied direct reader I would remove one entry from a diagram of explicit temporary arrays. I can point to the expression that consumes the two planes, reproduce the results and explain why no packed list is needed. I would leave the output array in place. For the staged reader I would keep both entries even though the profile has room for just one name.

For a compiled implementation I would keep separate notes on what the graph requests, what the execution report groups together and what the storage observations establish. If a region gets faster but the temporary writes remain unknown, the timing result can still guide a trial. It just leaves the proposed explanation open.

The most interesting result might be a direct reader that saves the array and takes longer. That would prompt a comparison of access order, repeated reads and work in the neighboring branch. I would keep the simple packed reader available for that comparison. An implementation with a clear contract makes a useful control regardless of its speed.

The next time a packing row disappears, start with the second value of the first pair. Establish how it got there, whether any other reader still needs it and what observation would reveal an extra write. Those answers determine how much of the old memory budget you can safely retire.

## Reproduce the exercise

[Source](src/trace_layout.py)

[Synthetic input](fixtures/planes.json)

[Unit tests](tests/test_trace_layout.py)

[Design decision](ADR.md)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/10-layout-and-fusion/src/layout.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/10-layout-and-fusion/tests/test_layout.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/10-layout-and-fusion/src/trace_layout.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/10-layout-and-fusion/README.md#c11-host-exercise)
