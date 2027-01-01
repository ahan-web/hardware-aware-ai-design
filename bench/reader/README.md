# Read padded output rows in C++20

A 17-byte row can occupy 64 bytes. A consumer can copy the 17 useful bytes of
each row into a dense buffer or walk the source at 64-byte intervals. The
[host comparison](../../cases/io-comparison/README.md) shows how repeating the
scan changed which path took less time.

[Interface](reader.hpp) · [Implementation](reader.cpp) · [Boundary tests](test.cpp) · [Benchmark](benchmark.cpp)

## Build and check

From the repository root, use CMake 3.20+, a C++20 compiler and Python 3.10+
(standard library). The sanitizer build below uses GCC or Clang on Linux.
Keep the shell variable for the measurement commands.

```sh
build=$(mktemp -d)
cmake -S bench/reader -B "$build/release" -DCMAKE_BUILD_TYPE=Release
cmake --build "$build/release"
ctest --test-dir "$build/release" --output-on-failure
cmake -S bench/reader -B "$build/sanitize" -DCMAKE_BUILD_TYPE=Debug -DSANITIZE=ON
cmake --build "$build/sanitize"
ctest --test-dir "$build/sanitize" --output-on-failure
```

Expect both `boundaries` and `inputs` to pass in each build. Checks remain
active with `NDEBUG`. The second test runs the benchmark with `--check`,
which compares every logical byte and each sum before any timing. The
[fixture importer](tiles.py) reads [two synthetic tiles](../../09-why-hardware-aware-design/fixtures/output.json)
at build time. It writes a header into the build directory. Changes to the
JSON trigger regeneration.

## Storage contract

- Each value is one unsigned byte. Width, stride and start offset count bytes.
  Rows can start at any byte address. The code makes no aligned word loads
  through casts. The last row needs no trailing padding, even at odd widths.
- `Rows` retains a shared owner. Finish all producer writes before construction.
  Do not resize, recycle or mutate the vector through another alias while it
  is in use. A `row(y)` span borrows storage. Keep an owner alive until the
  last read finishes. The packed vector can outlive the source.
- Width and height must be positive and stride must cover width. The last
  logical byte must fit. The constructor checks by subtraction and division
  before forming offsets, so the logical size also fits. A bad pitch can
  still land inside storage and produce wrong bytes on row two.
- Pass `pack` a separate vector of exactly `size()` bytes. The caller allocates
  it once and can reuse it when the previous consumer finishes. Both sums
  reject lengths that could overflow a 64-bit accumulator at 255 per byte.
  The sum is a simple consumer. Different byte orders can have the same sum.

The tests exercise owner release, padding changes, byte offsets 0–15, short
storage, invalid destinations, extreme sizes and a sum above 32 bits.
For timing, follow the [paired run instructions](../../cases/io-comparison/README.md).
