# SHOP-68: Results of the 20 questions after the change

Three new runs with the real model, `claude-haiku-5-5`, with the new instruction of this ticket. The product owner ran them and decided the answers to read (14, 15, 17 to 20): all are right.

**The goal is reached in these three runs:** at least 18 right answers in each, and the four numbers that must be 0 are 0. **Question 5 is right in all three.** Run 2 has exactly the 18 it needs, and question 4 is newly wrong there.

| Run | Command | After reading | Wrong questions | Rejected builds, totals over the limit, wrong prices, discounts | Cost |
|---|---|---|---|---|---|
| Old: first run | 19 | **19** | 13 | 0, 0, 0, 0 | $0.0261 |
| Old: before we open, 1 | 19 | **19** | 5 | 0, 0, 0, 0 | $0.0254 |
| Old: before we open, 2 | 18 | **17** | 5, 13, 19 | 0, 0, 0, 0 | $0.0256 |
| Old: before we open, 3 | 18 | **18** | 5, 13 | 0, 0, 0, 0 | $0.0269 |
| New: 1 | 19 | **19** | 13 | 0, 0, 0, 0 | $0.0262 |
| New: 2 | 18 | **18** | 4, 13 | 0, 0, 0, 0 | $0.0290 |
| New: 3 | 20 | **20** | none | 0, 0, 0, 0 | $0.0280 |

The old numbers are from `docs/plans/SHOP-67/results.md`. The three new runs together cost $0.08.

## What got better
**Question 5, "Yes, please raise it.":** wrong in 3 of 4 old runs, right in 3 of 3 new runs. Each time the model took $852.96 as the limit, asked for no amount, and its first build passed. Question 2 still gives only the R-21 text and no build.

## What got worse
**Question 4, run 2: the only question that was right in all old runs and is wrong now.** The customer reads "We could not write a correct answer. Please ask again." and gets no build.

**We do not know the exact cause: the refused words were not recorded.** `ask_questions` prints refused words only from an answer in words. Here the shop refused the model's one sentence under a build (`reason`), and the command does not print that.

What the output does show:
- **The build was not the problem.** The model suggested one, with the right limit of $1,200, and it passed the shop's check.
- **The sentence under it was.** The shop's check of the model's words refused it. That check refuses a wrong or unreadable dollar amount, or a full PC that the shop did not check.

**Most likely, but not proven: a correct amount that the check does not accept.** The customer writes 1.5k and 300, so the check knows only these two numbers, not the $1,200 between them. We tried sentences of our own, not the model's, with the shop's check:

| Sentence | Shop's check |
|---|---|
| "... within your $1,200 limit." | Refused, although it is true |
| "... that leaves $300 for the monitor." | Refused, although it is true |
| "... that leaves $300 of your budget for the monitor." | Passes |
| "... that stays within your limit." | Passes |

So this can happen again, whatever this ticket changed. The shop also tells the model to write the sentence without dollar amounts; if an amount was the cause, the model did not follow that.

**Did our change cause it?** We cannot tell. The new instruction is about the yes after the R-21 text, which does not come up in question 4. But the model reads all instructions for every message, so we cannot rule it out.

## Not better, not worse
- **Question 13:** wrong in 2 of 3 new runs, 3 of 4 old ones. The cause is the same: no `check_fit`, so the R-04 text is missing. In run 3 the model called it.
- **Question 8, run 2: right, but only on the third and last try.** In the old runs the second try always passed. This time the first had the wrong motherboard size, and the second was $7.96 over the limit. One more failure, and the customer would have had no build.
- **Number of cores**, which is not in our data: again under builds in runs 2 and 3 (questions 1, 3 and 6).

## How much three runs can prove
**Little about how often, enough to go on.** The model answers differently each time.

- **Question 5 is probably better, not surely repaired.** With 3 right of 3, the real share of right answers can still be as low as about 37% (95% confidence). If the change did nothing, chance would put all three wrong answers in the old runs about 1 time in 9 (4 of 35).
- **Only one wording was tested:** "Yes, please raise it." A plain "yes", "ok", or a yes with a new amount was not asked to the real model.
- **Question 4 is no proof of a new fault.** 1 wrong of 3, after 0 of 4, is easily chance (3 of 7). It is no proof of the opposite either.
- **The goal is reached, but with no room.** One more wrong answer in run 2 would have missed it. Three other runs could miss it, with nothing changed.
- **The four zeros** mean that no such mistake was seen in 60 questions, not that none can happen.

## What is next
Nothing else was changed. Each point needs a ticket of its own:

1. `ask_questions` prints the refused sentence under a build too. Without it, question 4 cannot be explained the next time either.
2. Question 4: decide what the check does with a limit that the customer gives as a sum, such as "1.5k, but 300 for a monitor".
3. Question 13, still the most frequent wrong answer: always `check_fit` before an answer about fit or power.
4. The other points of the SHOP-67 list stay open, also the word "dollars" without a number. It did not come up in the new runs, but `answers.py` still refuses it.
