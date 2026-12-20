"""Capture the Python reference decisions for the lab. Synthetic inputs only."""
from itertools import product
from pathlib import Path
import json


def checkpoints(age, scores, approved):
    fresh = age <= 15
    complete = scores == 5
    authorized = bool(approved)
    publish = fresh and complete and authorized
    return [int(flag) for flag in (fresh, complete, authorized, publish)]


if __name__ == "__main__":
    cases = [[age, scores, approved, *checkpoints(age, scores, approved)]
             for age, scores, approved in product(range(31), range(6), range(2))]
    assert len(cases) == 372 and sum(row[-1] for row in cases) == 16
    Path(__file__).with_name('reference.json').write_text(
        '[\n' + ',\n'.join(json.dumps(row) for row in cases) + '\n]\n')
