# Can 15 FPS Still Miss a Deadline?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

The synthetic waiting case still completes 15 frames each second. Frame 7 takes 186 ms against a 145 ms deadline.

| Quantity | Start | End | Unit |
| --- | --- | --- | --- |
| Frame age from reservation | Scheduled release (reservation) | Postprocessing done, including drain | ms per ID |
| Camera latency | Capture on the board time axis | Postprocessing done | ms per ID |
| Completion rate | Start of each aligned second | End excluded | completions/s |

A missing capture timestamp leaves camera latency unknown. A missing completion fails the closed trace. Keep [06 storage occupancy](../06-memory-evidence/) separate from these clocks. See the [separate measured I/O results](../cases/board-results/README.md#throughput-and-scheduled-latency) for run-level p95s. [09 compares arrival patterns](../09-why-hardware-aware-design/) and [11 checks deadlines](../11-profile-to-replay/).

## C11 host exercise

[Implementation](src/timeline.c) · [Typed records](src/timeline.h) · [Tests](tests/test_timeline.c)

Run here with a C11 compiler. C constructs the same 31 synthetic rows from the schedule below. The default and tests exit 0. Look for 30 completions, 29 paired IDs and a reservation p95 of 91 ms. `--fault` delays fetch and later events by 95 ms for ID 7. Both seconds still have 15 completions, but that ID takes 186 ms and fails its deadline.

Tests cover all nine Python cases. C fixes the two-second window and 15 FPS target. Signed 32-bit millisecond stamps reserve INT32_MIN for missing events. Clock alignment and age calculations use 64 bits. The audit flags missing terminal events separately from incomplete instrumentation. The report retains the first missing terminal event and the last deadline miss on a completed audit. It measures no live device or network.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai05
/tmp/hwai05
rc=0
/tmp/hwai05 --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai05-test
/tmp/hwai05-test
```

## Python exercise

Count completions in a window, then follow each scheduled ID until it finishes. The two populations can differ even when their sizes agree.

## Reproduce

Run separately from this directory with Python 3.9 or later, standard library only. [timeline.json](fixtures/timeline.json) is a synthetic closed trace. It includes pre-roll, drain and an invented receiver clock. There is no video, network or hardware dependency.

```sh
python3 -B src/frame_timeline.py fixtures/timeline.json base
python3 -B src/frame_timeline.py fixtures/timeline.json boundary
python3 -B src/frame_timeline.py fixtures/timeline.json waiting
python3 -B src/frame_timeline.py fixtures/timeline.json duplicate
python3 -B src/frame_timeline.py fixtures/timeline.json reverse
python3 -B src/frame_timeline.py fixtures/timeline.json no-display
python3 -B src/frame_timeline.py fixtures/timeline.json no-receipt
python3 -B src/frame_timeline.py fixtures/timeline.json unfinished
python3 -B src/frame_timeline.py fixtures/timeline.json partial
python3 -B -m unittest discover -s tests -v
```

Case | Exit | Expected evidence
--- | --- | ---
base | 0 | 30 completions, 29 paired within the window, 15 in each second, reserve p95 of 91 ms, camera p95 of 85 ms
boundary | 1 | 14 then 16 completions, average 15 FPS
waiting | 1 | ID 7 takes 186 ms, reserve p95 still 91 ms
duplicate | 1 | Repeated ID 2
reverse | 1 | ID 4 collected before submission
no-display | 1 | ID 8 lacks a display event
no-receipt | 1 | 30 displays and 29 receipts, no receipt for ID 8
unfinished | 1 | No completion for ID 9, only 29 latency samples
partial | 2 | Missing camera timestamp for ID 3, timing evidence incomplete

All unit tests should pass. A case applies sparse field edits by original ID to the same rows. The code computes every outcome.

## Follow the clocks

All times are integer milliseconds. Reservation, camera timestamp mapped to board time, fetch, submission, collection, postprocessing completion (`done`) and local display use one monotonic board axis. The receiver clock leads it by exactly 5000 ms here. Subtract the offset before checking event order and counting receptions. An unknown offset is incomplete evidence. Real devices require clock alignment and an uncertainty estimate.

For ID i from -1 through 29, reserve at floor(1000 i / 15). The base events follow at offsets 6, 15, 27, 81, 91, 106 and 121 ms on board time. This exercise assumes a scheduled capture after each reservation and a display and receipt for every completed ID. A null terminal event in a closed trace means the expected event was absent. A missing intermediate timestamp means instrumentation is incomplete.

- Count each event independently in [0, 2000). The target is 15 completions per aligned second. IDs 0 through 29 are expected reservations.
- ID -1 finishes inside after starting earlier. ID 29 finishes during drain. Neither is a drop. Only a recorded completion at or after the end qualifies as carry-out.
- For reservations inside the window, use all known finishes including drain. Report the nearest-rank p95 (sorted one-based rank ceil(0.95 n)) from both reservation and camera to completion. Check each reservation against an inclusive 145 ms limit. Missing completions still fail the audit.

## Limits

The synthetic schedule verifies arithmetic. It cannot measure RKNPU execution, concurrent capacity, pixel equivalence, physical presentation or delivery reliability. Collect both endpoint traces, applied clock mappings and actual queue policy before evaluating a live path. See the [decision record](ADR.md).
