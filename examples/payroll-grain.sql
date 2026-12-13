-- Teaching example. Every row is invented. Runs on SQLite and SQL Server.
-- Two checks happen to have the same gross pay. One has two deductions,
-- the other has none. We still need one row per paycheck in the report.
-- Amounts here are whole dollars to keep the example small.
WITH checks AS (
    SELECT 101 AS check_id, 2400 AS gross_pay
    UNION ALL SELECT 102, 2400
),
deductions AS (
    SELECT 101 AS check_id, 150 AS amount
    UNION ALL SELECT 101, 50
),
direct_join AS (
    SELECT c.check_id, c.gross_pay, d.amount
    FROM checks c
    LEFT JOIN deductions d ON d.check_id = c.check_id
),
by_check AS (
    SELECT check_id, SUM(amount) AS total_deductions
    FROM deductions
    GROUP BY check_id
),
report AS (
    SELECT c.check_id, c.gross_pay, COALESCE(d.total_deductions, 0) AS deductions
    FROM checks c
    LEFT JOIN by_check d ON d.check_id = c.check_id
)
SELECT
    (SELECT SUM(gross_pay) FROM direct_join) AS inflated_gross,
    (SELECT SUM(DISTINCT gross_pay) FROM direct_join) AS understated_gross,
    COUNT(*) AS check_count,
    SUM(gross_pay) AS correct_gross,
    SUM(deductions) AS total_deductions,
    CASE WHEN COUNT(*) = (SELECT COUNT(*) FROM checks)
          AND COUNT(DISTINCT check_id) = (SELECT COUNT(*) FROM checks)
          AND SUM(gross_pay) = (SELECT SUM(gross_pay) FROM checks)
          AND SUM(deductions) = COALESCE((SELECT SUM(amount) FROM deductions), 0)
         THEN 'PASS' ELSE 'CHECK TOTALS' END AS reconciliation
FROM report;
-- Expected: 7200 | 2400 | 2 | 4800 | 200 | PASS
