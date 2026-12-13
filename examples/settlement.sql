-- SQLite. A statement and a received feed are independent snapshots
-- of the same settlement period. Values are signed integer cents in USD.
-- An event ID must identify one immutable account / amount pair.
-- Corrections arrive as new events. Hold this batch on any discrepancy.
WITH distinct_events AS (
    SELECT DISTINCT event_id, account, cents FROM received
),
versions AS (
    SELECT event_id, COUNT(*) AS variants
    FROM distinct_events
    GROUP BY event_id
),
ids AS (
    SELECT event_id FROM statement
    UNION
    SELECT event_id FROM versions
),
comparison AS (
    SELECT i.event_id,
           s.account AS expected_account, s.cents AS expected_cents,
           d.account AS actual_account, d.cents AS actual_cents,
           CASE
             WHEN v.variants > 1 THEN 'CONFLICT'
             WHEN s.event_id IS NULL THEN 'UNEXPECTED'
             WHEN v.event_id IS NULL THEN 'MISSING'
             WHEN d.account <> s.account THEN 'WRONG_ACCOUNT'
             WHEN d.cents <> s.cents THEN 'WRONG_AMOUNT'
             ELSE 'MATCH'
           END AS status
    FROM ids i
    LEFT JOIN statement s ON s.event_id = i.event_id
    LEFT JOIN versions v ON v.event_id = i.event_id
    -- Never guess which version is right when the same ID disagrees.
    LEFT JOIN distinct_events d ON d.event_id = i.event_id AND v.variants = 1
)
SELECT * FROM comparison ORDER BY event_id;
