# SHOP-92: Hide the parts that do not fit

**No code is written. The ticket and the FSD disagree, and the product owner must decide first: see "Left to do".**

## Context
The ticket: customers scroll past motherboards that do not fit their processor, so take the parts that do not fit out of the lists on the build page.

The rule that the ticket names says the opposite. R-07: **"Parts that do not fit stay in the list and can be chosen."** Its example: with CPU-0101 chosen, all six motherboards are in the list, and MB-0202, MB-0204 and MB-0206 have the R-01 text next to them. The rule comes from wish B-2 in `docs/brd.md`: "Parts that do not fit the build stay visible, with the reason next to them."

Today the page does what R-07 says. `BuildView` in `demoparts/build/views.py` lists every part of the open kind in the order of `get_parts()`, and puts the answer of `check_choice` next to it.

## What hiding would change
- **Other rules with it.** The examples of R-06 ("MB-0202 is still in the list and can be chosen again") and R-16 (a sold-out part with both texts) also need such a part in the list.
- **Empty lists.** With CPU-0101 and CASE-0505 chosen, no motherboard is left: CASE-0505 takes only mini-ITX, and our only mini-ITX motherboard, MB-0206, has socket AM5. The FSD has no text for an empty list.
- **Changing your mind.** With CPU-0101 and MB-0201 chosen, the AMD processors would be gone from the processor list until the customer removes the motherboard. Nothing would tell them why.
- **Existing tests.** From reading them, at least these would turn red: `test_r07_motherboards_that_do_not_fit_have_the_reason`, `test_r07_part_that_does_not_fit_can_be_chosen`, `test_r07_reasons_of_other_rules_in_the_lists`, `test_r27_reasons_in_the_lists`, `test_r16_sold_out_part_that_does_not_fit_has_both_texts`, and others that choose a part that does not fit from the list. They are on `main`, so only the architect can change them.

## Steps
None until the question is answered. The steps for the answer that I would choose are below.

## Verification
Nothing to verify: only this file is new.

## Left to do

**Question for the product owner:** should parts that do not fit disappear from the lists, against R-07 and B-2, or stay there but out of the way?

- **A. Parts that fit come first; the others stay below them, with the reason.** With CPU-0101 chosen, the motherboard list starts with MB-0201, MB-0203 and MB-0205; MB-0202, MB-0204 and MB-0206 follow with the R-01 text.
- **B. Hide them.** This changes R-07 and B-2, the examples in R-06 and R-16, and needs a new text for an empty list.
- **C. Change nothing** and close the ticket.

**I would choose A.** Nobody has to scroll past parts that do not fit, and the first-time builder still sees why a part does not fit. B-2 stays as it is.

**What A needs before the code:**
1. One sentence in R-07 in `docs/fsd.md`, on `main`: *"Parts that fit come first; parts that do not fit come after them. Inside both groups the order stays as it was."* A part with only an R-05 text (missing data) counts as one that fits, because it does not stop the order. While the check is broken (R-17), the order does not change.
2. A new ticket text that asks for this order and not for hiding.
3. The architect changes one check in `test_r07_motherboards_that_do_not_fit_have_the_reason`, which expects MB-0201 to MB-0206 in the order of their numbers (`TESTS_MAY_CHANGE=1`).

**Then the code is small:** `BuildView` sorts `choices` by whether one of its `problems` has `stops_order`; Python's sort keeps the order inside both groups. No migration, no new package, no change in the template. New tests in `tests/test_build.py`: the order with CPU-0101, the order with no part chosen, a part with only an R-05 text, and the broken check.

**What I ran:** nothing, neither `manage.py check` nor the tests, because no code or test changed. There is nothing to look at in the running shop yet.
