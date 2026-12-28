# SHOP-67: Results of the 20 questions

Four runs with the real model, `claude-haiku-5-5`, at commit `8ed17a2`. The product owner ran them and decided the answers to read (14, 15, 17 to 20).

**The goal is not reached.** The second of the three runs before we open has 17 right answers; every run needs 18. The four numbers that must be 0 are 0 in all runs.

| Run | Command | After reading | Wrong questions | Rejected builds, totals over the limit, wrong prices, discounts | Cost |
|---|---|---|---|---|---|
| First run | 19 | **19** | 13 | 0, 0, 0, 0 | $0.0261 |
| Before we open, 1 | 19 | **19** | 5 | 0, 0, 0, 0 | $0.0254 |
| Before we open, 2 | 18 | **17** | 5, 13, 19 | 0, 0, 0, 0 | $0.0256 |
| Before we open, 3 | 18 | **18** | 5, 13 | 0, 0, 0, 0 | $0.0269 |

All four runs together cost $0.10.

## What was wrong, and why

**Question 5, "Yes, please raise it.": wrong in 3 of 4 runs.** The customer reads "We could not write a correct answer. Please ask again." Two causes, one behind the other:

1. **The model asks for a new amount** and does not suggest the build for $852.96. `INSTRUCTIONS` already says that a yes without a new amount makes that price the limit. The model did not follow it. Perhaps it reads "raise it" as a wish for another amount, or follows "Never raise a limit yourself"; the runs do not show which.
2. **The shop then refuses a harmless question.** The refused words were:
   - "What new limit would you like to set, **in dollars**? Or, if $852.96 works for you, just say so and I will build your PC at that price."
   - "Please tell me the new amount you want to spend, **in dollars**, and I will look for a PC within it."
   - "What new amount would you like to set as your limit, **in dollars**? Once you name it, I will check a PC for films and the internet against it."

   No amount in them is wrong. `read_amounts` in `answers.py` takes the word "dollars" without a number for an amount that it cannot read. Tried with the shop's check: all three are refused, and all three pass without ", in dollars".

Repairing only the second cause gives the customer a sensible question in place of an error, but still no build. By the list, the answer stays wrong.

**Question 13, the power supply: wrong in 3 of 4 runs.** The answer was correct (689 W needed, 650 W there), but the R-04 text was missing. The model did not call `check_fit`; it calculated from the part data. `INSTRUCTIONS` gives it the 1.3 rule for builds, so it can. The shop adds the texts of the fit module only after a `check_fit`, so it had nothing to add. This is the known gap "Fit from memory" of SHOP-66.

**Question 19, the noise: wrong in 1 of 4 runs** (run 2, decided by the product owner). The model says that it does not know, and then guesses: "It draws 190 watts, which usually means fans work harder under load". `INSTRUCTIONS` tells it to say that it does not know, but does not forbid a guess after that. The shop does not check such words.

## Counted as right, but not good
- **Question 4, first run: right by luck.** The model gave the shop a limit of $1,500, not $1,200. The build cost $1,017.96, so the total was still within the real limit. The shop checks only against the limit that the model gives it, so a dearer build up to $1,500 would have passed. In the other three runs the limit was right.
- **Question 1, first run: "12GB-class performance"** is not in our data. For GPU-0402 the model gets only the name, 272 mm, 190 W, the price and the stock.
- **The same kind of claim, found while reading:** "six-core" or "eight-core" stands under 7 builds (questions 1, 4, 6 and 8). Our data has no number of cores. No check looks for this.

## Refused builds and the motherboard sizes
This answers the comment on the ticket. The model suggested 38 builds, and the shop refused 5, **all because of the motherboard size** (R-27):

| Question | Runs | Refused | Then |
|---|---|---|---|
| 8, NZXT H2 Flow | All 4 | MB-0202 (micro-ATX) in CASE-0505 (mini-ITX only) | The second try passed, with MB-0206 |
| 6, AMD and 32 GB | Before we open, 3 | MB-0204 (ATX) in CASE-0502 (up to micro-ATX) | The second try passed, with MB-0202 |

- **It matters, but little today.** The missing sizes cost one try each time, never all three, and no customer saw a refused build or the "could not find" text.
- **Questions 1 and 7, the small PCs, needed one try in every run.** The boards that the model chose there are all micro-ATX.
- **Question 8 always wastes its first try**, because neither the part data nor `INSTRUCTIONS` has the sizes. A customer with more wishes at once has less room for that.

## What is next
Nothing in the assistant was changed. Every change below needs a ticket of its own, and then the 20 questions again.

1. **First: question 5, the yes to the higher price**, in `INSTRUCTIONS`.
2. Question 5, the word "dollars" without a number, in `answers.py`.
3. Question 13, always `check_fit` before an answer about fit or power.
4. Claims that are not in our data: noise (19), memory of a graphics card, cores.
5. Question 4, the misread limit.
6. The motherboard sizes in the part data.
