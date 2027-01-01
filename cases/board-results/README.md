# What changed on the board?

Sharing weights reduced the amount of allocated memory after the first inference. A separate I/O change raised throughput but made one schedule slower. In a third comparison, the converted candidate had a lower mean run p95 and higher measured AP but failed a separate quality check.

These are **measured aggregates on one board**. Each comparison stands on its own. Baselines, candidates and changes were rounded independently from the original measurements. Each reported timing estimate used six pairs of runs. The paired 95% t intervals estimate uncertainty in the mean change, assuming independent, approximately normal paired differences. With six pairs, individual runs can have a large effect. These intervals describe uncertainty across runs on this board. They cannot bound individual frame latency or variation across devices.

Each completed scheduled run contributes one nearest-rank p95 from scheduled release to detection completion, including frames that finished after the window closed. Scheduled latency is the arithmetic mean of six run-level p95s. Frames from different runs are never pooled.

Only board aggregates are available here. The linked durations and event logs come from generated host workloads. The numbered exercises illustrate the checks with synthetic inputs. They cannot regenerate the board measurements. The aggregate tables omit raw traces, model artifacts and deployment settings.

## Weights and allocation

| Three inference contexts | Independent → shared | Change |
| --- | ---: | ---: |
| Unique buffer allocation after the first inference | 176.9 → 127.2 MiB | −49.6 MiB (−28.1%) |

An earlier attempt failed output checks and was excluded. The shared-weight path passed sampled tensor and detection checks. Count a shared allocation once across contexts. This snapshot leaves peak system memory and transferred bytes unknown.

[06 Count shared buffers](../../06-memory-evidence/) · [Lifetime tests](../../06-memory-evidence/tests/test_lifetime.py)

## Throughput and scheduled latency

The compiled detector stayed fixed. The lighter schedule had gaps between requests. Exact arrival rates are undisclosed. Input synchronization and direct output access changed together. The detection files agreed on the evaluation collections checked. Integer-output comparisons covered a smaller sample.

| Workload | Original → combined change | Mean change [95% CI] |
| --- | ---: | ---: |
| Unrestricted completions | 61.1 → 63.4 fps | +2.36 fps [+2.31, +2.41] |
| Regular schedule, mean run p95 | 47.3 → 45.9 ms | −1.38 ms [−1.47, −1.30] |
| Lighter schedule, mean run p95 | 50.0 → 62.4 ms | +12.42 ms [+5.19, +19.64] |

**Keep the original path available.** Under the lighter schedule, p95 rose in five of six pairs. The cause remains open. In an earlier output-only trial on other variants, box counts looked plausible but all raw integer codes were zero. We excluded those timings. The combined comparison cannot assign either change a separate share of the gain.

[09 Board account](../../09-why-hardware-aware-design/ARTICLE.md) · [Cost of keeping two readers](../../09-why-hardware-aware-design/ADR.md) · [Byte checks](../../09-why-hardware-aware-design/tests/test_paths.c)

## Model change and missed detections

**Diagnostic comparison.** Both variants used the same conversion procedure. The exported models failed the strict coordinate check against their originals. Conversion effects may have influenced the results. The scheduled replay and quality evaluation were separate runs.

| Scope | Baseline → candidate | Change |
| --- | ---: | ---: |
| Scheduled replay, mean run p95 | 129.4 → 119.1 ms | −10.24 ms [−10.38, −10.09] |
| Higher rate | Both overloaded during warm-up | NA, no valid p95 |
| Ranked detections | 54.38 → 55.78 AP | +1.39 AP points before rounding the endpoints |

At a fixed threshold on the same 5,000 evaluation images, net changes from the comparison baseline were **+778 false negatives** and **−2,724 false positives**. AP summarizes a ranking. The board evaluation protocol is undisclosed. The synthetic AP formula in the linked exercise applies only to its teaching example. The net counts alone cannot identify which objects were lost or recovered.

**Decision.** The candidate failed the missed-detection limit set against a separate quality reference. The reported +778 uses the comparison baseline. The acceptance reference counts and limit are undisclosed, so the aggregate table alone cannot reproduce the rejection.

[07 Separate quality and timing references](../../07-attention-ablation/ADR.md) · [Synthetic rejection with IDs](../model-change/) · [11 Replay limits](../../11-profile-to-replay/)

## Preprocessing and frame time

| Scope | Baseline → candidate | Mean change [95% CI] |
| --- | ---: | ---: |
| Preprocessing stage | 24.4 → 3.9 ms | −20.52 ms (−84.1%) [−20.60, −20.43] |
| Camera buffer acquisition through postprocessing and output release | 156.4 → 134.6 ms | −21.81 ms (−13.9%) [−22.00, −21.61] |

Frame timing starts at buffer acquisition, after sensor capture. It includes preprocessing and excludes display transport. Both the backend and the number of resize stages changed. Scenes varied. Pixel and accuracy equivalence remain unverified, so these means alone cannot qualify the change.

[12 Check geometry and pixel values separately](../../12-camera-input-geometry/)

## SRAM placement

| Fixed input, runtime only, shared weights | Throughput | Mean change [95% CI] |
| --- | ---: | ---: |
| SRAM disabled → enabled | 33.79 → 34.33 fps | +0.53 fps [+0.31, +0.75] |
| Equal capacity, early → reuse-prioritized placement | 34.33 → 34.29 fps | −0.04 fps [−0.35, +0.28] |

The SRAM trial checked mappings and sampled outputs. Enabling SRAM showed a small gain in this test. Changing placement at equal capacity showed no clear additional gain. Keep early placement as the control. Neither comparison measures memory traffic.

[06 Placement decision](../../06-memory-evidence/ADR.md) · [Synthetic allocation tests](../../06-memory-evidence/tests/test_lifetime.c)
