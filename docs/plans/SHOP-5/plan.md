# SHOP-5: The graphics card must fit the case, in the cart and the checkout

## Context
Today a graphics card that is too long for the case can be ordered without a warning. After this ticket the cart names the problem with both lengths (R-03), and the checkout sends the customer back (R-11). The catalogue already stores `length_mm` and `max_gpu_length_mm` as whole numbers. The cart template and the checkout already handle every problem of the fit module. Design: decision 0001, option A.

**Ticket and FSD:** they agree. The FSD also checks R-03 on the build page, which the ticket leaves out on purpose. SHOP-3, which this ticket waits for, is Done.

## Steps

1. **`demoparts/compat/__init__.py`**: the kinds `graphics-card` (the slug in the shop, with a hyphen) and `case`, and `check_graphics_card_fits_case`. It compares every graphics card with every case and returns one R-03 problem, which stops the order, per pair where the card is longer than the case allows. The same length fits. A pair with an unknown length is skipped, without an error. `check_build` returns the R-03 problems after R-01 and R-02.
   *Proves:* R-03, all three examples. `tests/test_compat.py`:
   - `test_r03_graphics_card_fits_case`
   - `test_r03_graphics_card_must_fit_case` (exact text)
   - `test_r03_same_length_fits_and_one_mm_more_does_not` (338 and 339 mm)
   - `test_r03_unknown_length_is_not_an_error`

2. **`demoparts/apps/basket/fit.py`**: `length_mm` and `max_gpu_length_mm` join `FIT_ATTRIBUTES`, so the cart and the checkout both pass them on. Power supplies also have a `length_mm`; the check looks only at graphics cards, so it does no harm.
   *Proves:* R-03 in the cart, `tests/test_cart.py`:
   - `test_r01_r02_r03_good_build_has_no_warning_in_cart` (the existing test, renamed and extended)
   - `test_r03_cart_shows_graphics_card_does_not_fit`
   - `test_r03_limit_in_cart` (GPU-0401 changed to 338, then 339 mm in the test database)

   And in the checkout, `tests/test_checkout.py`; each test asserts the orders:
   - `test_r01_r02_r03_good_build_can_be_ordered_as_guest`, `..._signed_in` (existing, renamed)
   - `test_r03_proceed_to_checkout_goes_back_to_cart`
   - `test_r03_place_order_after_second_tab_as_guest`, `..._signed_in`. The second tab adds GPU-0401 and CASE-0501, because GPU-0401 alone fits the good build's case (348 of 377 mm).

   The R-03 texts go into `tests/base.py`, next to those of R-01 and R-02.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test` (all 34 tests pass today). Then R-03 examples 1 and 2 in the running shop. Example 3 stays in the automatic tests, so that the development catalogue does not change.

## Not in this ticket
- **Power supply** (R-04).
- **The "we do not know" text** (R-05). Until then an unknown length gives no text and the order goes through.
- **Two parts of one kind** (R-12). Until then two graphics cards that both fit can be ordered.
- **The build page**, also for R-03.
- **The motherboard against the case**, which version 1.0 does not check.
