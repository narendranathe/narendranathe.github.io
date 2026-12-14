"""Reproduce the original examples and test a separate allocation regression."""

import argparse
from collections import Counter
from contextlib import closing
import json
import math
import platform
import sqlite3
import statistics
import time

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples"))
from evaluate import HERE, PAYCHECK_REPORT, check_payroll, check_settlement

EXPECTED = [(101, 2400, 200), (102, 2400, 0)]
SWAPPED = [(101, 2400, 0), (102, 2400, 200)]
SWAPPED_REPORT = f"""
    WITH report AS ({PAYCHECK_REPORT}),
    mapping (destination_id, source_id) AS (VALUES (101, 102), (102, 101))
    SELECT paycheck.id, paycheck.gross, deduction.deductions
    FROM report AS paycheck
    JOIN mapping ON paycheck.id = mapping.destination_id
    JOIN report AS deduction ON mapping.source_id = deduction.id
    ORDER BY paycheck.id
"""


def load_swap_fixture(db):
    db.executescript("""
        CREATE TABLE checks(id INTEGER PRIMARY KEY, gross INTEGER NOT NULL);
        CREATE TABLE deductions(check_id INTEGER NOT NULL, amount INTEGER NOT NULL);
        INSERT INTO checks VALUES (101, 2400), (102, 2400);
        INSERT INTO deductions VALUES (101, 150), (101, 50);
    """)


def totals(rows):
    return len(rows), sum(row[1] for row in rows), sum(row[2] for row in rows)


def differences(expected, actual):
    return Counter(expected) - Counter(actual), Counter(actual) - Counter(expected)


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def check_teaching_sql(db):
    result = db.execute((HERE / "payroll-grain.sql").read_text(encoding="utf8")).fetchone()
    require(result == (7200, 2400, 2, 4800, 200, "PASS"), result)
    print("Original teaching SQL (inflated gross, distinct gross, check count, correct gross, deductions, status)")
    print(result)


def check_swap(db):
    clean = db.execute(PAYCHECK_REPORT + " ORDER BY c.id").fetchall()
    mutated = db.execute(SWAPPED_REPORT).fetchall()
    require(clean == EXPECTED, clean)
    require(mutated == SWAPPED, mutated)
    require(totals(clean) == totals(mutated) == (2, 4800, 200), totals(mutated))
    require({row[0] for row in clean} == {row[0] for row in mutated}, mutated)
    missing, extra = differences(EXPECTED, mutated)
    require(missing == Counter(EXPECTED) and extra == Counter(SWAPPED), (missing, extra))
    print("\nSeparate lab case (check_id, gross, deductions)")
    print(f"Expected rows: {EXPECTED}")
    print(f"Swapped rows:  {mutated}")
    print(f"Totals PASS (row count, gross, deductions): {totals(mutated)}")
    print(f"Keyed comparison HOLD (missing expected rows: {sorted(missing)}, unexpected rows: {sorted(extra)})")


def time_query(db, label, statement, expected_status, runs, warmups):
    def operation():
        actual = db.execute(statement).fetchall()
        observed = (totals(actual) == expected_totals, differences(EXPECTED, actual) == empty_diff)
        require(observed == expected_status, (label, observed))

    expected_totals = totals(EXPECTED)
    empty_diff = (Counter(), Counter())
    for _ in range(warmups):
        operation()
    samples = []
    start_cpu = time.process_time_ns()
    for _ in range(runs):
        start = time.perf_counter_ns()
        operation()
        samples.append(time.perf_counter_ns() - start)
    cpu_ns = time.process_time_ns() - start_cpu
    ordered = sorted(samples)
    return {
        "label": label, "samples": runs, "p50_us": ordered[math.ceil(0.50 * runs) - 1] / 1000,
        "p95_us": ordered[math.ceil(0.95 * runs) - 1] / 1000,
        "p99_us": ordered[math.ceil(0.99 * runs) - 1] / 1000,
        "mean_us": round(statistics.mean(samples) / 1000, 3),
        "batch_process_cpu_ms": round(cpu_ns / 1_000_000, 3),
    }


def benchmark(db, runs, warmups):
    return {
        "python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
        "os": platform.system(), "os_release": platform.release(), "machine": platform.machine(),
        "warmups_per_case": warmups, "percentile_method": "nearest rank",
        "timed_scope": "execute, fetchall, totals, keyed comparison, verify gate outcome",
        "cases": [
            time_query(db, "grouped control", PAYCHECK_REPORT, (True, True), runs, warmups),
            time_query(db, "deduction swap", SWAPPED_REPORT, (True, False), runs, warmups),
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true", help="emit timing results as JSON")
    parser.add_argument("--runs", type=int, default=5000)
    parser.add_argument("--warmups", type=int, default=500)
    args = parser.parse_args()
    if args.runs < 1 or args.warmups < 0:
        parser.error("--runs must be positive and --warmups must be nonnegative")

    with closing(sqlite3.connect(":memory:")) as db:
        load_swap_fixture(db)
        if args.benchmark:
            print(json.dumps(benchmark(db, args.runs, args.warmups), indent=2))
            return
        check_teaching_sql(db)
        print("\nOriginal settlement scenarios")
        check_settlement()
        print("\nOriginal payroll fixture scores")
        check_payroll()
        check_swap(db)


if __name__ == "__main__":
    main()
