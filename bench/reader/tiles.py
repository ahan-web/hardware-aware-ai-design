"""Import only the synthetic byte fixture from exercise 09."""
import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
frames = data["frames"]
if ([data[k] for k in ("width", "height", "stride")] != [3, 3, 5]
        or [f["id"] for f in frames] != ["tile-a", "tile-b"]):
    raise ValueError("unexpected fixture layout or order")

with Path(sys.argv[2]).open("w", encoding="utf-8") as header:
    for name, size in (("direct", 15), ("packed", 9)):
        values = []
        for frame in frames:
            item = frame[name]
            if len(item) != size or any(type(v) is not int or not 0 <= v <= 255 for v in item):
                raise ValueError("invalid fixture bytes")
            values.extend(item)
        header.write(f"const reader::Bytes tiles_{name}{{{', '.join(map(str, values))}}};\n")
