"""Signed changes along one channel axis in a synthetic sweep."""

from itertools import pairwise

# Varied axis, input channels, output channels, elapsed ticks
POINTS = [("in", 19, 16, 7), ("in", 20, 16, 10), ("in", 21, 16, 8)]


def deltas(points):
    if len(points) < 2:
        raise ValueError("need two widths")
    axis = points[0][0]
    fixed = points[0][2 if axis == "in" else 1]
    costs = {}
    for label, inputs, outputs, ticks in points:
        if label != axis or axis not in ("in", "out"):
            raise ValueError("mixed or unknown axis")
        if any(type(n) is not int or n <= 0 for n in (inputs, outputs, ticks)):
            raise ValueError("expected positive integers")
        width, other = (inputs, outputs) if axis == "in" else (outputs, inputs)
        if other != fixed or width in costs:
            raise ValueError("changed control or duplicate width")
        costs[width] = ticks
    return [(a, b, costs[b] - costs[a]) for a, b in pairwise(sorted(costs))]


if __name__ == "__main__":
    for a, b, change in deltas(POINTS):
        print(f"input {a} -> {b}  {change:+d} ticks")
