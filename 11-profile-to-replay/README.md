# 11 · From profile to replay

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Decision](ADR.md) · [Series](../README.md)

The article follows a design from the hardware baseline through architecture choices, training, conversion and final verification. The exercise and [decision record](ADR.md) cover one step in that process. They screen a proposed reader change that should preserve integer outputs. The convolution comparison in the article is a separate calculation.

Run from this directory with Python 3.10+ and the standard library.

```sh
python3 -B src/review.py fixtures/review.json
python3 -B -m unittest discover -s tests -v
```

Expected output for the [synthetic plan and observations](fixtures/review.json) follows.

```text
ticks saved {'even AB': 3, 'even BA': 2, 'burst AB': 3, 'burst BA': 2}
review
```

The development profile uses positive integer ticks for serial stages. Choose a largest stage, allowing ties. For each replay load, provide one pair with the control A first and one with candidate B first. Both arms use the listed frame order. Each row is `[frame ID, integer result, elapsed ticks]`. The control must reproduce its output across orders. Times and limits are positive integers.

The [reviewer](src/review.py) requires identical results within each pair, at most 14 ticks per candidate frame and at least 2 ticks saved per pair, summed over frames. These invented budgets belong only to this example. Savings are differences in summed latencies, independent of overlap between frames.

| Exit | Meaning | Example using a separate in-memory copy |
| --- | --- | --- |
| 0 | Review eligible | Complete supplied fixture |
| 1 | Reject | Change the last candidate time from 14 to 15 |
| 2 | Invalid | Reverse the frame order in one arm |
| 3 | Pending | Omit the last pair with no failures elsewhere |

The [tests](tests/test_review.py) make those kinds of changes without editing the fixture. A malformed pair invalidates the input. A known failure takes precedence over an absent pair. No result authorizes deployment.

The plan is trusted. This program cannot verify the provenance of a profile, whether the change touched only one stage, the actual run order or the independence of replay inputs. It does not time a device, compute detection quality or estimate uncertainty.
