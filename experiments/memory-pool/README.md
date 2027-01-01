# How large must this private pool be?

**1,920 B failed and 1,984 B passed** with two overlapping request-buffer lifetimes.
At 1,920 B the second output needed 128 aligned bytes with 64 left.
The observed boundary is **(1,920, 1,984] B** at 64 B granularity.
The smallest successful permitted capacity was 1,984 B for this host
arena and allocation order.
System RAM requirements and device memory traffic remain unknown.

[C11 allocator and workload](pool.c) · [Sweep and replay](sweep.py) ·
[Tests](tests/test_pool.py) · [Events](events.csv) · [Per-process results](runs.csv)

| Peak in a successful process | Bytes | Counted storage |
| --- | ---: | --- |
| Logical | 1,643 | Sum of live tensor lengths, including both temporary views |
| Unique live ranges | 1,451 | Union within each owner, then sum across owners |
| Requested backing storage | 1,517 | Each live owner once, before rounding |
| Allocated | 1,984 | Live backing blocks with alignment and unused space |
| Reserved in the first trial | 4,096 | Capacity, of which 2,112 B stayed unused at peak |

One shared 173 B weight block rounds to 192 B. Each request holds input,
temporary storage, workspace and output. Their requested sizes are
193, 257, 131 and 91 B. They occupy 256 + 320 + 192 + 128 = 896 B.
Two temporary views cover [0, 160) and [64, 224) within each temporary
owner. Their overlap is 96 B per request. Other owners count their whole
requested span as live, even if the kernel uses only part of it.
Thus 192 + 2 × 896 = 1,984 B can be occupied while the views describe
fewer distinct bytes. The temporary owners have 66 B outside the live views
and alignment adds another 467 B. The logical peak alone would under-size
the pool.

## Replay or measure

From this directory use Python 3.10+ and the standard library. Fresh runs
require Linux, a C11 compiler named `cc` and an executable temporary directory.

```sh
python3 -B sweep.py
python3 -B -m unittest discover -s tests -v
work=$(mktemp -d)
python3 -B sweep.py --measure "$work/pool"
```

Replay rebuilds the table from the saved stream. Measurement creates a new
directory. Both should report the same adjacent failure and success here.
The recorded sweep used x86-64 Linux on WSL2, Core i7-13620H, GCC 13.3
with `-O2` and Python 3.12.3.

1. Start three new processes at each probe. Reserve one aligned arena.
   Admit weights, warm up with one request, run one normal request, then
   retain two sets of buffers through the last consumer. This simulates
   concurrent lifetimes in a single thread. There is no asynchronous device.
2. Allocate only from the arena, zero the aligned blocks and record the
   current pending request count. For `take`, `fail` and `free`, offsets
   are arena-relative. View offsets are owner-relative. IDs are reused
   only after release. Compare each produced byte with an independent
   arithmetic expression, close views after the check and pop owners in
   reverse order. Unwind partial allocations on failure. The native release
   rewinds to a supplied pointer. The Python replay verifies LIFO order.
3. Step down from 4,096 B. Check repeatability and monotonicity across
   sampled capacities before each bisection. Recheck both sides and one
   unit above. Reject inconsistent traces, live views at release, missing
   checks or returns and unexpected process exits.

| Capacity | Successful processes | Peak occupied | Minimum spare | Output bytes checked per process |
| ---: | ---: | ---: | ---: | ---: |
| 1,920 B | 0/6 | 1,856 B | 64 B | 273 of 364 |
| 1,984 B | 6/6 | 1,984 B | 0 B | 364 of 364 |
| 2,048 B | 6/6 | 1,984 B | 64 B | 364 of 364 |

Across all 33 processes every acquired owner was returned. The six
per-process maximum allocation times at 1,984 B ranged from 52 to 261 ns.
These monotonic samples include allocator work and zeroing, exclude event
printing and are sensitive to timer overhead. Failed probes also time
the rejected request. No throughput or bandwidth claim follows.

## Limits and board evidence still needed

This stack discipline avoids external fragmentation inside the arena.
Metadata, stack, loader and logging live outside it. There is no spill path.
An allocator with reuse holes, asynchronous consumers or hidden allocations
needs a new sweep. Record pool IDs, per-owner offsets, view lifetimes through
device completion, allocation waits and failures, queue depth, maximum
concurrency, double buffering, shared weights, workspace, output equality
and final returns. Freeze alignment, fallback policy and the exact order.
If an allocation escapes the controlled pool or outcomes disagree, leave the
boundary open. Keep RSS, shared mappings, actual transfers and
[latency measurements](../forecast/README.md) separate.
