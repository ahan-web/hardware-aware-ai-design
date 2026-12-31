# Can We Reduce Attention Without Losing Small Objects?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![Small-object AP and mean p95 latency for the control, narrowed attention and omission](cover.png)

*A faster detector lost too much accuracy on small objects. Deciding what to preserve changed how I planned the next training run.*

## What the timing table left out

One of the faster designs in our YOLO comparison was also one we ruled out. Removing the attention contribution at two places in the detector shortened the long end of the latency distribution under a tested load. For an engineer looking at a queue of frames on an RK3588, that is an attractive result. Then I put the small object scores beside the timings. The detector had given up enough quality to rule out the change.

There was a second surprise in the memory figures. One measure of allocated space went down while the memory attributed to a runtime context went up. Did the change also reduce traffic to external memory? We had no direct measurement of that traffic, so I left the question open for the next test.

Those are qualitative observations from a completed removal experiment. The investigation used an existing detector architecture and training tools, with changes to the blocks and comparisons on the RKNPU. My interest here is the decision that followed. Which part of attention might be worth keeping, and what would count as enough evidence to try a replacement?

## Why start with this block?

A timing breakdown can point to an expensive region of a graph. That gives me a place to intervene. I still need to know whether time in that region matters at the boundary a user cares about. A layer profile describes work in a particular execution arrangement. A frame can spend time waiting for other frames, passing through image processing, running on the device and waiting for the application to finish decoding.

For this question I start the latency clock when a frame is scheduled and stop it when the detection work is complete. A separate measurement can start when an image becomes available. Even with the same end point, those clocks answer different questions. I keep the origin in the column heading because a change in the waiting time before image processing can otherwise look like a change in model execution.

The attention operation offered a specific experiment. Think of each query as a location looking for relevant information. Keys help determine which locations matter to that query. Values supply the information to combine. With many locations, forming and applying the table of relationships can be expensive. An object that occupies very few locations might also benefit disproportionately from its surroundings. That last sentence is a hypothesis I wanted to test.

## What exactly did we remove?

A diagram with a rectangle labelled attention leaves out a useful distinction. The block can contain a path that carries the input forward, an attention contribution and a feed-forward network that transforms features at each location. Bypassing the entire rectangle changes several functions at once. Removing the attention contribution while retaining the other computation asks a narrower question.

The investigation separated those interventions and compared changes at individual positions with changes at both. I would draw the paths that remain connected before looking at a score. If a residual route survives in one run and disappears in another, a quality difference between them has more than one plausible explanation. Even the neighboring layers see a different distribution of inputs after a branch disappears.

The combined removal shortened latency under a tested load and reduced both overall average precision and average precision on small objects. Average precision summarizes precision and recall as detections are ranked by confidence. The small object calculation focuses on a size range that can be easy to overlook in an overall score. A change in either measure deserves investigation even if a particular operating threshold happens to give an appealing count.

There were also limits on what we could conclude from these trials. The export used as a diagnostic reference failed a stricter coordinate comparison with the original model. Whether the two could still be treated as equivalent for these tests remained undecided. A run under a more demanding operating condition stopped during warmup. The first issue limits which model comparison I can claim. The second leaves no main measurement interval for that load. Neither gap can be repaired by averaging the good runs.

## Give the original model two jobs

Our own control showed why one reference was not enough. We trained an unchanged copy of the model under the same budget as the candidates. On the main evaluation set its overall average precision rose, its average precision on small objects fell and it produced more false positives at the operating threshold. A candidate compared only with the starting checkpoint could have been blamed for a small object loss that also occurs without any structural change.

I keep a copy of the starting checkpoint as an anchor. That tells me how much of the starting capability survived. I also need an unchanged architecture trained under the same budget as the candidate. That control tells me how well the old design could have done with the same opportunity. Both comparisons belong in the record, particularly when the second round of training improves the control.

For each candidate I divide the parameters into groups. Some carry over with their surroundings essentially intact. Others keep their values but sit next to a changed operation. A third group has to learn from a fresh initialization. This inventory tells me what to restore when repeating a run and where to look if a new module appears to do very little.

For a fair first comparison I keep the data order, training budget and endpoint fixed. I also record the initial state for each architecture and the treatment of normalization statistics. A promising intermediate checkpoint makes a useful diagnostic. One unchanged model did score higher on the main evaluation set at an earlier checkpoint than at its registered endpoint. We reported the difference and kept the endpoint. Switching would have let the validation results choose the comparison after the fact.

## Two ways to keep some context

One follow-up design uses a local filter operating separately on each channel, followed by a projection that mixes channels. The filter can learn local patterns and the projection can combine them. This is an appealing way to put spatial information back into a block. It also creates coefficients that were absent from the original model. Those coefficients need an opportunity to learn before a poor score tells us much about the architecture.

Another design keeps the query positions while reducing the spatial resolution of the keys and values at one location in the network. Each query can still look beyond its immediate neighborhood. The information it can retrieve has been summarized over a coarser grid. A small feature could be diluted by that summary. Keeping the query grid intact gives me a concrete reason to test this approach, along with a specific failure to look for.

On paper, reducing the number of keys reduces the width of the relationship table. On a board, creating those keys may involve pooling, rearranging a tensor or moving work to the CPU. I would check where those operations execute and time the complete path again. A smaller matrix multiplication alone gives me no reliable multiplier for frame throughput.

At the time of this review, both follow-up designs had completed training under a common policy. The full board comparison was still outstanding, and a tailored training policy was under investigation. Neither design had earned adoption. The completed removal trials had already given us a reason for caution about tailoring. Every schedule we tried with lower learning rates on inherited layers finished behind the common policy in overall average precision. To assess a tailored policy for the new designs, I would restore the same initial state for the same structure, change the learning policy and compare against that structure under the common policy. Changing both the optimizer and its decay settings together would test the combination. I would leave attribution to another experiment.

## A small comparison you can audit

The accompanying exercise uses invented numbers throughout. The comparison script runs on a host and reads a registration file and a table of summaries. The names identify teaching cases. None of the values below describe the boards, checkpoints or follow-up candidates from the investigation.

In the example the anchor has 63 points of overall average precision and 46 on small objects. The equally trained control reaches 64 and 47. A candidate called narrow reaches 62 and 44. That costs one point overall and two on small objects against the starting model. Against the trained control the losses are two and three. Both descriptions are true, which is why I name the reference before quoting a difference.

The synthetic plan allows losses of two and three points against the anchor. For each load it also requires a lower mean of the run percentiles than the trained control achieves, an absolute latency ceiling, a minimum completion rate and separate memory limits. In the slower schedule the control has run percentiles of 70 and 72 milliseconds. Their mean is 71. Narrow records 61 and 63, giving 62.

Look at the two memory columns for that same comparison. Peak unique allocation drops from 45 to 42 MiB while context memory rises from 9 to 10 MiB. The categories may overlap. Adding them could count the same storage twice. In the example each has a separate ceiling, and the candidate stays within both. It earns a review under the toy rules.

Now select omit. The slower schedule improves further to 51 milliseconds, yet the quality losses against the anchor reach six and eleven points. The script reports both reasons for rejection. Try early and the comparison stops on an epoch mismatch. Try local and a stopped repeat leaves the result pending. The distinction matters to the next engineer. One design missed a requirement, another record needs correction and a third needs more evidence.

## What would change my decision?

For a real candidate I would first repeat the output checks against its own reference, including the decoded choices. Then I would compare detections on the same reviewed inputs, keep evaluation populations separate and examine uncertainty in the paired changes. I would inspect both misses and false alarms at the intended operating threshold. An apparent gain driven by a handful of related scenes deserves a closer look at how those scenes were sampled.

Finally I would repeat the scheduled tests and account for missed work, queues that fail to drain, display behavior and recovery. A candidate that finishes the easy load may still leave the harder one unresolved. The original removal experiment answered a useful question about what we could afford to lose. It left me with a better question for the next training run. Can a cheaper representation preserve enough information at the locations where the smallest objects get their evidence?

## Reproduce the example

[Comparison script](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/07-attention-ablation/src/compare_variants.py)

[Registered variants and budgets](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/07-attention-ablation/variants.yaml)

[Decision tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/07-attention-ablation/tests/test_compare_variants.py)

[Design decision](https://github.com/ahan-web/hardware-aware-ai-design/blob/4f2c75ce8a77906ee18928dec66b19ccb139d130/07-attention-ablation/ADR.md)

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/07-attention-ablation/src/ablation.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/07-attention-ablation/tests/test_ablation.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/07-attention-ablation/src/compare_variants.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/07-attention-ablation/README.md#c11-host-exercise)
