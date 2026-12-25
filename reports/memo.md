# Memo: you are watching the wrong alarm

**To:** Customer experience and pricing teams (simulated stakeholder)

Ask anyone what people complain about in reviews, and they will say the price. So when bad reviews jump, the price gets the blame.

**In 3.5 years of Netflix and Disney+ reviews, bad reviews exploded nine times. Not one of those storms was mainly about price**, even though prices went up seven times.

![Netflix: bad reviews per day, with price increases marked](figures/storms_netflix.png)

![Disney+: bad reviews per day, with price increases marked](figures/storms_disney.png)

## What we found

**1. Events start storms.** On a normal day, Netflix gets about 12 bad reviews and Disney+ about 7.

| What happened | Bad reviews on the worst day |
| --- | --- |
| Disney suspends Jimmy Kimmel | 784 |
| Netflix's Tyson vs Paul stream keeps freezing | 699 |
| Netflix gives anime fans one episode and no date for the next | 380 |

**2. Star ratings can blame the wrong thing.** The anime storm began the day after Netflix announced a price increase. Low stars went from 27% to 74% of reviews, and it looked like a price backlash. It was fans asking for episode 2.

![Netflix reviews per day around March 26, 2026](figures/march_2026.png)

**3. Price is a slow burn.** In the first 10 days after each Netflix increase, there were 2.2 to 2.8 times as many price complaints per day as before. That is a clear jump, but too small to set off the storm alarm. Where we could follow them, they were still high 8 weeks later. No storm lasted more than 8 days. At Disney+, one of three increases had a clear rise.

**4. The slow burn is worth watching.** At Netflix, 25% of people who complain about price also mention canceling, against 4% of everyone else. Password limits do the same, and led to more cancel talk than price did (408 bad reviews against 278).

![Netflix: share of bad reviews that mention canceling, by topic](figures/cancel_netflix.png)

## What to do

1. **Run two alarms, not one.** A daily count of bad reviews catches storms. A weekly count of price complaints catches the slow burn. The star rating mixes them up.
2. **Read 20 reviews before blaming the price.** It would have been enough to spot the anime storm.
3. **After a price increase, plan 8 weeks of support, not one.**
4. **Prepare for live events and release dates the way you prepare for a price change.** They caused far bigger storms.

## Good to know

- Reviews show what people say. Whether they really cancel is only in company data, and linking the two is the next step.
- People who write reviews are not a random sample of customers.
- An AI model tagged the reviews. A larger AI model agreed with 91% of the price complaints it found.
- For Netflix 2026, the rise in price complaints shows in the share of reviews only after the anime reviews are removed, a step added after the first results.

All numbers and checks are in the [notebook](../notebooks/analysis.ipynb).
