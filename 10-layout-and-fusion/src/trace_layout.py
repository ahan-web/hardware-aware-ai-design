"""Count explicit writes into a temporary array in a toy two-channel pipeline."""

import argparse
import json
from pathlib import Path


def trace(planes, mode):
    if (not isinstance(planes, list) or len(planes) != 2
            or any(not isinstance(row, list) or not row for row in planes)
            or len(planes[0]) != len(planes[1])
            or any(type(x) is not int for row in planes for x in row)):
        raise ValueError("expected two nonempty integer lists of equal length")

    a, b = planes
    reference = [2 * x + y for x, y in zip(a, b)]
    n = len(a)
    if mode in ("split", "staged", "opaque"):
        scratch = []
        for i in range(n):
            scratch.append(a[i])
            scratch.append(b[i])
        values = [2 * scratch[j] + scratch[j + 1] for j in range(0, 2 * n, 2)]
        writes = None if mode == "opaque" else len(scratch)
    elif mode == "direct":
        values = [2 * a[i] + b[i] for i in range(n)]
        writes = 0
    elif mode == "wrong":
        # Deliberate fault: adjacent planar elements treated as a pair.
        flat = a + b
        values = [2 * flat[j] + flat[j + 1] for j in range(0, 2 * n, 2)]
        writes = len(flat)
    else:
        raise ValueError("unknown mode")
    label = "pack + mix" if mode == "split" else "mix"
    return label, values, reference, writes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("mode", choices=["split", "staged", "direct", "opaque", "wrong"])
    args = parser.parse_args()
    try:
        result = trace(json.loads(args.fixture.read_text()), args.mode)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    label, values, reference, writes = result
    print(f"row={label} output={values} reference={reference}")
    if values != reference:
        print("mismatch")
        return 1
    print("temporary_elements_written=", writes if writes is not None else "unknown", sep="")
    return 3 if writes is None else 0


if __name__ == "__main__":
    raise SystemExit(main())
