-- Data quality checks. Each query is preceded by a "-- name:" line that
-- src/build_db.py uses as a heading. None of them reads ratings over time or
-- review text, so they are safe to run before the hypotheses are written.

-- name: Rows and distinct review ids (must match)
SELECT store, service, COUNT(*) AS row_count, COUNT(DISTINCT review_id) AS distinct_ids
FROM reviews
GROUP BY store, service;

-- name: Date coverage
SELECT store, service, MIN(review_date) AS first_day, MAX(review_date) AS last_day,
       COUNT(DISTINCT review_date) AS days_with_reviews,
       CAST(julianday(MAX(review_date)) - julianday(MIN(review_date)) + 1 AS INTEGER) AS days_in_range
FROM reviews
GROUP BY store, service;

-- name: Missing values
SELECT store, service,
       SUM(CASE WHEN review_text IS NULL OR TRIM(review_text) = '' THEN 1 ELSE 0 END) AS empty_text,
       ROUND(100.0 * SUM(CASE WHEN app_version IS NULL THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_no_version
FROM reviews
GROUP BY store, service;

-- name: Google Play days with under 50% of the surrounding 29-day average
-- The baseline is a centered moving average, not a quarterly one: volume drifts
-- within a quarter, and a quarterly baseline raised false alarms.
WITH daily AS (
    SELECT service, review_date, COUNT(*) AS n
    FROM reviews
    WHERE store = 'google_play'
    GROUP BY service, review_date
),
local_average AS (
    SELECT service, review_date, n,
           AVG(n) OVER (PARTITION BY service ORDER BY review_date
                        ROWS BETWEEN 14 PRECEDING AND 14 FOLLOWING) AS avg_n,
           MIN(review_date) OVER (PARTITION BY service) AS first_day,
           MAX(review_date) OVER (PARTITION BY service) AS last_day
    FROM daily
)
SELECT review_date, COUNT(*) AS services_affected,
       GROUP_CONCAT(service || ' ' || CAST(ROUND(100.0 * n / avg_n) AS INTEGER) || '%', ', ') AS pct_of_average
FROM local_average
WHERE n < 0.5 * avg_n
  AND review_date > first_day AND review_date < last_day  -- edge days are partial
GROUP BY review_date
ORDER BY review_date;

-- name: Price events whose 12-week window is fully covered, by store
SELECT e.event_id, e.day0, e.window_start, e.window_end, c.store,
       CASE WHEN e.window_start >= c.first_day AND e.window_end <= c.last_day
            THEN 'yes' ELSE 'no' END AS covered
FROM study_events AS e
INNER JOIN (
    SELECT store, service, MIN(review_date) AS first_day, MAX(review_date) AS last_day
    FROM reviews GROUP BY store, service
) AS c ON c.service = e.service
ORDER BY c.store, e.day0;

-- name: Clean control services per event (see the event_controls view)
SELECT event_id, day0,
       COALESCE(GROUP_CONCAT(CASE WHEN is_clean = 1 THEN control_service END, ', '), 'NONE') AS clean_controls,
       COALESCE(GROUP_CONCAT(CASE WHEN is_clean = 0 THEN control_service || ' (' || conflicts || ')' END, ', '), '-') AS excluded
FROM event_controls
GROUP BY event_id, day0
ORDER BY day0;

-- name: App Store events: is the control service clean, and covered by App Store reviews?
WITH coverage AS (
    SELECT service, MIN(review_date) AS first_day, MAX(review_date) AS last_day
    FROM reviews WHERE store = 'app_store' GROUP BY service
)
SELECT k.event_id, k.day0, k.control_service,
       CASE WHEN k.is_clean = 1 THEN 'yes' ELSE 'no (' || k.conflicts || ')' END AS clean,
       CASE WHEN e.window_start >= cc.first_day AND e.window_end <= cc.last_day
            THEN 'yes' ELSE 'no' END AS control_covered
FROM event_controls AS k
INNER JOIN study_events AS e ON e.event_id = k.event_id
INNER JOIN coverage AS own ON own.service = k.service
       AND e.window_start >= own.first_day AND e.window_end <= own.last_day
INNER JOIN coverage AS cc ON cc.service = k.control_service
ORDER BY k.day0, k.control_service;

-- name: Text flags (whole period only, so no trend is visible)
SELECT store, service, COUNT(*) AS row_count,
       SUM(1 - is_english) AS not_english,
       ROUND(100.0 * SUM(1 - is_english) / COUNT(*), 1) AS pct_not_english
FROM reviews
GROUP BY store, service;

-- name: Rules for the App Store events
SELECT event_id, day0, window_start, last_day_used, use_for_size, use_for_recovery, COALESCE(flag, '-') AS flag
FROM main_events
ORDER BY day0;
