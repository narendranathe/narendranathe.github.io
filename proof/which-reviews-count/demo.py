"""Reproduce a synthetic review-membership discrepancy using only Python's stdlib."""

import argparse
from collections import Counter
from dataclasses import dataclass
from math import ceil
from statistics import median
from time import perf_counter_ns


@dataclass(frozen=True)
class Review:
    review_id: str
    in_original_report: bool
    status: str


@dataclass(frozen=True)
class Reconciliation:
    before: frozenset
    added: frozenset
    removed: frozenset
    held: frozenset
    after: frozenset


def reconcile(reviews):
    before = set()
    included = set()
    held = set()
    seen = set()
    for review in reviews:
        key = review.review_id
        if key in seen:
            raise ValueError(f"Duplicate review ID {key}")
        seen.add(key)
        if review.in_original_report:
            before.add(key)
        if review.status == "include":
            included.add(key)
        elif review.status == "hold":
            held.add(key)
        elif review.status != "exclude":
            raise ValueError(f"Unexpected status {review.status}")
    retained_held = before & held
    after = included | retained_held
    return Reconciliation(
        frozenset(before), frozenset(after - before), frozenset(before - after),
        frozenset(held), frozenset(after),
    )


def fixture(group):
    prefix = f"mock-{group:05d}"
    return (
        Review(f"{prefix}-extra", True, "exclude"),
        Review(f"{prefix}-missing", False, "include"),
        Review(f"{prefix}-kept", True, "include"),
        Review(f"{prefix}-held-in", True, "hold"),
        Review(f"{prefix}-held-out", False, "hold"),
    )


def verify():
    reviews = fixture(0)
    extra, missing, kept, held_in, held_out = (row.review_id for row in reviews)
    result = reconcile(reviews)
    assert result.before == {extra, kept, held_in}
    assert result.added == {missing}
    assert result.removed == {extra}
    assert result.held == {held_in, held_out}
    assert result.after == {missing, kept, held_in}
    assert len(result.before) == len(result.after)
    replay = reconcile(Review(row.review_id, row.review_id in result.after, row.status) for row in reviews)
    assert replay.after == result.after and replay.held == result.held
    assert replay.added == replay.removed == frozenset()
    assert reconcile(()) == Reconciliation(*([frozenset()] * 5))
    for invalid in ((reviews[0], reviews[0]), (Review("mock-invalid", True, "unexpected"),)):
        try:
            reconcile(invalid)
        except ValueError:
            continue
        raise AssertionError("Invalid review input should fail closed")
    return result


def benchmark(groups, repeats):
    reviews = tuple(review for group in range(groups) for review in fixture(group))
    for _ in range(20):
        reconcile(reviews)
    elapsed_ms = []
    for _ in range(repeats):
        start = perf_counter_ns()
        result = reconcile(reviews)
        elapsed_ms.append((perf_counter_ns() - start) / 1_000_000)
        assert len(result.added) == len(result.removed) == groups
        assert len(result.held) == groups * 2
    elapsed_ms.sort()
    p95 = elapsed_ms[ceil(repeats * 0.95) - 1]
    p99 = elapsed_ms[ceil(repeats * 0.99) - 1]
    return len(reviews), Counter(row.status for row in reviews), median(elapsed_ms), p95, p99


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--groups", type=int, default=2000)
    parser.add_argument("--repeats", type=int, default=200)
    args = parser.parse_args()
    if args.groups < 1 or args.repeats < 100:
        parser.error("Use at least one group and 100 repeats")
    if not __debug__:
        parser.error("Run without -O so the regression checks execute.")
    result = verify()
    for label in ("before", "added", "removed", "held", "after"):
        print(f"{label} = {', '.join(sorted(getattr(result, label)))}")
    print("Assertions passed, including replay, duplicate rejection, and unknown-status rejection.")
    rows, distribution, p50, p95, p99 = benchmark(args.groups, args.repeats)
    print(f"rows={rows} repeats={args.repeats} distribution={dict(distribution)}")
    print(f"p50_ms={p50:.3f} p95_ms={p95:.3f} p99_ms={p99:.3f}")


if __name__ == "__main__":
    main()
