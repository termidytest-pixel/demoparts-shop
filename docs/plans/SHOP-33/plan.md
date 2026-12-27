# SHOP-33: The motherboard must fit the case, on the build page, in the cart and at the checkout

## Context
Today an ATX motherboard can be ordered with a case that is too small for it. After this ticket the build page and the cart name the problem at once (R-27), and the checkout sends the customer back (R-11). The catalogue already stores `form_factor` and `fits_boards`.

**Ticket and FSD:** they agree. SHOP-32, which this ticket waits for, is Done.

**Agreed with the plan:** the new spot for the text in the drawing (step 3), and working test first.

## Steps

1. **`demoparts/compat/__init__.py`**: `check_motherboard_fits_case`.
   - It splits the case's sizes at `;` and compares every motherboard with every case. Each pair that does not fit gives one R-27 problem, which stops the order.
   - An unknown value is skipped here and gives the R-05 text ("size", "motherboard sizes").
   - R-27 comes after R-04 and before R-05.

   *Proves:* R-27, all four examples. `tests/test_compat.py`:
   - `test_r27_motherboard_fits_case`
   - `test_r27_motherboard_must_fit_case` (exact text)
   - `test_r27_smallest_case_takes_only_the_smallest_size` (exact text)
   - `test_r27_unknown_size_is_not_an_error`
   - The R-05 and R-18 tests get the two new values. In `test_r05_says_nothing_until_all_parts_are_there`, motherboard + case leaves the "says nothing" list, because the two are now compared.

2. **`demoparts/apps/basket/fit.py`**: `form_factor` and `fits_boards` join `FIT_ATTRIBUTES`.

   *Proves:* the cart, `tests/test_cart.py`:
   - `test_r27_cart_shows_motherboard_does_not_fit_case` (also R-10: both parts stay in the cart)
   - `test_r27_limit_in_cart`
   - `test_r27_unknown_sizes_show_in_cart`
   - `test_r17_text_takes_the_place_of_r27`

   And the checkout, `tests/test_checkout.py`; each test asserts the orders:
   - `test_r27_proceed_to_checkout_goes_back_to_cart_as_guest`, `..._signed_in`
   - `test_r27_place_order_after_second_tab_as_guest`, `..._signed_in`: the checkout is open with CASE-0501, and the second tab adds MB-0204
   - `test_r27_unknown_sizes_order_goes_through_as_guest`, `..._signed_in`

3. **`demoparts/build/views.py`, `build_page.html`, `build.css`**: a new spot in the drawing, `at_motherboard`, at the lower left edge of the motherboard.
   - It is a new spot because under the R-01 text, R-27 could run into the R-03 text.
   - The red outlines of the motherboard and the case come by themselves.
   - The R-05 texts stay where they are today: "size" at the processor spot, "motherboard sizes" at the graphics card spot.

   *Proves:* the build page, `tests/test_build.py`:
   - `test_r27_page_shows_motherboard_does_not_fit_case`
   - `test_r27_limit_on_page`
   - `test_r27_reasons_in_the_lists` (R-07, in both the motherboard and the case list)
   - `test_r27_unknown_sizes_on_page` (above the drawing, in it and in the list, not red)
   - `test_r15_motherboard_text_stands_in_the_drawing`
   - `test_r17_text_takes_the_place_of_r27`

4. **The four good build tests** (page, cart, checkout as guest and signed in) get `r27` in their names. They already assert that there is no problem or that the order is made.

5. **Documents**: R-27 in `docs/decisions/0001-where-the-fit-check-runs.md`, and in `docs/traceability.md` a new row, the renamed tests, and the new tests and ticket at the other rules. A commit cannot contain its own hash, so the row says "the commit of SHOP-33" there.

## Verification
- `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test` (all 169 tests pass today).
- The four R-27 examples in the running shop, on a copy of the database.
- Screenshots at 1280 and 390: example 2, and all five problems at once (CPU-0102, MB-0205, RAM-0302, GPU-0401, CASE-0501, PSU-0601), to see that no text covers another.

## Not in this ticket
- **E-ATX motherboards.** We sell none and R-27 leaves this open. The code would say that one does not fit, because "E-ATX" is not the same as "E-ATX up to 277 mm".
- **The power supply size against the case.**
- **The mockup**, which does not show this text.
- **The sizes under the part names in the lists.** The FSD does not ask for them, so before a choice the customer does not see them there.
