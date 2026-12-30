# Compare training mixtures on a frozen, reviewed split

## Context

A training score can include related views of the same scene. Review coverage can also differ by class. We need a reproducible CPU comparison that isolates a recipe change and accounts for missing labels. Fixed windows make the scoring procedure inspectable with a small dataset.

## Decision Drivers

Preserve scene and original identity before deriving samples. Use identical initialization, ordering rules, training budget, review coverage and operating thresholds. Report the cost to each class. Avoid choosing a checkpoint after viewing evaluation results.

## Considered Options

| Option | Benefit | Cost |
| --- | --- | --- |
| Compare existing training summaries | Immediate and inexpensive | Split overlap, checkpoint selection and differing evaluators can confound the result |
| Randomly partition rendered frames and compare mean AP | Easy to scale and summarize | Related originals can cross splits and one class can hide another |
| Audit provenance first and score paired outputs per class | Makes exclusions, tradeoffs and changed decisions inspectable | Requires lineage metadata, review work and aligned predictions |

## Decision and rationale

Choose the third option. Reject leakage and incomplete training review before fitting. Exclude unknown evaluation pairs and report their IDs. Retrain from the same initialization with two tile substitutions. Use the final epoch and a fixed operating point. A second fit with extra updates would mix a composition change with additional optimization.

## Consequences

The ranking and operating comparisons share a denominator within each class. Class A recovers two targets while B loses one in this fixture. Keep the base as a control and revisit the mixture before claiming improvement. Manual provenance can be wrong, and a single seed with fixed boxes leaves uncertainty and localization untested. Reopen the decision if review coverage changes, new derivatives appear, or a detector introduces proposal limits, learned geometry or suppression.
