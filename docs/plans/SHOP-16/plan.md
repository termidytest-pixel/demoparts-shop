# SHOP-16: If the check breaks, the cart and the build page still work, but nobody checks out

## Context
Today an error in the fit module breaks the cart, the build page and the checkout with an error page. After this ticket, the cart and the build page show the R-17 text once and keep working. The checkout sends the customer back to the cart, and no order is made. When the check works again, the customer can order.

**How it works:** `fit.py` is the only place that asks the fit module, so the error is caught there. It is logged, and the answer becomes a single R-17 problem that stops the order. A broken check therefore never looks like "nothing wrong". Design: decision 0001, point 2.

The ticket and the FSD agree.

## Steps

1. **`demoparts/apps/basket/fit.py`**: one function asks the module for all three pages.
   - It catches an error in the module, or in preparing the parts for it.
   - It also treats an answer the shop cannot read (not a list of problems) as broken.
   - It logs the error with its traceback. This needs no new settings: Python writes it to the server's error output.

   The cart template needs no change: it already shows every problem that stops the order in red.

   *Proves,* in `tests/test_cart.py`:
   - `test_r17_cart_shows_the_text_once_in_place_of_the_others`: CPU-0101 + two of MB-0202, so the R-01 and R-12 texts are replaced
   - `test_r17_parts_can_be_added_and_removed`
   - `test_r17_unreadable_answer_is_a_broken_check`: `None`, and a list of something else
   - `test_r17_error_is_logged`

2. **`demoparts/apps/checkout/session.py`**: R-17 sends the customer back to the cart without the R-11 text, as R-12 already does.

   *Proves,* in `tests/test_checkout.py`:
   - `test_r17_place_order_with_broken_check_as_guest`, `..._signed_in`: example 1 in full, from the open checkout to the order after the repair
   - `test_r17_proceed_to_checkout_goes_back_to_cart_as_guest`, `..._signed_in`: CPU-0101 + MB-0202, with no R-11 text

3. **`demoparts/build/views.py`**: the page asks about the chosen parts and about each part in the open list. If any of these checks breaks, the R-17 text shows once above the drawing, and the lists show no reasons. "Sold out" stays. The page stops asking after the first error, so one page view writes one error to the log.

   *Proves,* in `tests/test_build.py`:
   - `test_r17_good_build_with_broken_check`: example 2, with the text, "Total: $972.96" and six parts in the cart after the click
   - `test_r17_parts_can_be_chosen_and_removed`
   - `test_r17_check_that_breaks_only_in_the_list`: the text still shows once, and no reasons show
   - `test_r17_sold_out_still_shows`

4. **`CLAUDE.md`**: the note on fit checks says that `fit.py` turns a broken check into R-17, and that nothing should call `check_build` past it.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then both R-17 examples in the running shop, on a copy of the database with the check broken on purpose, as a guest and signed in.

## Not in this ticket
- **Missing data of a part** (R-05): it still does not stop the order.
- **A message to the developers** other than the error in the log.
- **The final look of the build page** (R-15, SHOP-17). R-17 is about no single part, so I suggest its text stays above the drawing on a laptop too.
- **A fault that lasts only a moment:** if the check breaks at "Place order" but works again when the cart opens, the customer is back in the cart without a text. They can simply check out again.
