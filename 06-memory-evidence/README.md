# Which Memory Cost Did We Actually Reduce?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

Which memory figure changed? Count live data and allocated storage separately. A reservation alone cannot show that a buffer used the space.

**Board measurements.** [Sharing weights](../cases/board-results/README.md#weights-and-allocation) reduced unique allocation across three contexts from 176.9 to 127.2 MiB after the first inference. An earlier context duplication test reported smaller buffers but failed output checks. In a separate [fixed-input SRAM test](../cases/board-results/README.md#sram-placement), prioritizing reuse at equal capacity showed no clear additional throughput benefit. [What was checked](ARTICLE.md) · [Placement decision](ADR.md)

| Synthetic comparison | Logical peak | Allocated peak | Fast peak | Transferred |
| --- | ---: | ---: | ---: | --- |
| Enable fast storage, off → early | 736 → 736 B | 1024 → 1024 B | 0 → 384 B | NA |
| Move the block, early → late | 736 → 736 B | 1024 → 1024 B | 384 → 384 B | NA |
| Grow block A, 384 → 512 B in early | 736 → 736 B | 1024 → 1152 B | 384 → 512 B | NA |

The [last comparison](tests/test_lifetime.py) holds all lifetimes fixed. Both views of A still share one block. A missing release leaves the result incomplete. The tables contain no durations. Check [frame timing](../05-frame-timeline/), [07 detection quality](../07-attention-ablation/) and the [11 channel width example](../11-profile-to-replay/README.md#channel-width-and-latency) separately.

The [C++20 reader](../bench/reader/) keeps an owner alive while a row is borrowed. Its [timing harness](../cases/io-comparison/) holds scratch space for both paths, so skipping a copy cannot demonstrate a reduction in measured peak memory.

**Separate host measurement.** The [dedicated pool sweep](../experiments/memory-pool/) tracks overlapping byte ranges, alignment and returns. In that allocation order, 1,920 B failed and 1,984 B passed. The exercise below uses a different graph and supplied records.

## C11 host exercise

[Implementation](src/lifetime.c) · [Typed records](src/lifetime.h) · [Tests](tests/test_lifetime.c)

Run here with a C11 compiler. The default and tests exit 0. Compare off, early and late using the same graph and mappings as the Python tables. All three give logical, live capacity and allocated peaks of 736, 640 and 1024 bytes. Moving A or C to the fast pool gives a 384-byte fast peak. `--fault` duplicates an allocation and fails before summation.

The tests cover all six Python cases, distinguishing an unverified reservation or missing mapping from a duplicate. C uses typed records for up to four tensors and four blocks with 32-bit byte sizes and 64-bit totals. Aliases share capacity. The records contain no traffic or timing evidence, so transferred bytes stay unavailable.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai06
/tmp/hwai06
rc=0
/tmp/hwai06 --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai06-test
/tmp/hwai06-test
```

## Python exercise

How much storage is live when two tensors share a buffer? How much is allocated before its first use? Reconcile two independent synthetic tables before comparing placements.

## Reproduce

Run separately in this directory with Python 3.9 or later and its standard library. [profile.csv](fixtures/profile.csv) describes invented tensor lifetimes. [allocations.csv](fixtures/allocations.csv) supplies simulated pool mappings and release events. No profiler, runtime or device is involved.

```sh
python3 -B src/tensor_lifetime.py fixtures/profile.csv fixtures/allocations.csv off
python3 -B src/tensor_lifetime.py fixtures/profile.csv fixtures/allocations.csv early
python3 -B src/tensor_lifetime.py fixtures/profile.csv fixtures/allocations.csv late
python3 -B src/tensor_lifetime.py fixtures/profile.csv fixtures/allocations.csv duplicate
python3 -B src/tensor_lifetime.py fixtures/profile.csv fixtures/allocations.csv reserved
python3 -B src/tensor_lifetime.py fixtures/profile.csv fixtures/allocations.csv missing
python3 -B -m unittest discover -s tests -v
```

Case | Exit | Expected result
--- | --- | ---
off | 0 | No fast allocation, fast peak 0
early | 0 | A in fast storage, fast peak 384 bytes
late | 0 | C in fast storage, fast peak 384 bytes
duplicate | 1 | Repeated allocation A would double count storage
reserved | 2 | Reservation for A without confirmed occupancy
missing | 2 | No allocation record for C

All tests should pass. Exit 1 flags contradictory or invalid data, while 2 indicates incomplete mapping evidence. A valid profile still has `transfer_bytes=NA`.

## Reconcile the peaks

Each tensor is live from creation through last use inclusive. Each allocation is mapped from begin up to release exclusive. An allocation ID denotes one complete block for one interval. Tensors sharing it are views starting at offset zero. The model checks that each view fits and that its full lifetime is covered. Source fields distinguish graph, mapping and reservation evidence.

Metric | Synthetic peak in bytes for all three complete cases | Calculation
--- | --- | ---
logical | 736 | At step 2, add input 320, view 160 and bridge 256
live_capacity | 640 | Count blocks referenced by live tensors once each, A 384 plus B 256
allocated | 1024 | At step 3, C 384 is mapped before the tail starts and A is still held

The fast peak is a subset of allocated storage. Each peak is computed independently. The example changes the location of one equal-sized block between early and late. It provides no access counts or timing. A later block is simply a placement alternative.

## Limits

These are synthetic mapping records. On hardware, check actual occupancy, release and output equivalence across repeated off and on runs before comparing placements at equal capacity. Record concurrency and the same workload. Traffic requires a separate calibrated observation with an attributable scope and time interval. No lifetime sum or utilization reading establishes bytes transferred. See the [decision record](ADR.md).
