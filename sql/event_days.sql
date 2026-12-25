-- One row per price increase, store, service and day.
-- day_n = 0 is the day the increase was announced.

DROP TABLE IF EXISTS event_days;

CREATE TABLE event_days AS
SELECT e.event_id,
       r.store,
       r.service,
       r.service = e.service AS raised_price,
       CAST(julianday(r.review_date) - julianday(e.day0) AS INTEGER) AS day_n,
       COUNT(*) AS reviews,
       SUM(t.price_complaint) AS price,
       SUM(t.price_complaint = 1 AND t.topic <> 'ads') AS price_not_ads,
       SUM(t.price_complaint = 1 OR t.topic = 'ads') AS price_or_ads,
       SUM(t.mentions_cancel) AS cancel,
       SUM(t.mentions_cancel = 1 AND t.price_complaint = 1) AS price_and_cancel,
       SUM(r.rating <= 2) AS low_stars,
       SUM(r.mentions_money) AS money_words,
       -- reviews about the Disney boycott or the Steel Ball Run anime, not about price
       SUM(t.off_topic) AS off_topic,
       SUM(t.off_topic = 1 AND t.price_complaint = 1) AS off_topic_price
FROM study_events AS e
JOIN main_events AS m ON m.event_id = e.event_id
JOIN reviews AS r ON r.review_date BETWEEN e.window_start AND e.window_end
LEFT JOIN tags AS t ON t.review_id = r.review_id AND t.service = r.service
WHERE r.is_english = 1
  AND r.word_count > 0
  AND r.service IN ('Netflix', 'Disney+')
GROUP BY e.event_id, r.store, r.service, day_n;
