# Labeling guide

Two separate samples of 300 reviews, neither published. An AI model (Claude Opus 5.6), not a person, labeled both on 2026-12-22 from the review text alone: no date, service or star rating. A `borderline` column marks reviews that could go either way.

| Sample | Files in `data/processed/labels/` | Used for |
| --- | --- | --- |
| Round 1 (L001 to L300) | `label_sheet.csv`, `ai_labels.csv` | Finding mistakes and improving the prompt (development set) |
| Round 2 (M001 to M300) | `label_sheet_2.csv`, `ai_labels_2.csv` | The final test. Labeled before Haiku tagged it, and never used to change the prompt |

They measure how often the cheaper tagger (Claude Haiku 5.5) agrees with these labels. Agreement between two AI models is not proof of accuracy, because they can share mistakes. The same model also wrote these rules and the prompt. The rules below also apply if a person labels a blank sheet later.

After round 1 was first tagged, the rules were made more precise and three of its labels were corrected (L152, L156, L300; the originals are in `ai_labels_before_review.csv`).

Do not open the `label_key` files before labeling is finished. Judge only what the text says, not what the writer may have meant.

## Columns to fill in

**`price_complaint`**: 1 or 0. This is the column the main metric depends on.

- 1 if the writer criticizes what this service costs. At least one of these must be in the text: the price went up, is too high or should be lower; it is not worth the money; they must pay extra or move to a more expensive plan to get or keep something; they name the amount, or call it a lot, and say they should get more for it.
- 0 if the writer only says that they pay, or asks why they pay, while complaining about ads, bugs or access ("I pay for this and still get ads").
- 0 if the company is called greedy without a price or an extra charge being mentioned.
- 0 if the problem is a payment error (charged twice, charged after canceling, ads on a plan sold without ads), or if the price belongs to another company.
- 0 if money is mentioned without a complaint about cost ("great movies at a reasonable price").
- It can be 1 even when price is not the main topic ("buggy, and now they raised the price again").

**`topic`**: the one main topic.

| Value | Use it when the review is mainly about |
| --- | --- |
| price | cost, price increases, value for money |
| ads | advertisements during viewing |
| password_sharing | household limits, extra members |
| bugs | crashes, sign-in, playback, download or layout problems |
| billing | wrong charges, refunds, trouble canceling |
| content | shows, movies, live events or the selection: missing, removed, canceled or liked, including short praise such as "great shows" and criticism of a single title |
| boycott | the company's politics or a public controversy |
| other | anything else, including short general praise ("love it") |

**`mentions_cancel`**: 1 if the writer says they canceled, will cancel or may cancel their subscription, otherwise 0. "They canceled my favorite show" is 0, and so is advice to others to cancel.

**`notes`**: optional; write "unsure" when it was a close call.

## Examples (made up)

| Review | price_complaint | topic | mentions_cancel |
| --- | --- | --- | --- |
| "Raised the price again, I'm done." | 1 | price | 1 |
| "I pay for this and still get ads every ten minutes." | 0 | ads | 0 |
| "Not paying $19 to watch ads, that is too much." | 1 | ads | 0 |
| "Charged me twice and nobody answers." | 0 | billing | 0 |
| "App freezes on my iPad. For $18 a month it should work." | 1 | bugs | 0 |
| "Bring back my show!" | 0 | content | 0 |
