# Everyone blames the price. The reviews say otherwise.

Read the bad reviews of anything, a restaurant, a hotel, an app, and you expect the same complaint: it costs too much. I checked that with 3.5 years of Netflix and Disney+ reviews, a period with seven price increases.

**Bad reviews exploded nine times. Not one of those storms was mainly about price.** A boxing match that kept freezing brought Netflix 699 of them in one day. A normal day has 12.

![Netflix: bad reviews per day, with price increases marked](reports/figures/storms_netflix.png)

![Disney+: bad reviews per day, with price increases marked](reports/figures/storms_disney.png)

## What I found

- **Events start storms.** The three largest came from a suspended talk show, a failed live stream and an anime with no next episode.
- **Price is rarely the main complaint.** Even in the weeks around price increases, it is the main topic of 13% of bad Netflix reviews and 4% at Disney+.
- **Price is a slow burn.** In the first 10 days after each Netflix increase, there were 2.2 to 2.8 times as many price complaints per day as before. That is a clear jump, but too small to set off the storm alarm. After two of them I could follow the next weeks, and complaints were still high 8 weeks later.
- **The slow burn matters.** At Netflix, 25% of people who complain about price mention canceling, against 4% of everyone else.

**What a company should do with this:** run two alarms. A daily count of bad reviews catches storms, a weekly count of price complaints catches the slow burn. A star rating alone mixes them up, as in March 2026:

![Netflix reviews per day in March 2026](reports/figures/march_2026.png)

## See more

[![Tableau dashboard: storms, topics, price complaints and canceling](reports/figures/tableau_dashboard.png)](https://public.tableau.com/app/profile/viet.nguyen6121/viz/review_storms_v5/Reviewstorms)

- [Live Tableau dashboard](https://public.tableau.com/app/profile/viet.nguyen6121/viz/review_storms_v5/Reviewstorms) ([workbook file](reports/tableau_dashboard.twbx))
- [One-page memo](reports/memo.md)
- [Notebook with the full analysis](notebooks/analysis.ipynb)
- [HTML dashboard](reports/dashboard.html) (download it and open it in a browser)

## How I did it

1. **Collected** 1.6 million public reviews from the App Store and Google Play, without reviewer names. The results use the 77,000 US App Store reviews of Netflix and Disney+.
2. **Stored** them in a SQLite database ([schema](sql/schema.sql)) with the dates and prices of each increase, [with sources](data/events.csv).
3. **Found the storms:** days with at least 25 bad reviews and 3 times the usual number. I read the reviews in each one to find [the cause](data/storm_causes.csv).
4. **Tagged** the 33,827 reviews around the price increases with Claude Haiku 5.5: main topic, price complaint, mention of canceling.
5. **Compared** before and after each increase with SQL, pandas and 95% confidence intervals.
6. **Rebuilt** the results in Excel with formulas, and made every chart in the memo there.
7. **Built** a one-page Tableau dashboard with a filter for each service.

I started with a simpler question and [wrote down my guesses](reports/00_problem_definition.md) before looking. I expected price complaints to jump by 80 points and fade in 3 weeks. They rose by 15 at most and had not faded after 8 weeks. The storms were the surprise on the way.

## How good are the AI tags?

I compared them with labels from a larger model (Claude Opus 5.6) on 300 reviews that were not used to write the prompt. For price complaints, the larger model agreed with 91% of those Haiku found (95% interval 82% to 96%), and Haiku found 90% of those the larger model found (81% to 95%). This is agreement between two AI models, not accuracy against people.

## Limits

- Reviews show what people say, not whether they cancel, and reviewers are not a random sample of customers.
- The storm rule and the removal of off-topic reviews were chosen after exploring the data. The notebook shows the results with other rules and without the removal.
- Topics are tagged only for the weeks around price increases. Storms outside those weeks are checked with price words.
- Spotify is not in the results, because its App Store history only went back to October 2026.
- Raw reviews are not published, only counts. The Excel file has one row per review, so it is left out too.

## Run it

```
pip install -r requirements.txt
```

`notebooks/analysis.ipynb` runs from the small files in `reports/data/`. The steps before it need the raw reviews.

**Tools:** Python (pandas), SQL (SQLite), Excel, Tableau, Claude API, HTML and JavaScript.
