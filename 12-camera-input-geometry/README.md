# Can a Perfect Box Hide a Distorted Camera Input?

[English article](ARTICLE.md) · [한국어 아티클](ARTICLE.ko.md) · [Cover](cover.png)

## C11 host exercise

[Source](src/geometry.c) · [Types](src/geometry.h) · [Tests](tests/test_geometry.c)

Compare two resize passes with one at fixed geometry, then change the fit. A good box round trip can hide different model pixels.

Run from this directory with a C11 compiler. The tests exit 0 on success.

```sh
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc src/*.c -lm -o /tmp/hwai12_geometry
/tmp/hwai12_geometry
rc=0
/tmp/hwai12_geometry --fault || rc=$?
test "$rc" -eq 1
cc -std=c11 -Wall -Wextra -Werror -pedantic -O2 -Isrc -DLAB_NO_MAIN src/*.c tests/*.c -lm -o /tmp/hwai12_geometry_test
/tmp/hwai12_geometry_test
```

Expect 140.9375 and 240 at (2, 5) and two correct inverses (exit 0). With `--fault`, applying the other fit's inverse to the tall box returns vertical edges 1.5 and 10.5 (exit 1).

C builds the same synthetic grayscale frame as Python. The tests check orientation, projected boxes, edge samples, the wrong inverse and padding. Each image holds up to 24 × 24 double samples. Fit rejects empty content. The sampler uses half-pixel centers. As in Python, dimensions round to even at exact ties after floating-point scaling. A computed value just below 7.5 rounds to 7. Actual camera scalers can differ.

## Python exercise

This host exercise separates orientation, interpolation and box coordinates. It uses a synthetic grayscale frame with four distinct corner marks. No camera, trained model or image library is required.

## Reproduce

Use Python 3.10+ and its standard library from this directory.

```sh
python3 -B src/check_frame.py
python3 -B -m unittest discover -s tests -v
```

Both commands should exit 0. The script prints deliberate discrepancies. A failed assertion makes the test command exit nonzero.

```text
tile-7 preview [40, 80, 120, 160] model source [160, 120, 80, 40]
half-turn box [15, 3, 21, 9]
via display (16, 12) (0, 2) box [2.0, 5.0, 6.0, 11.0] back [3.0, 3.0, 9.0, 9.0]
preserve (16, 8) (0, 4) box [2.0, 6.0, 6.0, 10.0] back [3.0, 3.0, 9.0, 9.0]
pixel (2, 5) at fixed geometry 140.9375 240.0
upright preview, identical model pixels? False
```

## Compare one change at a time

The [fixture](fixtures/frame.json) uses width before height, zero-based pixel indices and continuous box edges with exclusive right and bottom boundaries. The background is 0, the square is 240 and the marks are listed row by row. The program starts each comparison from the same generated frame.

| Comparison | Hold fixed | Expected result |
| --- | --- | --- |
| Correct the preview alone | Captured pixels, final fit | Preview looks upright while the model source remains rotated. |
| Resize twice or once | Content 16 × 12, top padding 2 | The square covers the same geometric region. The upper left sample differs. |
| Change the fit in a single pass | Source and 16 × 16 canvas | The box shrinks from 4 × 6 to 4 × 4. Padding changes too. |
| Apply the other inverse | Box [2, 5, 6, 11] | The vertical edges return as 1.5 and 10.5. |

For a deliberate failure, change only the test's expected half-turn box to [14, 3, 20, 9] in a working copy and rerun the tests. This simulates using the last pixel index in place of the right frame edge. Restore the expected box and confirm all tests pass.

## Scope

The sampler uses floating-point arithmetic and half-pixel centers. Content dimensions use Python rounding, with an extra padding row or column placed last. Boxes are projected analytically. A real scaler may sample or round differently. The checks establish no detection accuracy or speed result. See the [design decision](ADR.md) for the deployment checks.
