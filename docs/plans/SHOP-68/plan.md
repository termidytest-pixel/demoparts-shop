# SHOP-68: After "yes, please raise it", the customer gets the cheapest PC

## Context
In 3 of the 4 runs of SHOP-67, the answer to "Yes, please raise it." was wrong (question 5). The model asked for a new amount instead of suggesting the build for $852.96. After this ticket, a yes without an amount makes that price the limit, and the model suggests a build at once (R-21). The ticket and the FSD agree.

The shop's side already works: `test_r21_customer_agrees_to_the_price` covers it with a false model. If the first build is over $852.96, the shop tells the model which six parts cost exactly that. So only the instruction changes.

## Steps

1. **`demoparts/assistant/conversation.py`**, only in `INSTRUCTIONS`. The point about the limit now ends with "If they agree to that price without a new amount, that price is their new limit. Never raise a limit yourself." These two sentences go, and a new point follows it:

   > - After the shop's text "The cheapest full PC in our shop costs ... Do you want to raise your limit?", any yes without a new amount, also "yes, raise it", means that the price in that text is the customer's new limit. Do not ask for an amount: call suggest_build in this same answer, with that price as the limit. If the customer names a new amount, that amount is the limit. Without a yes or a new amount, the limit stays as it was: never raise it yourself.

   This quotes the text that the model sees in the conversation, says what to do, and limits "never raise" to the case without a yes. The last two were the possible causes in the SHOP-67 results, but neither is proven.

   *Proves:* R-21, but only with the real model (step 2). There is no new test, because a false model does not read the instructions.

2. **Three runs with the real model, by the product owner**, after the tests pass: `python manage.py ask_questions --times 3`. By the old runs, it costs about $0.08. The product owner decides the answers marked "please read" (14, 15, 17 to 20).

3. **`docs/plans/SHOP-68/results.md`** (new): the three new runs next to the old ones.
   - **For each run:** right answers after reading, wrong questions, the four numbers that must be 0, and the cost.
   - **Also if it got worse:** every question that was right before and is wrong now, by name.
   - **The goal:** reached or not, at least 18 of 20 in each run and all four numbers 0.

## Verification
- `python manage.py check` and `python manage.py test`.
- The three runs: question 5 gives the build for $852.96, and question 2 still gives only the R-21 text and no build.

The one commit comes after the results, so it holds the change and its proof together. If question 5 is still wrong or the goal is missed, that is written down, and the product owner decides before another wording is tried.

## Not in this ticket
- **The word "dollars" without a number** (`answers.py`). If the model still asks for an amount, the customer can still read "We could not write a correct answer."
- **Question 13** (`check_fit`), **question 19** and other claims that are not in our data, **question 4** (the misread limit), and **the motherboard sizes** in the part data.
- **The 20 questions** and their right answers.
