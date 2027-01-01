"""Rebuild the Markdown table and paired plot using only the standard library."""
import argparse
import csv
import math
import statistics
from pathlib import Path

# Name -> repetitions, expected batch sum, chart title, ns per display unit
PLAN = {
    "tiles": (2_000_000, 180_000_000, "Two tiles · 1 scan", 1),
    "wide": (128, 16_726_475_520, "Wide rows · 1 scan", 1000),
    "narrow": (1024, 9_089_584_128, "Narrow rows · 1 scan", 1000),
    "reuse": (128, 9_089_584_128, "Narrow rows · 8 scans", 1000),
}


def read_pairs(path, control=False):
    names = ("narrow", "reuse") if control else tuple(PLAN)
    groups = {name: [] for name in names}
    if control:
        schedule = [name for i in range(12)
                    for name in (names if i % 4 < 2 else names[::-1])]
    else:
        schedule = [name for name in names for _ in range(12)]
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.reader(source)
        if next(reader, []) != "input,pair,order,repeats,checksum,pack_ns,direct_ns".split(","):
            raise ValueError("invalid header")
        for planned, row in zip(schedule, reader, strict=True):
            name, pair, order, repeats, checksum, a, b = row
            if name != planned:
                raise ValueError("unexpected workload order")
            n, expected, _, scale = PLAN[name]
            if control and name == "reuse":
                n, expected = 1024, 72_716_673_024
            index = len(groups[name]) + 1
            if int(pair) != index or order != ("AB" if index % 2 else "BA"):
                raise ValueError("missing, duplicate or misordered pair")
            if int(repeats) != n or int(checksum) != expected or min(int(a), int(b)) <= 0:
                raise ValueError("invalid workload, checksum or duration")
            groups[name].append((int(a) / n / scale, int(b) / n / scale))
    return groups


def render(groups):
    table = ["| Input · unit | Pack | Direct | Δ | Δ % | SD of Δ | Paired 95% CI | Direct slower |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    height = 800 if len(groups) == 4 else 444
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 {height}" width="1040" height="{height}">',
           '<title>Host time per input, paired by run. Lower is faster.</title>',
           f'<rect width="1040" height="{height}" fill="white"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#172c42" font-size="15">',
           '<text x="36" y="36" font-size="22" font-weight="bold">Host time per input · lower is faster</text>',
           '<text x="36" y="65">Blue ring = pack + scan. Green dot = direct scan. Orange line = direct took longer.</text>']
    for i, (name, rows) in enumerate(groups.items()):
        _, _, title, scale = PLAN[name]
        unit = "ns" if scale == 1 else "µs"
        a, b = zip(*rows)
        before, after = statistics.mean(a), statistics.mean(b)
        differences = [y - x for x, y in rows]
        delta, sd = statistics.mean(differences), statistics.stdev(differences)
        margin = 2.200985 * sd / math.sqrt(12)  # two-sided t, 11 df
        ci = f"[{delta - margin:+.3f}, {delta + margin:+.3f}]"
        slower = sum(d > 0 for d in differences)
        table.append(f"| {name} · {unit} | {before:.3f} | {after:.3f} | {delta:+.3f} | "
                     f"{100 * delta / before:+.1f}% | {sd:.3f} | {ci} | {slower}/12 |")

        svg.append(f'<g transform="translate({36 + i % 2 * 510} {106 + i // 2 * 356})">')
        svg.append(f'<text font-size="19" font-weight="bold">{title} ({unit})</text>')
        svg.append(f'<text y="26">Mean {before:.3f} → {after:.3f}   Δ {delta:+.3f}</text>')
        svg.append(f'<text y="48">Paired 95% CI {ci}</text>')
        step = math.ceil(max(*a, *b) / 4)
        for tick in range(5):
            x = 45 + tick * 96
            svg.append(f'<path d="M{x} 62v226" stroke="#dbe3eb"/>')
            svg.append(f'<text x="{x}" y="309" text-anchor="middle">{tick * step}</text>')
        for pair, (u, v) in enumerate(rows, 1):
            y = 53 + pair * 19
            x1, x2 = (45 + value * 96 / step for value in (u, v))
            line = "#be5200" if v > u else "#788da1"
            svg.append(f'<text x="23" y="{y + 5}" text-anchor="end">{pair}</text>')
            svg.append(f'<path d="M{x1:.2f} {y}H{x2:.2f}" stroke="{line}" stroke-width="3"/>')
            svg.append(f'<circle cx="{x1:.2f}" cy="{y}" r="6" stroke="#2052a0" stroke-width="2" fill="white"/>')
            svg.append(f'<circle cx="{x2:.2f}" cy="{y}" r="4" fill="#007358"/>')
        svg.append("</g>")
    svg.append("</g></svg>")
    return "\n".join(table), "\n".join(svg) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("svg", type=Path)
    parser.add_argument("--control", action="store_true", help="read the interleaved follow-up")
    args = parser.parse_args()
    table, figure = render(read_pairs(args.csv, args.control))
    args.svg.write_text(figure, encoding="utf-8")
    print(table)
