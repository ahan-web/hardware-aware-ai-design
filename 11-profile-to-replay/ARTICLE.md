# From a Hot Stage to a Repeatable Design Decision

[English](ARTICLE.md) · [한국어](ARTICLE.ko.md) · [README](README.md) · [ADR](ADR.md)

![Four replay pairs meet both limits, but one edit breaks a frame deadline despite a net saving](cover.png)

*A profile can tell you where to spend the next afternoon. A replay plan tells you what evidence would justify spending another week on the change.*

## One tick on the last frame

Take the final row of the sample replay. A replacement implementation finishes a frame in fourteen ticks, exactly on the deadline. Edit that one number to fifteen. The replacement still saves time across the pair of frames. Should it go forward?

For the detector in this exercise the answer is no. A consumer needs every result within fourteen ticks of each frame’s scheduled arrival. There is also a minimum saving that would justify maintaining another implementation. The edited run breaks both conditions. In a second example we can make the first frame fast enough to recover the required saving. The late frame still disqualifies the change.

These are invented ticks and a deliberately small set of inputs. The point of starting at the last row is that the most expensive part of a development profile cannot tell you which acceptance criteria to set. Someone has to work backward from the consumer, choose the rules and write them down while the outcome is still unknown.

## Start with a profile that has a boundary

Imagine a serial path with preparation, mixing and selection. On a development input they take three, eight and two ticks respectively. The example allows a change to a stage with the largest observed cost. Mixing gets the first trial. If two stages tie, either is eligible. The choice spends a limited engineering budget on a plausible source of delay.

For the real profiling session I would first identify the event that starts the clock and the event that makes a result usable. An application may wait for an input slot before any of the three stages runs. It may also wait for a previous result to leave a queue. A timer around the mixer alone would exclude both waits.

I would preserve an ordinary run and collect a separate diagnostic breakdown. For each interval I want to know which frame owns it, whether it overlaps another interval and whether instrumentation forced a wait. A serial example lets us add stage durations. Once work overlaps, shortening the longest recorded operation may leave the completion time unchanged. In that situation I would trace the chain of dependencies that actually held up the result.

Even for a serial path the shape of the input matters. A busy scene could move the largest cost into selection. Keep the inputs used to generate the hypothesis separate from the ones that will challenge it. Otherwise the team can spend weeks learning how to make a single convenient frame cheaper.

## Name the change before opening the replay

Suppose the mixer can read two channels in place instead of receiving a packed temporary array. The tenth exercise gives a small implementation of that idea. Here it serves as a possible intervention. The review program reads prepared observations and has no way to establish which instructions a compiler emitted.

I would write a short prediction. The new reader should return the same values and reduce the time from scheduled arrival to usable result. It might fail because another branch still needs packed data or because irregular arrivals expose setup costs. That prediction suggests what to inspect if the replay disappoints.

Keep the model, inputs, precision, conversion settings, scoring code and workload schedule fixed. Record the baseline build and the candidate build separately, including enough information to reconstruct both. If the reader requires a new export, call that out. A comparison between two complete builds can still be useful, but assigning all the difference to the reader would require another control.

A proposal to remove a feature channel would take a different route. Its output can change by design. I would arrange a quality comparison with reviewed labels, a control trained with the original architecture and a matching budget and a fixed evaluation point. The attention example in part seven explores that question. The procedure here deliberately takes the narrower route where exact integer agreement is a sensible demand.

## Turn the workload into a list of obligations

The example plan calls the two loads even and burst. The first contains frames p and q, the second r and s. These names stand for two arrival patterns. The fixture supplies elapsed times directly. It contains no arrival generator, so the names alone cannot establish that a real burst ever occurred.

For each load, run the original implementation A followed by the candidate B. Then reverse the order of the implementations. The frames stay in their original order within each run. This distinction is easy to lose in a spreadsheet. Reversing the frame sequence would change the history experienced by each frame and introduce a second variable.

For an actual replay I would keep the release times relative to a common start, the source identity for each frame and the rule for draining unfinished work. A frame that never arrived needs its own record. Giving it the time of the next successful completion could make a dropped result look fast.

Decide how to handle warmup and state between runs. A candidate that always goes second might inherit a warm cache. Reversing the order gives us a chance to notice a reversal in the result. It cannot remove all drift or tell us how variable a longer series would be. That is one reason a passing candidate gets another trial.

## Read the control before scoring the candidate

Each observation in the file contains a frame name, an integer output and an elapsed time. Start with A. On the even load, p returns six and q returns four. On the burst load, r returns three and s returns eight. The control has to repeat those results when it runs second. Its elapsed times can change.

Why insist on checking A twice? Suppose both implementations return a different answer on the second pass. They could agree perfectly within each pair while the reference itself has moved. I would look for input substitution, retained state or a difference in preprocessing. Until that discrepancy is explained, a timing comparison cannot establish the benefit of preserving a particular computation.

The program checks every listed frame in order. A duplicate pair, a reversed frame list or a truncated row makes the record invalid. An entirely absent planned pair gets different treatment. If everything present has passed so far, the answer is pending. There is still a well-defined measurement to request.

Now change just the candidate output for p. The pair is well formed and the result is wrong. This is a rejection. Dropping the last pair from that same file leaves a known failure on the table. There is no need to collect the missing pair to discover whether this particular proposal satisfies every requirement.

## Do the arithmetic by hand

For the first even pair the original times are thirteen and twelve. The candidate takes eleven ticks on each frame. Add the original times to get twenty-five and subtract twenty-two. The saving is three ticks. With the order reversed the control takes twelve ticks on both frames. The candidate still totals twenty-two and the saving falls to two.

On the burst load the first pair saves three. The control takes fourteen and thirteen ticks, while the candidate takes twelve ticks twice. In the reverse order the control uses fourteen ticks twice. The candidate takes twelve and fourteen, for a total of twenty-six. That leaves exactly the minimum saving of two. The last frame also lands exactly on the allowed maximum. The program includes equality on both boundaries.

Return to the edit at the beginning. With twelve and fifteen ticks the candidate totals twenty-seven. It saves one tick and misses the deadline on s. Now change twelve to ten while keeping fifteen. The total drops to twenty-five and the saving climbs to three. The deadline still fails. The tests keep that counterexample so a future change to the arithmetic cannot silently turn the sum into the only rule.

The sum has a specific meaning. It adds the time each frame waited for its result, measured from its own starting event. If two frames were in flight together, part of their wait might cover the same stretch of wall time. A reduction in the sum cannot be converted directly into a higher completion rate. That would require counting completions over a defined interval.

## Give the next reviewer a way to disagree

For the unedited fixture, all four pairs qualify for review. I would send the next reviewer the frozen plan, the two builds, the input manifest and the observations used to reach that result. I would also include the commands, environment description and an example of a failure that the reviewer can reproduce without changing the original evidence.

Ask the reviewer to recreate the control first and then collect new pairs on previously reserved inputs. Choose the repetition count and uncertainty rule in advance. Inspect results by workload and order before pooling anything. A change that depends on going second deserves a closer look at state, even if the pooled estimate is attractive.

A practical test of that handoff is to give the reviewer only the instructions and a clean working directory. Can they tell which command generates the candidate, which file defines the replay order and which output belongs to each invocation? Version names can be ambiguous if local edits went into a build. A retained build recipe and an independent check of the resulting artifacts help resolve that ambiguity. In the host exercise, rerunning the script checks only the decision logic because the observations already exist.

I would keep a short comparison between the original prediction and the follow-up evidence. Suppose mixing did get faster but the full result arrived at the same time. Plot the waits around that stage again with the same clock boundaries. If selection now starts later because a shared buffer stays occupied, the next experiment concerns ownership of that buffer. Repeating the stage benchmark with more inputs would leave the suspected wait outside the measurement yet again.

Keep a record of the candidates that stopped along the way. An invalid control calls for a repaired experiment. A mismatching output calls for tracing the first differing value. A deadline failure with a correct output calls for the frame timeline. These are different next jobs, and a single column labeled unsuccessful would make them hard to recover later.

Finally, leave the decision open to a change in requirements. A consumer that can tolerate occasional late frames might want a different rule and a much larger sample. Register that as a new question and preserve the first answer. The most useful thing about that last frame is that another engineer can point to it, change one assumption and explain precisely why the design decision would change.

## Reproduce the exercise

[Source](src/review.py)

[Synthetic input](fixtures/review.json)

[Unit tests](tests/test_review.py)

[Design decision](ADR.md)
