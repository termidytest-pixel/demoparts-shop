# SHOP-64: The customer gets a full build that fits and is within the limit

## Context
Today the assistant only finds parts and answers in words. After this ticket it can suggest a full build. The shop checks the build before the customer sees it (R-20). If the limit is too low, the customer reads what the cheapest full PC costs (R-21), and if the fit check is broken, the R-17 text. The ticket and the FSD agree. Design: decision 0002, points 2 and 3.

**Agreed with the plan:**
- **The shop ends the message.** A build that passes is shown at once, with no further request to the model. The model's only words next to it are its one sentence.
- **"Yes" to the R-21 question** without a new amount makes the named price the new limit ($852.96).
- **"Small" is an instruction to the model** (CASE-0501 or CASE-0502). The shop does not check it, because the model sends only the parts, the limit and the reason (FSD, "The Claude API").
- **A build in the conversation keeps the prices it was shown with**, also if a price changes later. A new suggestion always reads the database again.
- **Known gap: a build written in plain words.** The model is told never to do this, but nothing stops it yet. The check comes in SHOP-66 (a comment there says so). Until then, the assistant stays off.

## Steps

1. **`demoparts/assistant/builds.py`** (new): checks a suggested build and finds the cheapest one.
   - **A build passes** with six known parts in the right places, all in stock, no problem from `fit.py` (not R-05 either), a total up to the limit, and a reason.
   - **The cheapest PC** is found by adding parts from the lowest price up and dropping a combination as soon as it does not fit. Sold-out parts are left out.
   - **The order of the answers:** broken check → R-17 text; no build possible at all → "could not find" text; limit below the cheapest → R-21 text; then the suggested build itself.

   *Proves*, in `tests/test_assistant.py`:
   - `test_r20_build_at_exactly_the_limit_passes`, and one cent less does not
   - `test_r20_build_that_does_not_pass`: does not fit, missing data, sold out, unknown part, wrong place, no reason, unreadable limit
   - `test_r21_cheapest_pc_costs_852_96`
   - `test_r21_cheapest_pc_leaves_out_what_is_sold_out_or_does_not_fit`

2. **`demoparts/assistant/questions.py`, `conversation.py`**: the question `suggest_build`, with six part numbers, the limit or nothing, and the reason.
   - A build that fails goes back to the model with the reasons. If it is over the limit, the model also gets the part numbers of the cheapest build.
   - After the third failed try for one message, the customer reads the "could not find" text and nothing more is sent. An unreadable suggestion counts as a try.
   - Later messages give the model the shown build as words, so "a cheaper one" works.
   - The instructions change: suggest every full PC through `suggest_build`, also when the limit looks too low, and write no dollar amounts in the reason.

   *Proves*, with a false `ask_model`:
   - `test_r20_build_that_does_not_fit_is_never_shown`: FSD example 2, CPU-0101 with MB-0202; the second try passes
   - `test_r20_three_tries_for_one_message`, and the next message has three again
   - `test_r20_two_builds_in_one_answer_are_two_tries` (added during the work)
   - `test_r20_no_build_is_possible`
   - `test_r21_limit_is_too_low`: the FSD example with $700, the text and no build
   - `test_r21_customer_agrees_to_the_price`
   - `test_r17_broken_check_shows_its_text_and_no_build`
   - `test_model_gets_the_shown_build_in_the_next_message`
   - the R-25 tests, extended to `suggest_build`

3. **`templates/oscar/assistant/assistant_page.html`, `static/demoparts/assistant.css`**: the build in the answer. It shows the reason, six rows with kind, name and price, "Total: …" and "We do not sell drives and coolers."

   *Proves:*
   - `test_r20_page_shows_the_build`: FSD example 1 with the good build, "Total: $972.96"
   - `test_r20_names_and_prices_come_from_the_database`
   - `test_r20_reason_is_never_html`

4. **`CLAUDE.md`**: a short note on `builds.py` and the three tries.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then, in the running shop with a false model at 1280 and 390 pixels: both R-20 examples, the R-21 example and a broken check.

A false model cannot show whether the real one follows the new instructions or finishes within 30 seconds. That needs a few real messages with a key: the $1,000 and $700 examples, then "Yes".

"Place order" does not change, so it gets no new cases. The existing guest and signed-in ones run with the full suite.

## Not in this ticket
- **The cart button and "Change this build"** (R-23): SHOP-65.
- **Questions about parts, links on names and the check of dollar amounts** (R-24, R-22): SHOP-66. Until then, nothing checks an amount in the model's sentence.
- **The motherboard against the case.** The assistant can suggest an ATX board in a small case, such as MB-0205 in CASE-0502. The ticket says this has its own ticket, but there was none on the board on 2026-12-27.
