# Problem definition

Status: the main dataset is the App Store, US only (Netflix and Disney+, 7 events). Google Play is a secondary view because its reviews are worldwide. Day 0 is decided. The hypotheses were written on 2026-12-22, before any rating, topic or text trend was looked at.

## Business problem

The pricing and retention team of a streaming service (simulated stakeholder) is planning its next US price increase. It needs to know how strong the public reaction is likely to be and how long it lasts, so it can choose the size, timing and wording of the increase.

## Questions

1. After a price increase, how much does the share of reviews complaining about price rise, and how many weeks until it returns to baseline?
2. Does a larger increase (in percent) go with a larger rise in complaints? Descriptive only: there are 6 usable events in the main dataset.
3. Do Netflix and Disney+ recover at different speeds? Spotify can only be compared in the worldwide Google Play data.

Worldwide comparison (supporting view): for the same 7 events, does the price-complaint share also move in the worldwide English Google Play reviews? The two sources differ in both country and device, so a gap between them is reported as it is, with no conclusion about iPhone against Android or about the US against other countries.

## Main metric

Price-complaint share = reviews tagged as price complaints / all reviews, per service, store and week. The count is always shown next to it.

## What we know and do not know (Rumsfeld Matrix)

| | Known | Unknown |
| --- | --- | --- |
| **Known** | Dates and sizes of 10 US price increases; which months each store covers | Size and length of the reaction; whether size of increase matters |
| **Unknown** | Domain knowledge we use without stating it, such as existing subscribers paying later than new ones | Surprises, such as Google Play showing far fewer reviews on 2026-03-26 and 27 for all three apps |

## What is day 0?

Prices are often announced well before anyone pays them.

| Event | Announced | New price starts | Days between |
| --- | --- | --- | --- |
| Disney+ 2023 | 2023-08-09 | 2023-10-12 | 64 |
| Disney+ 2024 | 2024-08-06 | 2024-10-17 | 72 |
| Disney+ 2025 | 2025-09-23 | 2025-10-21 | 28 |
| All others | same day, or existing subscribers billed later | | |

If day 0 is the start date, the Disney+ 2025 "before" period begins on the announcement day, so the baseline already contains the reaction.

**Decided 2026-12-21, before looking at any trend: day 0 is the announcement day for every event.** The start date is a robustness check.

## Which events count

Decided 2026-12-21, before looking at any result (`data/event_rules.csv`).

- **Size of the reaction, 6 events:** share in days 0 to 9 against the 28 days before, the same window for every event.
- **Recovery time, 5 events:** the same events without Netflix 2025-01-21, where the number of new star ratings jumped about tenfold from day 10, so the mix of reviewers may have changed.
- **Reported separately:** Disney+ 2023-08-09, with the same kind of jump from day 2.
- **With and without:** Disney+ 2025-09-23, because the Jimmy Kimmel boycott falls inside its baseline.

## Hypotheses (written by the project owner)

Each one names a direction and a number, so it can turn out wrong.

Written 2026-12-22. They are not edited after results are seen.

- **H1 (size and duration):** in the 10 days after a price increase is announced, the price-complaint share rises by at least 80 percentage points, and it is back to baseline after 3 weeks. The share of reviews that mention canceling and the share of 1 and 2 star reviews rise too.
- **H2 (size of increase):** a larger increase in percent does not lead to a larger rise in complaints; the reaction is about the same for every increase.
- **H3 (difference between services):** Disney+ returns to baseline sooner than Netflix, because it has fewer users.

How each one is judged:

- H1 is wrong on size if the rise is below 80 points, and wrong on duration if recovery takes clearly more or less than 3 weeks. The parts are reported separately.
- H2 predicts no difference. With 6 events, finding no clear link does not prove that there is none, so the result is reported as "no link found" at most.
- H3 rests on 2 Netflix and 3 Disney+ events, so it is descriptive. Disney+ also has fewer reviews, which makes its normal range wider and can make it look recovered sooner. To check this, Netflix is also measured on random subsamples as small as Disney+'s.
- Mentions of canceling are a sign of intent, not a count of lost subscribers.

## Limits known in advance

- Reviewers choose to write, so they are not a random sample of subscribers. The project compares changes over time, not levels.
- Some event windows overlap. A service whose own increase falls in or just before an event window cannot serve as the control for that event (`event_controls` view in `sql/schema.sql`).
- Association around an event is not proof of cause.
