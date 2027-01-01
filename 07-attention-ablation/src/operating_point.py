"""Score a fixed, pre-matched single-class example using whole score groups."""

import csv
import re
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures/ranked_candidates.csv"
FIELDS = "arm rank cohort threshold ties score truth matched".split()
TRUTHS = {"g1", "g2", "g3"}
FP_LIMIT = 1


class Pending(Exception):
    pass


@dataclass
class Result:
    ap: Fraction
    hits: set
    fp: int
    budget_hits: set

    @property
    def fn(self):
        return len(TRUTHS - self.hits)


def read_rows(path=FIXTURE):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != FIELDS:
            raise ValueError("unexpected CSV header")
        return list(reader)


def score(entries, budget):
    """Each rank holds (score in hundredths, truth ID or '-')."""
    ranked = [entries[i] for i in sorted(entries)]
    seen, hits, budget_hits = set(), set(), set()
    count = fp = 0
    ap = Fraction()
    previous = 101
    for value, rows in groupby(ranked, key=lambda item: item[0]):
        if value >= previous:
            raise ValueError("rank order")
        previous = value
        before = len(seen)
        for _, truth in rows:
            count += 1
            if truth != "-":
                if truth in seen:
                    raise ValueError("repeated truth")
                seen.add(truth)
        ap += Fraction((len(seen) - before) * len(seen), count * len(TRUTHS))
        if value >= 70:
            hits, fp = seen.copy(), count - len(seen)
        if count - len(seen) <= budget:
            budget_hits = seen.copy()
    return Result(ap, hits, fp, budget_hits)


def compare(rows, diagnostic_budget=FP_LIMIT):
    if type(diagnostic_budget) is not int or diagnostic_budget < 0:
        raise ValueError("FP budget")
    arms = {"A": {}, "B": {}}
    incomplete = False
    for row in rows:
        if None in row:
            raise ValueError("extra field")
        if any(not row.get(key) for key in FIELDS):
            incomplete = True
            continue
        if (row["cohort"], row["threshold"], row["ties"]) != ("three", "0.70", "whole"):
            raise ValueError("evaluation policy")
        if row["arm"] not in arms or row["rank"] not in ("1", "2", "3", "4"):
            raise ValueError("arm or rank")
        table, rank = arms[row["arm"]], int(row["rank"])
        if rank in table:
            raise ValueError("duplicate rank")
        if not re.fullmatch(r"0\.[0-9]{2}|1\.00", row["score"]):
            raise ValueError("score")
        truth = row["truth"]
        if (truth, row["matched"]) != ("-", "0") and not (
                truth in TRUTHS and row["matched"] == "1"):
            raise ValueError("match")
        table[rank] = int(row["score"].replace(".", "")), truth

    a, b = (score(arms[key], diagnostic_budget) for key in ("A", "B"))
    if incomplete or any(len(table) < 4 for table in arms.values()):
        raise Pending("missing rank or field")
    decision = "REJECT" if b.fn > a.fn or b.fp > FP_LIMIT else "REVIEW"
    return a, b, decision


if __name__ == "__main__":
    try:
        a, b, decision = compare(read_rows())
    except Pending as exc:
        print("PENDING", exc)
        raise SystemExit(2)
    except OSError:
        print("PENDING input unavailable")
        raise SystemExit(2)
    except (csv.Error, ValueError):
        print("INVALID ranked input")
        raise SystemExit(3)
    for arm, result in zip("AB", (a, b)):
        print(f"{arm} AP={float(result.ap):.6f} FN={result.fn} FP={result.fp}",
              f"hits at FP<={FP_LIMIT} (diagnostic)={sorted(result.budget_hits)}")
    print(decision, "lost", sorted(a.hits - b.hits), "gained", sorted(b.hits - a.hits))
    raise SystemExit(int(decision == "REJECT"))
