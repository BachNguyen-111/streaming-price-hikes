# Makes the five small tables used by the notebook and the Tableau dashboard. They hold counts only, no review text.

import sqlite3
import pandas as pd

con = sqlite3.connect("data/processed/reviews.db")

reviews = pd.read_sql("""
    SELECT service, review_id, review_date, rating, is_english, word_count,
           COALESCE(review_title, '') || ' ' || COALESCE(review_text, '') AS text
    FROM reviews
    WHERE store = 'app_store' AND service IN ('Netflix', 'Disney+')
""", con)
reviews["text"] = reviews["text"].str.lower()

# 1. Bad reviews (1 and 2 stars) per day, June 2023 to December 2026
bad = reviews[(reviews["rating"] <= 2) & (reviews["is_english"] == 1) & (reviews["word_count"] > 0)].copy()
bad["price_words"] = bad["text"].str.contains("price|pricing|expensive|cost|hike|raise|raising|increas")
daily = bad.groupby(["service", "review_date"]).agg(
    bad_reviews=("review_id", "size"),
    price_words=("price_words", "sum"),
).reset_index()
daily["review_date"] = pd.to_datetime(daily["review_date"])
days_filled = []
for service, d in daily.groupby("service"):
    d = d.set_index("review_date")[["bad_reviews", "price_words"]].asfreq("D", fill_value=0)  # days without bad reviews count as 0
    d.insert(0, "service", service)
    days_filled.append(d.reset_index())
daily = pd.concat(days_filled)[["service", "review_date", "bad_reviews", "price_words"]]
daily.to_csv("reports/data/bad_reviews_daily.csv", index=False)

# 2. What each storm was about. The causes were found by reading the reviews.
storms = pd.read_csv("data/storm_causes.csv")
for i, storm in storms.iterrows():
    same_app = bad[bad["service"] == storm["service"]]
    during = same_app[same_app["review_date"].between(storm["start"], storm["end"])]
    storms.loc[i, "bad_reviews"] = len(during)
    storms.loc[i, "about_cause_%"] = 100 * during["text"].str.contains(storm["words"]).mean()
    storms.loc[i, "price_words_%"] = 100 * during["price_words"].mean()
    storms.loc[i, "price_words_usual_%"] = 100 * same_app["price_words"].mean()
storms.drop(columns="words").round(1).to_csv("reports/data/storms.csv", index=False)

# 3. What bad reviews are about, from the Haiku tags (weeks around the price increases)
tags = pd.read_csv("data/processed/tags/windows_v2.csv", dtype={"review_id": str})
topics = tags.merge(bad[["service", "review_id"]], on=["service", "review_id"])
topics = topics.groupby(["service", "topic"]).agg(
    bad_reviews=("review_id", "size"),
    price_complaints=("price_complaint", "sum"),
    cancel=("mentions_cancel", "sum"),
).reset_index()
topics.to_csv("reports/data/bad_review_topics.csv", index=False)

# 4. Counts per day around each price increase, from the Haiku tags
tags = tags.merge(reviews[["service", "review_id", "text"]], on=["service", "review_id"])
anime = tags["text"].str.contains("sbr|steel ball|ball run|jojo")
tags["off_topic"] = (anime | (tags["topic"] == "boycott")).astype(int)
tags.drop(columns="text").to_sql("tags", con, if_exists="replace", index=False)
con.execute("CREATE INDEX idx_tags ON tags (review_id)")

con.executescript(open("sql/event_days.sql").read())
days = pd.read_sql("SELECT * FROM event_days", con)
days.to_csv("reports/data/event_days.csv", index=False)

# 5. Before and after each price increase, off-topic reviews removed (for Tableau)
names = {"NFX-2023-10": "Netflix Oct 2023", "NFX-2025-01": "Netflix Jan 2025", "NFX-2026-03": "Netflix Mar 2026",
         "DIS-2024-10": "Disney+ Aug 2024", "DIS-2025-10": "Disney+ Sep 2025", "DIS-2026-09": "Disney+ Sep 2026"}
ba = days[(days["store"] == "app_store") & (days["raised_price"] == 1) & (days["day_n"] < 10)].copy()
ba["price_increase"] = ba["event_id"].map(names)
ba["period"] = ba["day_n"].apply(lambda n: "Before" if n < 0 else "After")
ba["reviews"] = ba["reviews"] - ba["off_topic"]
ba["price_complaints"] = ba["price"] - ba["off_topic_price"]
ba = ba.groupby(["service", "price_increase", "period"])[["reviews", "price_complaints"]].sum().astype(int)
ba.reset_index().to_csv("reports/data/before_after.csv", index=False)

print(len(daily), "days,", len(storms), "storms,", len(tags), "tagged reviews")
con.close()
