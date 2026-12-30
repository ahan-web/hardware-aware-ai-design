# How Board Measurements Change the Next Training Run

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](../README.md) · [ADR](ADR.md)

![Trace a miss, measure delay, revise the model and repeat training and replay](cover.png)

*A faster detector missed more small objects. Deciding what to train next meant tracing a prediction all the way from the input frame to the display.*

## The change I would keep on the comparison sheet

The faster model failed a test I cared about. Removing attention shortened the wait for a detection, but accuracy fell, especially on small objects. Even the memory results were mixed. Unique allocations took less space while the runtime context grew. We set that version aside and kept the comparison on the table for the next training run.

Which part of the operation could we afford to simplify while preserving the information a small object needs? The timing result gave us a reason to investigate that part of the graph. The accuracy result gave us a reason to keep some of its behavior. Neither told us which weights to reuse or how to train a replacement.

Before committing to that experiment, I wanted to rule out other ways a detection could disappear. A resize can change the pixels available to the detector. An output format can erase a score. A rule in the decoder can discard a second class before anyone gets to look at it. Each failure calls for a different intervention.

This series follows those decisions through work with YOLO on the RK3588 and its integrated RKNPU. The application investigations, conversion checks and architecture experiments came from separate comparisons. I built independent exercises so readers can inspect the reasoning without the original workloads. Every numerical example below comes from those synthetic exercises. You can run them with Python on a host computer.

## Keep the identity of the missing object

Imagine that a reviewed frame contains an object of class B. The final list has an A in the right neighborhood. My first question is whether the detector ever gave B a plausible score. If the application saved only the winning label, the most useful piece of evidence may already be gone.

In the opening exercise, a single location has scores of 0.88 for A and 0.84 for B. Both clear a cutoff of 0.60. The first policy keeps the highest score at each location. When the threshold check runs, there is no B left to compare. Lowering the cutoff would be an easy change to ship and a frustrating one to explain after another miss.

The input file gives the location ID, both scores and the padded coordinates. Match that ID to the replay output to see the restored box and the reason a label was discarded. A second policy lets both labels through to suppression within each class. B now matches the reviewed object. An unmatched A remains at that same location. Even this tiny example gives me a reason to record the cost of a recovery alongside the object I got back.

A useful application review includes a few of these short histories. Keep one for a recovery, one for a new miss and one for a prediction the reviewers have yet to classify. The last group tells me where another round of annotation could change the comparison.

## Make the training comparison worth repeating

While reviewing earlier training records, I found overlap between material used for fitting and material used to judge the result. That changed the weight I gave the scores in the training logs. A replay on fixed inputs could still help diagnose differences. Establishing how well either model would generalize required a separate look at where those inputs came from.

A crop can have a new filename and still show the same scene. Group related frames and derivatives before splitting the data, preserve the original identifiers and check what was reviewed for each class. A frame with no B annotations might be a carefully checked negative. It might also be a frame where nobody was asked to look for B.

The training exercise makes this distinction visible with generated tiles and a small logistic regression classifier. Replace two B tiles in the training set with A tiles and repeat the fit from the same initialization. At the chosen cutoff A gains two correct detections and B loses one. The ranking measure for A, average precision, stays the same to the precision shown.

The little classifier learns to score fixed windows. A YOLO training run also has to learn where objects are. The comparison method carries over to that run. The toy scores tell us nothing about its accuracy. Freeze the evaluation frames, training budget and checkpoint selection rule. Ask which objects moved across the operating threshold and how the full ranking changed for each class.

## Check what survived the export

There is a gap between the checkpoint selected for evaluation and the graph that reaches a converter. In an earlier reconstruction, the learned arrays looked reassuring while an activation differed from the saved structure. The operation carried no learned weights of its own. Comparing the arrays alone gave it a free pass.

The floating point exercise lets you change that operation while holding the weights fixed. A second case changes only the grouping of arithmetic. The score difference fits inside the numerical tolerance, yet two overlapping candidates exchange places in the ranking. The candidate visited first gets to suppress the other. That makes the order of the surviving IDs part of the export check.

Once the floating reference is credible, I can ask what precision did to it. In the integer exercise, a coordinate of 364 survives a round trip exactly. A probability of 0.87 beside it comes back as zero. Both fields share a step size of four. Even the strongest possible probability falls short of half a step.

Separate scales preserve the decisions on those example rows. In earlier device work there was also a case where moving selected operations to the CPU restored scores on a diagnostic input. That called for a comparison of intermediate values around the changed boundary. A visible symptom at the final output can originate well upstream of the buffer the application reads.

## Ask how long the image waited

Once I can account for the predictions, I want to know how old the image was when its result became useful. A camera pipeline can be accepting a new frame while the previous one is still being processed. A completion counter collapses all those overlapping histories into one number.

The timing exercise records thirty reservations and thirty completions inside a two-second window. Only twenty-nine IDs appear in both sets. One job started earlier and another finishes during the drain. In a separate replay a frame takes 186 milliseconds against a deadline of 145. The average remains fifteen frames per second and even the reported 95th percentile stays put.

That is the kind of example I want in front of me when deciding where to start a timer. Starting at fetch hides time already spent waiting for the application. Stopping at the end of postprocessing leaves out the display path. In a remote viewing setup, a local display record still leaves the question of reception open. Matching IDs across the two ends helps answer it.

A comparison of preprocessing paths on hardware made the connection back to accuracy especially clear. A direct image processing path shortened preparation, and the resulting pixels also differed. Before crediting a later model change with a recovery, I would replay the same source frames through both transforms and check the small objects again.

## Find the memory that actually moved

I expected to get more out of fast memory by putting frequently reused tensors there. The important comparison came after checking the mappings. At the same allocation size, the alternative placement failed to establish an extra throughput benefit over the simpler placement. That left the simpler policy as a useful control.

The memory exercise shows why I start with allocation identities. A view can describe part of an existing buffer. Counting it adds to the logical tensor total without requiring new storage. A different buffer can already occupy space before the first tensor that needs it appears on the graph. The two effects pull the accounting in opposite directions.

A record of when storage exists leaves the number of transfers open. I would need an observation that identifies which traffic was counted and over what interval. Without it, I can still compare allocations and elapsed time. Designing the next block around an assumed bandwidth bottleneck would be a gamble.

## Give the next candidate a fair test

Back at the attention experiment, I would keep the starting checkpoint as a reference for the capability I want to preserve. I would also train an unchanged copy with the candidate's budget. That second comparison helps answer how much of the movement could come from another round of training alone.

One candidate could keep the original projections and reduce the number of spatial positions used for keys and values. Another could introduce local filters with new coefficients. The first raises questions about lost context and the cost of reshaping data. The second raises a training question. How much opportunity will the new filters get to learn alongside inherited weights?

The seventh exercise uses invented summaries to show how I would review the evidence. The fast omission case loses too much quality. An interrupted trial remains pending. A candidate that clears the example limits earns another review. The hardware design choice remains open. I want independent checks of small-object errors, matched outputs and repeated timing under the intended workloads before making it.

## Two ways to use the series on an existing application

For a missing object, start with the application review in part eight. Hold the decoded candidates fixed and change one selection rule at a time. A runner-up can disappear at its own location or lose to another class during overlap suppression. Recording the first exclusion tells you which switch to try next and which upstream evidence to request if the candidate never arrived.

For a timing problem, start with the input and output comparison in part nine. Check that both readers return the same logical bytes even when rows have padding. Then compare an unrestricted loop with the actual arrival schedules. In the example, direct access improves open throughput while the scheduled latency gets worse at the lighter load.

That last result changes what I would put in a training proposal. Along with the proposed block and its initialization, I would specify the output layout, the workloads that matter and the objects whose loss would rule out the change. If the evidence points to a reader or a queue, I can fix that first. When the next training run really is warranted, I know which failure it has to address.

## Explore the eleven exercises

1. [Where Did the Detection Disappear?](../01-detection-baseline/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/01-detection-baseline)
2. [Did Retraining Improve Both Classes?](../02-yolo-training-audit/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/02-yolo-training-audit)
3. [Can Identical Weights Produce Different Detections?](../03-fp32-parity/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/03-fp32-parity)
4. [Why Did INT8 Erase the Scores?](../04-rknn-output-contract/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/04-rknn-output-contract)
5. [Can 15 FPS Still Miss a Deadline?](../05-frame-timeline/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/05-frame-timeline)
6. [Which Memory Cost Did We Actually Reduce?](../06-memory-evidence/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/06-memory-evidence)
7. [Can We Reduce Attention Without Losing Small Objects?](../07-attention-ablation/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/07-attention-ablation)
8. [Five Checks Before I Blame a YOLO Model for Missed Detections](../08-yolo-integration-mistakes/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/08-yolo-integration-mistakes)
9. [Why Better Throughput Made Me Recheck Latency on the RK3588](../09-why-hardware-aware-design/ARTICLE.md) · [Exercise folder](https://github.com/ahan-web/rk3588-hardware-aware-detection/tree/230543908d9ec8d9e81313ef7852b32047ad1ee3/09-why-hardware-aware-design)
10. [Did Fusion Remove the Write?](../10-layout-and-fusion/ARTICLE.md) · [Exercise folder](../10-layout-and-fusion/)
11. [From a Hot Stage to a Repeatable Design Decision](../11-profile-to-replay/ARTICLE.md) · [Exercise folder](../11-profile-to-replay/)
