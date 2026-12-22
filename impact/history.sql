-- Two fictional payments, one code and two reporting years.
-- Run in a new SQLite session. All tables and views are temporary.
CREATE TEMP TABLE payments (
    id INTEGER PRIMARY KEY,
    year INTEGER NOT NULL,
    code TEXT NOT NULL,
    amount INTEGER NOT NULL   -- whole dollars in this example
);
CREATE TEMP TABLE descriptions (
    code TEXT NOT NULL,
    year INTEGER NOT NULL,
    label TEXT NOT NULL,
    PRIMARY KEY (code, year)
);
INSERT INTO payments VALUES (101, 2024, 'B7', 120), (102, 2025, 'B7', 180);
INSERT INTO descriptions VALUES ( 'B7', 2024, 'Bonus'), ('B7', 2025, 'Shift bonus');

-- Reproduce the defect. Each payment matches both names.
CREATE TEMP VIEW code_only AS
SELECT p.id, p.year, p.code, p.amount, d.label, d.year AS label_year
FROM payments AS p
JOIN descriptions AS d ON p.code = d.code;

-- A code can change names. Each payment needs the name for its own year.
CREATE TEMP VIEW code_and_year AS
SELECT p.id, p.year, p.code, p.amount, d.label, d.year AS label_year
FROM payments AS p
JOIN descriptions AS d ON p.code = d.code AND p.year = d.year;

-- Check every input ID. An inner join could quietly drop an unlabeled payment.
CREATE TEMP VIEW exceptions AS
SELECT p.id, COUNT(r.id) AS matches
FROM payments AS p LEFT JOIN code_and_year AS r ON p.id = r.id
GROUP BY p.id HAVING COUNT(r.id) <> 1;

SELECT 'Code only' AS rule, COUNT(*) AS rows_returned, COALESCE(SUM(amount),0) AS dollars
FROM code_only
UNION ALL
SELECT 'Code and year', COUNT(*), COALESCE(SUM(amount),0) FROM code_and_year;
SELECT * FROM code_and_year ORDER BY id;
SELECT * FROM exceptions ORDER BY id;
