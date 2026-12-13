"""Two synthetic regression exercises. Run with python3 examples/evaluate.py."""
from pathlib import Path
import sqlite3
from contextlib import closing

HERE = Path(__file__).resolve().parent
RECONCILE = (HERE / "settlement.sql").read_text(encoding="utf8")
A = ("p1", "A", 60000)
B = ("p2", "B", 40000)
REVERSAL = ("r1", "A", -5000)
BOOK = [A, B]

# Exceptions are the expected output. The reference comes from the statement,
# never from the raw feed. Late arrival tests use two snapshots of one period.
SCENARIOS = [
    ("wrong account", BOOK, [A, ("p2", "A", 40000)], {"p2": "WRONG_ACCOUNT"}),
    ("exact replay", BOOK, [B, A, A], {}),
    ("late reversal", BOOK + [REVERSAL], BOOK, {"r1": "MISSING"}),
    ("reversal received", BOOK + [REVERSAL], BOOK + [REVERSAL], {}),
    ("conflicting ID", BOOK, [A, B, ("p2", "B", 41000)], {"p2": "CONFLICT"}),
    ("unknown ID", BOOK, [A, B, REVERSAL], {"r1": "UNEXPECTED"}),
    ("offsetting errors", BOOK, [("p1", "A", 61000), ("p2", "B", 39000)],
     {"p1": "WRONG_AMOUNT", "p2": "WRONG_AMOUNT"}),
    ("empty feed", BOOK, [], {"p1": "MISSING", "p2": "MISSING"}),
    ("one cent", [("p3", "B", 1)], [("p3", "B", 1)], {}),
]


def compare(statement, received):
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE statement(event_id TEXT PRIMARY KEY NOT NULL,
              account TEXT NOT NULL, cents INTEGER NOT NULL CHECK(typeof(cents) = 'integer'));
            CREATE TABLE received(event_id TEXT NOT NULL,
              account TEXT NOT NULL, cents INTEGER NOT NULL CHECK(typeof(cents) = 'integer'));
        """)
        db.executemany("INSERT INTO statement VALUES (?, ?, ?)", statement)
        db.executemany("INSERT INTO received VALUES (?, ?, ?)", received)
        return db.execute(RECONCILE).fetchall()


def check_settlement():
    for name, statement, received, expected in SCENARIOS:
        rows = compare(statement, received)
        keys = {row[0] for row in statement + received}
        if len(rows) != len(keys) or keys != {row[0] for row in rows}:
            raise AssertionError((name, "expected one row per event", rows))
        errors = {row[0]: row[-1] for row in rows if row[-1] != "MATCH"}
        if errors != expected or rows != compare(statement, received[::-1] * 2):
            raise AssertionError((name, expected, rows))
        if not errors:
            # Verify the final amounts and account assignments independently.
            actual = sorted((key, account, cents) for key, _, _, account, cents, _ in rows)
            if actual != sorted(statement):
                raise AssertionError((name, statement, actual))
        print(f"{name:20} {'HOLD' if errors else 'PASS'}  {errors or ''}")


GROSS_BASELINE = "SELECT COALESCE(SUM(gross), 0) FROM checks"
PAYCHECK_REPORT = """
    WITH grouped AS (
        SELECT check_id, SUM(amount) AS total FROM deductions GROUP BY check_id
    )
    SELECT c.id, c.gross, COALESCE(d.total, 0) AS deductions
    FROM checks c LEFT JOIN grouped d ON c.id = d.check_id
"""

# Three fixed, hand-written candidates answer the same question:
# "What is gross pay, including checks without deductions?"
# Fixture amounts are whole dollars as in payroll-grain.sql.
CANDIDATES = {
    "direct join": """
      SELECT COALESCE(SUM(c.gross), 0) FROM checks c
      LEFT JOIN deductions d ON c.id = d.check_id""",
    "distinct amounts": """
      SELECT COALESCE(SUM(DISTINCT c.gross), 0) FROM checks c
      LEFT JOIN deductions d ON c.id = d.check_id""",
    "one row per check": f"""
      SELECT COALESCE(SUM(gross), 0) FROM ({PAYCHECK_REPORT}) AS report""",
}

# Each input is a list of (gross pay, deduction amounts) plus a label
# and an independently specified expected answer.
FIXTURES = [
    ("single check", [(2400, [150])], 2400),
    ("two equal checks", [(2400, []), (2400, [])], 4800),
    ("two deductions", [(2000, [50, 30]), (2400, [])], 4400),
    ("both traps", [(2400, [150, 50]), (2400, [])], 4800),
    ("no checks", [], 0),
    ("net adjustment", [(1200, [20]), (-100, [])], 1100),
]


def check_payroll():
    observed = {name: [] for name in CANDIDATES}
    for label, checks, expected in FIXTURES:
        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE checks(id INTEGER PRIMARY KEY, gross INTEGER NOT NULL);
                CREATE TABLE deductions(check_id INTEGER NOT NULL, amount INTEGER NOT NULL);
            """)
            for index, (gross, deductions) in enumerate(checks):
                db.execute("INSERT INTO checks VALUES (?, ?)", (index, gross))
                db.executemany("INSERT INTO deductions VALUES (?, ?)",
                               [(index, amount) for amount in deductions])
            baseline = db.execute(GROSS_BASELINE).fetchone()[0]
            if baseline != expected:
                raise AssertionError((label, "gross pay", expected, baseline))
            # A correct total can still hide a deduction on the wrong check.
            expected_rows = [(i, gross, sum(amounts))
                             for i, (gross, amounts) in enumerate(checks)]
            rows = db.execute(PAYCHECK_REPORT + " ORDER BY c.id").fetchall()
            if rows != expected_rows:
                raise AssertionError((label, "per paycheck", expected_rows, rows))
            for name, query in CANDIDATES.items():
                result = db.execute(query).fetchall()
                if result != [(expected,)]:
                    observed[name].append(label)
    wanted = {"direct join": ["two deductions", "both traps"],
              "distinct amounts": ["two equal checks", "both traps"],
              "one row per check": []}
    if observed != wanted:
        raise AssertionError(observed)
    for name, errors in observed.items():
        print(f"{name:20} {len(FIXTURES) - len(errors)}/{len(FIXTURES)}  {', '.join(errors)}")


if __name__ == "__main__":
    check_settlement()
    check_payroll()
