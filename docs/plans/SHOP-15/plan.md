# SHOP-15: The lists show the reason or "Sold out" next to each part

## Context
Today the lists on the build page show only name, price and facts. The customer learns that a part does not fit after choosing it, and that it is sold out only after clicking "Put the build in the cart". After this ticket, both are next to the part in the list (R-07, R-16, and the last sentence of the R-05 example).

**How it works:** for each part in the open list, the page asks the fit module about that part together with the chosen parts in the *other* places. It shows only the problems that are about that part. The fit module does not change.

## Where the FSD disagrees with itself
The FSD says "No warning" means the page shows none of the texts. With this ticket, that can't be true for the lists:
- **Good build, memory list open:** RAM-0302 must have the R-02 text next to it (R-07).
- **R-06, example 3:** after "Remove" next to MB-0202, "the R-01 text is gone". If the motherboard list is open, R-07 puts that text next to MB-0202 again.

**Agreed:** on the build page, "no warning" and "gone" are about the chosen parts, so about the texts above the drawing. The definition in `docs/fsd.md` gets one sentence: *"On the build page this is about the chosen parts; the lists can still show texts next to other parts (R-07)."*

## Steps

1. **`demoparts/apps/basket/fit.py`**: a new function that returns the problems of one product next to other products, and only those about that product.

2. **`demoparts/build/parts.py`**: each part knows if it is sold out. `PutBuildView` in `demoparts/apps/basket/views.py` uses the same answer in place of its own check, so the list and the button cannot disagree.
   *Proves:* the existing sold-out tests still pass.

3. **`demoparts/build/views.py`, `build_page.html`, `build.css`**: the texts and "Sold out" next to each part, in the mockup's style.
   - R-01 to R-04 are red, and R-05 is not.
   - A sold-out part has a dashed border and no link, so a click changes nothing.
   - The chosen part has its reason in the list too, as in the mockup. The same text can then be on the page twice: above the drawing and in the list.
   - A part that sells out *after* it was chosen stays in the build, marked "Sold out". The button then refuses it, as today (R-06).

   *Steps 1 to 3 prove*, in `tests/test_build.py`:
   - `test_r07_motherboards_that_do_not_fit_have_the_reason`: all six are listed, exact texts next to MB-0202, MB-0204 and MB-0206, nothing next to the others
   - `test_r07_part_that_does_not_fit_can_be_chosen`: MB-0202 takes the place, the text stays, and both parts go into the cart
   - `test_r07_part_is_not_compared_with_the_one_it_replaces`: with CPU-0101 and MB-0202 chosen, MB-0201 has no text
   - `test_r07_only_the_reasons_about_the_part_itself`
   - `test_r07_reasons_of_other_rules_in_the_lists`: R-02, R-03 and R-04
   - `test_r05_unknown_value_shows_next_to_the_part`: only GPU-0401 chosen, the text is next to CASE-0503 only and is not red
   - `test_r16_sold_out_part_cannot_be_chosen`: MB-0201 is listed with "Sold out" and has no link
   - `test_r16_sold_out_part_that_does_not_fit_has_both_texts`: with CPU-0103
   - `test_r16_part_sold_out_after_the_choice_stays_in_the_build`

   The helpers `assert_problems` and `assert_no_problems` from SHOP-14 search the whole page. They will look only at the texts above the drawing.

4. **`docs/fsd.md`**: the sentence above.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the R-07 example in the running shop, and R-05 and R-16 on a copy of the database. A look at the page at 1280 and 390 pixels if a browser is available.

"Place order" does not change, so there are no new guest and signed-in cases. The existing ones run with the full test suite.

## Not in this ticket
- **The texts for the chosen parts** (SHOP-14, done).
- **A broken check** (R-17, SHOP-16). Until then an error in the fit module also breaks the build page.
- **The full comparison with the mockup**, and the texts inside the drawing (R-15, SHOP-17).
- **Hiding or sorting** parts that do not fit.
