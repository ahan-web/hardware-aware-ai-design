"""Trace one synthetic grayscale frame. Dimensions are width, height."""
import json
from math import floor
from pathlib import Path


def draw(frame):
    width, height = frame["size"]
    left, top, right, bottom = frame["box"]
    pixels = [[240 if left <= x < right and top <= y < bottom else 0
               for x in range(width)] for y in range(height)]
    pixels[0][0], pixels[0][-1], pixels[-1][0], pixels[-1][-1] = frame["corners"]
    return pixels


def orient(pixels, horizontal=False, vertical=False):
    rows = pixels[::-1] if vertical else pixels
    return [row[::-1] if horizontal else row[:] for row in rows]


def half_turn_box(box, size):
    width, height = size
    left, top, right, bottom = box
    return [width - right, height - bottom, width - left, height - top]


def corners(pixels):
    return [pixels[y][x] for y in (0, -1) for x in (0, -1)]


def resize(pixels, size):
    """Separable bilinear interpolation at half-pixel centers, clamped edges."""
    def line(values, count):
        for i in range(count):
            x = (i + 0.5) * len(values) / count - 0.5
            x = min(max(0, x), len(values) - 1)
            lo = floor(x)
            hi = min(lo + 1, len(values) - 1)
            yield values[lo] + (values[hi] - values[lo]) * (x - lo)

    width, height = size
    rows = [list(line(row, width)) for row in pixels]
    columns = [list(line(col, height)) for col in zip(*rows)]
    return [list(row) for row in zip(*columns)]


def fit(size, canvas):
    scale = min(c / s for c, s in zip(canvas, size))
    content = tuple(round(s * scale) for s in size)
    offset = tuple((c - n) // 2 for c, n in zip(canvas, content))
    return content, offset


def project(box, source, content, offset, inverse=False):
    mapped = []
    for i, edge in enumerate(box):
        axis = i % 2
        scale = content[axis] / source[axis]
        pad = offset[axis]
        mapped.append((edge - pad) / scale if inverse else edge * scale + pad)
    return mapped


def canvas_pixels(pixels, canvas, content, offset):
    left, top = offset
    image = [[0] * canvas[0] for _ in range(canvas[1])]
    for y, row in enumerate(resize(pixels, content), top):
        image[y][left:left + content[0]] = row
    return image


def main():
    frame = json.loads(Path("fixtures/frame.json").read_text())
    pixels = draw(frame)
    captured = orient(pixels, True, True)
    preview = orient(captured, True, True)
    print(frame["id"], "preview", corners(preview), "model source", corners(captured))

    print("half-turn box", half_turn_box(frame["box"], frame["size"]))
    canvas = frame["canvas"]
    display = resize(pixels, frame["display"])
    via = fit(frame["display"], canvas)
    direct = fit(frame["size"], canvas)
    for name, (content, offset) in (("via display", via), ("preserve", direct)):
        box = project(frame["box"], frame["size"], content, offset)
        back = project(box, frame["size"], content, offset, inverse=True)
        print(name, content, offset, "box", box, "back", back)

    twice = canvas_pixels(display, canvas, *via)
    once = canvas_pixels(pixels, canvas, *via)
    print("pixel (2, 5) at fixed geometry", round(twice[5][2], 4), once[5][2])
    turned = canvas_pixels(captured, canvas, *direct)
    upright = canvas_pixels(preview, canvas, *direct)
    print("upright preview, identical model pixels?", turned == upright)


if __name__ == "__main__":
    main()
