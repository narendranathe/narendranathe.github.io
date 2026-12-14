"""A local recovery rehearsal. No files, database connections or external services."""
import argparse
from collections import Counter
from dataclasses import dataclass, field
from math import ceil
import platform
import time

# Approved manifest, in-memory staged records, and previously released snapshot.
# A distinct manifest would be signed off for every source boundary.
EXPECTED = {"east": {"c1": 15}, "west": {"c2": 3, "c3": 9}, "south": {"c4": 11}}
OLD = {"c0": 7}
BOUNDARY = "b7"


@dataclass
class State:
    staged: dict = field(default_factory=dict)
    complete: set = field(default_factory=set)
    calls: Counter = field(default_factory=Counter)
    live: dict = field(default_factory=lambda: OLD.copy())
    resumed: bool = False
    capacity_ok: bool = False

    def attempt(self, batch, payload, boundary=BOUNDARY, fail=False):
        if boundary != BOUNDARY or batch not in EXPECTED or self.resumed:
            raise ValueError("unexpected input or closed run")
        if batch in self.complete:
            if self.staged[batch] != payload:
                raise ValueError("conflict on completed key")
            return "SKIP"
        if self.staged.get(batch) and not self.capacity_ok:
            return "HOLD"
        self.calls[batch] += 1
        if fail:
            self.capacity_ok = False
            self.staged[batch] = dict(list(payload.items())[:1])
            return "INTERRUPTED"
        if payload != EXPECTED[batch]:
            return "HOLD"
        self.staged[batch] = payload.copy()
        self.complete.add(batch)
        return "READY"

    def promote(self):
        if self.complete != set(EXPECTED) or self.staged != EXPECTED:
            return "HOLD"
        flat = {k: v for part in self.staged.values() for k, v in part.items()}
        if len(flat) != sum(map(len, self.staged.values())):
            return "HOLD"
        self.live = flat
        return "PUBLISHED"

    def resume(self, boundary):
        if boundary != BOUNDARY or self.live != {"c1": 15, "c2": 3, "c3": 9, "c4": 11}:
            return "HOLD"
        self.resumed = True
        return "RESUMED"


def check(observed, wanted):
    if observed != wanted:
        raise AssertionError((observed, wanted))


def reject(action):
    try:
        action()
    except ValueError:
        return
    raise AssertionError("invalid action succeeded")


def rehearse():
    state = State()
    check(state.attempt("east", {"c1": 15}), "READY")
    check(state.attempt("west", {"c2": 3, "c3": 9}, fail=True), "INTERRUPTED")
    check(state.promote(), "HOLD")
    check(state.live, OLD)
    check(state.resume(BOUNDARY), "HOLD")
    check(state.attempt("west", {"c2": 3, "c3": 9}), "HOLD")
    state.capacity_ok = True  # simulated sign-off, no capacity test
    reject(lambda: state.attempt("west", {"c2": 3, "c3": 9}, "b8"))
    check(state.attempt("west", {"c2": 9, "c3": 3}), "HOLD")
    check(state.attempt("west", {"c2": 3, "c3": 9}), "READY")
    check(state.attempt("east", {"c1": 15}), "SKIP")
    reject(lambda: state.attempt("east", {"c1": 18}))
    check(state.attempt("south", {"c4": 11}), "READY")
    check(state.promote(), "PUBLISHED")
    check(state.resume("b8"), "HOLD")
    check(state.resume(BOUNDARY), "RESUMED")
    check(state.calls, {"east": 1, "west": 3, "south": 1})
    reject(lambda: state.attempt("south", {"c4": 11}))
    # Separate failure before handoff. Discard candidate and retain prior view.
    other = State()
    other.attempt("east", {"c1": 15})
    other.staged.clear()
    other.complete.clear()
    check(other.promote(), "HOLD")
    check(other.live, OLD)
    check(other.resumed, False)
    return state


def benchmark():
    for _ in range(100):
        rehearse()
    values = []
    for _ in range(2000):
        t = time.perf_counter_ns()
        rehearse()
        values.append((time.perf_counter_ns() - t) / 1000)
    values.sort()
    print("Python", platform.python_version(), platform.system(), platform.machine())
    print("Microseconds per full rehearsal, nearest rank, n =", len(values))
    for p in (50, 95, 99):
        print("p%d %.3f" % (p, values[ceil(len(values) * p / 100) - 1]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    run = rehearse()
    print("PASS  Partial writes stayed private. A conflicting retry was held.")
    print("PASS  Completed batches skipped. Per-key comparison passed before handoff.")
    print("PASS  Wrong resume boundary blocked. Abandoning a candidate kept the old view.")
    print("Attempts including the deliberately wrong retry", dict(run.calls))
    if args.benchmark:
        benchmark()
