-- Schema for data/processed/reviews.db (SQLite).
-- reviews is the fact table; services and events are dimension tables.
-- events.csv has one row per event and plan. Here it is split in two so that an
-- event's dates are stored once (events) and its prices once per plan (event_prices).

DROP VIEW IF EXISTS main_events;
DROP VIEW IF EXISTS event_controls;
DROP VIEW IF EXISTS study_events;
DROP TABLE IF EXISTS event_rules;
DROP TABLE IF EXISTS event_prices;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS services;

CREATE TABLE services (
    service   TEXT PRIMARY KEY,
    in_scope  INTEGER NOT NULL CHECK (in_scope IN (0, 1))  -- 1 if reviews were collected
);

CREATE TABLE events (
    event_id       TEXT PRIMARY KEY,
    service        TEXT NOT NULL REFERENCES services (service),
    event_type     TEXT NOT NULL,
    announce_date  TEXT,  -- YYYY-MM-DD, NULL if not verified
    effective_date TEXT,  -- YYYY-MM-DD, NULL if not verified
    CHECK (announce_date IS NOT NULL OR effective_date IS NOT NULL)
);

CREATE TABLE event_prices (
    event_id    TEXT NOT NULL REFERENCES events (event_id),
    plan        TEXT NOT NULL,
    old_price   REAL NOT NULL,
    new_price   REAL NOT NULL,
    change_usd  REAL NOT NULL,
    change_pct  REAL NOT NULL,
    source_url  TEXT NOT NULL,
    notes       TEXT,
    PRIMARY KEY (event_id, plan)
);

-- How each App Store event may be used, decided before any result was seen.
CREATE TABLE event_rules (
    event_id         TEXT PRIMARY KEY REFERENCES events (event_id),
    use_for_size     INTEGER NOT NULL CHECK (use_for_size IN (0, 1)),
    use_for_recovery INTEGER NOT NULL CHECK (use_for_recovery IN (0, 1)),
    days_used        INTEGER NOT NULL CHECK (days_used BETWEEN 1 AND 56),  -- days from day 0
    flag             TEXT,
    reason           TEXT
);

CREATE TABLE reviews (
    store           TEXT NOT NULL CHECK (store IN ('google_play', 'app_store')),
    service         TEXT NOT NULL REFERENCES services (service),
    review_id       TEXT NOT NULL,
    review_ts_utc   TEXT NOT NULL,  -- YYYY-MM-DD HH:MM:SS
    review_date     TEXT NOT NULL,  -- UTC calendar day
    week_start      TEXT NOT NULL,  -- Monday of the UTC week
    rating          INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    review_title    TEXT,
    review_text     TEXT,
    app_version     TEXT,
    thumbs_up       INTEGER,
    developer_reply TEXT,
    reply_ts_utc    TEXT,
    is_english      INTEGER NOT NULL CHECK (is_english IN (0, 1)),
    mentions_money  INTEGER NOT NULL CHECK (mentions_money IN (0, 1)),  -- broad keyword match, not a complaint label
    word_count      INTEGER NOT NULL,
    PRIMARY KEY (store, service, review_id)
);

CREATE INDEX idx_reviews_week ON reviews (service, store, week_start);

-- Price increases under study. Day 0 is the first public date: the announcement,
-- decided 2026-12-21 before any trend was looked at.
CREATE VIEW study_events AS
SELECT e.event_id, e.service,
       COALESCE(e.announce_date, e.effective_date) AS day0,
       e.effective_date,
       date(COALESCE(e.announce_date, e.effective_date), '-28 days') AS window_start,
       date(COALESCE(e.announce_date, e.effective_date), '+55 days') AS window_end  -- 8 full weeks from day 0
FROM events AS e
INNER JOIN services AS s ON s.service = e.service AND s.in_scope = 1
WHERE e.event_type = 'price_increase';

-- Every event paired with the other services. A service is a clean control only if
-- none of its own announcements or price starts falls inside the event window or in
-- the 8 weeks before it, when its own reaction could still be running.
CREATE VIEW event_controls AS
SELECT ev.event_id, ev.service, ev.day0, c.service AS control_service,
       CASE WHEN COUNT(o.event_id) = 0 THEN 1 ELSE 0 END AS is_clean,
       GROUP_CONCAT(o.event_id, ', ') AS conflicts
FROM study_events AS ev
INNER JOIN services AS c ON c.in_scope = 1 AND c.service <> ev.service
LEFT JOIN study_events AS o
       ON o.service = c.service
      AND (o.day0 BETWEEN date(ev.window_start, '-56 days') AND ev.window_end
        OR o.effective_date BETWEEN date(ev.window_start, '-56 days') AND ev.window_end)
GROUP BY ev.event_id, ev.service, ev.day0, c.service;

-- The App Store events with their rules. last_day_used is the end of the "after" period.
CREATE VIEW main_events AS
SELECT e.event_id, e.service, e.day0, e.window_start,
       date(e.day0, '+' || (r.days_used - 1) || ' days') AS last_day_used,
       r.use_for_size, r.use_for_recovery, r.flag, r.reason
FROM study_events AS e
INNER JOIN event_rules AS r ON r.event_id = e.event_id;
