"""Exercise the in-memory bundle decision using the ranked fixture in 07."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "07-attention-ablation" / "src"))
from operating_point import Pending, compare, read_rows


def attempt(state, rows):
    # The compatibility table and initial active bundle are trusted inputs.
    if state["active"] != "A" or state["proposal"] != state["compatible"]["B"]:
        return "INVALID"
    try:
        _, _, decision = compare(rows)
    except Pending:
        return "PENDING"
    except ValueError:
        return "INVALID"
    if decision == "REVIEW":
        state["active"] = "B"
    return decision


def main(manifest=HERE / "manifest.json"):
    try:
        state = json.loads(manifest.read_text())
        decision = attempt(state, read_rows())
        active = state["active"]
        print(decision, "simulated active", active, state["compatible"][active])
    except (csv.Error, ValueError, KeyError, TypeError):
        print("INVALID bundle or ranked input")
        return 3
    except OSError:
        print("PENDING input unavailable")
        return 2
    return ("REVIEW", "REJECT", "PENDING", "INVALID").index(decision)


if __name__ == "__main__":
    raise SystemExit(main())
