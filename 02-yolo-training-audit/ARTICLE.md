# Did Retraining Improve Both Classes?

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md)

![Class A gains two hits at unchanged AP. Class B loses one hit and its AP falls.](cover.png)

*Two extra hits for one class, one lost hit for another, and a ranking metric that barely tells the story of the first change.*

The most interesting line in my training comparison was the one where the score stayed exactly the same. Average precision for class A came out to 0.883333 in both runs. At the threshold I had chosen for the exercise, the second fit found five of the six reviewed A boxes. The first found three. Meanwhile class B lost a detection.

I got those numbers from a small CPU experiment with synthetic shapes. The model has two linear classifiers and fixed windows. It makes the calculation short enough to check by hand. The reason I wanted that calculation came from an earlier review of YOLO training runs, where even deciding which scores belonged in a comparison took some investigation.

## A training summary can answer the wrong question

When I followed the training records back to their input lists, I found overlap between training and validation paths. In another mixture, material intended for validation had also gone into training. A validation curve could still help trace how optimization progressed. I could no longer use it as evidence of performance on unseen scenes.

There was a second problem with comparing the runs. A checkpoint in an experiment directory tells me which weights I can evaluate today. Establishing which model an application actually ran takes a separate chain of evidence. I kept those claims apart and treated the available models as candidates for a diagnostic comparison.

We could still run them on the same images, pair the predictions and examine errors by class. That comparison gave different impressions depending on whether we looked at ranking or the decisions at a particular cutoff. The available review coverage also limited what we could say about unmatched predictions. Without a complete review for the relevant class, an apparent false positive might be an unlabeled object.

I would have liked to attribute the difference directly to retraining. The evidence left other explanations open, including export differences and uncertainty about whether every diagnostic image was independent of every training source. The practical outcome was a list of controls to put in place before the next experiment. The exercise below implements a small version of those controls with a new dataset.

## Split the scene before making its derivatives

Imagine saving an image, cropping the left side and giving the crop a new name. A check for repeated filenames will pass even if the original goes into training and the crop goes into evaluation. The two images can share exactly the visual evidence the model needs to recognize the object.

I use three identifiers in the exercise. A frame ID names the individual example. A source ID ties derivatives to their original. A scene ID groups related originals that could share the same setup or background. A frame must appear once, and a source or scene must belong to only one split. Several derivatives may live together on the same side.

The supplied split is called tiles-v1. It assigns eight frames to training and ten to evaluation. Each frame contains a left tile and a right tile. A plus sign represents A, crossing diagonals represent B and a dot in the recipe starts a tile with no shape. The renderer draws each pattern on a five by five binary grid and flips a specified number of bits at seeded positions.

This setup lets me break one rule at a time. The scene fault gives an evaluation frame the scene identifier of a training frame while keeping its own frame and source IDs. The audit stops before any fitting. A second fault reuses a source under a different scene. That fails independently. These checks rely on whoever assigned the identifiers. A missing link between related originals can still defeat them.

## Count the review decisions

The renderer knows which shapes it drew. I deliberately withhold some of that information from the evaluator to test the treatment of incomplete annotations. Frame v8 has no A review. Frame v7 has no B review. Each class therefore gets nine reviewed frames, with six positive boxes per class. The two sets of nine differ by one frame on each side.

On v7 I can score the A prediction and its target. I drop every B prediction on that frame from the B ranking along with any B label. Keeping the predictions while removing only the labels would manufacture false positives. Dropping the entire frame for both classes would waste a valid A review.

A reviewed empty tile is valuable in its own right. Consider the left tile of v4. It started blank and picked up noise during rendering. Both fitted models assign it an A score above the operating cutoff. That is a real false positive within the rules of this exercise. The right tile contains B, which leads to a separate and more interesting change later.

Training uses complete review for both classes. I reject an incomplete training entry because this particular learner treats absence as a negative target. A more elaborate training pipeline could mask individual losses. That would introduce another variable to verify before comparing the two mixtures.

## Retrain from the same starting point

For each window the classifier reads twenty-five binary pixels and a constant input for the bias. Each class has its own vector of weights. A dot product followed by a sigmoid gives the score. The training step takes the difference between the binary target and that score, multiplies by the learning rate and adjusts the weights attached to active inputs.

I initialized both fits from seed 731 and used a learning rate of 0.08. Each epoch shuffles the same eight frame positions and visits the left window before the right. Seven epochs give 112 window updates per fit. Each update touches both class vectors. I compared the final states and kept the untrained state in the report so that the starting point was visible.

The second fit changes two training windows. I replace the left B in u7 and u8 with A, render the corresponding targets and keep the positions of the noise flips fixed. The replacement gives A more examples at the expense of B. Starting again from the same initialization keeps the total training budget equal. Continuing from the first model would have given the second model extra optimization steps as well as different examples.

Before training, neither class has a score high enough to pass the fixed cutoff of 0.65. Both classes miss all six reviewed targets. Their average precision values are already above zero because the initial weights still put the proposals in an order. A ranking can exist even when the application would display nothing.

## Check the arithmetic behind the unchanged score

Each fit sees the same evaluation windows, and the evaluator checks the ordered frame IDs before comparing results. Reversing the second list produces an error. On real data I would also bind those IDs to image content and the exact preprocessing recipe, since the same filename can survive a change of pixels.

For each reviewed class I sort the scores from highest to lowest. A prediction can match one unused truth of that class in its own frame if intersection over union reaches one half. Here the windows occupy fixed, disjoint tiles, so the geometry is deliberately easy. The exercise isolates classification and ranking. There is no learned box regression.

At every correct match I record the fraction of predictions so far that were correct. Adding those fractions and dividing by the number of reviewed truths gives the non-interpolated average precision used here. The first three A predictions are correct in both fits. The fourth is the noisy blank on v4. The remaining hits arrive at ranks five, six and nine.

That gives three perfect precision terms followed by four fifths, five sixths and six ninths. Divide their sum by six and the result rounds to 0.883333. Both fits earn the same value because the hits occupy the same ranks. The operating threshold cuts those lists in different places.

On v5 the right A window moves from 0.571278 to 0.667534. On v7 the left A window moves from 0.629378 to 0.725813. Both cross 0.65. The higher scoring false positive on v4 stays above the cutoff. Class A therefore moves from three hits, one false positive and three misses to five hits, one false positive and one miss.

## The price shows up in the other class

Return to the right tile on v4. Its B score falls from 0.715962 to 0.595970. The second fit loses that hit. Across the reviewed frames, B goes from four hits to three and from two misses to three. Neither fit produces a B false positive at the operating point. Lower down the list, incorrect proposals move ahead of additional truths. B average precision drops from 0.944444 to 0.885714.

I would keep the original fit as a control. The next hypothesis I would test is whether retaining the difficult B examples while varying the noise around A can recover those A hits without giving up v4. That needs a fresh comparison with the same budget and a separate evaluation set once these examples start influencing the design. I have already used their errors to propose the next change.

A repeat with the same seed reproduced the numbers here. It checks my implementation and my record of the experiment. Six positives per class and a single seed give very little information about variation across new scenes or training runs.

## What carries over to YOLO

For a detector I would freeze the source groups and review masks before exporting the dataset in the trainer's format. I would inspect decoded labels, record the starting checkpoint and architecture, and capture the actual sample order, augmentations, update count and final checkpoint. The small recipe in this exercise belongs to the proxy. A YOLO trainer needs its own configuration and an independent check of how it reads the data.

Before measuring an RK3588 deployment, I would compare the exported model with its training reference on identical inputs. Only after that check would I interpret paired detection errors as evidence about the training change. A different activation can alter the comparison even when every learned weight appears to match. That possibility deserves its own test.

When I read a claim that retraining improved a detector, I now look first for the list of excluded examples and the changed decisions on the same frames. Here, two recovered A windows and a lost B window tell me exactly what I would investigate next.

## Reproduce the exercise

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/02-yolo-training-audit/src/paired_eval.py

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/02-yolo-training-audit/src/check_split.py

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/02-yolo-training-audit/tests/test_audit.py

https://github.com/ahan-web/hardware-aware-ai-design/blob/230543908d9ec8d9e81313ef7852b32047ad1ee3/02-yolo-training-audit/ADR.md

## Source Code & Tests

[C11 Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/02-yolo-training-audit/src/tiles.c)

[C11 Unit Tests](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/02-yolo-training-audit/tests/test_tiles.c)

[Python Reference Implementation](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/02-yolo-training-audit/src/paired_eval.py) · [Data Split Check](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/02-yolo-training-audit/src/check_split.py)

[Build & Run Instructions](https://github.com/ahan-web/hardware-aware-ai-design/blob/d6df4c4842c6eaac6aeaa99ef45ff00ab482e0c4/02-yolo-training-audit/README.md#c11-host-exercise)
