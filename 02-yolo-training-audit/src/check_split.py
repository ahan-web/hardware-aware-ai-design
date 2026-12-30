"""Check the lineage and review contract before rendering tiles."""
import argparse
import json
from pathlib import Path


def load():
    config = json.loads(Path("train.yaml").read_text())
    return config, json.loads(Path(config["manifest"]).read_text())


def audit(rows):
    ids, owners = set(), {}
    for row in rows:
        split = row["split"]
        if split not in ("train", "eval"):
            raise ValueError("invalid split")
        if not row.get("id") or row["id"] in ids:
            raise ValueError("missing or duplicate frame ID")
        ids.add(row["id"])
        for key in ("scene", "source"):
            if not row.get(key):
                raise ValueError(f"missing {key}")
            family = key, row[key]
            if owners.setdefault(family, split) != split:
                raise ValueError(f"{key} leakage: {row[key]}")
        if split == "train" and set(row.get("reviewed") or "") != set("AB"):
            raise ValueError("training labels incomplete")
        if split == "eval" and "replace" in row:
            raise ValueError("evaluation must be frozen")
        for tiles in (row["tiles"], row.get("replace", row["tiles"])):
            if len(tiles) != 2 or set(tiles) - set("AB."):
                raise ValueError("invalid shape recipe")
    if set(owners.values()) != {"train", "eval"}:
        raise ValueError("empty split")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--leak", choices=["scene", "source"])
    args = parser.parse_args()
    config, rows = load()
    if args.leak:
        rows[-1][args.leak] = rows[0][args.leak]
    try:
        audit(rows)
    except ValueError as exc:
        print(exc)
        return 2
    print(config["split_id"], "lineage disjoint")
    for split in ("train", "eval"):
        group = [r for r in rows if r["split"] == split]
        print(split, len(group), "frames")
        for cls in "AB":
            excluded = [r["id"] for r in group if cls not in (r.get("reviewed") or "")]
            print(cls, "excluded", excluded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
